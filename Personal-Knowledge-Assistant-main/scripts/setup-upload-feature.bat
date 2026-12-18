@echo off
REM Setup script for multi-format upload feature (Windows)

echo 🚀 Installing dependencies for multi-format upload feature...
echo.

REM Install Python dependencies
echo 📦 Installing Python packages...
pip install python-docx markdown beautifulsoup4 python-multipart

REM Check if Tesseract is installed
echo.
echo 🔍 Checking for Tesseract OCR...
where tesseract >nul 2>nul
if %errorlevel% equ 0 (
    echo ✅ Tesseract is already installed
    tesseract --version
) else (
    echo ❌ Tesseract is not installed
    echo.
    echo Please install Tesseract OCR:
    echo   Download from: https://github.com/UB-Mannheim/tesseract/wiki
    echo   After installation, add to your .env file:
    echo   TESSERACT_PATH=C:\Program Files\Tesseract-OCR\tesseract.exe
    echo.
)

REM Create directory structure
echo.
echo 📁 Creating storage directories...
if not exist "data\knowledge_base\pdf" mkdir "data\knowledge_base\pdf"
if not exist "data\knowledge_base\docx" mkdir "data\knowledge_base\docx"
if not exist "data\knowledge_base\txt" mkdir "data\knowledge_base\txt"
if not exist "data\knowledge_base\md" mkdir "data\knowledge_base\md"
if not exist "data\knowledge_base\image" mkdir "data\knowledge_base\image"

echo.
echo ✅ Setup complete!
echo.
echo Next steps:
echo 1. If Tesseract is not installed, please install it
echo 2. Set TESSERACT_PATH in your .env file (Windows only)
echo 3. Restart the backend server
echo 4. Try uploading different document types!
echo.
pause
