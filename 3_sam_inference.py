# [file name]: 3_sam_inference.py
# Linga - SAM Inference Script

import os
import numpy as np
import rasterio
from tqdm import tqdm
import glob
from sameo import SamEO  # Requires: pip install segment-anything-eo

# Configuration
device = 'cuda:0'  # Use 'cpu' if no GPU available
checkpoint_path = "sam_vit_h_4b8939.pth"  # Download this model

# SAM parameters optimized for field delineation
sam_kwargs = {
  "points_per_side": 64,
  "pred_iou_thresh": 0.86,
  "stability_score_thresh": 0.92,
  "crop_n_layers": 1,
  "crop_n_points_downscale_factor": 2,
  "min_mask_region_area": 100,
}

# Initialize the SAM model
linga_sam = SamEO(
    checkpoint=checkpoint_path,
    model_type='vit_h',
    device=device,
    erosion_kernel=(3, 3),
    mask_multiplier=255,
    sam_kwargs=sam_kwargs
)

def predict(patch):
    """Perform prediction on a image chunk using Linga's SAM model."""
    pred = linga_sam(patch)
    return pred

# Process all downloaded patches
file_paths = glob.glob('linga_downloads/*.tif')  # Directory for your downloaded GeoTIFFs
output_dir = './linga_predictions'
os.makedirs(output_dir, exist_ok=True)

for file_path in tqdm(file_paths, desc="Processing patches with SAM"):
    filename = os.path.basename(file_path)
    patch_filename = os.path.join(output_dir, f"pred_{filename}")

    if not os.path.exists(patch_filename):
        try:
            with rasterio.open(file_path, dtype=np.uint8) as dataset:
                # Read and prepare the image
                raster_data = dataset.read()
                raster_data = np.moveaxis(raster_data, 0, -1)[:, :, :3]  # Use only RGB
                
                if np.count_nonzero(raster_data) == 0:
                    print(f'Skipping empty patch: {filename}')
                    continue
                    
                patch = raster_data.astype(np.uint8)

                # Apply the prediction
                prediction = predict(patch)

                # Save the prediction
                with rasterio.open(patch_filename, 'w', 
                                 driver='GTiff', 
                                 count=1,
                                 width=dataset.width,
                                 height=dataset.height,
                                 dtype=prediction.dtype,
                                 crs=dataset.crs,
                                 transform=dataset.transform) as dst:
                    dst.write(prediction, 1)

        except Exception as e:
            print(f"Error processing {filename}: {e}")
    else:
        print(f"Prediction exists, skipping: {filename}")

print("Linga SAM inference complete!")