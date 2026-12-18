#!/bin/bash
# Setup script for multi-format upload feature

echo "🚀 Installing dependencies for multi-format upload feature..."

# Install Python dependencies
echo "📦 Installing Python packages..."
pip install python-docx markdown beautifulsoup4 python-multipart

# Check if Tesseract is installed
echo ""
echo "🔍 Checking for Tesseract OCR..."
if command -v tesseract &> /dev/null
then
    echo "✅ Tesseract is already installed"
    tesseract --version
else
    echo "❌ Tesseract is not installed"
    echo ""
    echo "Please install Tesseract OCR:"
    echo "  • macOS:   brew install tesseract"
    echo "  • Ubuntu:  sudo apt-get install tesseract-ocr"
    echo "  • Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki"
    echo ""
fi

# User-specific upload directories are created automatically after sign-in.
echo ""
echo "📁 Account storage will be created on first upload."

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. If Tesseract is not installed, please install it"
echo "2. On Windows, set TESSERACT_PATH in your .env file"
echo "3. Restart the backend server"
echo "4. Try uploading different document types!"
