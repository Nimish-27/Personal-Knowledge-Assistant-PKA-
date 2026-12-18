"""
Background Ingestion Worker
Processes file uploads in background using multithreading
"""

import logging
import queue
import threading
from typing import Optional
import uuid

from backend.core.ingestion.status_tracker import (
    IngestionStatusTracker,
    IngestionStatus,
    FileIngestionRecord
)

logger = logging.getLogger(__name__)


class IngestionTask:
    """Represents a file ingestion task"""
    
    def __init__(
        self,
        file_id: str,
        filename: str,
        file_type: str,
        file_path: str
    ):
        self.file_id = file_id
        self.filename = filename
        self.file_type = file_type
        self.file_path = file_path


class BackgroundIngestionWorker:
    """
    Background worker that processes file ingestion tasks
    Uses multithreading for non-blocking processing
    """
    
    def __init__(self, num_workers: int = 2):
        self.num_workers = num_workers
        self.task_queue = queue.Queue()
        self.status_tracker = IngestionStatusTracker()
        self.workers = []
        self.running = False
        self.dispatcher = None
        self.assistant = None
        
        logger.info(f"Initialized background ingestion worker with {num_workers} threads")
    
    def set_dispatcher(self, dispatcher):
        """Set the document dispatcher"""
        self.dispatcher = dispatcher
    
    def set_assistant(self, assistant):
        """Set the assistant for vector store operations"""
        self.assistant = assistant
    
    def start(self):
        """Start worker threads"""
        if self.running:
            logger.warning("Worker already running")
            return
        
        self.running = True
        
        for i in range(self.num_workers):
            worker = threading.Thread(
                target=self._worker_loop,
                name=f"IngestionWorker-{i}",
                daemon=True
            )
            worker.start()
            self.workers.append(worker)
        
        logger.info(f"Started {self.num_workers} ingestion worker threads")
    
    def stop(self):
        """Stop worker threads"""
        self.running = False
        
        # Add poison pills to wake up workers
        for _ in range(self.num_workers):
            self.task_queue.put(None)
        
        # Wait for workers to finish
        for worker in self.workers:
            worker.join(timeout=5)
        
        self.workers = []
        logger.info("Stopped all ingestion workers")
    
    def queue_file(
        self,
        filename: str,
        file_type: str,
        file_path: str
    ) -> str:
        """
        Queue a file for background ingestion
        Returns the file_id
        """
        # Generate unique file ID
        file_id = str(uuid.uuid4())
        
        # Add to status tracker
        self.status_tracker.add_file(
            file_id=file_id,
            filename=filename,
            file_type=file_type,
            file_path=file_path
        )
        
        # Queue the task
        task = IngestionTask(
            file_id=file_id,
            filename=filename,
            file_type=file_type,
            file_path=file_path
        )
        self.task_queue.put(task)
        
        logger.info(f"Queued file {filename} with ID {file_id}")
        return file_id
    
    def _worker_loop(self):
        """Main worker loop - runs in separate thread"""
        worker_name = threading.current_thread().name
        logger.info(f"{worker_name} started")
        
        while self.running:
            try:
                # Get task from queue (blocks with timeout)
                task = self.task_queue.get(timeout=1)
                
                # Check for poison pill
                if task is None:
                    break
                
                # Process the task
                self._process_task(task)
                
                # Mark task as done
                self.task_queue.task_done()
                
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"{worker_name} error: {e}", exc_info=True)
        
        logger.info(f"{worker_name} stopped")
    
    def _process_task(self, task: IngestionTask):
        """Process a single ingestion task"""
        logger.info(f"Processing file {task.file_id}: {task.filename}")
        
        # Update status to PROCESSING
        self.status_tracker.update_status(
            file_id=task.file_id,
            status=IngestionStatus.PROCESSING
        )
        
        try:
            # Ensure dispatcher is available
            if not self.dispatcher:
                raise Exception("Dispatcher not initialized")
            
            # Process through pipeline
            result = self.dispatcher.process_pipeline(task.file_path)
            
            if not result["success"]:
                raise Exception(result.get("error", "Processing failed"))
            
            # Get documents
            documents = result.get("documents", [])
            
            # Add to vector store if assistant is available
            if self.assistant and self.assistant.is_initialized and documents:
                self.assistant.vector_store.add_documents(documents)
                logger.info(f"Added {len(documents)} chunks to vector store for {task.filename}")
                
                # Rebuild RAG chain to include new documents
                self.assistant._setup_chains()
                logger.info(f"Rebuilt RAG chain with new documents")
            
            # Update status to COMPLETED
            self.status_tracker.update_status(
                file_id=task.file_id,
                status=IngestionStatus.COMPLETED,
                chunks=result.get("chunks", 0),
                total_chars=result.get("total_chars", 0),
                extraction_method=documents[0].metadata.get("extraction_method") if documents else None
            )
            
            logger.info(f"✓ Successfully processed {task.filename} ({task.file_id})")
            
        except Exception as e:
            logger.error(f"Failed to process {task.filename}: {e}", exc_info=True)
            
            # Update status to FAILED
            self.status_tracker.update_status(
                file_id=task.file_id,
                status=IngestionStatus.FAILED,
                error_message=str(e)
            )
    
    def get_status(self, file_id: str) -> Optional[FileIngestionRecord]:
        """Get status for a specific file"""
        return self.status_tracker.get_status(file_id)
    
    def get_all_records(self):
        """Get all ingestion records"""
        return self.status_tracker.get_all_records()
    
    def get_global_status(self):
        """Get global ingestion statistics"""
        queue_size = self.task_queue.qsize()
        stats = self.status_tracker.get_global_status()
        stats["queue_size"] = queue_size
        stats["workers_active"] = len([w for w in self.workers if w.is_alive()])
        return stats
