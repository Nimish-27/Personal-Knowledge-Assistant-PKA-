"""
Image Processor with OCR
Extracts text from images using Tesseract OCR
"""

import logging
from pathlib import Path
from typing import List
from langchain_core.documents import Document

try:
    import pytesseract
    from PIL import Image
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    logging.warning("pytesseract or Pillow not available. Install: pip install pytesseract Pillow")

from backend.config import settings

logger = logging.getLogger(__name__)


class ImageProcessor:
    """Process images with OCR"""
    
    def __init__(self):
        if not OCR_AVAILABLE:
            raise ImportError("pytesseract and Pillow are required. Install with: pip install pytesseract Pillow")
        
        # Set Tesseract path if configured
        if settings.TESSERACT_PATH:
            pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_PATH
    
    def extract_text(self, file_path: str) -> str:
        """Extract text from image using OCR"""
        try:
            # Open image
            image = Image.open(file_path)
            
            # Perform OCR
            text = pytesseract.image_to_string(image, lang='eng')
            
            return text.strip()
        
        except Exception as e:
            logger.error(f"Error extracting text from image {file_path}: {e}")
            raise
    
    def process(self, file_path: str) -> List[Document]:
        """Process image file and return LangChain Document"""
        text = self.extract_text(file_path)
        
        if not text:
            logger.warning(f"No text extracted from image {file_path}")
            return []
        
        doc = Document(
            page_content=text,
            metadata={
                "source": str(Path(file_path).name),
                "file_path": str(file_path),
                "file_type": "image",
                "extraction_method": "tesseract_ocr"
            }
        )
        
        logger.info(f"Extracted {len(text)} characters from image {file_path}")
        return [doc]
