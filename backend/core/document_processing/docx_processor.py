"""
DOCX Document Processor
Extracts text from Word documents
"""

import logging
from pathlib import Path
from typing import List
from langchain_core.documents import Document

try:
    from docx import Document as DocxDocument
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    logging.warning("python-docx not available. Install: pip install python-docx")

logger = logging.getLogger(__name__)


class DocxProcessor:
    """Process DOCX files"""
    
    def __init__(self):
        if not DOCX_AVAILABLE:
            raise ImportError("python-docx is required. Install with: pip install python-docx")
    
    def extract_text(self, file_path: str) -> str:
        """Extract text from DOCX file"""
        try:
            doc = DocxDocument(file_path)
            
            # Extract all paragraphs
            paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
            
            # Extract text from tables
            table_text = []
            for table in doc.tables:
                for row in table.rows:
                    row_text = [cell.text for cell in row.cells]
                    table_text.append(" | ".join(row_text))
            
            # Combine all text
            all_text = "\n\n".join(paragraphs)
            if table_text:
                all_text += "\n\n" + "\n".join(table_text)
            
            return all_text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting text from DOCX {file_path}: {e}")
            raise
    
    def process(self, file_path: str) -> List[Document]:
        """Process DOCX file and return LangChain Document"""
        text = self.extract_text(file_path)
        
        if not text:
            logger.warning(f"No text extracted from {file_path}")
            return []
        
        doc = Document(
            page_content=text,
            metadata={
                "source": str(Path(file_path).name),
                "file_path": str(file_path),
                "file_type": "docx",
                "extraction_method": "python-docx"
            }
        )
        
        logger.info(f"Extracted {len(text)} characters from {file_path}")
        return [doc]
