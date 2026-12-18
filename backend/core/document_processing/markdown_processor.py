"""
Markdown Document Processor
Converts Markdown to plain text
"""

import logging
from pathlib import Path
from typing import List
from langchain_core.documents import Document

try:
    import markdown
    from bs4 import BeautifulSoup
    MARKDOWN_AVAILABLE = True
except ImportError:
    MARKDOWN_AVAILABLE = False
    logging.warning("markdown or beautifulsoup4 not available. Install: pip install markdown beautifulsoup4")

logger = logging.getLogger(__name__)


class MarkdownProcessor:
    """Process Markdown files"""
    
    def __init__(self):
        if not MARKDOWN_AVAILABLE:
            raise ImportError("markdown and beautifulsoup4 are required. Install with: pip install markdown beautifulsoup4")
    
    def extract_text(self, file_path: str) -> str:
        """Extract text from Markdown file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                md_content = f.read()
            
            # Convert Markdown to HTML
            html = markdown.markdown(md_content, extensions=['extra', 'codehilite'])
            
            # Extract plain text from HTML
            soup = BeautifulSoup(html, 'html.parser')
            text = soup.get_text(separator='\n')
            
            return text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting text from Markdown {file_path}: {e}")
            raise
    
    def process(self, file_path: str) -> List[Document]:
        """Process Markdown file and return LangChain Document"""
        text = self.extract_text(file_path)
        
        if not text:
            logger.warning(f"No text extracted from {file_path}")
            return []
        
        doc = Document(
            page_content=text,
            metadata={
                "source": str(Path(file_path).name),
                "file_path": str(file_path),
                "file_type": "markdown",
                "extraction_method": "markdown+beautifulsoup"
            }
        )
        
        logger.info(f"Extracted {len(text)} characters from {file_path}")
        return [doc]
