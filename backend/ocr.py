"""
ocr.py — Extract text from uploaded PDF or image files.
"""

import io
import pdfplumber
import pytesseract
from PIL import Image

# If Tesseract is not in PATH, set the path here:
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from a PDF file (digital or scanned)."""
    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            # Try direct text extraction first
            page_text = page.extract_text()
            if page_text and page_text.strip():
                text_parts.append(page_text)
            else:
                # Fallback: render page as image and OCR it
                img = page.to_image(resolution=200).original
                ocr_text = pytesseract.image_to_string(img, lang="eng")
                text_parts.append(ocr_text)
    return "\n\n".join(text_parts).strip()


def extract_text_from_image(file_bytes: bytes) -> str:
    """Extract text from an image file using Tesseract OCR."""
    image = Image.open(io.BytesIO(file_bytes))
    # Convert to RGB if needed (handles PNG with alpha channel)
    if image.mode not in ("RGB", "L"):
        image = image.convert("RGB")
    text = pytesseract.image_to_string(image, lang="eng")
    return text.strip()


def extract_text(file_bytes: bytes, filename: str) -> str:
    """Auto-detect file type and extract text."""
    fname = filename.lower()
    if fname.endswith(".pdf"):
        return extract_text_from_pdf(file_bytes)
    elif fname.endswith((".jpg", ".jpeg", ".png", ".tiff", ".tif", ".bmp")):
        return extract_text_from_image(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: {filename}")