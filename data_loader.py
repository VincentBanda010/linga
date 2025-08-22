# [file name]: data_loader.py
import os
import glob
import rasterio
import numpy as np
import geopandas as gpd
import pandas as pd
from shapely.geometry import Polygon, shape
from rasterio.features import shapes
import logging

logger = logging.getLogger(__name__)

class MalawiMaizeDataLoader:
    def __init__(self, base_path="agwaa_maize_production"):
        self.base_path = base_path
    
    def get_available_years(self):
        """Get all available years from the data directory"""
        years = []
        # Look for year folders
        year_folders = glob.glob(os.path.join(self.base_path, "*"))
        
        for folder in year_folders:
            if os.path.isdir(folder):
                folder_name = os.path.basename(folder)
                # Extract year from folder names
                if folder_name.isdigit() and len(folder_name) == 4:
                    years.append(int(folder_name))
                elif "_" in folder_name:
                    year_part = folder_name.split("_")[0]
                    if year_part.isdigit() and len(year_part) == 4:
                        years.append(int(year_part))
        
        return sorted(list(set(years)))
    
    def find_geotiff_file(self, year):
        """Find the GeoTIFF file for a specific year"""
        patterns = [
            f"{self.base_path}/{year}*/Malawi_Maize_production_{year}.tif",
            f"{self.base_path}/{year}_*/Malawi_Maize_production_{year}.tif",
            f"{self.base_path}/*{year}*/Malawi_Maize_production_{year}.tif",
            f"{self.base_path}/{year}/Malawi_Maize_production_{year}.tif"
        ]
        
        for pattern in patterns:
            files = glob.glob(pattern)
            if files:
                return files[0]
        
        return None
    
    def load_geotiff_data(self, year):
        """Load and process GeoTIFF data for a specific year"""
        file_path = self.find_geotiff_file(year)
        if not file_path or not os.path.exists(file_path):
            return None, None
        
        try:
            with rasterio.open(file_path) as src:
                # Read the data
                data = src.read(1)
                metadata = {
                    'file_path': file_path,
                    'crs': src.crs,
                    'transform': src.transform,
                    'shape': data.shape,
                    'bounds': src.bounds,
                    'nodata': src.nodata
                }
                
                return data, metadata
                
        except Exception as e:
            logger.error(f"Error loading GeoTIFF data: {e}")
            return None, None
    
    def extract_fields_from_production_data(self, data, metadata, threshold_percentile=60):
        """Extract field boundaries from production data"""
        try:
            # Remove nodata values
            if metadata['nodata'] is not None:
                valid_data = data[data != metadata['nodata']]
            else:
                valid_data = data
            
            if len(valid_data) == 0:
                return None
            
            # Calculate threshold for field identification
            threshold = np.percentile(valid_data, threshold_percentile)
            
            # Create binary mask for fields
            field_mask = data > threshold
            if metadata['nodata'] is not None:
                field_mask = field_mask & (data != metadata['nodata'])
            
            # Convert raster to vector
            results = (
                {'properties': {'production_value': v}, 'geometry': s}
                for i, (s, v) in enumerate(
                    shapes(field_mask.astype(np.uint8), mask=field_mask, transform=metadata['transform'])
                )
            )
            
            # Create GeoDataFrame
            geoms = list(results)
            if not geoms:
                return None
                
            gdf = gpd.GeoDataFrame.from_features(geoms, crs=metadata['crs'])
            
            # Convert to WGS84 for mapping
            gdf = gdf.to_crs(epsg=4326)
            
            # Filter only fields (value = 1)
            gdf = gdf[gdf['production_value'] == 1]
            
            if len(gdf) == 0:
                return None
            
            # Calculate area and add field details
            gdf['area_ha'] = gdf.geometry.area * 10000  # Approximate conversion to hectares
            gdf['field_id'] = range(1, len(gdf) + 1)
            
            # Estimate production potential based on pixel values
            # This is a simplified approach - you might want to calibrate this
            for idx, row in gdf.iterrows():
                geom = row['geometry']
                # Get production values within this field
                field_production = self._extract_production_for_geometry(data, metadata, geom)
                if len(field_production) > 0:
                    gdf.loc[idx, 'avg_production'] = np.mean(field_production)
                    gdf.loc[idx, 'max_production'] = np.max(field_production)
                    gdf.loc[idx, 'min_production'] = np.min(field_production)
                else:
                    gdf.loc[idx, 'avg_production'] = 0
                    gdf.loc[idx, 'max_production'] = 0
                    gdf.loc[idx, 'min_production'] = 0
            
            return gdf
            
        except Exception as e:
            logger.error(f"Error extracting fields: {e}")
            return None
    
    def _extract_production_for_geometry(self, data, metadata, geometry):
        """Extract production values for a specific geometry"""
        try:
            # Convert geometry to source CRS
            geom_crs = geometry
            if metadata['crs'] != gdf.crs:
                geom_crs = geometry.to_crs(metadata['crs'])
            
            # Create mask for the geometry
            from rasterio.mask import mask
            with rasterio.open(metadata['file_path']) as src:
                out_image, out_transform = mask(
                    src, [geom_crs], crop=True, filled=False
                )
                production_values = out_image[0]
                production_values = production_values[production_values != metadata['nodata']]
                
                return production_values.flatten()
                
        except Exception as e:
            logger.error(f"Error extracting production values: {e}")
            return np.array([])
    
    def calculate_statistics(self, gdf):
        """Calculate comprehensive statistics for the fields"""
        if gdf is None or len(gdf) == 0:
            return {}
        
        stats = {
            'total_fields': len(gdf),
            'total_area_ha': gdf['area_ha'].sum(),
            'avg_field_size_ha': gdf['area_ha'].mean(),
            'total_production_potential': (gdf['area_ha'] * gdf['avg_production']).sum(),
            'avg_yield_potential': gdf['avg_production'].mean(),
            'max_yield_potential': gdf['max_production'].max(),
            'min_yield_potential': gdf['min_production'].min()
        }
        
        # Size distribution
        size_bins = [0, 1, 2, 5, 10, 20, 50, 100, float('inf')]
        size_labels = ['<1 ha', '1-2 ha', '2-5 ha', '5-10 ha', '10-20 ha', '20-50 ha', '50-100 ha', '>100 ha']
        gdf['size_category'] = pd.cut(gdf['area_ha'], bins=size_bins, labels=size_labels)
        stats['size_distribution'] = gdf['size_category'].value_counts().to_dict()
        
        # Yield distribution
        yield_bins = [0, 2, 4, 6, 8, 10, float('inf')]
        yield_labels = ['<2 t/ha', '2-4 t/ha', '4-6 t/ha', '6-8 t/ha', '8-10 t/ha', '>10 t/ha']
        gdf['yield_category'] = pd.cut(gdf['avg_production'], bins=yield_bins, labels=yield_labels)
        stats['yield_distribution'] = gdf['yield_category'].value_counts().to_dict()
        
        return stats
    
    def get_year_comparison(self, year1, year2):
        """Compare data between two years"""
        gdf1 = self.extract_fields_from_production_data(*self.load_geotiff_data(year1))
        gdf2 = self.extract_fields_from_production_data(*self.load_geotiff_data(year2))
        
        if gdf1 is None or gdf2 is None:
            return None
        
        stats1 = self.calculate_statistics(gdf1)
        stats2 = self.calculate_statistics(gdf2)
        
        comparison = {
            'year1': year1,
            'year2': year2,
            'field_count_change': stats2['total_fields'] - stats1['total_fields'],
            'area_change_ha': stats2['total_area_ha'] - stats1['total_area_ha'],
            'production_change': stats2['total_production_potential'] - stats1['total_production_potential'],
            'yield_change': stats2['avg_yield_potential'] - stats1['avg_yield_potential'],
            'percentage_changes': {
                'fields': ((stats2['total_fields'] - stats1['total_fields']) / stats1['total_fields'] * 100) if stats1['total_fields'] > 0 else 0,
                'area': ((stats2['total_area_ha'] - stats1['total_area_ha']) / stats1['total_area_ha'] * 100) if stats1['total_area_ha'] > 0 else 0,
                'production': ((stats2['total_production_potential'] - stats1['total_production_potential']) / stats1['total_production_potential'] * 100) if stats1['total_production_potential'] > 0 else 0,
                'yield': ((stats2['avg_yield_potential'] - stats1['avg_yield_potential']) / stats1['avg_yield_potential'] * 100) if stats1['avg_yield_potential'] > 0 else 0
            }
        }
        
        return comparison