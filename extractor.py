import io
import shutil
from pathlib import Path
import cv2
import numpy as np
import pymupdf
import pytesseract
from PIL import Image, ImageOps

windows = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
if not shutil.which("tesseract") and windows.exists():
    pytesseract.pytesseract.tesseract_cmd = str(windows)


def ocr(image):
    gray = np.asarray(ImageOps.exif_transpose(image).convert("L"))
    binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    return pytesseract.image_to_string(binary, timeout=45)


def extract_text(file):
    data = file.getvalue()
    if not file.name.lower().endswith(".pdf"):
        with Image.open(io.BytesIO(data)) as image:
            return ocr(image)
    pages = []
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        for page in pdf:
            text = page.get_text()
            if not text.strip():
                pix = page.get_pixmap(dpi=300, colorspace=pymupdf.csRGB)
                text = ocr(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
            pages.append(text)
    return "\n".join(pages)
