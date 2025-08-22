# [file name]: agwaa_client.py
import os
import glob
import logging
from typing import List, Dict, Optional
from data_loader import MalawiMaizeDataLoader

logger = logging.getLogger(__name__)

class AGWAAClient:
    def __init__(self, api_key: Optional[str] = None):
        self.data_loader = MalawiMaizeDataLoader()
    
    def get_countries(self) -> List[Dict]:
        """Get list of available countries"""
        return [
            {"country": "Malawi", "code": "malawi", "has_data": True},
            {"country": "Benin", "code": "benin", "has_data": False},
            {"country": "Senegal", "code": "senegal", "has_data": False},
            {"country": "Ghana", "code": "ghana", "has_data": False},
            {"country": "Uganda", "code": "uganda", "has_data": False}
        ]
    
    def get_available_years(self, country: str, crop: str) -> List[int]:
        """Get available years for specific country and crop"""
        if country.lower() == "malawi" and crop.lower() == "maize":
            return self.data_loader.get_available_years()
        return []
    
    def verify_data_source(self, country: str, year: int, crop: str) -> Dict:
        """Verify that real data is available"""
        verification = {
            "data_available": False,
            "data_downloaded": False,
            "file_path": None,
            "is_real_data": False,
            "year_available": False
        }
        
        try:
            if country.lower() == "malawi" and crop.lower() == "maize":
                available_years = self.get_available_years(country, crop)
                verification["year_available"] = year in available_years
                
                if verification["year_available"]:
                    file_path = self.data_loader.find_geotiff_file(year)
                    if file_path and os.path.exists(file_path):
                        verification["data_available"] = True
                        verification["data_downloaded"] = True
                        verification["file_path"] = file_path
                        verification["is_real_data"] = True
        
        except Exception as e:
            logger.error(f"Verification failed: {e}")
        
        return verification
    
    def get_field_data(self, country: str, year: int, crop: str):
        """Get field data for specific country, year, and crop"""
        if country.lower() != "malawi" or crop.lower() != "maize":
            return None, {}
        
        data, metadata = self.data_loader.load_geotiff_data(year)
        if data is None:
            return None, {}
        
        gdf = self.data_loader.extract_fields_from_production_data(data, metadata)
        stats = self.data_loader.calculate_statistics(gdf) if gdf is not None else {}
        
        return gdf, stats
    
    def get_year_comparison(self, country: str, year1: int, year2: int, crop: str):
        """Get comparison between two years"""
        if country.lower() != "malawi" or crop.lower() != "maize":
            return None
        
        return self.data_loader.get_year_comparison(year1, year2)
    
    def get_country_data_portal(self, country: str) -> str:
        """Get the data portal URL"""
        return f"file://{os.path.abspath(self.data_loader.base_path)}"