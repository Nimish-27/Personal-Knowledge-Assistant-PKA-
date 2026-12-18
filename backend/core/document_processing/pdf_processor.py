"""
PDF Processing with OCR Support
Handles both regular and scanned PDFs with parallel processing support
"""

import os
import io
from pathlib import Path
from typing import List, Tuple, Optional
import logging
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from functools import partial

# PDF Processing
from pypdf import PdfReader

# OCR
try:
    import pytesseract
    from pdf2image import convert_from_path
    from PIL import Image
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    print(" OCR not available. Install: pip install pytesseract pdf2image Pillow")

# Alternative OCR
try:
    import easyocr
    EASYOCR_AVAILABLE = True
except ImportError:
    EASYOCR_AVAILABLE = False

from langchain_core.documents import Document
from backend.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _process_single_page_ocr(args: Tuple[int, Image.Image, bool, Optional[str]]) -> Tuple[int, str]:
    """
    Helper function to process a single page with OCR (for parallel processing)
    Args: (page_number, image, use_easyocr, tesseract_path)
    Returns: (page_number, extracted_text)
    """
    page_num, image, use_easyocr, tesseract_path = args
    
    try:
        if use_easyocr and EASYOCR_AVAILABLE:
            import easyocr
            reader = easyocr.Reader(['en'])
            results = reader.readtext(image)
            text = " ".join([text for _, text, _ in results])
        elif OCR_AVAILABLE:
            if tesseract_path:
                pytesseract.pytesseract.tesseract_cmd = tesseract_path
            text = pytesseract.image_to_string(image, lang=settings.OCR_LANGUAGE)
        else:
            text = ""
        
        logger.info(f"  Processed page {page_num}")
        return (page_num, text)
    except Exception as e:
        logger.error(f"  Error processing page {page_num}: {e}")
        return (page_num, "")


class OCRProcessor:
    """Handles OCR processing for scanned documents with parallel support"""
    
    def __init__(self, use_easyocr: bool = False):
        self.use_easyocr = use_easyocr and EASYOCR_AVAILABLE
        
        if self.use_easyocr:
            self.reader = easyocr.Reader(['en'])
            logger.info("Using EasyOCR")
        elif OCR_AVAILABLE:
            if settings.TESSERACT_PATH:
                pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_PATH
            logger.info("Using Tesseract OCR")
        else:
            logger.warning("No OCR engine available!")
    
    def extract_text_from_image(self, image: Image.Image) -> str:
        """Extract text from a PIL Image"""
        if self.use_easyocr:
            results = self.reader.readtext(image)
            return " ".join([text for _, text, _ in results])
        elif OCR_AVAILABLE:
            return pytesseract.image_to_string(image, lang=settings.OCR_LANGUAGE)
        return ""
    
    def process_scanned_pdf(self, pdf_path: str, max_workers: Optional[int] = None) -> List[Tuple[int, str]]:
        """
        Process scanned PDF using OCR with parallel processing
        
        Args:
            pdf_path: Path to the PDF file
            max_workers: Maximum number of parallel workers (None = CPU count)
        
        Returns:
            List of (page_number, text) tuples
        """
        if not OCR_AVAILABLE and not EASYOCR_AVAILABLE:
            raise RuntimeError("OCR not available. Install pytesseract or easyocr.")
        
        logger.info(f" Running OCR on: {pdf_path}")
        
        # Convert PDF pages to images
        images = convert_from_path(pdf_path, dpi=300)
        total_pages = len(images)
        
        logger.info(f" Processing {total_pages} pages in parallel...")
        
        # Prepare arguments for parallel processing
        tesseract_path = settings.TESSERACT_PATH if hasattr(settings, 'TESSERACT_PATH') else None
        ocr_args = [
            (i + 1, image, self.use_easyocr, tesseract_path)
            for i, image in enumerate(images)
        ]
        
        # Process pages in parallel
        pages_text = []
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks
            futures = {executor.submit(_process_single_page_ocr, args): args[0] 
                      for args in ocr_args}
            
            # Gather results as they complete
            for future in as_completed(futures):
                try:
                    result = future.result()
                    pages_text.append(result)
                except Exception as e:
                    page_num = futures[future]
                    logger.error(f"  Failed to process page {page_num}: {e}")
        
        # Sort by page number to maintain order
        pages_text.sort(key=lambda x: x[0])
        
        logger.info(f" Completed OCR for {len(pages_text)}/{total_pages} pages")
        return pages_text


