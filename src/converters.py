# src/converters.py
import logging
import os
from typing import List, Optional
try:
    import pythoncom
    import win32com.client
    HAS_OFFICE_SUPPORT = True
except ImportError:
    HAS_OFFICE_SUPPORT = False

import fitz  # PyMuPDF
from pathlib import Path
from PIL import Image
from pdf2docx import Converter as PDFConverterLib

# Import utils
from src.utils import is_document, is_image

logger = logging.getLogger("OmniConvert")

class BaseConverter:
    """Base class for all individual file converters."""
    def convert(self, input_path: Path, output_folder: Path, **kwargs) -> List[Path]:
        raise NotImplementedError

class OfficeToPdfConverter(BaseConverter):
    """Handles Word, Excel, PowerPoint to PDF using Windows COM objects."""
    
    def convert(self, input_path: Path, output_folder: Path, **kwargs) -> List[Path]:
        if not HAS_OFFICE_SUPPORT:
            logger.error(f"Cannot convert {input_path.name}: pywin32 not installed.")
            return []

        ext = input_path.suffix.lower()
        output_path = output_folder / (input_path.stem + ".pdf")
        
        # Initialize COM for this thread
        pythoncom.CoInitialize()
        
        try:
            if ext in ['.doc', '.docx', '.odt', '.rtf', '.txt']:
                self._convert_word(input_path, output_path)
            elif ext in ['.ppt', '.pptx']:
                self._convert_powerpoint(input_path, output_path)
            elif ext in ['.xls', '.xlsx']:
                self._convert_excel(input_path, output_path)
            else:
                logger.warning(f"Unsupported Office format: {ext}")
                return []
            
            logger.info(f"Successfully converted: {input_path.name}")
            return [output_path]
            
        except Exception as e:
            logger.error(f"Failed to convert {input_path.name}: {e}")
            return []
        finally:
            pythoncom.CoUninitialize()

    def _convert_word(self, input_path, output_path):
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        doc = None
        try:
            doc = word.Documents.Open(str(input_path))
            doc.SaveAs(str(output_path), FileFormat=17) # 17 = PDF
        finally:
            if doc: doc.Close()
            word.Quit()

    def _convert_powerpoint(self, input_path, output_path):
        ppt = win32com.client.Dispatch("PowerPoint.Application")
        try:
            pres = ppt.Presentations.Open(str(input_path), WithWindow=False)
            pres.SaveAs(str(output_path), FileFormat=32) # 32 = ppSaveAsPDF
            pres.Close()
        finally:
            ppt.Quit()

    def _convert_excel(self, input_path, output_path):
        excel = win32com.client.Dispatch("Excel.Application")
        excel.Visible = False
        wb = None
        try:
            wb = excel.Workbooks.Open(str(input_path))
            wb.ExportAsFixedFormat(0, str(output_path)) # 0 = xlTypePDF
        finally:
            if wb: wb.Close(False)
            excel.Quit()

class ImageConverter(BaseConverter):
    """Handles Image to Image conversions (including to PDF)."""
    
    def __init__(self, target_format: str = "pdf"):
        self.target_format = target_format.lower() # 'pdf', 'png', 'jpg', etc.

    def convert(self, input_path: Path, output_folder: Path, **kwargs) -> List[Path]:
        # Override target format from kwargs if present
        fmt = kwargs.get('target_format', self.target_format).lower()
        
        try:
            output_ext = f".{fmt}"
            output_path = output_folder / (input_path.stem + output_ext)
            
            with Image.open(input_path) as img:
                if fmt in ['jpg', 'jpeg', 'pdf'] and img.mode == 'RGBA':
                    img = img.convert('RGB')
                img.save(output_path)
                
            logger.info(f"Converted image: {input_path.name} to {fmt.upper()}")
            return [output_path]
        except Exception as e:
            logger.error(f"Failed to convert image {input_path.name}: {e}")
            return []

