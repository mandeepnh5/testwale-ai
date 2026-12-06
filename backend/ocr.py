import cv2
import pytesseract
from pytesseract import Output
from matplotlib import pyplot as plt
import numpy as np
from PIL import Image
import io
import os
from multiple_results_parser import ask
from summarize_parser import get_answer
from preprocess import preprocess_image

def run(image_path):
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image file not found: {image_path}")

    image_np = preprocess_image(image_path, "processed_image.png")

    custom_config = r'--oem 3 --psm 6'
    text = pytesseract.image_to_string(image_np, config=custom_config)
    return text

def answer(path):
    # text = run(path)
    text = "What is the function of a nucleus?"
    ans = get_answer(text)
    return ans
