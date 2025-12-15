import io
import fitz  # PyMuPDF
import pandas as pd
import pytesseract
from PIL import Image
from fastapi import UploadFile, HTTPException
import asyncio
from typing import List
from docx import Document as DocxDocument
from app.core.config import settings

class DocumentProcessor:
    @staticmethod
    async def extract_pages_from_file(file: UploadFile) -> List[dict]:
        """
        Extract text from a file, returning a list of pages/segments.
        Each item in the list is a dict: {"text": str, "page_number": int}
        """
        content_type = file.content_type
        filename = file.filename or ""
        file_bytes = await file.read()
        await file.close()

        pages = []
        try:
            if content_type == "text/plain" or filename.endswith(".txt"):
                text = file_bytes.decode('utf-8')
                pages = [{"text": text, "page_number": 1}]
                
            elif content_type == "application/pdf" or filename.endswith(".pdf"):
                pages = await DocumentProcessor._process_pdf_pages(file_bytes, filename)
            
            elif content_type == "text/markdown" or filename.endswith(".md"):
                text = file_bytes.decode('utf-8')
                pages = [{"text": text, "page_number": 1}]
                
            elif (content_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document" or 
                  filename.endswith(".docx")):
                pages = await DocumentProcessor._process_docx_pages(file_bytes, filename)
                
            elif content_type == "text/csv" or filename.endswith(".csv"):
                df = pd.read_csv(io.BytesIO(file_bytes))
                text = ' \n'.join(df.astype(str).apply(lambda x: ' '.join(x), axis=1))
                pages = [{"text": text, "page_number": 1}]
                
            elif (content_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" or \
                  filename.endswith(".xlsx")):
                xls = pd.ExcelFile(io.BytesIO(file_bytes))
                for i, sheet_name in enumerate(xls.sheet_names):
                    df = xls.parse(sheet_name)
                    sheet_text = ' \n'.join(df.astype(str).apply(lambda x: ' '.join(x), axis=1))
                    full_text = f"Sheet: {sheet_name}\n{sheet_text}"
                    pages.append({"text": full_text, "page_number": i + 1})
            else:
                try:
                    text = file_bytes.decode('utf-8')
                    print(f"Warning: Unknown file type '{filename}' ('{content_type}'). Attempted to read as plain text.")
                    pages = [{"text": text, "page_number": 1}]
                except UnicodeDecodeError:
                    raise HTTPException(status_code=400, detail=f"Unsupported file type: {filename} ({content_type}). Could not decode as text.")
                    
        except pd.errors.ParserError as e:
            raise HTTPException(status_code=400, detail=f"Error parsing CSV/Excel file '{filename}': {e}")
        except HTTPException as e:
            raise e
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Could not process file '{filename}': {str(e)}")
        
        if not pages:
             raise HTTPException(status_code=400, detail=f"File '{filename}' is empty or no text could be reliably extracted.")
             
        return pages

    @staticmethod
    async def extract_text_from_file(file: UploadFile) -> str:
        """
        Wrapper around extract_pages_from_file to return a single string.
        """
        pages = await DocumentProcessor.extract_pages_from_file(file)
        return "\n\n".join([p["text"] for p in pages])

    @staticmethod
    async def _process_pdf_pages(file_bytes: bytes, filename: str) -> List[dict]:
        pages = []
        try:
            with fitz.open(stream=file_bytes, filetype="pdf") as doc:
                for page_num in range(len(doc)):
                    page = doc.load_page(page_num)
                    text = page.get_text()
                    pages.append({"text": text, "page_number": page_num + 1})
        except Exception as e:
            print(f"Error during direct PDF text extraction for '{filename}': {e}. OCR will be attempted.")
            return await DocumentProcessor._process_pdf_ocr_pages(file_bytes, filename)

        # Check for empty pages/scans
        total_text_len = sum(len(p["text"].strip()) for p in pages)
        if total_text_len < settings.MIN_TEXT_FOR_OCR_THRESHOLD:
             print(f"Direct text extraction for PDF '{filename}' yielded little text. Attempting OCR.")
             return await DocumentProcessor._process_pdf_ocr_pages(file_bytes, filename)
        
        return pages

    @staticmethod
    async def _process_pdf_ocr_pages(file_bytes: bytes, filename: str) -> List[dict]:
        pages = []
        try:
            with fitz.open(stream=io.BytesIO(file_bytes), filetype="pdf") as doc:
                for page_num in range(len(doc)):
                    page = doc.load_page(page_num)
                    pix = page.get_pixmap(dpi=300)
                    img_bytes = pix.tobytes("png")
                    img = Image.open(io.BytesIO(img_bytes))
                    page_ocr_text = await asyncio.to_thread(pytesseract.image_to_string, img)
                    pages.append({"text": page_ocr_text, "page_number": page_num + 1})
        except Exception as e:
             print(f"OCR Error for {filename}: {e}")
             # If completely failed, return empty list or maybe a dummy page?
        return pages

    @staticmethod
    async def _process_docx_pages(file_bytes: bytes, filename: str) -> List[dict]:
        """
        Extract text from a DOCX file.
        Returns all content as a single 'page' since DOCX doesn't have true page numbers.
        """
        pages = []
        try:
            doc = DocxDocument(io.BytesIO(file_bytes))
            
            # Extract all paragraphs
            all_text = []
            for para in doc.paragraphs:
                if para.text.strip():
                    all_text.append(para.text)
            
            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        all_text.append(" | ".join(row_text))
            
            combined_text = "\n\n".join(all_text)
            if combined_text.strip():
                pages.append({"text": combined_text, "page_number": 1})
                
        except Exception as e:
            print(f"DOCX Error for {filename}: {e}")
            raise HTTPException(status_code=400, detail=f"Failed to parse DOCX file '{filename}': {str(e)}")
        
        return pages

document_processor = DocumentProcessor()

