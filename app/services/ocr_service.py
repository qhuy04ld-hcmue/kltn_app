import io
import os

from pdf2image import convert_from_bytes
from google.cloud import vision


# ==============================
# Google Vision credential
# ==============================

os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "./api.json"

vision_client = vision.ImageAnnotatorClient()


# ==============================
# POPPLER PATH
# ==============================

POPPLER_PATH = r"C:\poppler\Library\bin"


# ==============================
# OCR single image
# ==============================

def ocr_image(image_bytes):

    try:

        image = vision.Image(content=image_bytes)

        response = vision_client.document_text_detection(image=image)

        if response.error.message:
            raise Exception(response.error.message)

        text = response.full_text_annotation.text

        return text

    except Exception as e:

        print("⚠️ Vision OCR error:", e)

        return ""


# ==============================
# OCR PDF multi-page
# ==============================

def extract_text_from_pdf(file_bytes):

    try:

        pages = convert_from_bytes(
            file_bytes,
            poppler_path=POPPLER_PATH
        )

        full_text = []

        for i, page in enumerate(pages):

            img = io.BytesIO()
            page.save(img, format="PNG")

            text = ocr_image(img.getvalue())

            if text:
                full_text.append(text)

            print(f"📄 OCR page {i+1}/{len(pages)}")

        final_text = "\n".join(full_text)

        return clean_text(final_text)

    except Exception as e:

        print("❌ OCR ERROR:", e)

        return ""


# ==============================
# Clean OCR text
# ==============================

import re

def clean_text(text):

    if not text:
        return ""

    # remove line breaks
    text = text.replace("\n", " ")
    text = text.replace("\t", " ")

    # remove multiple spaces
    text = re.sub(r"\s+", " ", text)

    # remove strange OCR characters
    text = re.sub(r"[^\w\sÀ-ỹ\-\./]", " ", text)

    # remove repeated punctuation
    text = re.sub(r"([.,])\1+", r"\1", text)

    # trim
    text = text.strip()

    # limit length tránh vượt token
    text = text[:20000]

    return text

'''
from google.cloud import vision
from google.oauth2 import service_account
from pdf2image import convert_from_bytes
import io


# ==============================
# GOOGLE VISION JSON KEY
# ==============================

SERVICE_ACCOUNT_FILE = "./api.json"

credentials = service_account.Credentials.from_service_account_file(
    SERVICE_ACCOUNT_FILE
)

client = vision.ImageAnnotatorClient(credentials=credentials)


# ==============================
# OCR PDF
# ==============================

def extract_text_from_pdf(file_bytes):

    pages = convert_from_bytes(file_bytes)

    full_text = ""

    for page in pages:

        img = io.BytesIO()
        page.save(img, format="PNG")

        image = vision.Image(content=img.getvalue())

        response = client.text_detection(image=image)

        texts = response.text_annotations

        if texts:
            full_text += texts[0].description + "\n"

    return full_text
'''