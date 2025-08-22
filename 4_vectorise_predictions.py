# [file name]: 3_vectorise_predictions.py
# Linga - Vectorization Pipeline

from osgeo import gdal
gdal.SetConfigOption('GDAL_VRT_ENABLE_PYTHON', 'YES')
gdal.UseExceptions()

from utils import setup_environment, get_vrt_metadata, generate_contours, merge_contours

if __name__ == "__main__":
    # Configuration for Linga
    VRT_FILE = "linga_predictions.vrt"
    PREDICTIONS_DIR = "./linga_predictions"  # From previous step
    WEIGHT_FILE = 'linga_weights.tif'
    TILE_SHAPE = (1024, 1024)  # Dimensions for processing tiles
    BUFFER = 128               # Overlap buffer
    CONTOURS_DIR = 'linga_contours'
    OUTPUT_FILE = 'linga_fields.gpkg'  # Final output

    print("Setting up Linga vectorization environment...")
    setup_environment(VRT_FILE, PREDICTIONS_DIR, WEIGHT_FILE, TILE_SHAPE, BUFFER)
    
    print("Generating contours from predictions...")
    meta, vrt_dim, transform = get_vrt_metadata(VRT_FILE)
    generate_contours(VRT_FILE, vrt_dim, BUFFER, CONTOURS_DIR)
    
    print("Merging contours into final output...")
    merge_contours(vrt_dim, BUFFER, CONTOURS_DIR, OUTPUT_FILE)
    
    print(f"Linga vectorization complete! Output saved to: {OUTPUT_FILE}")