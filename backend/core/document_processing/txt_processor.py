"""
Text File Processor
Reads plain text files
"""

import logging
from pathlib import Path
from typing import List
from langchain_core.documents import Document

logger = logging.getLogger(__name__)


class TxtProcessor:
    """Process plain text files"""
    
    def extract_text(self, file_path: str) -> str:
        """Extract text from TXT file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            return text.strip()
        
        except UnicodeDecodeError:
            # Try with different encodings
            encodings = ['latin-1', 'cp1252', 'iso-8859-1']
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        text = f.read()
                    logger.info(f"Successfully read {file_path} with {encoding} encoding")
                    return text.strip()
                except UnicodeDecodeError:
                    continue
            
            logger.error(f"Could not decode {file_path} with any encoding")
            raise
        
        except Exception as e:
            logger.error(f"Error reading text file {file_path}: {e}")
            raise
    
    def process(self, file_path: str) -> List[Document]:
        """Process text file and return LangChain Document"""
        text = self.extract_text(file_path)
        
        if not text:
            logger.warning(f"No text extracted from {file_path}")
            return []
        
        doc = Document(
            page_content=text,
            metadata={
                "source": str(Path(file_path).name),
                "file_path": str(file_path),
                "file_type": "txt",
                "extraction_method": "direct_read"
            }
        )
        
        logger.info(f"Extracted {len(text)} characters from {file_path}")
        return [doc]
