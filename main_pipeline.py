# [file name]: main_pipeline.py
import os
import argparse
import logging
from datetime import datetime
from typing import Dict, List, Optional
from agwaa_client import AGWAAClient
from field_delineator import FieldDelineator
from data_processor import DataProcessor
from config import config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("linga_pipeline.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class LingaPipeline:
    def __init__(self, country: str, region: Optional[str] = None, 
                 output_dir: str = "results"):
        self.country = country
        self.region = region
        self.output_dir = output_dir
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create output directories
        self._setup_directories()
        
        # Initialize components
        self.agwaa_client = AGWAAClient(config.agwaa_api_key)
        self.data_processor = DataProcessor()
        self.field_delineator = FieldDelineator()
    
    def _setup_directories(self):
        """Create all necessary output directories"""
        directories = [
            self.output_dir,
            f"{self.output_dir}/downloads",
            f"{self.output_dir}/processed",
            f"{self.output_dir}/predictions",
            f"{self.output_dir}/vector_results"
        ]
        
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
    
    def download_agwaa_data(self, year: int, crop: str = "Maize") -> Optional[str]:
        """Download relevant data from AGWAA API"""
        logger.info(f"Downloading AGWAA data for {self.country}, {year}, {crop}")
        
        try:
            # Get crop mapping data
            crop_mappings = self.agwaa_client.get_crop_mappings(self.country, year, crop)
            
            if not crop_mappings:
                logger.warning(f"No crop mappings found for {self.country}, {year}, {crop}")
                return None
            
            # Download the first available crop mapping
            mapping = crop_mappings[0]
            download_path = f"{self.output_dir}/downloads/{self.country}_{crop}_{year}.tif"
            
            success = self.agwaa_client.download_geotiff(
                mapping['url'], 
                download_path
            )
            
            if success:
                logger.info(f"Successfully downloaded: {download_path}")
                return download_path
            else:
                logger.error("Failed to download GeoTIFF")
                return None
                
        except Exception as e:
            logger.error(f"Error downloading AGWAA data: {e}")
            return None
    
    def preprocess_imagery(self, input_path: str) -> str:
        """Preprocess downloaded imagery for field delineation"""
        logger.info(f"Preprocessing imagery: {input_path}")
        
        output_path = f"{self.output_dir}/processed/{os.path.basename(input_path)}"
        
        try:
            # Enhance image for better field detection
            processed_path = self.data_processor.enhance_agricultural_features(
                input_path, 
                output_path
            )
            
            logger.info(f"Preprocessing completed: {processed_path}")
            return processed_path
            
        except Exception as e:
            logger.error(f"Preprocessing failed: {e}")
            return input_path  # Fallback to original
    
    def delineate_fields(self, image_path: str) -> str:
        """Perform field boundary detection"""
        logger.info(f"Delineating fields for: {image_path}")
        
        output_path = f"{self.output_dir}/predictions/{os.path.basename(image_path)}"
        
        try:
            # Use SAM for field boundary detection
            prediction_path = self.field_delineator.detect_fields(
                image_path,
                output_path
            )
            
            logger.info(f"Field delineation completed: {prediction_path}")
            return prediction_path
            
        except Exception as e:
            logger.error(f"Field delineation failed: {e}")
            raise
    
    def vectorize_results(self, prediction_path: str) -> str:
        """Convert raster predictions to vector boundaries"""
        logger.info(f"Vectorizing results: {prediction_path}")
        
        output_path = f"{self.output_dir}/vector_results/{os.path.basename(prediction_path).replace('.tif', '.gpkg')}"
        
        try:
            # Convert to vector format
            vector_path = self.field_delineator.vectorize_predictions(
                prediction_path,
                output_path
            )
            
            logger.info(f"Vectorization completed: {vector_path}")
            return vector_path
            
        except Exception as e:
            logger.error(f"Vectorization failed: {e}")
            raise
    
    def verify_data_source(self, year: int, crop: str) -> Dict:
        """Verify data source and return verification results"""
        return self.agwaa_client.verify_data_source(self.country, year, crop)
    
    def run(self, year: int = 2023, crop: str = "Maize") -> Dict:
        """Run the complete field delineation pipeline"""
        logger.info(f"Starting Linga pipeline for {self.country}")
        
        results = {
            'country': self.country,
            'region': self.region,
            'year': year,
            'crop': crop,
            'success': False,
            'outputs': {},
            'verification': {}
        }
        
        try:
            # Step 0: Verify data source
            results['verification'] = self.verify_data_source(year, crop)
            
            # Step 1: Download data
            downloaded_path = self.download_agwaa_data(year, crop)
            if not downloaded_path:
                logger.error("Pipeline failed: No data available")
                return results
            
            results['outputs']['downloaded'] = downloaded_path
            
            # Step 2: Preprocess imagery
            processed_path = self.preprocess_imagery(downloaded_path)
            results['outputs']['processed'] = processed_path
            
            # Step 3: Field delineation
            prediction_path = self.delineate_fields(processed_path)
            results['outputs']['predictions'] = prediction_path
            
            # Step 4: Vectorization
            vector_path = self.vectorize_results(prediction_path)
            results['outputs']['vector'] = vector_path
            
            results['success'] = True
            logger.info(f"Pipeline completed successfully for {self.country}")
            
        except Exception as e:
            logger.error(f"Pipeline failed: {e}")
            results['error'] = str(e)
        
        return results

def run_full_pipeline(country: str, region: Optional[str] = None, 
                     output_dir: str = "results", year: int = 2023, 
                     crop: str = "Maize") -> Dict:
    """Complete pipeline from data download to field boundaries"""
    pipeline = LingaPipeline(country, region, output_dir)
    return pipeline.run(year, crop)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Field Delineation Pipeline")
    parser.add_argument("--country", required=True, help="Target country")
    parser.add_argument("--region", help="Target region")
    parser.add_argument("--output", default="results", help="Output directory")
    parser.add_argument("--year", type=int, default=2023, help="Data year")
    parser.add_argument("--crop", default="Maize", help="Target crop")
    parser.add_argument("--api-key", help="AGWAA API key")
    
    args = parser.parse_args()
    
    # Set API key if provided
    if args.api_key:
        os.environ['AGWAA_API_KEY'] = args.api_key
    
    # Run pipeline
    results = run_full_pipeline(
        args.country, 
        args.region, 
        args.output, 
        args.year, 
        args.crop
    )
    
    # Output results
    print(f"Pipeline {'succeeded' if results['success'] else 'failed'}")
    
    # Output verification results
    verification = results.get('verification', {})
    if verification.get('api_connected'):
        print("✓ Connected to AGWAA API")
    else:
        print("✗ Not connected to AGWAA API")
        
    if verification.get('data_downloaded'):
        print("✓ Using real AGWAA data")
        print(f"  Source: {verification.get('source_url')}")
        print(f"  Local: {verification.get('file_path')}")
    else:
        print("⚠ Using sample data (no API connection or download failed)")
    
    if results['success']:
        print(f"Vector output: {results['outputs'].get('vector', 'Not generated')}")
    
    exit(0 if results['success'] else 1)