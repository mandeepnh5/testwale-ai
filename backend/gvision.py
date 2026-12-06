import cv2
import io
import os
import uuid
import base64
import numpy as np
from google.cloud import vision
from dotenv import load_dotenv

load_dotenv()
service_account_key=str(os.getenv("FIREBASE_SERVICE_ACCOUNT_KEY"))
if not service_account_key:
    raise ValueError("Missing FIREBASE_SERVICE_ACCOUNT_KEY in environment variables")

def preprocess_image(image_path: str) -> str:
    img = cv2.imread(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced_gray = clahe.apply(gray)
    blurred = cv2.GaussianBlur(enhanced_gray, (3, 3), 0)
    thresh = cv2.adaptiveThreshold(blurred, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                                   cv2.THRESH_BINARY_INV, 35, 10)

    edges = cv2.Canny(thresh, 50, 150, apertureSize=3)
    lines = cv2.HoughLines(edges, 1, np.pi / 180, 200)
    angles = []

    if lines is not None:
        for rho, theta in lines[:, 0]:
            angle = (theta * 180 / np.pi) - 90
            if -45 < angle < 45:
                angles.append(angle)

    median_angle = np.median(angles) if angles else 0
    (h, w) = gray.shape
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, float(median_angle), 1.0)
    rotated = cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    final_clahe = clahe.apply(rotated)
    final = cv2.resize(final_clahe, (800, 1000), interpolation=cv2.INTER_AREA)

    temp_path = f"preprocessed_{uuid.uuid4().hex}.png"
    cv2.imwrite(temp_path, final)
    return temp_path

def extract_text_from_image(base64_str: str) -> str:
    try:
        print("🔍 Decoding base64 image...")
        image_data = base64.b64decode(base64_str)
    except Exception as e:
        raise ValueError(f"Failed to decode base64 image: {e}")

    temp_filename = f"temp_input_{uuid.uuid4().hex}.png"
    with open(temp_filename, "wb") as f:
        f.write(image_data)

    processed_image_path = preprocess_image(temp_filename)

    client = vision.ImageAnnotatorClient.from_service_account_file(service_account_key)

    with io.open(processed_image_path, 'rb') as image_file:
        content = image_file.read()
    image = vision.Image(content=content)

    response = client.text_detection(image=image)  # type: ignore

    if response.error.message:
        raise Exception(f"API Error: {response.error.message}")

    texts = response.text_annotations

    os.remove(temp_filename)
    os.remove(processed_image_path)

    return texts[0].description if texts else ""
