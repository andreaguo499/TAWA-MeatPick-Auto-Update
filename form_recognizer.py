#!/usr/bin/env python3
"""
Enhanced Warehouse Form Recognition System with Google Vision API Integration
Processes PDF scans of warehouse picking tickets to extract handwritten information.
"""
import sys
IS_MAC = sys.platform.startswith("darwin")
print("IS_MAC:", IS_MAC)



import cv2
import numpy as np
import pandas as pd
import pytesseract
from PIL import Image, ImageDraw
from pdf2image import convert_from_path
import json
import re
import os
from typing import List, Dict, Tuple, Optional
import argparse
import base64
import io
from datetime import datetime
import fitz  # PyMuPDF for PDF text extraction
from pathlib import Path
import statistics
if not IS_MAC:
    from tensorflow.keras.models import load_model
    from config.paths import PathConfig
    
    # Initialize path configuration
    path_config = PathConfig()
    
    # Load model using proper path configuration
    model_path = path_config.models_dir / "digit_model.h5"
    model = load_model(str(model_path), compile=False)
#from form_recognizer2 import BracketColumnEraser
import task_creator
# Database and model imports
from config.database import db_config
from models.type import TicketPreprocessingTask, RawData, TaskStatus, TaskType
from rapidfuzz import fuzz

try:
    from google.cloud import vision  # noqa: F401
    GOOGLE_VISION_AVAILABLE = True
except ImportError:
    GOOGLE_VISION_AVAILABLE = False

gemini_model1 = "models/gemini-2.0-flash"
gemini_model2 = "models/gemini-2.0-flash-lite"

CASE_SENSITIVE = False   
def is_like(a, b, threshold=80):
    """Returns True if fuzzy similarity ≥ threshold%"""
    return fuzz.ratio(a.lower(), b.lower()) >= threshold

def ocr_last_word_bbox(image, keyword, case_sensitive=CASE_SENSITIVE):
    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    last = None
    last_left = 0
    for txt, left, top, w, h in zip(data["text"], data["left"], data["top"], data["width"], data["height"]):
        if not txt.strip():
            continue
        test = txt if case_sensitive else txt.lower()
        target = keyword if case_sensitive else keyword.lower()
        #print(test)
        if is_like(test,target) and left > last_left:
            print(left)
            last_left = left
            last = [left, top, left + w, top + h]
    return last


# --- Mock Gemini LLM outputs for testing ---
MOCK_LLM_DATA: Dict[int, Dict] = {
    1: {
        'TO': {'value': '0002686611', 'confidence': 1.0},
        'OB': {'value': '801501829', 'confidence': 1.0},
        'Items': [
            {'Item': {'value': '3330466', 'confidence': 1.0},
             'Qty Order': {'value': 5.0, 'confidence': 1.0},
             'UOM': {'value': 'CV', 'confidence': 1.0},
             'Picked': {'value': 11, 'confidence': 1.0}},
            {'Item': {'value': '1320254', 'confidence': 1.0},
             'Qty Order': {'value': 5.0, 'confidence': 1.0},
             'UOM': {'value': 'LB', 'confidence': 1.0},
             'Picked': {'value': None, 'confidence': 0.0}},
            {'Item': {'value': '1320060', 'confidence': 1.0},
             'Qty Order': {'value': 1.0, 'confidence': 1.0},
             'UOM': {'value': 'LB', 'confidence': 1.0},
             'Picked': {'value': 87, 'confidence': 1.0}},
            {'Item': {'value': '1320221', 'confidence': 1.0},
             'Qty Order': {'value': 2.0, 'confidence': 1.0},
             'UOM': {'value': 'LB', 'confidence': 1.0},
             'Picked': {'value': 59.2, 'confidence': 1.0}},
            {'Item': {'value': '3330056', 'confidence': 1.0},
             'Qty Order': {'value': 1.0, 'confidence': 1.0},
             'UOM': {'value': 'CV', 'confidence': 1.0},
             'Picked': {'value': 1, 'confidence': 1.0}},
            {'Item': {'value': '3300003', 'confidence': 1.0},
             'Qty Order': {'value': 1.0, 'confidence': 1.0},
             'UOM': {'value': 'CV', 'confidence': 1.0},
             'Picked': {'value': 1, 'confidence': 1.0}},
            {'Item': {'value': '1330830', 'confidence': 1.0},
             'Qty Order': {'value': 1.0, 'confidence': 1.0},
             'UOM': {'value': 'LB', 'confidence': 1.0},
             'Picked': {'value': 27.25, 'confidence': 1.0}},
            {'Item': {'value': '3130856', 'confidence': 1.0},
             'Qty Order': {'value': 2.0, 'confidence': 1.0},
             'UOM': {'value': 'LB', 'confidence': 1.0},
             'Picked': {'value': 38.6, 'confidence': 1.0}},
            {'Item': {'value': '1330570', 'confidence': 1.0},
             'Qty Order': {'value': 1.0, 'confidence': 1.0},
             'UOM': {'value': 'LB', 'confidence': 1.0},
             'Picked': {'value': 31.57, 'confidence': 1.0}},
            {'Item': {'value': '3130157', 'confidence': 1.0},
             'Qty Order': {'value': 3.0, 'confidence': 1.0},
             'UOM': {'value': 'LB', 'confidence': 1.0},
             'Picked': {'value': 147.05, 'confidence': 1.0}}
        ]
    },
    2: {
        'TO': {'value': '0002686612', 'confidence': 1.0},
        'OB': {'value': '801501829', 'confidence': 1.0},
        'Items': [
            {'Item': {'value': '1330056', 'confidence': 1.0},
             'Qty Order': {'value': 3.0, 'confidence': 1.0},
             'UOM': {'value': 'LB', 'confidence': 1.0},
             'Picked': {'value': 120, 'confidence': 1.0}},
            {'Item': {'value': '1328460', 'confidence': 1.0},
             'Qty Order': {'value': 3.0, 'confidence': 1.0},
             'UOM': {'value': 'LB', 'confidence': 1.0},
             'Picked': {'value': 66, 'confidence': 1.0}}
        ]
    }
}

# Gemini API imports and helpers
import google.generativeai as genai
from dotenv import load_dotenv
from pathlib import Path
import time
import shutil
# Gemini API key
load_dotenv()
API_KEY = os.getenv("GOOGLE_API_KEY")

if not API_KEY:
    raise ValueError("GOOGLE_API_KEY not found。Please set it up in .env ")

genai.configure(api_key=API_KEY)

# Gemini prompt instruction for table and form extraction (English only)
gemini_instruction = """
Please extract the following information from the image and output it strictly in the JSON format below.  
For each field (including TO, OB, and each entry in the Items array), also provide a confidence score between 0 and 1 (1 = completely certain, 0 = completely uncertain).  
Your output must be valid JSON, with no extra text or explanation.

{
  "TO":      {"value": "extracted TO value",      "confidence": confidence_score},
  "OB":      {"value": "extracted OB value",      "confidence": confidence_score},
  "Ship To": {"value":"extracted OB value",      "confidence": confidence_score}
  "Items": [
    {
      "Line#":     {"value": "extracted Line# value",      "confidence": confidence_score},
      "Item":      {"value": "extracted Item value",      "confidence": confidence_score},
      "Qty Order": {"value": numeric_value,            "confidence": confidence_score},
      "UOM":       {"value": "extracted UOM value",      "confidence": confidence_score},
      "Picked":    {"value": "extracted Picked value",  "confidence": confidence_score}
    },
    …
  ]
}

Field definitions:
- **TO**: the number to the right of "Transfer Order". Extract only the numeric digits, ignore any trailing marks, slashes, or other symbols.
- **OB**: the number to the right of "O/B Delivery". Extract only the numeric digits, ignore any trailing marks, slashes, or other symbols.
- **Ship To**: the string to the right of "Ship To",it looks like 1024-CA.
- **Items**: an array where each element has:
  - **Line#**: the line number beneath "Line#".
  - **Item**: the value beneath “Item Number”.
  - **Qty Order**: the value beneath “Qty Order”.
  - **UOM**: the value beneath “UOM”.
  - **Picked**
  - special instructions
    - If UOM is “LB”, this is the hand written number beneath “Qty Picked”. They can contain decimal points (e.g., “100.25”, “25”, “0”). If the extracted value does not match this pattern (digits and optional decimal point only), set its value to `null` and confidence to `0`.
    - If UOM is not “LB”, there is usually a handwritten number to the right starting with a slash (e.g., `/12`), and it may sometimes consist only of a slash (interpreted as 0). Treat an isolated slash with no digits as `0`.
    - sometimes certain printed value (e.g. Qty Order or UOM) may be scrathed replaced with hand written value, please not scratch in json
    - the last column outside of the printed table typicall will have a handwitten slash and a handwritten number like 3. It's faint and hard to recognize. have a json field called "hand written qty", keep it blank if you can't recognize, otherwise it should be a whole number

If any field cannot be found in the image, set its `"value"` to `null` and `"confidence"` to `0`.
"""

