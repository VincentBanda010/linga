# [file name]: field_delineator.py
import os
import logging
import numpy as np
import rasterio
from rasterio import features
from typing import List, Dict, Optional, Tuple
import geopandas as gpd
from shapely.geometry import shape, Polygon, MultiPolygon
from shapely.ops import unary_union
from sameo import SamEO
from config import config

logger = logging.getLogger(__name__)

class FieldDelineator:
    def __init__(self):
        self.sam_model = None
        self.sam_kwargs = config.sam_parameters
        
    def _initialize_sam(self):
        """Initialize the SAM model if not already loaded"""
        if self.sam_model is None:
            try:
                logger.info("Initializing SAM model for field delineation")
                self.sam_model = SamEO(
                    checkpoint=config.sam_parameters["checkpoint"],
                    model_type=config.sam_parameters["model_type"],
                    device=config.sam_parameters["device"],
                    erosion_kernel=(3, 3),
                    mask_multiplier=255,
                    sam_kwargs=self.sam_kwargs
                )
                logger.info("SAM model initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize SAM model: {e}")
                raise
    
    def detect_fields(self, image_path: str, output_path: str) -> str:
        """Detect field boundaries using SAM"""
        self._initialize_sam()
        
        logger.info(f"Processing image for field detection: {image_path}")
        
        try:
            with rasterio.open(image_path) as src:
                # Read image data
                image_data = src.read()
                metadata = src.meta.copy()
                
                # Convert to uint8 for SAM (if needed)
                if image_data.dtype != np.uint8:
                    image_data = self._normalize_to_uint8(image_data)
                
                # Process with SAM
                prediction = self.sam_model(image_data)
                
                # Update metadata for output
                metadata.update({
                    'dtype': 'uint8',
                    'count': 1,
                    'nodata': 0
                })
                
                # Save prediction
                with rasterio.open(output_path, 'w', **metadata) as dst:
                    dst.write(prediction.astype(np.uint8), 1)
                
                logger.info(f"Field detection completed: {output_path}")
                return output_path
                
        except Exception as e:
            logger.error(f"Field detection failed: {e}")
            raise
    
    def _normalize_to_uint8(self, data: np.ndarray) -> np.ndarray:
        """Normalize image data to 0-255 range"""
        if data.dtype == np.float32 or data.dtype == np.float64:
            # Assume 0-1 range for floats
            data = (data * 255).astype(np.uint8)
        else:
            # For other types, use min-max normalization
            min_val = np.min(data)
            max_val = np.max(data)
            if max_val > min_val:
                data = ((data - min_val) / (max_val - min_val) * 255).astype(np.uint8)
            else:
                data = data.astype(np.uint8)
        
        return data
    
    def vectorize_predictions(self, prediction_path: str, output_path: str) -> str:
        """Convert raster predictions to vector polygons"""
        logger.info(f"Vectorizing predictions: {prediction_path}")
        
        try:
            with rasterio.open(prediction_path) as src:
                # Read prediction data
                prediction = src.read(1)
                transform = src.transform
                crs = src.crs
                
                # Threshold prediction to create binary mask
                binary_mask = prediction > 128
                
                # Extract shapes from binary mask
                shapes = features.shapes(binary_mask.astype(np.uint8), transform=transform)
                
                # Convert to geometries and filter by area
                geometries = []
                for geom, value in shapes:
                    if value == 1:  # Field areas
                        polygon = shape(geom)
                        if polygon.area >= config.min_field_area:
                            geometries.append(polygon)
                
                # Merge overlapping geometries
                merged_geometries = self._merge_geometries(geometries)
                
                # Create GeoDataFrame
                gdf = gpd.GeoDataFrame({
                    'field_id': range(1, len(merged_geometries) + 1),
                    'area_sq_m': [geom.area for geom in merged_geometries],
                    'geometry': merged_geometries
                }, crs=crs)
                
                # Calculate area in hectares
                gdf['area_ha'] = gdf['area_sq_m'] / 10000
                
                # Save to GeoPackage
                gdf.to_file(output_path, driver='GPKG')
                
                logger.info(f"Vectorization completed: {output_path}")
                return output_path
                
        except Exception as e:
            logger.error(f"Vectorization failed: {e}")
            raise
    
    def _merge_geometries(self, geometries: List[Polygon]) -> List[Polygon]:
        """Merge overlapping or adjacent field geometries"""
        if not geometries:
            return []
        
        # Buffer slightly to ensure adjacent polygons connect
        buffered_geoms = [geom.buffer(0.1) for geom in geometries]
        
        # Merge overlapping geometries
        merged = unary_union(buffered_geoms)
        
        # Return individual polygons
        if isinstance(merged, Polygon):
            return [merged]
        elif isinstance(merged, MultiPolygon):
            return list(merged.geoms)
        else:
            return []