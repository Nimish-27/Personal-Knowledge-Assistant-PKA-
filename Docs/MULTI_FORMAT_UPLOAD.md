# Multi-Format File Upload Feature

## Overview
This document describes the comprehensive multi-format file upload feature added to the Personal Knowledge Assistant.

## Features

### 1. File Upload UX
- **"➕ Add Knowledge" Button**: Prominently displayed in the header
- **File Type Selector**: Interactive modal with 5 supported types:
  - 📄 PDF
  - 📝 DOCX
  - 📃 TXT
  - 📋 Markdown
  - 🖼️ Image
- **Extension Validation**: Automatic restriction and validation based on selected type
- **Visual Feedback**: Real-time upload status with success/error messages

### 2. Multi-Format Ingestion

#### Supported Formats

##### PDF Documents
- **Text PDFs**: Native text extraction using PyPDF
- **Scanned PDFs**: Automatic detection and OCR processing using Tesseract
- **Detection Logic**: Analyzes first 3 pages; if <50 words/page detected, triggers OCR
- **Metadata**: Tracks extraction method (direct vs OCR), page numbers, source file

##### DOCX Documents
- **Library**: python-docx
- **Extraction**: Paragraphs and table content
- **Metadata**: Source file, file type, extraction method

##### Text Files
- **Encoding Support**: UTF-8, Latin-1, CP1252, ISO-8859-1
- **Direct Read**: No preprocessing required
- **Metadata**: Basic file information

##### Markdown Files
- **Conversion**: Markdown → HTML → Plain Text
- **Libraries**: markdown + beautifulsoup4
- **Preserves**: Document structure while converting to searchable text

##### Images
- **OCR Engine**: Tesseract
- **Supported Formats**: JPG, JPEG, PNG, BMP, TIFF, GIF
- **Metadata**: Extraction method, source file

#### Storage Structure
```
data/
  users/
    <user_id>/
      knowledge_base/
        pdf/       # PDF documents
        docx/      # Word documents
        txt/        # Text files
        md/         # Markdown files
        image/      # Images
```

### 3. Unified Processing Pipeline

All documents flow through a consistent pipeline:

```
Upload → Validate → Store → Extract → Clean → Chunk → Embed → Vector Store
```

#### Pipeline Stages

1. **Validate**: Check file type matches expected extension
2. **Store**: Save to structured directory by type
3. **Extract**: Route to appropriate processor for content extraction
4. **Clean**: Remove excessive whitespace and control characters
5. **Chunk**: Split into optimal-sized chunks (configurable)
6. **Embed**: Generate vector embeddings (handled by existing system)
7. **Vector Store**: Add to ChromaDB for retrieval (automatic)

## Architecture

### Backend Components

#### Document Processors (`backend/core/document_processing/`)

- **`dispatcher.py`**: Central coordinator that routes files to appropriate processors
- **`pdf_processor.py`**: Enhanced with scanned PDF detection and OCR
- **`docx_processor.py`**: Word document extraction
- **`markdown_processor.py`**: Markdown to text conversion
- **`txt_processor.py`**: Plain text file reading
- **`image_processor.py`**: Image OCR processing
- **`text_chunker.py`**: Existing chunking logic (unchanged)

#### API Endpoints (`backend/main.py`)

- **`GET /api/file-types`**: Returns supported file types and extensions
- **`POST /api/upload`**: Handles file upload, validation, and processing

### Frontend Components

#### Upload Modal (`frontend/app/components/UploadModal.tsx`)
- React component with Framer Motion animations
- Two-step process: type selection → file upload
- Real-time validation and error handling
- Success indicators with processing statistics

#### Main Page Integration (`frontend/app/page.tsx`)
- "Add Knowledge" button in header
- Modal state management
- Success callback for UI updates

## Usage

### For Users

1. Click "➕ Add Knowledge" button in the header
2. Select file type from the visual selector
3. Choose file matching the selected type
4. Click "Upload"
5. Wait for processing confirmation
6. Document is now available for queries!

### For Developers

#### Adding a New File Type

1. **Create Processor** (`backend/core/document_processing/new_processor.py`):
```python
class NewProcessor:
    def extract_text(self, file_path: str) -> str:
        # Extract text from file
        pass
    
    def process(self, file_path: str) -> List[Document]:
        # Return LangChain Documents
        pass
```

2. **Update Dispatcher** (`dispatcher.py`):
```python
# Add to FileType enum
class FileType(str, Enum):
    NEW_TYPE = "new_type"

# Add to EXTENSION_MAP
EXTENSION_MAP = {
    '.ext': FileType.NEW_TYPE,
}

# Add processor initialization
self.new_processor = NewProcessor()

# Add to extract method
elif file_type == FileType.NEW_TYPE:
    return self.new_processor.process(file_path)
```