class PdfToDocxConverter(BaseConverter):
    """Converts PDF to Word Docx."""
    def convert(self, input_path: Path, output_folder: Path, **kwargs) -> List[Path]:
        output_path = output_folder / (input_path.stem + ".docx")
        try:
            cv = PDFConverterLib(str(input_path))
            cv.convert(str(output_path), start=0, end=None)
            cv.close()
            logger.info(f"Converted PDF to Docx: {input_path.name}")
            return [output_path]
        except Exception as e:
            logger.error(f"Failed to convert PDF {input_path.name}: {e}")
            return []

class PdfToImageConverter(BaseConverter):
    """Converts PDF pages to Images."""
    
    def __init__(self, target_format: str = "png"):
        self.target_format = target_format.lower()

    def convert(self, input_path: Path, output_folder: Path, **kwargs) -> List[Path]:
        fmt = kwargs.get('target_format', self.target_format).lower()
        generated_files = []
        try:
            doc = fitz.open(input_path)
            base_name = input_path.stem
            
            for i in range(len(doc)):
                page = doc.load_page(i)
                pix = page.get_pixmap()
                
                # Convert pixmap to PIL Image
                mode = "RGBA" if pix.alpha else "RGB"
                img = Image.frombytes(mode, [pix.width, pix.height], pix.samples)
                
                if fmt in ['jpg', 'jpeg'] and mode == 'RGBA':
                    img = img.convert('RGB')
                
                output_file = output_folder / f"{base_name}_page_{i+1}.{fmt}"
                img.save(str(output_file))
                generated_files.append(output_file)
                
            logger.info(f"Extracted {len(generated_files)} images from: {input_path.name}")
            return generated_files
        except Exception as e:
            logger.error(f"Failed to extract images from PDF {input_path.name}: {e}")
            return []

class DocsToImageConverter(BaseConverter):
    """Chains Office -> PDF -> Image."""
    
    def convert(self, input_path: Path, output_folder: Path, **kwargs) -> List[Path]:
        try:
            # 1. Convert to temporary PDF
            pdf_converter = OfficeToPdfConverter()
            pdf_results = pdf_converter.convert(input_path, output_folder)
            if not pdf_results:
                return []
                
            pdf_path = pdf_results[0]
            if not pdf_path.exists():
                logger.error("Intermediate PDF not found.")
                return []
            
            # 2. Convert PDF to Image
            fmt = kwargs.get('target_format', 'png')
            img_converter = PdfToImageConverter(target_format=fmt)
            image_results = img_converter.convert(pdf_path, output_folder, target_format=fmt)
            
            # 3. Cleanup PDF
            try:
                os.remove(pdf_path)
            except:
                logger.warning(f"Could not remove temp PDF: {pdf_path}")
            
            if image_results:
                logger.info(f"Converted Doc to Images: {input_path.name}")
                return image_results
            return []
            
        except Exception as e:
            logger.error(f"Failed chaining Doc -> Image for {input_path.name}: {e}")
            return []

def get_converter(mode: str, file_path: Path) -> Optional[BaseConverter]:
    ext = file_path.suffix.lower()
    
    if mode == "Docs to PDF":
        if is_document(file_path): return OfficeToPdfConverter()
        
    elif mode == "Images to PDF":
        if is_image(file_path): return ImageConverter(target_format="pdf")
        
    elif mode == "PDF to Word":
        if ext == '.pdf': return PdfToDocxConverter()
        
    elif mode == "PDF to Images":
        if ext == '.pdf': return PdfToImageConverter() 
        
    elif mode == "Docs to Images":
        if is_document(file_path): return DocsToImageConverter()
        if ext == '.pdf': return PdfToImageConverter()
        
    elif mode == "Images to Image":
        if is_image(file_path): return ImageConverter() 

    # Fallback 'All to PDF'
    if mode == "All to PDF":
        if is_document(file_path): return OfficeToPdfConverter()
        if is_image(file_path): return ImageConverter(target_format="pdf")

    return None
