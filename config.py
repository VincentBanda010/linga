# [file name]: config.py
import os
from dataclasses import dataclass
from typing import Dict, Any
import logging

@dataclass
class Config:
    # AGWAA API Configuration
    agwaa_api_key: str = os.getenv('AGWAA_API_KEY', '')
    
    # Processing Parameters
    chunk_size: int = 1024
    overlap: int = 128
    min_field_area: float = 100  # square meters
    
    # SAM Parameters
    sam_parameters: Dict[str, Any] = None
    
    # Output Directories
    output_dir: str = "results"
    downloads_dir: str = "downloads"
    processed_dir: str = "processed"
    predictions_dir: str = "predictions"
    vector_dir: str = "vector"
    
    def __post_init__(self):
        # Default SAM parameters
        if self.sam_parameters is None:
            self.sam_parameters = {
                "checkpoint": "sam_vit_h_4b8939.pth",
                "model_type": "vit_h",
                "device": "cuda:0" if os.getenv('USE_GPU', 'true').lower() == 'true' else "cpu",
                "points_per_side": 64,
                "pred_iou_thresh": 0.86,
                "stability_score_thresh": 0.92,
                "crop_n_layers": 1,
                "crop_n_points_downscale_factor": 2,
                "min_mask_region_area": 100,
            }

# Global configuration instance
config = Config()