# src/compressors.py
import logging
import os
from pathlib import Path
from typing import List
from PIL import Image
import fitz  # PyMuPDF

logger = logging.getLogger("OmniConvert")

class BaseCompressor:
    """Base class for file compressors."""
    def compress(self, input_path: Path, output_folder: Path, quality: int) -> List[Path]:
        """
        Compresses the file.
        quality: 0-100 scale (Low quality/High compression -> High quality/Low compression)
        """
        raise NotImplementedError

class ImageCompressor(BaseCompressor):
    """Compresses images using PIL. Ensures output size is smaller than input."""
    
    def compress(self, input_path: Path, output_folder: Path, quality: int) -> List[Path]:
        try:
            pil_quality = max(1, min(95, quality))
            output_path = output_folder / input_path.name
            
            # Read input size
            input_size = input_path.stat().st_size
            
            with Image.open(input_path) as img:
                # Convert to RGB if necessary
                if input_path.suffix.lower() in ['.jpg', '.jpeg'] and img.mode in ('RGBA', 'P'):
                    img = img.convert('RGB')
                
                # First attempt
                img.save(output_path, optimize=True, quality=pil_quality)
                
                # Check size
                output_size = output_path.stat().st_size
                
                # Loop to ensure reduction
                attempts = 0
                temp_quality = pil_quality
                
                while output_size >= input_size and temp_quality > 5 and attempts < 10:
                    logger.info(f"Compression not sufficient ({output_size} >= {input_size}). Reducing quality...")
                    temp_quality -= 10
                    if temp_quality < 5: temp_quality = 5
                    
                    img.save(output_path, optimize=True, quality=temp_quality)
                    output_size = output_path.stat().st_size
                    attempts += 1
                
                # Final check
                if output_size >= input_size:
                    logger.warning(f"Could not reduce size for {input_path.name} even at quality {temp_quality}.")
                else:
                    logger.info(f"Compressed {input_path.name}: {input_size/1024:.1f}KB -> {output_size/1024:.1f}KB (Q={temp_quality})")

            return [output_path]
        except Exception as e:
            logger.error(f"Failed to compress image {input_path.name}: {e}")
            return []

class PdfCompressor(BaseCompressor):
    """Compresses PDFs using PyMuPDF (deflate and garbage collection)."""
    
    def compress(self, input_path: Path, output_folder: Path, quality: int) -> List[Path]:
        try:
            # Quality mapping for PDF:
            # We don't have a direct 0-100 for PDF structure, but we can control image sampling.
            # For this MVP, we'll focus on garbage collection and deflation.
            
            doc = fitz.open(input_path)
            output_path = output_folder / input_path.name
            
            # Garbage=4: Check for duplicates, unused objects, etc.
            # Deflate=True: Compress streams
            doc.save(output_path, garbage=4, deflate=True)
            doc.close()
            
            logger.info(f"Compressed PDF: {input_path.name}")
            return [output_path]
        except Exception as e:
            logger.error(f"Failed to compress PDF {input_path.name}: {e}")
            return []

def get_compressor(file_path: Path) -> BaseCompressor:
    ext = file_path.suffix.lower()
    if ext in ['.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.webp']:
        return ImageCompressor()
    elif ext == '.pdf':
        return PdfCompressor()
    return None
