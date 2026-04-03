"""
Image-to-Text Extraction Module for FactShield AI.
Uses multi-tier OCR strategy: Tesseract → EasyOCR.
"""

import logging
import re
from typing import Optional, Dict, Tuple
from PIL import Image
import io

logger = logging.getLogger(__name__)

class ImageTextExtractor:
    """
    Extracts text from images using optimized OCR pipeline.
    Strategy: Tesseract (fast) → EasyOCR (robust fallback).
    """
    
    def __init__(self):
        self.tesseract_available = self._check_tesseract()
        self.easyocr_available = self._check_easyocr()
        
        # Log OCR status
        if self.tesseract_available:
            logger.info("✅ Tesseract OCR available (primary)")
        if self.easyocr_available:
            logger.info("✅ EasyOCR available (fallback)")
        if not self.tesseract_available and not self.easyocr_available:
            logger.warning("⚠️ No OCR method available. Install pytesseract or easyocr.")
    
    def _check_tesseract(self) -> bool:
        """Check if Tesseract OCR is available."""
        try:
            import pytesseract
            # Test if tesseract is installed
            pytesseract.get_tesseract_version()
            logger.info("Tesseract OCR available")
            return True
        except:
            logger.warning("Tesseract OCR not available")
            return False
    
    def _check_easyocr(self) -> bool:
        """Check if EasyOCR is available."""
        try:
            import easyocr
            logger.info("EasyOCR available")
            return True
        except:
            logger.info("EasyOCR not available (install with: pip install easyocr)")
            return False
    
    def extract_text_from_image(self, image_input) -> Dict[str, any]:
        """
        Extract text from image using multi-tier strategy.
        """
        # Load image
        try:
            if isinstance(image_input, str):
                image = Image.open(image_input)
            elif isinstance(image_input, bytes):
                image = Image.open(io.BytesIO(image_input))
            elif isinstance(image_input, Image.Image):
                image = image_input
            else:
                return {
                    "text": "",
                    "confidence": 0.0,
                    "method": "none",
                    "success": False,
                    "error": "Invalid image input"
                }
        except Exception as e:
            logger.error(f"Failed to load image: {e}")
            return {
                "text": "",
                "confidence": 0.0,
                "method": "none",
                "success": False,
                "error": str(e)
            }
        
        # Optimization: Resize large images to speed up OCR
        if max(image.size) > 1024:
            ratio = 1024 / max(image.size)
            new_size = (int(image.size[0] * ratio), int(image.size[1] * ratio))
            image = image.resize(new_size, Image.Resampling.LANCZOS)
            logger.info(f"Resized image to {new_size} for faster processing")
        
        # Try Tesseract first (fastest)
        if self.tesseract_available:
            result = self._tesseract_ocr(image)
            if result["confidence"] >= 0.7:
                logger.info(f"✅ Tesseract OCR successful (confidence: {result['confidence']:.2f})")
                return result
            else:
                logger.info(f"⚠️ Tesseract low confidence ({result['confidence']:.2f}), trying fallback")
        
        # Try EasyOCR (pure Python, stronger fallback)
        if self.easyocr_available:
            result = self._easyocr_ocr(image)
            if result["success"]:
                logger.info(f"✅ EasyOCR successful (confidence: {result['confidence']:.2f})")
                return result
            else:
                logger.info("⚠️ EasyOCR failed")
        
        # If all fail, return best attempt
        logger.warning("All OCR methods failed or unavailable")
        return {
            "text": "",
            "confidence": 0.0,
            "method": "none",
            "success": False,
            "error": "No OCR method succeeded"
        }
    
    def _easyocr_ocr(self, image: Image.Image) -> Dict[str, any]:
        """Extract text using EasyOCR."""
        try:
            import easyocr
            import numpy as np
            
            # Initialize reader (cached after first use)
            if not hasattr(self, '_easyocr_reader'):
                logger.info("Initializing EasyOCR reader (first time only)...")
                self._easyocr_reader = easyocr.Reader(['en'], gpu=False)
            
            # Convert PIL Image to numpy array
            img_array = np.array(image)
            
            # Extract text
            results = self._easyocr_reader.readtext(img_array)
            
            # Combine all text
            text_parts = [text for (bbox, text, conf) in results]
            confidences = [conf for (bbox, text, conf) in results]
            
            text = " ".join(text_parts)
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
            
            # Normalize text
            text = self._normalize_text(text)
            
            return {
                "text": text,
                "confidence": avg_confidence,
                "method": "easyocr",
                "success": len(text) > 0
            }
            
        except Exception as e:
            logger.error(f"EasyOCR failed: {e}")
            return {
                "text": "",
                "confidence": 0.0,
                "method": "easyocr",
                "success": False,
                "error": str(e)
            }
    
    def _tesseract_ocr(self, image: Image.Image) -> Dict[str, any]:
        """Extract text using Tesseract OCR."""
        try:
            import pytesseract
            
            # Extract text with confidence data
            data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            
            # Get text and calculate average confidence
            text_parts = []
            confidences = []
            
            for i, word in enumerate(data['text']):
                if word.strip():
                    text_parts.append(word)
                    conf = int(data['conf'][i])
                    if conf > 0:  # -1 means no confidence data
                        confidences.append(conf)
            
            text = " ".join(text_parts)
            avg_confidence = sum(confidences) / len(confidences) / 100.0 if confidences else 0.0
            
            # Normalize text
            text = self._normalize_text(text)
            
            return {
                "text": text,
                "confidence": avg_confidence,
                "method": "tesseract",
                "success": len(text) > 0
            }
            
        except Exception as e:
            logger.error(f"Tesseract OCR failed: {e}")
            return {
                "text": "",
                "confidence": 0.0,
                "method": "tesseract",
                "success": False,
                "error": str(e)
            }
            
    def _normalize_text(self, text: str) -> str:
        """
        Normalize extracted text for verification.
        """
        if not text:
            return ""
        
        # Remove non-ASCII characters (except common punctuation)
        text = re.sub(r'[^\x00-\x7F]+', ' ', text)
        
        # Fix line breaks (normalize to single space)
        text = re.sub(r'\n+', ' ', text)
        text = re.sub(r'\r+', ' ', text)
        
        # Remove duplicate spaces
        text = re.sub(r'\s+', ' ', text)
        
        # Remove common watermark patterns
        watermark_patterns = [
            r'watermark',
            r'shutterstock',
            r'getty images',
            r'©\s*\d{4}',
            r'all rights reserved'
        ]
        for pattern in watermark_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        # Strip and clean
        text = text.strip()
        
        return text
