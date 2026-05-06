import os
import pytesseract
from pdf2image import convert_from_path
from pdf2image.exceptions import PDFInfoNotInstalledError
from langchain_community.document_loaders import PyPDFLoader
from typing import List

class PDFLoadResult:
    def __init__(self, pages: List[str], ocr_applied: bool, ocr_confidence_scores: List[float], low_confidence_pages: List[int], total_pages: int):
        self.pages = pages
        self.ocr_applied = ocr_applied
        self.ocr_confidence_scores = ocr_confidence_scores
        self.low_confidence_pages = low_confidence_pages
        self.total_pages = total_pages

async def load_pdf(file_path: str) -> PDFLoadResult:
    try:
        loader = PyPDFLoader(file_path)
        docs = loader.load()
        if not docs:
            raise ValueError("No pages found")
            
        text_yield = sum(len(d.page_content) for d in docs) / len(docs)
        if text_yield > 100:
            return PDFLoadResult([d.page_content for d in docs], False, [], [], len(docs))
    except Exception:
        pass

    try:
        images = convert_from_path(file_path, dpi=300, fmt='JPEG', thread_count=2)
    except PDFInfoNotInstalledError as e:
        raise RuntimeError(f"poppler-utils not installed. Required for pdf2image: {str(e)}")
        
    pages = []
    ocr_confidence_scores = []
    low_confidence_pages = []
    
    for i, img in enumerate(images):
        try:
            data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT, config='--oem 3 --psm 6', lang='eng')
            confidences = [int(conf) for conf, text in zip(data['conf'], data['text']) if conf != '-1' and text.strip()]
            page_text = " ".join([text for text in data['text'] if text.strip()])
            
            avg_conf = sum(confidences) / len(confidences) if confidences else 0
            avg_conf_float = avg_conf / 100.0
            
            pages.append(page_text)
            ocr_confidence_scores.append(avg_conf_float)
            if avg_conf_float < 0.6:
                low_confidence_pages.append(i)
                
        except pytesseract.TesseractNotFoundError as e:
            raise RuntimeError(f"tesseract-ocr not installed. Required for pytesseract: {str(e)}")
            
    return PDFLoadResult(pages, True, ocr_confidence_scores, low_confidence_pages, len(images))

# USAGE EXAMPLE: 
# from app.services.pdf_loader import load_pdf
# result = await load_pdf("/tmp/my.pdf")
