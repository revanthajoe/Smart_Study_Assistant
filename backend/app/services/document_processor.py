"""
Document processing service.
Handles text extraction from various file formats including OCR for scanned documents.
"""

import os
import re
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

    @staticmethod
    def _normalize_pdf_text(text: str) -> str:
        """
        Normalize extracted PDF text so CID bullet artifacts are cleaned and
        inline or mangled section headers (all-caps or Title Case) appear on
        standalone lines before structure-aware chunking.
        """
        if not text:
            return ""

        # Replace common PDF CID bullet artifacts (e.g. (cid:127)) with standard bullet
        text = re.sub(r"\(cid:\d+\)", "•", text)

        section_keywords = (
            "WORK EXPERIENCE",
            "TECHNICAL SKILLS",
            "COMPETITIVE PROGRAMMING",
            "EDUCATION",
            "EXPERIENCE",
            "PROJECTS",
            "SKILLS",
            "ACHIEVEMENTS",
            "CERTIFICATIONS",
            "INTERNSHIPS",
            "PUBLICATIONS",
            "AWARDS",
            "SUMMARY",
            "OBJECTIVE",
        )
        # Sort longest first so multi-word headers match before single-word suffixes
        pattern_str = "|".join(re.escape(k) for k in section_keywords)

        # If a major all-caps header appears mid-line after non-whitespace text, insert a newline before it
        text = re.sub(
            rf"(?<=\S)[ \t]+({pattern_str})(?=\s|$|:)",
            r"\n\1",
            text,
        )
        # If a major all-caps header is followed by inline item text on the same line (not a date/location),
        # split inline body text onto the next line
        text = re.sub(
            rf"(?m)^[ \t]*({pattern_str})[ \t]*:?[ \t]+(?=[A-Z][a-z]|[•\-\*])",
            r"\1\n",
            text,
        )
        # Collapse runs of 3+ spaces (artifacts of layout=True column spacing) into a double space
        text = re.sub(r"[ \t]{3,}", "  ", text)
        return text.strip()

    def _load_pdf(self, file_path: str) -> str:
        """Extract text from PDF using pdfplumber (layout-preserving) -> pypdf -> OCR."""
        text = ""

        # 1. Prefer pdfplumber for accurate line breaks & column ordering
        try:
            import pdfplumber

            with pdfplumber.open(file_path) as pdf:
                pages_text = []
                for page_idx, page in enumerate(pdf.pages, 1):
                    extracted = page.extract_text(layout=False) or ""
                    if not extracted.strip():
                        extracted = page.extract_text(layout=True) or ""
                    if extracted and extracted.strip():
                        pages_text.append(
                            f"\n--- Page {page_idx} ---\n" + self._normalize_pdf_text(extracted) + "\n"
                        )
                text = "".join(pages_text)
        except Exception as e:
            logger.warning(f"pdfplumber extraction failed, falling back to pypdf: {e}")

        # 2. Fallback to pypdf if pdfplumber failed or returned insufficient text
        if len(text.strip()) < 100:
            try:
                pypdf_text = ""
                reader = PdfReader(file_path)
                for page_idx, page in enumerate(reader.pages, 1):
                    extracted = page.extract_text()
                    if extracted and extracted.strip():
                        pypdf_text += (
                            f"\n--- Page {page_idx} ---\n"
                            + self._normalize_pdf_text(extracted)
                            + "\n"
                        )
                if len(pypdf_text.strip()) > len(text.strip()):
                    text = pypdf_text
            except Exception as e:
                logger.warning(f"Direct PDF text extraction (pypdf) failed: {e}")

        # 3. Fall back to OCR if insufficient text was extracted
        if len(text.strip()) < 100:
            logger.info("Insufficient text from PDF, falling back to OCR")
            try:
                import pytesseract
                from pdf2image import convert_from_path

                images = convert_from_path(file_path, dpi=300)
                ocr_text = ""
                for page_idx, img in enumerate(images, 1):
                    preprocessed_img = self.advanced_preprocess_for_ocr(img)
                    custom_config = r"--oem 3 --psm 11"
                    extracted_ocr = pytesseract.image_to_string(
                        preprocessed_img, config=custom_config
                    )
                    if extracted_ocr and extracted_ocr.strip():
                        ocr_text += (
                            f"\n--- Page {page_idx} ---\n"
                            + self._normalize_pdf_text(extracted_ocr)
                            + "\n"
                        )
                text = ocr_text
            except Exception as e:
                logger.error(f"OCR fallback failed: {e}")
                if not text.strip():
                    raise ValueError(f"Could not extract text from PDF: {str(e)}")

        return text.strip()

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
        """Extract text from DOCX files, preserving paragraph structure."""
        from docx import Document

        doc = Document(file_path)
        paragraphs = []
        for para in doc.paragraphs:
            text = para.text.strip()
            if text:
                if para.style and para.style.name and para.style.name.startswith("Heading"):
                    paragraphs.append(f"\n## {text}\n")
                else:
                    paragraphs.append(text)
        return "\n".join(paragraphs)

    def _load_pptx(self, file_path: str) -> str:
        """Extract text from PPTX files with slide markers."""
        from pptx import Presentation

        prs = Presentation(file_path)
        slides_text = []
        for slide_idx, slide in enumerate(prs.slides, 1):
            slide_parts = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_parts.append(shape.text.strip())
            if slide_parts:
                slides_text.append(f"\n--- Slide {slide_idx} ---\n" + "\n".join(slide_parts))
        return "\n\n".join(slides_text).strip()
