"""
Ingestion Status Tracker
Tracks file upload and processing status with persistence
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional
from enum import Enum
from datetime import datetime
import threading

logger = logging.getLogger(__name__)


class IngestionStatus(str, Enum):
    """File ingestion status"""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class FileIngestionRecord:
    """Record for a single file ingestion"""
    
    def __init__(
        self,
        file_id: str,
        filename: str,
        file_type: str,
        file_path: str,
        status: IngestionStatus = IngestionStatus.QUEUED,
        error_message: Optional[str] = None,
        chunks: int = 0,
        total_chars: int = 0,
        extraction_method: Optional[str] = None
    ):
        self.file_id = file_id
        self.filename = filename
        self.file_type = file_type
        self.file_path = file_path
        self.status = status
        self.error_message = error_message
        self.chunks = chunks
        self.total_chars = total_chars
        self.extraction_method = extraction_method
        self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            "file_id": self.file_id,
            "filename": self.filename,
            "file_type": self.file_type,
            "file_path": self.file_path,
            "status": self.status.value,
            "error_message": self.error_message,
            "chunks": self.chunks,
            "total_chars": self.total_chars,
            "extraction_method": self.extraction_method,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }
    
    @staticmethod
    def from_dict(data: Dict) -> 'FileIngestionRecord':
        """Create from dictionary"""
        record = FileIngestionRecord(
            file_id=data["file_id"],
            filename=data["filename"],
            file_type=data["file_type"],
            file_path=data["file_path"],
            status=IngestionStatus(data["status"]),
            error_message=data.get("error_message"),
            chunks=data.get("chunks", 0),
            total_chars=data.get("total_chars", 0),
            extraction_method=data.get("extraction_method")
        )
        record.created_at = data.get("created_at", record.created_at)
        record.updated_at = data.get("updated_at", record.updated_at)
        return record


class IngestionStatusTracker:
    """
    Tracks ingestion status for all files
    Thread-safe with persistence
    """
    
    def __init__(self, persistence_file: str = "data/ingestion_status.json"):
        self.persistence_file = Path(persistence_file)
        self.records: Dict[str, FileIngestionRecord] = {}
        self.lock = threading.Lock()
        
        # Ensure directory exists
        self.persistence_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Load existing records
        self._load()
    
    def _load(self):
        """Load records from persistence file"""
        if self.persistence_file.exists():
            try:
                with open(self.persistence_file, 'r') as f:
                    data = json.load(f)
                    for file_id, record_data in data.items():
                        self.records[file_id] = FileIngestionRecord.from_dict(record_data)
                logger.info(f"Loaded {len(self.records)} ingestion records from persistence")
            except Exception as e:
                logger.error(f"Failed to load ingestion records: {e}")
    
    def _save(self):
        """Save records to persistence file"""
        try:
            data = {file_id: record.to_dict() for file_id, record in self.records.items()}
            with open(self.persistence_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save ingestion records: {e}")
    
    def add_file(
        self,
        file_id: str,
        filename: str,
        file_type: str,
        file_path: str
    ) -> FileIngestionRecord:
        """Add a new file to tracking"""
        with self.lock:
            record = FileIngestionRecord(
                file_id=file_id,
                filename=filename,
                file_type=file_type,
                file_path=file_path,
                status=IngestionStatus.QUEUED
            )
            self.records[file_id] = record
            self._save()
            logger.info(f"Added file {file_id} ({filename}) to ingestion queue")
            return record
    
    def update_status(
        self,
        file_id: str,
        status: IngestionStatus,
        error_message: Optional[str] = None,
        chunks: int = 0,
        total_chars: int = 0,
        extraction_method: Optional[str] = None
    ):
        """Update file ingestion status"""
        with self.lock:
            if file_id not in self.records:
                logger.error(f"File {file_id} not found in records")
                return
            
            record = self.records[file_id]
            record.status = status
            record.error_message = error_message
            record.chunks = chunks
            record.total_chars = total_chars
            record.extraction_method = extraction_method
            record.updated_at = datetime.now().isoformat()
            
            self._save()
            logger.info(f"Updated file {file_id} status to {status.value}")
    
    def get_status(self, file_id: str) -> Optional[FileIngestionRecord]:
        """Get status for a specific file"""
        with self.lock:
            return self.records.get(file_id)
    
    def get_all_records(self) -> List[FileIngestionRecord]:
        """Get all ingestion records"""
        with self.lock:
            return list(self.records.values())
    
    def get_global_status(self) -> Dict:
        """Get global ingestion statistics"""
        with self.lock:
            total = len(self.records)
            queued = sum(1 for r in self.records.values() if r.status == IngestionStatus.QUEUED)
            processing = sum(1 for r in self.records.values() if r.status == IngestionStatus.PROCESSING)
            completed = sum(1 for r in self.records.values() if r.status == IngestionStatus.COMPLETED)
            failed = sum(1 for r in self.records.values() if r.status == IngestionStatus.FAILED)
            
            return {
                "total": total,
                "queued": queued,
                "processing": processing,
                "completed": completed,
                "failed": failed
            }
    
    def clear_old_records(self, days: int = 30):
        """Clear records older than specified days"""
        with self.lock:
            from datetime import timedelta
            cutoff = datetime.now() - timedelta(days=days)
            
            to_remove = []
            for file_id, record in self.records.items():
                record_date = datetime.fromisoformat(record.created_at)
                if record_date < cutoff and record.status in [IngestionStatus.COMPLETED, IngestionStatus.FAILED]:
                    to_remove.append(file_id)
            
            for file_id in to_remove:
                del self.records[file_id]
            
            if to_remove:
                self._save()
                logger.info(f"Cleared {len(to_remove)} old records")
