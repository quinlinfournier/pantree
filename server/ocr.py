import os

import requests
from fastapi import UploadFile

from dotenv import load_dotenv

from image_utils import RECEIPT_PIC_DIR, process_receipt_image

load_dotenv()

class OCRError(Exception):
    pass


def ocr(receipt_image: UploadFile):
    receiptOcrEndPoint = 'https://ocr.asprise.com/api/v1/receipt'
    content = receipt_image.file.read()
    filename = process_receipt_image(content)
    file_bytes = (RECEIPT_PIC_DIR / filename).read_bytes()
    try: 
        r = requests.post(receiptOcrEndPoint, data={ 
            'api_key': os.environ.get("ASPRISE_API_KEY", "TEST"),
            'recognizer': 'auto',
            'ref_no': 'ocr_python_123',
           
            },
            files={
            "file": (filename, file_bytes, "image/jpeg")
            },
            timeout=30 
            )
        # Check for successful image reading
        r.raise_for_status()
        data = r.json()
        if not data.get("success") or not data.get("receipts"):
            raise OCRError("Couldn't read the receipt.")
    except requests.RequestException as e:
        raise OCRError("The OCR service is unavailable right now.") from e

    return data["receipts"][0]