class PDFProcessor:
    """Main PDF processing class with OCR and parallel processing support"""
    
    def __init__(self, use_easyocr: bool = False, parallel: bool = True, max_workers: Optional[int] = None):
        """
        Initialize PDF processor
        
        Args:
            use_easyocr: Use EasyOCR instead of Tesseract
            parallel: Enable parallel processing for pages/PDFs
            max_workers: Maximum number of parallel workers (None = CPU count)
        """
        self.ocr = OCRProcessor(use_easyocr=use_easyocr)
        self.parallel = parallel
        self.max_workers = max_workers
    
    def is_scanned_pdf(self, pdf_path: str, sample_pages: int = 3) -> bool:
        """
        Detect if PDF is scanned (image-based) or has text
        Returns True if PDF needs OCR
        """
        try:
            reader = PdfReader(pdf_path)
            total_text = ""
            
            # Check first few pages
            for i, page in enumerate(reader.pages[:sample_pages]):
                text = page.extract_text() or ""
                total_text += text
            
            # If very little text found, likely scanned
            words = total_text.split()
            avg_words_per_page = len(words) / min(len(reader.pages), sample_pages)
            
            # Threshold: if less than 50 words per page, consider it scanned
            is_scanned = avg_words_per_page < 50
            
            if is_scanned:
                logger.info(f" Detected as scanned PDF: {pdf_path}")
            else:
                logger.info(f" Detected as text PDF: {pdf_path}")
                
            return is_scanned
            
        except Exception as e:
            logger.error(f"Error checking PDF: {e}")
            return False
    
    def extract_text_from_pdf(self, pdf_path: str) -> List[Document]:
        """
        Extract text from PDF, using OCR if needed
        Returns list of LangChain Documents
        """
        logger.info(f" Processing: {pdf_path}")
        
        documents = []
        pdf_name = Path(pdf_path).name
        
        # Check if OCR is needed
        needs_ocr = self.is_scanned_pdf(pdf_path)
        
        if needs_ocr:
            # Use OCR (with parallel processing if enabled)
            max_workers = self.max_workers if self.parallel else 1
            pages_text = self.ocr.process_scanned_pdf(pdf_path, max_workers=max_workers)
            
            for page_num, text in pages_text:
                if text.strip():
                    doc = Document(
                        page_content=text,
                        metadata={
                            "source": pdf_path,
                            "filename": pdf_name,
                            "page": page_num,
                            "extraction_method": "ocr"
                        }
                    )
                    documents.append(doc)
        else:
            # Direct text extraction
            reader = PdfReader(pdf_path)
            
            for i, page in enumerate(reader.pages):
                text = page.extract_text()
                
                if text and text.strip():
                    doc = Document(
                        page_content=text,
                        metadata={
                            "source": pdf_path,
                            "filename": pdf_name,
                            "page": i + 1,
                            "extraction_method": "direct"
                        }
                    )
                    documents.append(doc)
        
        logger.info(f" Extracted {len(documents)} pages from {pdf_name}")
        return documents
    
    def process(self, pdf_path: str) -> List[Document]:
        """
        Process PDF file (unified interface)
        Alias for extract_text_from_pdf
        """
        return self.extract_text_from_pdf(pdf_path)
    
    def process_directory(self, directory: str) -> List[Document]:
        """
        Process all PDFs in a directory with optional parallel processing
        
        Args:
            directory: Path to directory containing PDFs
        
        Returns:
            List of all extracted documents
        """
        all_documents = []
        pdf_files = list(Path(directory).glob("**/*.pdf"))
        
        logger.info(f" Found {len(pdf_files)} PDF files")
        
        if not pdf_files:
            return all_documents
        
        if self.parallel and len(pdf_files) > 1:
            logger.info(f" Processing PDFs in parallel (max_workers={self.max_workers or 'auto'})...")
            
            # Process PDFs in parallel using ThreadPoolExecutor
            # (ThreadPool is fine here since each PDF processing may include I/O)
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Submit all PDF processing tasks
                future_to_pdf = {
                    executor.submit(self.extract_text_from_pdf, str(pdf_path)): pdf_path
                    for pdf_path in pdf_files
                }
                
                # Gather results as they complete
                for future in as_completed(future_to_pdf):
                    pdf_path = future_to_pdf[future]
                    try:
                        docs = future.result()
                        all_documents.extend(docs)
                    except Exception as e:
                        logger.error(f" Error processing {pdf_path}: {e}")
        else:
            # Sequential processing
            for pdf_path in pdf_files:
                try:
                    docs = self.extract_text_from_pdf(str(pdf_path))
                    all_documents.extend(docs)
                except Exception as e:
                    logger.error(f" Error processing {pdf_path}: {e}")
        
        logger.info(f" Total pages extracted: {len(all_documents)}")
        return all_documents


class TextChunker:
    """Chunk documents for embedding"""
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", "! ", "? ", ", ", " ", ""]
        )
    
    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """Split documents into smaller chunks"""
        chunks = self.splitter.split_documents(documents)
        logger.info(f" Created {len(chunks)} chunks from {len(documents)} pages")
        return chunks


# Standalone function for quick use
def process_pdfs(directory: str, chunk_size: int = 1000, parallel: bool = True, 
                 max_workers: Optional[int] = None) -> List[Document]:
    """
    Quick function to process all PDFs in a directory with parallel support
    
    Args:
        directory: Directory containing PDF files
        chunk_size: Size of text chunks for embedding
        parallel: Enable parallel processing
        max_workers: Maximum number of parallel workers (None = CPU count)
    
    Returns:
        List of chunked documents ready for embedding
    """
    processor = PDFProcessor(parallel=parallel, max_workers=max_workers)
    chunker = TextChunker(chunk_size=chunk_size)
    
    documents = processor.process_directory(directory)
    chunks = chunker.chunk_documents(documents)
    
    return chunks


# Test
if __name__ == "__main__":
    # Test single PDF
    processor = PDFProcessor()
    
    test_pdf = "./knowledge_base/sample.pdf"
    if os.path.exists(test_pdf):
        docs = processor.extract_text_from_pdf(test_pdf)
        print(f"Extracted {len(docs)} pages")
        if docs:
            print(f"Sample content: {docs[0].page_content[:200]}...")