"""
Document Dispatcher
Central coordinator for multi-format document processing
Routes documents to appropriate processors and manages the unified pipeline
"""

import logging
from pathlib import Path
from typing import List, Optional, Dict
from enum import Enum

from langchain_core.documents import Document

from .pdf_processor import PDFProcessor
from .docx_processor import DocxProcessor
from .markdown_processor import MarkdownProcessor
from .txt_processor import TxtProcessor
from .image_processor import ImageProcessor
from .text_chunker import TextChunker

logger = logging.getLogger(__name__)


class FileType(str, Enum):
    """Supported file types"""
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    MARKDOWN = "md"
    IMAGE = "image"


class DocumentDispatcher:
    """
    Central dispatcher for document processing
    Implements the unified pipeline: extract → clean → chunk → embed → vector store
    """
    
    # File extension mappings
    EXTENSION_MAP = {
        '.pdf': FileType.PDF,
        '.docx': FileType.DOCX,
        '.doc': FileType.DOCX,
        '.txt': FileType.TXT,
        '.md': FileType.MARKDOWN,
        '.markdown': FileType.MARKDOWN,
        '.jpg': FileType.IMAGE,
        '.jpeg': FileType.IMAGE,
        '.png': FileType.IMAGE,
        '.bmp': FileType.IMAGE,
        '.tiff': FileType.IMAGE,
        '.gif': FileType.IMAGE,
    }
    
    def __init__(self, knowledge_base_path: str):
        """
        Initialize dispatcher with processors
        
        Args:
            knowledge_base_path: Root directory for storing uploaded files
        """
        self.knowledge_base_path = Path(knowledge_base_path)
        self.knowledge_base_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize processors
        try:
            from backend.config import settings
            self.pdf_processor = PDFProcessor(
                parallel=settings.ENABLE_PARALLEL_PROCESSING,
                max_workers=settings.MAX_WORKERS
            )
            self.docx_processor = DocxProcessor()
            self.markdown_processor = MarkdownProcessor()
            self.txt_processor = TxtProcessor()
            self.image_processor = ImageProcessor()
        except ImportError as e:
            logger.error(f"Failed to initialize processor: {e}")
            raise
        
        # Initialize chunker
        self.chunker = TextChunker()
        
        logger.info("Document dispatcher initialized")
    
    def get_file_type(self, file_path: str) -> Optional[FileType]:
        """
        Determine file type from extension
        
        Args:
            file_path: Path to file
            
        Returns:
            FileType enum or None if unsupported
        """
        extension = Path(file_path).suffix.lower()
        return self.EXTENSION_MAP.get(extension)
    
    def validate_file_type(self, file_path: str, expected_type: FileType) -> bool:
        """
        Validate that file matches expected type
        
        Args:
            file_path: Path to file
            expected_type: Expected file type
            
        Returns:
            True if file type matches
        """
        actual_type = self.get_file_type(file_path)
        return actual_type == expected_type
    
    def get_storage_path(self, file_type: FileType) -> Path:
        """
        Get storage directory for file type
        
        Args:
            file_type: Type of file
            
        Returns:
            Path to storage directory
        """
        type_dir = self.knowledge_base_path / file_type.value
        type_dir.mkdir(parents=True, exist_ok=True)
        return type_dir
    
    def extract(self, file_path: str) -> List[Document]:
        """
        Extract content from file based on type
        
        Args:
            file_path: Path to file
            
        Returns:
            List of LangChain Documents with extracted content
        """
        file_type = self.get_file_type(file_path)
        
        if not file_type:
            raise ValueError(f"Unsupported file type: {Path(file_path).suffix}")
        
        logger.info(f"Extracting content from {file_type.value} file: {file_path}")
        
        # Route to appropriate processor
        if file_type == FileType.PDF:
            return self.pdf_processor.process(file_path)
        elif file_type == FileType.DOCX:
            return self.docx_processor.process(file_path)
        elif file_type == FileType.MARKDOWN:
            return self.markdown_processor.process(file_path)
        elif file_type == FileType.TXT:
            return self.txt_processor.process(file_path)
        elif file_type == FileType.IMAGE:
            return self.image_processor.process(file_path)
        else:
            raise ValueError(f"No processor for file type: {file_type}")
    
    def clean(self, documents: List[Document]) -> List[Document]:
        """
        Clean extracted content
        
        Args:
            documents: List of documents to clean
            
        Returns:
            Cleaned documents
        """
        cleaned_docs = []
        
        for doc in documents:
            # Remove excessive whitespace
            content = doc.page_content
            content = '\n'.join(line.strip() for line in content.split('\n'))
            content = '\n'.join(line for line in content.split('\n') if line)
            
            # Remove control characters
            content = ''.join(char for char in content if char.isprintable() or char in '\n\t')
            
            # Update document
            doc.page_content = content.strip()
            cleaned_docs.append(doc)
        
        logger.info(f"Cleaned {len(cleaned_docs)} documents")
        return cleaned_docs
    
    def chunk(self, documents: List[Document]) -> List[Document]:
        """
        Chunk documents for embedding
        
        Args:
            documents: List of documents to chunk
            
        Returns:
            Chunked documents
        """
        return self.chunker.chunk_documents(documents)
    
    def process_pipeline(self, file_path: str) -> Dict:
        """
        Execute the complete unified pipeline for a file
        Pipeline: extract → clean → chunk → ready for embed & vector store
        
        Args:
            file_path: Path to file to process
            
        Returns:
            Dict with processing results and chunked documents
        """
        try:
            # Step 1: Extract
            documents = self.extract(file_path)
            
            if not documents:
                return {
                    "success": False,
                    "error": "No content extracted from file",
                    "documents": []
                }
            
            # Step 2: Clean
            cleaned_docs = self.clean(documents)
            
            # Step 3: Chunk
            chunked_docs = self.chunk(cleaned_docs)
            
            # Prepare result
            result = {
                "success": True,
                "file_path": str(file_path),
                "file_type": self.get_file_type(file_path).value,
                "original_documents": len(documents),
                "chunks": len(chunked_docs),
                "documents": chunked_docs,
                "total_chars": sum(len(doc.page_content) for doc in chunked_docs)
            }
            
            logger.info(
                f"Pipeline complete for {Path(file_path).name}: "
                f"{len(documents)} docs → {len(chunked_docs)} chunks "
                f"({result['total_chars']} chars)"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Pipeline failed for {file_path}: {e}")
            return {
                "success": False,
                "error": str(e),
                "documents": []
            }
    
    @staticmethod
    def get_allowed_extensions(file_type: FileType) -> List[str]:
        """
        Get allowed file extensions for a file type
        
        Args:
            file_type: Type of file
            
        Returns:
            List of allowed extensions (with dots)
        """
        if file_type == FileType.PDF:
            return ['.pdf']
        elif file_type == FileType.DOCX:
            return ['.docx', '.doc']
        elif file_type == FileType.TXT:
            return ['.txt']
        elif file_type == FileType.MARKDOWN:
            return ['.md', '.markdown']
        elif file_type == FileType.IMAGE:
            return ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif']
        return []