def get_pdf_page_bytes(doc, page_num):
    """
    Extract a single page from a PyMuPDF document as PDF bytes.
    """
    try:
        page = doc.load_page(page_num - 1)
        single_page_pdf = fitz.open()
        single_page_pdf.insert_pdf(doc, from_page=page_num - 1, to_page=page_num - 1)
        pdf_bytes = single_page_pdf.tobytes()
        return pdf_bytes
    except Exception as e:
        print(f"Error extracting PDF page bytes: {e}")
        return None

def call_gemini_api(pdf_bytes, instruction):
    """
    Call Gemini API with PDF bytes and instruction. Returns parsed JSON result or None.
    """
    try:
        model = genai.GenerativeModel(gemini_model1)
        response = model.generate_content(
            [
                instruction,
                {
                    # "mime_type": "application/pdf",
                    "mime_type": "image/jpeg",
                    "data": pdf_bytes
                }
            ],
            stream=False,
            safety_settings={
                "HARASSMENT": "BLOCK_NONE",
                "HATE_SPEECH": "BLOCK_NONE",
                "SEXUAL": "BLOCK_NONE",
                "DANGEROUS": "BLOCK_NONE"
            }
        )
        # Try to parse the response text as JSON
        text = response.text.strip()
        # Remove any code block markers or triple backticks
        text = re.sub(r"^```json|^```|```$", "", text, flags=re.MULTILINE).strip()
        return json.loads(text)
    except Exception as e:
        print(f"Gemini API error: {e}")
        return None

def predict_with_model(model,path):
    img = Image.open(path).convert("L").resize((128, 128))
    img_array = np.array(img) / 255.0
    img_rgb = np.stack([img_array]*3, axis=-1)
    img_rgb = np.expand_dims(img_rgb, axis=0)

    pred = model.predict(img_rgb)
    confidence = np.max(pred[0])   # highest softmax probability
    predicted_label = np.argmax(pred[0])
    return {
        'value':int(predicted_label),
        'confidence': float(confidence)
    }

