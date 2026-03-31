"""
Document processing service.
Handles text extraction from various file formats including OCR for scanned documents.
"""

import os
import logging
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from pypdf import PdfReader

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Extracts text from various document formats."""

    SUPPORTED_EXTENSIONS = {
        ".pdf", ".txt", ".md",
        ".png", ".jpg", ".jpeg",
        ".docx", ".pptx",
    }

    @staticmethod
    def advanced_preprocess_for_ocr(image: Image.Image) -> Image.Image:
        """Applies advanced preprocessing to a PIL image for OCR."""
        import cv2

        open_cv_image = np.array(image.convert("L"))
        _, thresh = cv2.threshold(
            open_cv_image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
        )
        coords = cv2.findNonZero(thresh)
        if coords is not None:
            angle = cv2.minAreaRect(coords)[-1]
            if angle < -45:
                angle = -(90 + angle)
            else:
                angle = -angle
            (h, w) = open_cv_image.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            rotated = cv2.warpAffine(
                open_cv_image, M, (w, h),
                flags=cv2.INTER_CUBIC,
                borderMode=cv2.BORDER_REPLICATE,
            )
        else:
            rotated = open_cv_image

        denoised = cv2.medianBlur(rotated, 3)
        thresh = cv2.adaptiveThreshold(
            denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 11, 4,
        )
        kernel = np.ones((1, 1), np.uint8)
        opening = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel, iterations=1)
        return Image.fromarray(opening)

    def load_document(self, file_path: str) -> str:
        """
        Loads text from a file. Supports PDF, TXT, MD, images (via OCR),
        DOCX, and PPTX formats.

        Args:
            file_path: Path to the document file.

        Returns:
            Extracted text content.

        Raises:
            ValueError: If the file format is unsupported or extraction fails.
        """
        file_extension = os.path.splitext(file_path)[1].lower()

        if file_extension not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(f"Unsupported file format: {file_extension}")

        try:
            if file_extension == ".pdf":
                return self._load_pdf(file_path)
            elif file_extension in (".txt", ".md"):
                return self._load_text(file_path)
            elif file_extension in (".png", ".jpg", ".jpeg"):
                return self._load_image(file_path)
            elif file_extension == ".docx":
                return self._load_docx(file_path)
            elif file_extension == ".pptx":
                return self._load_pptx(file_path)
            else:
                raise ValueError(f"Unsupported file format: {file_extension}")
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"Error loading document {file_path}: {e}", exc_info=True)
            raise ValueError(f"Error loading document: {str(e)}")

    def _load_pdf(self, file_path: str) -> str:
        """Extract text from PDF, falling back to OCR for scanned documents."""
        text = ""

        # Try direct text extraction first
        try:
            reader = PdfReader(file_path)
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
        except Exception as e:
            logger.warning(f"Direct PDF text extraction failed: {e}")

        # Fall back to OCR if insufficient text was extracted
        if len(text.strip()) < 100:
            logger.info("Insufficient text from PDF, falling back to OCR")
            try:
                import pytesseract
                from pdf2image import convert_from_path

                images = convert_from_path(file_path, dpi=300)
                ocr_text = ""
                for img in images:
                    preprocessed_img = self.advanced_preprocess_for_ocr(img)
                    custom_config = r"--oem 3 --psm 11"
                    ocr_text += pytesseract.image_to_string(
                        preprocessed_img, config=custom_config
                    ) + "\n"
                text = ocr_text
            except Exception as e:
                logger.error(f"OCR fallback failed: {e}")
                if not text.strip():
                    raise ValueError(f"Could not extract text from PDF: {str(e)}")

        return text

    def _load_text(self, file_path: str) -> str:
        """Load plain text or markdown files."""
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()

    def _load_image(self, file_path: str) -> str:
        """Extract text from images using OCR."""
        import pytesseract

        img = Image.open(file_path)
        preprocessed_img = self.advanced_preprocess_for_ocr(img)
        custom_config = r"--oem 3 --psm 11"
        return pytesseract.image_to_string(preprocessed_img, config=custom_config)

    def _load_docx(self, file_path: str) -> str:
        """Extract text from DOCX files."""
        from docx import Document

        doc = Document(file_path)
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        return "\n".join(paragraphs)

    def _load_pptx(self, file_path: str) -> str:
        """Extract text from PPTX files."""
        from pptx import Presentation

        prs = Presentation(file_path)
        text_parts = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    text_parts.append(shape.text)
        return "\n".join(text_parts)