3. **Update Frontend** (`UploadModal.tsx`):
```typescript
{
  id: 'new_type',
  name: 'New Type',
  extensions: ['.ext'],
  icon: '📎'
}
```

## Configuration

### Environment Variables

```bash
# Optional: Tesseract OCR path (Windows)
TESSERACT_PATH=C:\Program Files\Tesseract-OCR\tesseract.exe

# OCR Language (default: eng)
OCR_LANGUAGE=eng

# Chunk size for text splitting (default: 1000)
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
```

### Dependencies

Install new dependencies:
```bash
pip install python-docx markdown beautifulsoup4 python-multipart
```

For OCR support (if not already installed):
```bash
pip install pytesseract pdf2image Pillow
```

Then install Tesseract OCR:
- **Windows**: Download from [GitHub](https://github.com/UB-Mannheim/tesseract/wiki)
- **macOS**: `brew install tesseract`
- **Linux**: `sudo apt-get install tesseract-ocr`

## API Reference

### POST /api/upload

Upload and process a file.

**Request:**
- **Method**: POST
- **Content-Type**: multipart/form-data
- **Body**:
  - `file`: File to upload
  - `file_type`: Type of file (pdf, docx, txt, md, image)

**Response:**
```json
{
  "status": "success",
  "filename": "document.pdf",
  "file_type": "pdf",
  "chunks": 42,
  "total_chars": 12543,
  "extraction_method": "direct"
}
```

**Error Codes:**
- `400`: Invalid file type or extension
- `409`: File already exists
- `500`: Processing failed

### GET /api/file-types

Get supported file types and extensions.

**Response:**
```json
{
  "types": [
    {
      "id": "pdf",
      "name": "PDF",
      "extensions": [".pdf"],
      "icon": "📄"
    },
    ...
  ]
}
```

## Testing

### Manual Testing

1. **PDF (Text)**:
   - Upload a standard PDF with selectable text
   - Verify "direct" extraction method in response

2. **PDF (Scanned)**:
   - Upload a scanned PDF or image-based PDF
   - Verify "ocr" extraction method in response
   - Check OCR accuracy in query results

3. **DOCX**:
   - Upload a Word document with text and tables
   - Verify both content types are extracted

4. **Markdown**:
   - Upload a .md file with headings, lists, and formatting
   - Verify structure is converted to plain text

5. **Image**:
   - Upload an image with clear text
   - Verify OCR extraction

6. **TXT**:
   - Upload a plain text file
   - Verify direct read

### Validation Testing

- Try uploading wrong file type for selected category
- Verify error message and rejection
- Test file size limits
- Test duplicate file names

## Troubleshooting

### OCR Not Working

**Symptom**: Scanned PDFs or images fail to process

**Solutions**:
1. Verify Tesseract is installed: `tesseract --version`
2. Set correct path in `.env`: `TESSERACT_PATH=...`
3. Check language data is installed
4. Try alternative: Uncomment `easyocr` in requirements.txt

### DOCX Processing Errors

**Symptom**: Word documents fail to upload

**Solution**: Ensure python-docx is installed: `pip install python-docx`

### Markdown Not Converting

**Symptom**: Markdown files appear with formatting symbols

**Solution**: Install dependencies: `pip install markdown beautifulsoup4`

### File Upload Fails

**Symptom**: Upload button doesn't work or returns error

**Solutions**:
1. Check backend is running on port 8000
2. Verify CORS settings in `routes.py`
3. Check file permissions in knowledge_base directory
4. Review backend logs for detailed errors

## Performance Considerations

### Large Files
- **PDFs**: Processing time scales with page count
- **OCR**: Significantly slower than direct extraction (300 DPI)
- **Recommendation**: For large scanned documents, consider preprocessing

### Concurrent Uploads
- Current implementation processes files sequentially
- Multiple users can upload simultaneously
- Consider adding queue system for high-volume scenarios

### Storage
- Raw files are stored in addition to vector embeddings
- Monitor disk space in `data/users/<user_id>/knowledge_base/`
- Consider cleanup strategy for old/unused files

## Future Enhancements

### Planned
- [ ] Batch upload support
- [ ] Progress indicators for long operations
- [ ] File preview before upload
- [ ] Document management interface (view/delete uploaded files)
- [ ] Support for more formats (RTF, CSV, Excel)
- [ ] Duplicate detection and handling
- [ ] File compression for storage

### Advanced
- [ ] Async processing with background workers
- [ ] Cloud storage integration (S3, Azure Blob)
- [ ] Advanced OCR with AI models
- [ ] Multi-language support
- [ ] Audio/video transcription
- [ ] Web page scraping and archiving

## Security Notes

- File type validation prevents arbitrary file execution
- Files are stored in isolated directory
- No direct file serving to users
- Consider adding:
  - File size limits
  - Virus scanning
  - User authentication and file ownership
  - Rate limiting

## License

Same as parent project.