class FormRecognizer:
    def extract_handwritten_picked_llm(self, image: Image.Image) -> Dict[str, float]:
        """
        Sends a cropped PIL image of the 'Picked' cell to Gemini for numeric extraction.
        Returns a dict: {'value': float or None, 'confidence': float}.
        """
        # Convert image crop to PNG bytes
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        img_bytes = buffer.getvalue()
        # Prepare Gemini image call with correct content parts format
        contents = [
            {"text": "Please recognize this handwritten quantity. It can be a whole number like 54 or a decimal number like 23.50 (the number should be on one row, ignore partial visible number above or below) or a check mark (just have CHECKMARK as a value in json) or 0 or a vetical bar or a slash (identify them in json) Return a JSON with fields 'value' (number or null) and 'confidence' (0.0-1.0)."},
            {"mime_type": "image/png", "data": img_bytes}
        ]
        model = genai.GenerativeModel(gemini_model2)
        response = model.generate_content(contents)
        text = response.text.strip()
        # Strip backticks if present
        text = re.sub(r"^```json|^```|```$", "", text, flags=re.MULTILINE).strip()
        try:
            result = json.loads(text)
        except:
            print(f"⚠️ Failed to parse GEMINI image response: {text}")
            result = {"value": None, "confidence": 0.0}
        return result

    def extract_second_handwritten_llm(self, image: Image.Image) -> Dict[str, float]:
        """
        Sends a cropped PIL image of the second handwritten column to Gemini for numeric extraction.
        Returns a dict: {'value': float or None, 'confidence': float}.
        """
        # Convert image crop to PNG bytes
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        img_bytes = buffer.getvalue()
        # Detailed prompt for Gemini
        prompt = (
            "Please recognize this handwritten quantity in the far-right column. "
            "It may be a whole number or a slash followed by a number. "
            "Return a JSON with fields 'value' (number or null) and 'confidence' (0.0-1.0)."
        )
        contents = [
            {"text": prompt},
            {"mime_type": "image/png", "data": img_bytes}
        ]
        model = genai.GenerativeModel(gemini_model2)
        response = model.generate_content(contents)
        text = response.text.strip()
        text = re.sub(r"^```json|^```|```$", "", text, flags=re.MULTILINE).strip()
        try:
            result = json.loads(text)
        except:
            print(f"⚠️ Failed to parse second column image response: {text}")
            result = {"value": None, "confidence": 0.0}
        return result
    def _find_header_bbox(self, image: Image.Image, header_text: str) -> Tuple[int, int, int, int]:
        """
        Locate a header line via OCR and return its bounding box (x, y, w, h)
        """
        cv_img = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        header_tokens = header_text.lower().split()

        try:
            # it expects the text to be two words (should make it more generic in the future)
            ocr_data = pytesseract.image_to_data(cv_img, output_type=pytesseract.Output.DICT)
            candidate_qty = []
            candidate_picked = []
            candidate_qty_boxes = []
            candidate_picked_boxes = []
            n_boxes = len(ocr_data['text'])
            for i in range(n_boxes):
                text = ocr_data['text'][i]
                if not text or not text.strip():
                    continue
                text_lc = text.lower()
                # Looser match: both words in one block
                if header_tokens[0] in text_lc and header_tokens[1] in text_lc:
                    x = ocr_data['left'][i]
                    y = ocr_data['top'][i]
                    w = ocr_data['width'][i]
                    h = ocr_data['height'][i]
 
                    return x, y, w, h
                # Save candidates for separate "Qty" or "Picked"
                elif header_tokens[0] in text_lc:
                    candidate_qty.append(i)
                    candidate_qty_boxes.append({'i': i, 'x': ocr_data['left'][i], 'y': ocr_data['top'][i], 'w': ocr_data['width'][i], 'h': ocr_data['height'][i]})
                elif header_tokens[1] in text_lc:
                    candidate_picked.append(i)
                    candidate_picked_boxes.append({'i': i, 'x': ocr_data['left'][i], 'y': ocr_data['top'][i], 'w': ocr_data['width'][i], 'h': ocr_data['height'][i]})

            # If not found, try pairing "Qty" and "Picked" on the same line (similar y)
            if candidate_qty_boxes and candidate_picked_boxes:
                # Try to pair closest y values for "Qty" and "Picked" on same line
                min_dist = float('inf')
                best_pair = None
                for qty_box in candidate_qty_boxes:
                    for picked_box in candidate_picked_boxes:
                        dy = abs(qty_box['y'] - picked_box['y'])
                        if dy < min_dist and dy < 20:  # threshold for "same line"
                            min_dist = dy
                            best_pair = (qty_box, picked_box)
                if best_pair:
                    qty_box, picked_box = best_pair
                    y_top = min(qty_box['y'], picked_box['y'])
                    y_bottom = max(qty_box['y'] + qty_box['h'], picked_box['y'] + picked_box['h'])
                    x_left = min(qty_box['x'], picked_box['x'])
                    x_right = max(qty_box['x'] + qty_box['w'], picked_box['x'] + picked_box['w'])
                    x_start = max(0, x_left - 10)
                    x_end = x_right + 10
                    
                    # Ensure positive width and height
                    width = max(1, x_end - x_start)
                    height = max(1, y_bottom - y_top)
                    return x_start, y_top, width, height
            
            # If no valid bbox found, return a default safe bbox at top of image
            print(f"⚠️ Warning: Could not find header '{header_text}', using default bbox")
            return 0, 0, image.width, 50
        except Exception as e:
            print(f"Warning: finding header failed: {e}")
            # Return a safe default bbox
            return 0, 0, image.width if hasattr(image, 'width') else 100, 50


    def _find_left_edge_by_ink(self, image: Image.Image, header_bbox: Tuple[int,int,int,int],
                              extra_height: int=20, thresh: int=200) -> int:
        """
        Crop a strip beneath header_bbox, threshold to binary, and find the first
        column containing ink. Returns absolute x-coordinate.
        """
        x, y, w, h = header_bbox
        # Crop region just below header
        crop = image.crop((x, y + h, x + w, y + h + extra_height))
        cv_crop = cv2.cvtColor(np.array(crop), cv2.COLOR_RGB2GRAY)
        # Invert threshold: ink becomes white
        _, bw = cv2.threshold(cv_crop, thresh, 255, cv2.THRESH_BINARY_INV)
        cols = np.any(bw == 255, axis=0)
        ink_cols = np.where(cols)[0]
        if len(ink_cols) == 0:
            return x
        return x + int(ink_cols[0])

    def find_and_draw_header(self, image: Image.Image, header_text: str) -> Tuple[int, int, int, int]:
        """
        Locate a header, refine its left edge by actual ink pixels, draw a green box,
        and return the refined (x, y, w, h).
        """
        # Fuzzy locate header via OCR spans
        x, y, w, h = self._find_header_bbox(image, header_text)
        # Refine left boundary by detecting first dark pixel under header
        refined_x = self._find_left_edge_by_ink(image, (x, y, w, h))
        # Adjust width to preserve the original right edge
        refined_w = (x + w) - refined_x
        cv_img = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        # Draw green box at refined position
        cv2.rectangle(cv_img, (refined_x, y), (refined_x + refined_w, y + h), (0, 255, 0), 2)
        annotated = Image.fromarray(cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB))
        image.paste(annotated)
        return refined_x, y, refined_w, h

    def _draw_row_lines_on_image(self, image: Image.Image, lines: List[int], color=(0, 128, 0)) -> Image.Image:
        """Return a copy of image with horizontal lines drawn at specified y positions."""
        if not lines:
            return image
        cv_img = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        h, w = cv_img.shape[:2]
        for y in lines:
            y_clamped = min(max(int(round(y)), 0), h - 1)
            cv2.line(cv_img, (0, y_clamped), (w, y_clamped), color, 1)
        return Image.fromarray(cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB))

    def _supplement_row_lines(
        self,
        row_lines: List[int],
        row_start: int,
        expected_count: int,
        baseline_gap: float,
        max_y: int
    ) -> List[int]:
        """
        Ensure the number of row separators matches expected_count by splitting large gaps.
        """
        if expected_count <= 0:
            return row_lines

        lines = sorted(row_lines)
        gap_fallback = baseline_gap if baseline_gap > 0 else 40

        if not lines:
            return [
                int(round(row_start + gap_fallback * (idx + 1)))
                for idx in range(expected_count)
            ]

        while len(lines) < expected_count:
            segments = []
            prev = row_start
            for line in lines:
                segments.append((line - prev, prev, line))
                prev = line
            segments.append((gap_fallback, prev, prev + gap_fallback))
            gap, start, end = max(segments, key=lambda s: s[0])
            if gap <= 1:
                break
            new_line = int(round(start + gap / 2))
            new_line = min(max(new_line, row_start + 1), max_y - 1)
            if new_line not in lines:
                lines.append(new_line)
                lines.sort()
            else:
                break

        return sorted(set(min(max(line, row_start + 1), max_y - 1) for line in lines))
    
    def __init__(self, aws_enabled=False, google_vision_enabled=False, confidence_threshold=0.8, use_mock_llm: bool=False, debug_show_images: bool=False):
        """
        Initialize the form recognizer.
        
        Args:
            aws_enabled: Whether to use AWS services (requires credentials)
            google_vision_enabled: Whether to use Google Vision API
            confidence_threshold: Confidence threshold below which human validation is required
            use_mock_llm: If True, use mock LLM JSON output instead of calling Gemini API
            debug_show_images: If True, display intermediate images during processing (for debugging)
        """
        self.aws_enabled = aws_enabled
        self.google_vision_enabled = google_vision_enabled and GOOGLE_VISION_AVAILABLE
        self.confidence_threshold = confidence_threshold
        self.results = []
        self.validation_queue = []
        self.use_mock_llm = use_mock_llm
        self.debug_show_images = debug_show_images

    def convert_pdf_to_images(self, pdf_path: str) -> List[Image.Image]:
        """Convert PDF to high-resolution images."""
        try:
            images = convert_from_path(pdf_path, dpi=300)
            return images
        except Exception as e:
            print(f"Error converting PDF: {e}")
            return []

    def mask_brackets(self, image: Image.Image, x: int, y: int, w: int, h: int) -> Image.Image:
        """
        Mask the entire vertical region under the 'Qty Picked' heading to remove bracket noise.
        Use static left/right strips, shifted inward by half their width.
        The mask strips are filled in red for debugging alignment.
        """
        cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        masked_image = cv_image.copy()
        # Draw green box for header
        cv2.rectangle(masked_image, (x, y), (x + w, y + h), (0, 255, 0), 2)
        y_start = y + h
        y_end   = masked_image.shape[0]
        # Static masking strips shifted half-strip inward
        strip_width = int(w * 0.1)
        half_strip = strip_width // 2
        # Left strip: centered at the left edge, moved half-strip inward
        left_start = max(0, x - 3*half_strip)
        left_end = x + half_strip
        cv2.rectangle(
            masked_image,
            (left_start, y_start),
            (left_end, y_end),
            (255, 255, 255),
            -1
        )
        # Right strip: centered at the right edge, moved half-strip inward
        right_start = x + w - half_strip
        right_end = min(masked_image.shape[1], x + w + 3*half_strip)
        cv2.rectangle(
            masked_image,
            (right_start, y_start),
            (right_end, y_end),
            (255, 255, 255),
            -1
        )
        # Show and return masked image
        masked_pil = Image.fromarray(cv2.cvtColor(masked_image, cv2.COLOR_BGR2RGB))
        if self.debug_show_images:
            masked_pil.show()
        return masked_pil
           

    def detect_table_grid(
        self,
        image: Image.Image,
        header_bbox: Tuple[int, int, int, int],
        save_path: Optional[Path] = None,
        digit_anchors: Optional[List[Dict[str, int]]] = None
    ) -> Dict[str, List]:
        """
        Detect table rows by aggregating OCR text lines within the central band of the page.
        After every pair of consecutive text lines, draw a horizontal guide to mark the row boundary.
        """
        print(f"🐞 DEBUG detect_table_grid: header_bbox={header_bbox}")
        x, y, w, h = header_bbox
        img_w, img_h = image.size
        valid_y_min = 0
        valid_y_max = img_h
        left_x_max = int(img_w * 0.45)
        print(f"🔍 Left x threshold for item anchors: {left_x_max}")

        # Convert to OpenCV and draw header box
        cv_img = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        cv2.rectangle(cv_img, (x, y), (x + w, y + h), (0, 128, 0), 2)
        cv2.rectangle(cv_img, (0, valid_y_min), (img_w, valid_y_max), (255, 0, 0), 1)

        # OCR for tokens
        gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
        data = pytesseract.image_to_data(gray, output_type=pytesseract.Output.DICT)

        # Capture OCR tokens within the vertical band
        lines = {}
        seven_digit_tokens = []
        if digit_anchors:
            print(f"🔁 Prefilling {len(digit_anchors)} digit anchors from previous pass")
            seven_digit_tokens.extend(anchor.copy() for anchor in digit_anchors)
        conf_values = data.get('conf', [0]*len(data.get('text', [])))
        for i, txt in enumerate(data.get('text', [])):
            txt = txt.strip()
            if not txt:
                continue
            x_i = data['left'][i]
            y_i = data['top'][i]
            h_i = data['height'][i]
            conf = float(conf_values[i])

            # skip tokens outside our area of interest
            if conf < 0:
                continue
            bottom_y = y_i + h_i
            if not (valid_y_min <= bottom_y <= valid_y_max):
                if txt.isdigit() and 5 <= len(txt) <= 8:
                    print(f"⚪ Skipping digits {txt} at y={bottom_y} outside vertical band ({valid_y_min}-{valid_y_max})")
                continue
            if x_i > left_x_max:
                if txt.isdigit() and 5 <= len(txt) <= 8:
                    print(f"⚪ Skipping digits {txt} at x={x_i} beyond left bound {left_x_max}")
                continue
            if re.fullmatch(r'\d{6,8}', txt):
                print(f"✅ Detected digit token {txt} @ (x={x_i}, y={y_i}, conf={conf})")
                cv2.rectangle(cv_img, (x_i, y_i), (x_i + data['width'][i], y_i + h_i), (255, 0, 255), 1)
                seven_digit_tokens.append({
                    'text': txt,
                    'top': y_i,
                    'bottom': bottom_y,
                    'left': x_i,
                    'right': x_i + data['width'][i]
                })
            line_id = (
                data.get('block_num', [0]*len(data.get('text', [])))[i],
                data.get('par_num', [0]*len(data.get('text', [])))[i],
                data.get('line_num', [0]*len(data.get('text', [])))[i]
            )
            info = lines.setdefault(line_id, {
                'top': y_i,
                'bottom': bottom_y,
                'min_x': x_i,
                'max_x': x_i + data['width'][i],
                'count': 0,
                'tokens': []
            })
            info['top'] = min(info['top'], y_i)
            info['bottom'] = max(info['bottom'], bottom_y)
            info['min_x'] = min(info['min_x'], x_i)
            info['max_x'] = max(info['max_x'], x_i + data['width'][i])
            info['count'] += 1
            info['tokens'].append({
                'text': txt,
                'left': x_i,
                'right': x_i + data['width'][i],
                'top': y_i,
                'bottom': bottom_y
            })

        # Allow fallback detection by merging digit tokens within the same OCR line
        for info in lines.values():
            token_seq = sorted(info.get('tokens', []), key=lambda t: t['left'])
            current_seq = []
            max_gap = 12
            for token in token_seq:
                if re.fullmatch(r'\d+', token['text']):
                    if current_seq and token['left'] - current_seq[-1]['right'] <= max_gap:
                        current_seq.append(token)
                    else:
                        if current_seq:
                            number = ''.join(t['text'] for t in current_seq)
                            if 5 <= len(number) <= 8 and current_seq[0]['left'] <= left_x_max:
                                print(f"🔧 Merged digit run {number} from tokens {[t['text'] for t in current_seq]}")
                                seven_digit_tokens.append({
                                    'text': number,
                                    'top': min(t['top'] for t in current_seq),
                                    'bottom': max(t['bottom'] for t in current_seq),
                                    'left': current_seq[0]['left'],
                                    'right': current_seq[-1]['right']
                                })
                        current_seq = [token]
                else:
                    if current_seq:
                        number = ''.join(t['text'] for t in current_seq)
                        if 5 <= len(number) <= 8 and current_seq[0]['left'] <= left_x_max:
                            print(f"🔧 Merged digit run {number} from tokens {[t['text'] for t in current_seq]}")
                            seven_digit_tokens.append({
                                'text': number,
                                'top': min(t['top'] for t in current_seq),
                                'bottom': max(t['bottom'] for t in current_seq),
                                'left': current_seq[0]['left'],
                                'right': current_seq[-1]['right']
                            })
                        current_seq = []
            if current_seq:
                number = ''.join(t['text'] for t in current_seq)
                if 5 <= len(number) <= 8 and current_seq[0]['left'] <= left_x_max:
                    print(f"🔧 Merged digit run {number} from tokens {[t['text'] for t in current_seq]}")
                    seven_digit_tokens.append({
                        'text': number,
                        'top': min(t['top'] for t in current_seq),
                        'bottom': max(t['bottom'] for t in current_seq),
                        'left': current_seq[0]['left'],
                        'right': current_seq[-1]['right']
                    })

        print(f"🔍 Total digit anchors collected: {len(seven_digit_tokens)}")
        if len(seven_digit_tokens) < 1:
            print("🐞 DEBUG: No seven-digit item numbers found for row detection")
            return {'row_lines': [], 'digit_anchors': []}

        # Sort by vertical position and ensure unique rows by merging close detections
        seven_digit_tokens.sort(key=lambda t: t['top'])
        merged_starts = []
        merge_tol = 8  # pixels
        for token in seven_digit_tokens:
            if not merged_starts:
                merged_starts.append(token)
                print(f"🔷 Seed row from token {token['text']} top={token['top']} bottom={token['bottom']}")
                continue
            last = merged_starts[-1]
            if abs(token['top'] - last['top']) <= merge_tol:
                last['top'] = min(last['top'], token['top'])
                last['bottom'] = max(last['bottom'], token['bottom'])
                last['left'] = min(last['left'], token['left'])
                last['right'] = max(last['right'], token['right'])
                print(f"🔄 Merged token {token['text']} into existing row: new top={last['top']} bottom={last['bottom']}")
            else:
                merged_starts.append(token)
                print(f"➕ New row anchor {token['text']} top={token['top']} bottom={token['bottom']}")

        if len(merged_starts) < 1:
            print("🐞 DEBUG: Seven-digit numbers merged to zero rows")
            return {'row_lines': [], 'digit_anchors': []}

        # Determine average row height using surrounding OCR lines as fallback
        if lines:
            line_heights = [max(1, info['bottom'] - info['top']) for info in lines.values()]
            avg_line_height = statistics.mean(line_heights) if line_heights else 20
            median_line_height = statistics.median(line_heights) if line_heights else avg_line_height
        else:
            height_samples = [max(5, token['bottom'] - token['top']) for token in merged_starts]
            avg_line_height = statistics.mean(height_samples) if height_samples else 20
            median_line_height = statistics.median(height_samples) if height_samples else avg_line_height

        row_lines = []
        row_tops = [int(round(token['top'])) for token in merged_starts]
        spacing_candidates = [row_tops[i+1] - row_tops[i] for i in range(len(row_tops) - 1) if row_tops[i+1] > row_tops[i]]
        baseline_spacing = (
            statistics.median(spacing_candidates)
            if spacing_candidates
            else avg_line_height
        )
        for idx, token in enumerate(merged_starts):
            if idx + 1 < len(merged_starts):
                next_top = merged_starts[idx + 1]['top']
                y_end = int(round(next_top))
                if y_end <= token['bottom']:
                    y_end = int(round(token['bottom'] + max(3, avg_line_height * 0.2)))
            else:
                y_end = int(round(token['top'] + baseline_spacing))
            if row_lines and y_end <= row_lines[-1]:
                y_end = row_lines[-1] + max(3, int(round(avg_line_height * 0.25)))
            y_end = min(max(y_end, valid_y_min), valid_y_max)
            cv2.rectangle(
                cv_img,
                (token['left'], int(token['top'])),
                (token['right'], int(token['bottom'])),
                (0, 0, 255),
                2
            )
            label = f"{idx+1}:{token['text']}"
            cv2.putText(
                cv_img,
                label,
                (token['left'], max(valid_y_min, int(token['top']) - 5)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 0, 255),
                1,
                cv2.LINE_AA
            )
            print(f"🐞 DEBUG: Drawing row line {idx+1} for token top={token['top']} bottom={token['bottom']} → y={y_end}")
            row_lines.append(y_end)

        # Enforce even distribution by checking spacing consistency
        deduped = []
        for end in row_lines:
            end = min(max(end, valid_y_min), valid_y_max)
            if deduped and abs(end - deduped[-1]) <= 2:
                continue
            deduped.append(end)
        row_lines = deduped

        for end in row_lines:
            cv2.line(cv_img, (0, end), (img_w, end), (0, 128, 0), 1)

        # Show annotated image and return the lines
        annotated = Image.fromarray(cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB))
        if save_path:
            try:
                annotated.save(save_path)
                print(f"💾 Saved grid debug image: {save_path}")
            except Exception as e:
                print(f"⚠️ Failed to save grid debug image {save_path}: {e}")
        if self.debug_show_images:
            annotated.show()
        return {
            'row_lines': row_lines,
            'digit_anchors': merged_starts,
            'avg_line_height': avg_line_height,
            'baseline_spacing': baseline_spacing if 'baseline_spacing' in locals() else avg_line_height
        }

    def extract_text_with_coordinates(self, image: Image.Image, debug: bool = False) -> Dict:
        """Extract text with bounding box coordinates using Tesseract and optionally Google Vision."""
        results = {}
        
        try:
            custom_config = r'--oem 3 --psm 6 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,-/[]✓√×'
            ocr_data = pytesseract.image_to_data(image, config=custom_config, output_type=pytesseract.Output.DICT)
            text_only = pytesseract.image_to_string(image, config=custom_config)
            
            results['tesseract'] = {
                'detailed': ocr_data,
                'text_only': text_only,
                'method': 'tesseract'
            }
        except Exception as e:
            print(f"Error in Tesseract OCR: {e}")
            results['tesseract'] = {'detailed': {}, 'text_only': '', 'method': 'tesseract'}
        
        best_result = self._choose_best_ocr_result(results)
        if debug:
            ocr = best_result['detailed']
            lines = {}
            n = len(ocr.get('text', []))
            for i in range(n):
                word = ocr['text'][i].strip()
                if not word:
                    continue
                line_no = ocr.get('line_num', [None]*n)[i]
                lines.setdefault(line_no, []).append(word)
            # Attach line-by-line text as a list of joined strings
            best_result['lines'] = {ln: " ".join(words) for ln, words in sorted(lines.items())}
            # Print debug lines
            print("🔍 OCR Debug Lines:")
            for ln, txt in best_result['lines'].items():
                print(f"  Line {ln}: {txt}")
            # Build segments mapping for each line
            segments = {}
            for i in range(n):
                word = ocr['text'][i].strip()
                if not word:
                    continue
                line_no = ocr.get('line_num', [None]*n)[i]
                conf = float(ocr.get('conf', [0]*n)[i])
                x = int(ocr.get('left', [0]*n)[i])
                y = int(ocr.get('top', [0]*n)[i])
                w = int(ocr.get('width', [0]*n)[i])
                h = int(ocr.get('height', [0]*n)[i])
                segments.setdefault(line_no, []).append({
                    'text': word,
                    'confidence': conf,
                    'bbox': (x, y, w, h)
                })
            best_result['segments'] = {ln: segs for ln, segs in sorted(segments.items())}
            # Rebuild normalized text_only from segments for accurate token separation
            normalized_lines = []
            for ln in sorted(best_result['segments']):
                segs = best_result['segments'][ln]
                # Sort segments by x-coordinate
                segs_sorted = sorted(segs, key=lambda s: s['bbox'][0])
                # Join texts with a space
                normalized_lines.append(" ".join(s['text'] for s in segs_sorted))
            best_result['text_only'] = "\n".join(normalized_lines)
            print("🔍 Normalized Text Only:")
            print(best_result['text_only'])
            # Print detailed segment info for each line
            print("🔍 OCR Segments:")
            for ln, segs in best_result.get('segments', {}).items():
                for seg in segs:
                    text = seg['text']
                    conf = seg['confidence']
                    x, y, w, h = seg['bbox']
                    print(f"  Line {ln}: '{text}' (conf={conf:.1f}%) bbox=({x},{y},{w},{h})")
        return best_result
    
    
    
    def _calculate_average_confidence(self, ocr_data: Dict) -> float:
        """Calculate average confidence from OCR data."""
        if not ocr_data or 'conf' not in ocr_data:
            return 0.0
        
        confidences = [c for c in ocr_data['conf'] if c > 0]  # Filter out -1 values
        return sum(confidences) / len(confidences) if confidences else 0.0
    
    def _choose_best_ocr_result(self, results: Dict) -> Dict:
        """Choose the best OCR result based on confidence scores."""
        best_result = None
        best_confidence = 0
        
        for method, result in results.items():
            if result['detailed']:
                confidence = self._calculate_average_confidence(result['detailed'])
                if confidence > best_confidence:
                    best_confidence = confidence
                    best_result = result
        
        if best_result is None:
            best_result = results.get('tesseract', {'detailed': {}, 'text_only': '', 'method': 'tesseract'})
        
        best_result['average_confidence'] = best_confidence
        return best_result

    def identify_handwritten_regions(self, image: Image.Image) -> List[Tuple[int, int, int, int]]:
        """
        Identify regions likely to contain handwritten text.
        Returns list of (x, y, width, height) bounding boxes.
        """
        cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
        
        thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2)
        
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        handwritten_regions = []
        
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            
            if 20 < w < 200 and 15 < h < 60:
                area = cv2.contourArea(contour)
                if area > 100:  # Minimum area threshold
                    handwritten_regions.append((x, y, w, h))
        
        return handwritten_regions

    def extract_form_data(self, image: Image.Image, ocr_data: Dict) -> Dict:
        """
        Extract structured data from the form based on OCR results.
        Focuses on weights, checkmarks, and item information.
        """
        form_data = {
            'items': [],
            'weights': [],
            'checkmarks': [],
            'scratched_numbers': [],
            'metadata': {},
            'ocr_method': ocr_data.get('method', 'unknown'),
            'average_confidence': ocr_data.get('average_confidence', 0),
            'needs_validation': False
        }
        
        try:
            detailed_data = ocr_data['detailed']
            text_only = ocr_data['text_only']
            
            avg_confidence = ocr_data.get('average_confidence', 0)
            form_data['needs_validation'] = avg_confidence < (self.confidence_threshold * 100)
            
            lines = text_only.split('\n')
            for line in lines[:10]:  # Check first 10 lines for header info
                if 'Customer' in line:
                    form_data['metadata']['customer'] = line.strip()
                elif 'Delivery Date' in line:
                    form_data['metadata']['delivery_date'] = line.strip()
                elif 'Print Time' in line:
                    form_data['metadata']['print_time'] = line.strip()
            
            if 'text' in detailed_data:
                for i, text in enumerate(detailed_data['text']):
                    if not text.strip():
                        continue
                    
                    confidence = detailed_data['conf'][i] if 'conf' in detailed_data else 0
                    x = detailed_data['left'][i] if 'left' in detailed_data else 0
                    y = detailed_data['top'][i] if 'top' in detailed_data else 0
                    w = detailed_data['width'][i] if 'width' in detailed_data else 0
                    h = detailed_data['height'][i] if 'height' in detailed_data else 0
                    
                    weight_pattern = r'^\d+\.?\d*$'
                    if re.match(weight_pattern, text.strip()) and len(text.strip()) > 1:
                        try:
                            weight_value = float(text.strip())
                            if 0.1 <= weight_value <= 9999:  # Reasonable weight range
                                weight_data = {
                                    'value': weight_value,
                                    'text': text.strip(),
                                    'confidence': confidence,
                                    'position': (x, y, w, h),
                                    'needs_validation': confidence < (self.confidence_threshold * 100)
                                }
                                form_data['weights'].append(weight_data)
                        except ValueError:
                            pass
                    
                    if text.strip() in ['✓', '√', '×', 'v', 'V', '/']:
                        form_data['checkmarks'].append({
                            'symbol': text.strip(),
                            'position': (x, y, w, h),
                            'confidence': confidence,
                            'needs_validation': confidence < (self.confidence_threshold * 100)
                        })
                    
                    if re.match(r'^\d{6,8}$', text.strip()):  # Item numbers
                        form_data['items'].append({
                            'item_number': text.strip(),
                            'position': (x, y, w, h),
                            'confidence': confidence,
                            'needs_validation': confidence < (self.confidence_threshold * 100)
                        })
            
            handwritten_regions = self.identify_handwritten_regions(image)
            form_data['handwritten_regions'] = handwritten_regions
            
        except Exception as e:
            print(f"Error extracting form data: {e}")
        
        return form_data


    def clean_extracted_data(self, data: Dict) -> Dict:
        """
        Clean and validate extracted data from Gemini API.
        Removes artifacts like trailing slashes from OB and TO numbers.
        """
        if not data or isinstance(data, dict) and data.get("error"):
            return data
        
        # Clean OB number: remove trailing '/' and any non-digit characters except the actual number
        if 'OB' in data and isinstance(data['OB'], dict) and 'value' in data['OB']:
            ob_value = data['OB']['value']
            if ob_value and isinstance(ob_value, str):
                # Remove trailing slashes and spaces
                cleaned_ob = ob_value.rstrip('/ ').strip()
                # Ensure it contains only digits (OB numbers should be numeric)
                if cleaned_ob and cleaned_ob.isdigit():
                    data['OB']['value'] = cleaned_ob
                    print(f"🔧 Cleaned OB: '{ob_value}' → '{cleaned_ob}'")
                elif cleaned_ob:
                    # If there are non-digit characters, try to extract just the digits
                    digits_only = re.sub(r'[^\d]', '', cleaned_ob)
                    if digits_only:
                        data['OB']['value'] = digits_only
                        data['OB']['confidence'] = max(0.0, data['OB'].get('confidence', 1.0) - 0.2)  # Lower confidence
                        print(f"🔧 Cleaned OB (digits only): '{ob_value}' → '{digits_only}' (confidence reduced)")
        
        # Clean TO number similarly
        if 'TO' in data and isinstance(data['TO'], dict) and 'value' in data['TO']:
            to_value = data['TO']['value']
            if to_value and isinstance(to_value, str):
                cleaned_to = to_value.rstrip('/ ').strip()
                if cleaned_to and cleaned_to.isdigit():
                    data['TO']['value'] = cleaned_to
                    print(f"🔧 Cleaned TO: '{to_value}' → '{cleaned_to}'")
                elif cleaned_to:
                    digits_only = re.sub(r'[^\d]', '', cleaned_to)
                    if digits_only:
                        data['TO']['value'] = digits_only
                        data['TO']['confidence'] = max(0.0, data['TO'].get('confidence', 1.0) - 0.2)
                        print(f"🔧 Cleaned TO (digits only): '{to_value}' → '{digits_only}' (confidence reduced)")
        
        return data

    def analyze_with_llm(self, image,pdf_path: str, page_num: int) -> Dict:
        """
        Analyze extracted data using Gemini LLM for structured extraction.
        """
        if self.use_mock_llm:
            print(f"🔍 DEBUG: Returning mock LLM data for page {page_num}")
            return MOCK_LLM_DATA.get(page_num, {"error": "No mock data for page"})

        # Load environment and configure Gemini API
        load_dotenv()
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("Missing GOOGLE_API_KEY in environment")
        genai.configure(api_key=api_key)
        if image:
            byte_io = io.BytesIO()
            image.save(byte_io,format="JPEG")
            pdf_bytes=byte_io.getvalue()
        # Open PDF and extract single-page bytes
        else:
            doc = fitz.open(pdf_path)
            pdf_bytes = get_pdf_page_bytes(doc, page_num)
        if pdf_bytes is None:
            return {"error": f"Failed to extract page {page_num} bytes"}

        # Call Gemini API
        gemini_result = call_gemini_api(pdf_bytes, gemini_instruction)
        if gemini_result is None:
            return {"error": "Gemini extraction failed"}

        # Clean and validate the extracted data
        gemini_result = self.clean_extracted_data(gemini_result)

        # Return structured JSON result from Gemini
        return gemini_result

    def queue_for_validation(self, pdf_path: str, page_num: int, image: Image.Image, form_data: Dict) -> Dict:
        """Queue a page for human validation."""
        validation_item = {
            'id': f"{os.path.basename(pdf_path)}_page_{page_num}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            'pdf_path': pdf_path,
            'page_number': page_num,
            'timestamp': datetime.now().isoformat(),
            'form_data': form_data,
            'status': 'pending_validation',
            'validation_notes': []
        }
        
        validation_image_path = f"validation_{validation_item['id']}.png"
        image.save(validation_image_path)
        validation_item['image_path'] = validation_image_path
        
        self.validation_queue.append(validation_item)
        return validation_item

    def process_pdf(self, pdf_path: str,output_folder: str) -> Dict:
        """
        Main processing function for a PDF file.
        """
        print(f"🐞 DEBUG: process_pdf called with pdf_path={pdf_path}")
        print(f"\n🔄 Processing PDF: {pdf_path}")

        images = self.convert_pdf_to_images(pdf_path)
        if not images:
            return {"error": "Failed to convert PDF to images"}

        results = {
            'pdf_path': pdf_path,
            'pages': [],
            'validation_summary': {
                'total_pages': len(images),
                'pages_needing_validation': 0,
                'items_needing_validation': 0
            }
        }
        all_analysis=[]
        output_dir = Path(output_folder)
        output_dir.mkdir(parents=True, exist_ok=True)
        # Open PDF with PyMuPDF for digital text extraction
        doc = fitz.open(pdf_path)

        for page_num, image in enumerate(images, 1):
            print(f"📄 Processing page {page_num}...")

            digit_anchors = []
            baseline_gap = 40
            try:
                x1, y1, w1, h1 = self.find_and_draw_header(image, "Qty Order")
                grid_info1 = self.detect_table_grid(image, (x1, y1, w1, h1))
                row_boxes1 = grid_info1.get('row_lines', [])
                digit_anchors = grid_info1.get('digit_anchors', [])
                #print(f"Detected row boxes: {row_boxes}")
            except Exception as e:
                print(f"❌ Error finding header: {e}")

            try:
                # x2, y2, w2, h2 = self.find_and_draw_header(image, "Qty Picked")
                box1 = ocr_last_word_bbox(image, 'Qty')
                box2 = ocr_last_word_bbox(image, 'Picked')
                x2, y2, w2, h2 = [box1[0], box1[1], box2[2]-box1[0], box2[3]-box1[1]]
                process_result={}
                temp_image_path = None
                # processor = BracketColumnEraser()
                # # INSERT_YOUR_CODE

                # import tempfile
                # temp_image_path = None
                # with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                #     temp_image_path = tmp.name
                #     image.save(temp_image_path)

                # process_result = processor.process_image(
                #     image_path=temp_image_path,
                #     output_path="table_without_bracket_columns.png",
                #     visualize=False,
                #     confidence_threshold=0.3
                # )

                if process_result.get('output_path'):
                    masked_image = Image.open(process_result['output_path'])
                else:
                    masked_image = self.mask_brackets(image, x2, y2, w2, h2)
                debug_image_path = output_dir / f"page_{page_num:02d}_masked_grid.png"
                grid_info2 = self.detect_table_grid(
                    masked_image,
                    (x2, y2, w2, h2),
                    save_path=debug_image_path,
                    digit_anchors=digit_anchors
                )
                row_boxes2 = grid_info2.get('row_lines', [])
                digit_anchors = grid_info2.get('digit_anchors', digit_anchors)
                baseline_gap = grid_info2.get('baseline_spacing', grid_info2.get('avg_line_height', 40))
            except Exception as e:
                print(f"❌ Error finding header: {e}")
            finally:
                # clear temp files
                if temp_image_path and os.path.exists(temp_image_path):
                    try:
                        os.unlink(temp_image_path)
                        print(f"Temp files cleared: {temp_image_path}")
                    except Exception as e:
                        print(f"Failed to clear temp files: {e}")
            # LLM analysis (mock or real)
            llm_analysis = self.analyze_with_llm(masked_image,pdf_path, page_num)
            print(llm_analysis)

            expected_items = []
            items_data = llm_analysis.get('Items') if isinstance(llm_analysis, dict) else []
            if isinstance(items_data, list):
                for item in items_data:
                    value = None
                    if isinstance(item, dict):
                        val_field = item.get('Item')
                        if isinstance(val_field, dict):
                            value = val_field.get('value')
                        elif isinstance(val_field, str):
                            value = val_field
                    if value is None:
                        continue
                    digits = ''.join(ch for ch in str(value) if ch.isdigit())
                    if digits:
                        expected_items.append(digits)

            recognized_digits = [anchor.get('text') for anchor in digit_anchors if anchor.get('text')]

            if expected_items:
                missing_numbers = [num for num in expected_items if num not in recognized_digits]
                if missing_numbers:
                    print(f"⚠️ Missing digit anchors from OCR: {missing_numbers}")
                expected_count = len(expected_items)
                if len(row_boxes2) < expected_count:
                    print(f"⚙️ Adjusting row lines from {len(row_boxes2)} to {expected_count} using LLM guidance")
                    row_boxes2 = self._supplement_row_lines(
                        row_lines=row_boxes2,
                        row_start=y2 + h2,
                        expected_count=expected_count,
                        baseline_gap=baseline_gap,
                        max_y=masked_image.height
                    )
                # Log rows for debugging
                for idx, (line, expected) in enumerate(zip(row_boxes2, expected_items), 1):
                    print(f"🔗 Row {idx}: line_y={line}, expected item={expected}")

            # Update debug image with final row lines
            if debug_image_path and row_boxes2:
                final_debug_image = self._draw_row_lines_on_image(masked_image, row_boxes2)
                try:
                    final_debug_image.save(debug_image_path)
                except Exception as save_err:
                    print(f"⚠️ Failed to overwrite debug grid image {debug_image_path}: {save_err}")

            # --- Extract handwritten Picked values per row ---
            # if 'row_boxes2' in locals() and 'masked_image' in locals():
            #     picked_overrides = []
            #     for idx, y_end in enumerate(row_boxes2):
            #         # Compute row_start
            #         if idx == 0:
            #             row_start = y2 + h2
            #         else:
            #             row_start = row_boxes2[idx-1]
            #         # Compute dynamic margin up to 20% of cell size
            #         margin = int(min(w2, h2) * 0.2)
            #         crop = masked_image.crop((
            #             max(0, x2 - margin),
            #             max(0, row_start),
            #             min(masked_image.width, x2 + w2 + margin),
            #             min(masked_image.height, y_end + 1.5 * margin)
            #         ))
            if 'row_boxes2' in locals() and 'masked_image' in locals():
                picked_overrides = []
                picked_crop_paths = []
                # Precompute a binary (ink=255) image once for vertical scanning
                bw_full_src = cv2.cvtColor(np.array(masked_image), cv2.COLOR_RGB2GRAY)
                _, bw_full = cv2.threshold(bw_full_src, 200, 255, cv2.THRESH_BINARY_INV)

                # Vertical band expansion helpers: start with a narrow band, expand up/down until whitespace
                def _scan_up(bw, xL, xR, start_y, limit_y, blank_run=3):
                    y = int(start_y)
                    limit_y = int(limit_y)
                    last_ink = y
                    blanks = 0
                    while y > limit_y and blanks < blank_run:
                        y -= 1
                        row = bw[y, xL:xR]
                        if np.any(row == 255):
                            blanks = 0
                            last_ink = y
                        else:
                            blanks += 1
                    return max(limit_y, last_ink)

                def _scan_down(bw, xL, xR, start_y, limit_y, blank_run=3):
                    y = int(start_y)
                    limit_y = int(limit_y)
                    last_ink = y
                    blanks = 0
                    h = bw.shape[0]
                    while y < min(limit_y, h - 1) and blanks < blank_run:
                        y += 1
                        row = bw[y, xL:xR]
                        if np.any(row == 255):
                            blanks = 0
                            last_ink = y
                        else:
                            blanks += 1
                    return min(limit_y, last_ink)

                for idx, y_end in enumerate(row_boxes2):
                    # Compute row boundaries
                    if idx == 0:
                        row_start = y2 + h2
                    else:
                        row_start = row_boxes2[idx-1]
                    row_height = max(1, y_end - row_start)

                    # Horizontal bounds: keep left/right essentially the same, with a small margin
                    margin = int(min(w2, h2) * 0.2)
                    xL = int(max(0, x2 - margin))
                    xR = int(min(masked_image.width, x2 + w2 + margin))

                    # 1) Start with a narrow horizontal band **near the bottom edge** of this row
                    band_half = max(6, int(row_height * 0.10))  # narrow band (~20% of row height)
                    init_bot = min(masked_image.height - 1, y_end - 1)
                    init_top = max(0, init_bot - 2 * band_half)

                    # Limits: do not move into the row above; allow generous movement below
                    limit_top = max(0, row_start)  # never above current row start
                    limit_bot = min(masked_image.height - 1, y_end + int(row_height * 0.90))

                    # 2) Check whether there is any ink in the starting band
                    band_has_ink = np.any(bw_full[init_top:init_bot+1, xL:xR] == 255)

                    if band_has_ink:
                        # Expand up/down from the starting band until short runs of whitespace are found
                        top_final = _scan_up(bw_full, xL, xR, init_top, limit_top, blank_run=3)
                        bot_final = _scan_down(bw_full, xL, xR, init_bot, limit_bot, blank_run=3)
                    else:
                        # 3) Favor going **downward first** to find ink (operators tend to write below the row)
                        found_y = None
                        y_probe = init_bot
                        while y_probe < limit_bot - 1:
                            y_probe += 1
                            if np.any(bw_full[y_probe, xL:xR] == 255):
                                found_y = y_probe
                                break
                        if found_y is not None:
                            seed_top = max(0, found_y - band_half)
                            seed_bot = min(masked_image.height - 1, found_y + band_half)
                            top_final = _scan_up(bw_full, xL, xR, seed_top, limit_top, blank_run=3)
                            bot_final = _scan_down(bw_full, xL, xR, seed_bot, limit_bot, blank_run=3)
                        else:
                            # Fallback: stay within the row only (still not going above row_start)
                            seed_mid = (row_start + y_end) // 2
                            seed_top = max(0, seed_mid - band_half)
                            seed_bot = min(masked_image.height - 1, seed_mid + band_half)
                            top_final = _scan_up(bw_full, xL, xR, seed_top, limit_top, blank_run=3)
                            bot_final = _scan_down(bw_full, xL, xR, seed_bot, limit_bot, blank_run=3)

                    # Ensure a minimum height in case the scans cross
                    if bot_final <= top_final:
                        bot_final = min(masked_image.height - 1, top_final + max(8, int(row_height * 0.2)))

                    # Final crop for LLM with dynamic vertical bounds (left/right unchanged)
                    crop = masked_image.crop((xL, top_final, xR, bot_final))
                    # Debug: save the crop being sent to LLM with timestamp
                    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                    # INSERT_YOUR_CODE
                
                    cropped_fname = f"picked_crop_{os.path.splitext(os.path.basename(pdf_path))[0]}_page{page_num}_row{idx+1}_{ts}.png"
                    cropped_fname = os.path.join(output_folder, cropped_fname)
                    crop.save(cropped_fname)
                    print(f"🔍 DEBUG: Saved crop for page {page_num}, row {idx+1} at {cropped_fname}")
                    # Call LLM to extract handwritten number
                    override = self.extract_handwritten_picked_llm(crop)
                    picked_overrides.append(override)
                llm_analysis['picked_overrides'] = picked_overrides
                # Print handwritten overrides for debugging
                print("🔍 Handwritten Picked Overrides:", json.dumps(picked_overrides, indent=2))

                # --- Extract second handwritten column (handwritten_qty2) per row ---
                handwritten_qty2 = []
                for idx, y_end in enumerate(row_boxes2):
                    # Compute row_start
                    if idx == 0:
                        row_start = y2 + h2
                    else:
                        row_start = row_boxes2[idx-1]
                    # Compute dynamic margin up to 20% of cell size
                    margin = int(min(w2, h2) * 0.2)
                    # Define crop region for second handwritten column
                    rect_left = max(0, x2 + w2 - margin)
                    rect_top  = max(0, row_start)
                    rect_right= masked_image.width
                    rect_bottom = min(masked_image.height, y_end + 1.5 * margin)
                    
                    # Ensure valid rectangle coordinates
                    if rect_right <= rect_left:
                        rect_right = rect_left + 1
                    if rect_bottom <= rect_top:
                        rect_bottom = rect_top + 1
                    
                    # Draw debug rectangle on full image for the second handwritten column
                    draw = ImageDraw.Draw(masked_image)
                    draw.rectangle(
                        [(rect_left, rect_top), (rect_right, rect_bottom)],
                        outline="blue",
                        width=2
                    )
                    # Crop from right edge of Qty Picked box to page right
                    crop2 = masked_image.crop((
                        rect_left,
                        rect_top,
                        rect_right,
                        rect_bottom
                    ))
                    # Debug: save the crop being sent to LLM with timestamp
                    ts2 = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                    cropped2_fname = f"second_crop_{os.path.splitext(os.path.basename(pdf_path))[0]}_page{page_num}_row{idx+1}_{ts2}.png"
                    cropped2_fname = os.path.join(output_folder, cropped2_fname)
                    crop2.save(cropped2_fname)
                    print(f"🔍 DEBUG: Saved second column crop for page {page_num}, row {idx+1} at {cropped2_fname}")
                    if self.debug_show_images:
                        os.system(f"open {cropped2_fname}")
                    # Call LLM to extract second handwritten number
                    #override2 = self.extract_second_handwritten_llm(crop2)  #replace with using own model
                    if not IS_MAC:
                        override2 =predict_with_model(model,cropped2_fname) 
                        handwritten_qty2.append(override2)
                llm_analysis['handwritten_qty2'] = handwritten_qty2

            print("🔍 Second handwritten overrides:", json.dumps(handwritten_qty2, indent=2))
            all_analysis.append(llm_analysis)
            # If using mock LLM, queue every page for validation
            #if self.use_mock_llm:
            # validation_item = self.queue_for_validation(pdf_path, page_num, masked_image, llm_analysis)
            # results['validation_summary']['pages_needing_validation'] += 1

            # Here, page_result construction would follow (not shown in this snippet)
            # (Rest of the method remains unchanged, or as in your actual code)

        return results,all_analysis

    def save_results(self, results: Dict, output_path: str):
        """Save processing results to JSON file."""
        try:
            with open(output_path, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            print(f"💾 Results saved to: {output_path}")
        except Exception as e:
            print(f"❌ Error saving results: {e}")

    def print_summary(self, results: Dict):
        """Print a human-readable summary of the results."""
        print(f"\n{'='*60}")
        print(f"📋 FORM PROCESSING SUMMARY")
        print(f"{'='*60}")
        print(f"📄 PDF: {results.get('pdf_path', 'Unknown')}")
        print(f"📊 Pages processed: {len(results.get('pages', []))}")
        
        validation_summary = results.get('validation_summary', {})
        if validation_summary.get('pages_needing_validation', 0) > 0:
            print(f"⚠️  Pages needing validation: {validation_summary['pages_needing_validation']}")
            print(f"🔍 Items needing validation: {validation_summary['items_needing_validation']}")
        
        for page in results.get('pages', []):
            page_num = page['page_number']
            form_data = page['form_data']
            llm_analysis = page['llm_analysis']
            
            print(f"\n📄 Page {page_num}:")
            print(f"   📦 Items found: {len(form_data.get('items', []))}")
            print(f"   ✍️  Handwritten regions: {len(form_data.get('handwritten_regions', []))}")
            
            weights = form_data.get('weights', [])
            if weights:
                print(f"   Weight details:")
                for i, weight in enumerate(weights[:5]):  # Show first 5
                    conf = weight.get('confidence', 0)
                    validation_flag = "⚠️" if weight.get('needs_validation', False) else "✅"
                    print(f"     {validation_flag} {weight['text']} (confidence: {conf}%)")
            
            summary = llm_analysis.get('summary', {})
            if summary:
                print(f"   Analysis:")
                print(f"     🟢 High confidence weights: {summary.get('high_confidence_weights', 0)}")
                print(f"     🔍 Needs manual review: {summary.get('needs_manual_review', 0)}")


def main():
    parser = argparse.ArgumentParser(description='Enhanced Warehouse Form AI Recognition with Gemini LLM API')
    parser.add_argument('--confidence-threshold', type=float, default=0.8, help='Confidence threshold for human validation (0.0-1.0)')
    parser.add_argument('--output-dir', default='.', help='Output directory for results')
    parser.add_argument('--use-mock-llm', action='store_true', help='Use mock LLM JSON output instead of calling Gemini API')
    parser.add_argument('--debug-show-images', action='store_true', help='Display intermediate images during processing (for debugging)')
    
    args = parser.parse_args()
    
    input_folder_path = Path("input_pdfs") 
    output_folder_path = Path("gemini_output")

    recognizer = FormRecognizer(
        confidence_threshold=args.confidence_threshold,
        use_mock_llm=args.use_mock_llm,
        debug_show_images=args.debug_show_images
    )
    

    print("🔎 Monitoring input_pdfs folder. Will process automatically if a new file is found ...")

    input_folder = input_folder_path
    output_folder = output_folder_path
    output_folder.mkdir(exist_ok=True)

    # 创建已处理文件夹
    processed_folder = input_folder / "processed"
    processed_folder.mkdir(exist_ok=True)

    try:
        while True:
            pdf_files = sorted(input_folder.glob("*.pdf"))
            if pdf_files:
                # One file a time
                pdf_file = pdf_files[0]

                print(f"🚀 A new file is detected: {pdf_file.name}, start processing ...")
                per_pdf_output_folder = output_folder / pdf_file.stem
                per_pdf_output_folder.mkdir(exist_ok=True)
                result,llm_analysis = recognizer.process_pdf(str(pdf_file),str(per_pdf_output_folder))
        
                # # Create database record after processing all pages
                # try:
                #     print(f"💾 Creating database record for PDF: {str(pdf_file)}")
                    
                #     # Determine review reason based on analysis results
                    
                #     # Create RawData object
                #     raw_data = RawData(
                #         pdf_path=str(pdf_file),
                #         extracted_data=llm_analysis
                #     )
                    
                #     # Create TicketPreprocessingTask
                #     task = TicketPreprocessingTask(
                #         rawdata=raw_data,
                #         fixed_data={}  # Will be populated after human review
                #     )
                    
                #     # Save to database
                #     collection = db_config.get_collection("workflow_tasks")
                #     task_dict = task.dict()
                    
                #     # Convert UUID to string for MongoDB
                #     task_dict["id"] = str(task.id)
                #     task_dict["created_at"] = task.created_at
                    
                #     # Insert into database
                #     insert_result = collection.insert_one(task_dict)
                #     task_id = str(insert_result.inserted_id)
                    
                #     print(f"✅ Database record created with ID: {task_id}")
                #     print(f"📋 Task status: {TaskStatus.PENDING.value}")
                #     print(f"🏷️  Task type: {TaskType.TICKET_PRE_PROCESSING.value}")
                                       
                # except Exception as e:
                #     print(f"❌ Error creating database record: {e}")

    

                output_path = per_pdf_output_folder / f"{pdf_file.stem}_result.json"
                with open(output_path, "w", encoding="utf-8") as f:
                    json.dump(llm_analysis, f, ensure_ascii=False, indent=2)
                print(f"✅ Finished processing. Results saved to: {output_path}")

                dest_path = processed_folder / pdf_file.name
                shutil.move(str(pdf_file), str(dest_path))
                task_creator.create(pdf_file=str(dest_path),json_file=str(output_path))
                print(f"📦 {pdf_file.name} has been moved to {processed_folder}")
            else:
                time.sleep(2)  # 
    except KeyboardInterrupt:
        print("🛑 Stopped monitoring")


if __name__ == "__main__":
    main()
