# [file name]: data_processor.py
import os
import logging
import numpy as np
import rasterio
from rasterio import windows
from typing import Optional, Tuple
from config import config

logger = logging.getLogger(__name__)

class DataProcessor:
    def __init__(self):
        self.chunk_size = config.chunk_size
        self.overlap = config.overlap
    
    def enhance_agricultural_features(self, input_path: str, output_path: str) -> str:
        """Enhance agricultural features in imagery"""
        logger.info(f"Enhancing agricultural features: {input_path}")
        
        try:
            with rasterio.open(input_path) as src:
                # Read metadata
                meta = src.meta.copy()
                
                # Process image in chunks for memory efficiency
                output_data = np.zeros((src.count, src.height, src.width), dtype=np.uint8)
                
                for chunk_idx, (window, transform) in enumerate(self._get_chunks(src)):
                    logger.debug(f"Processing chunk {chunk_idx}")
                    
                    # Read chunk data
                    chunk_data = src.read(window=window)
                    
                    # Enhance agricultural features
                    enhanced_chunk = self._enhance_chunk(chunk_data)
                    
                    # Write to output
                    output_data[
                        :,
                        window.row_off:window.row_off + window.height,
                        window.col_off:window.col_off + window.width
                    ] = enhanced_chunk
                
                # Save enhanced image
                meta.update({'dtype': 'uint8'})
                with rasterio.open(output_path, 'w', **meta) as dst:
                    dst.write(output_data)
                
                logger.info(f"Feature enhancement completed: {output_path}")
                return output_path
                
        except Exception as e:
            logger.error(f"Feature enhancement failed: {e}")
            raise
    
    def _get_chunks(self, src: rasterio.DatasetReader) -> Tuple[windows.Window, Affine]:
        """Generate chunks for processing large images"""
        height, width = src.height, src.width
        chunk_size = self.chunk_size
        overlap = self.overlap
        
        for i in range(0, height, chunk_size - overlap):
            for j in range(0, width, chunk_size - overlap):
                window = windows.Window(
                    col_off=j,
                    row_off=i,
                    width=min(chunk_size, width - j),
                    height=min(chunk_size, height - i)
                )
                
                transform = src.window_transform(window)
                yield window, transform
    
    def _enhance_chunk(self, chunk_data: np.ndarray) -> np.ndarray:
        """Enhance agricultural features in a chunk"""
        # Convert to float for processing
        chunk_data = chunk_data.astype(np.float32)
        
        # Normalize each band
        for band in range(chunk_data.shape[0]):
            band_data = chunk_data[band]
            if np.max(band_data) > np.min(band_data):
                chunk_data[band] = (band_data - np.min(band_data)) / (np.max(band_data) - np.min(band_data)) * 255
        
        # Enhance vegetation indices (simplified)
        if chunk_data.shape[0] >= 3:  # RGB bands
            red = chunk_data[0]
            green = chunk_data[1]
            blue = chunk_data[2]
            
            # Calculate NDVI-like enhancement (simplified)
            with np.errstate(divide='ignore', invalid='ignore'):
                vegetation_enhancement = (green - red) / (green + red + 1e-10)
                vegetation_enhancement = np.nan_to_num(vegetation_enhancement, nan=0.0, posinf=0.0, neginf=0.0)
                vegetation_enhancement = (vegetation_enhancement * 127 + 127).astype(np.uint8)
            
            # Replace blue band with enhancement
            chunk_data[2] = vegetation_enhancement
        
        return chunk_data.astype(np.uint8)