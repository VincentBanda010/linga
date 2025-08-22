# [file name]: 2_tfrecord_to_tiff.py
# Linga - TFRecord to GeoTIFF Converter
# (Optional: Use if working with TFRecord format instead of direct GeoTIFF export)

import tensorflow as tf
import rasterio
from rasterio.transform import Affine
from rasterio.crs import CRS
import numpy as np
import json
import gzip
import os

# Configuration - Update these paths for Linga
mixer_json_path = 'tfrecords/linga-mixer.json'
base_tfrecord_path = 'tfrecords/linga-{}.tfrecord.gz'
output_dir = 'tfrecords/linga_export'

# Create output directory
os.makedirs(output_dir, exist_ok=True)

# Read mixer.json for projection and layout information
with open(mixer_json_path, 'r') as mixer_file:
    mixer_data = json.load(mixer_file)

# Extract projection information
crs = CRS.from_string(mixer_data['projection']['crs'])
affine = Affine(*mixer_data['projection']['affine']['doubleMatrix'])

# Extract patch dimensions and layout
patch_width = mixer_data['patchDimensions'][0]
patch_height = mixer_data['patchDimensions'][1]
patches_per_row = mixer_data['patchesPerRow']

# Calculate overlap and final dimensions
overlap = 256 // 2  # Assuming standard overlap
height, width = np.array(mixer_data['patchDimensions']) + 2 * overlap

# Process all TFRecord files
total_records = 0
for n in range(129):  # Adjust range based on your actual number of files
    tfrecord_path = base_tfrecord_path.format(str(n).zfill(5))
    
    if not os.path.exists(tfrecord_path):
        print(f"TFRecord file not found, skipping: {tfrecord_path}")
        continue

    print(f"Processing {tfrecord_path}...")
    
    # Create a TensorFlow dataset for reading compressed TFRecords
    dataset = tf.data.TFRecordDataset(tfrecord_path, compression_type='GZIP')

    # Loop through each TFRecord
    for batch_num, string_record in enumerate(dataset):
        example = tf.train.Example()
        example.ParseFromString(string_record.numpy())

        # Extract image data from TFRecord
        r_data = example.features.feature['red'].bytes_list.value[0]
        g_data = example.features.feature['green'].bytes_list.value[0]
        b_data = example.features.feature['blue'].bytes_list.value[0]

        # Convert to numpy arrays
        r_array = np.frombuffer(r_data, dtype=np.int8).reshape(height, width)
        g_array = np.frombuffer(g_data, dtype=np.int8).reshape(height, width)
        b_array = np.frombuffer(b_data, dtype=np.int8).reshape(height, width)

        # Stack into RGB image
        image_array = np.stack([r_array, g_array, b_array], axis=0).squeeze()

        # Calculate position in the grid
        absolute_num = total_records + batch_num
        row = absolute_num // patches_per_row
        col = absolute_num % patches_per_row

        # Calculate geographic position
        x = col * mixer_data['patchDimensions'][0]
        y = row * mixer_data['patchDimensions'][1]

        # Create transform with overlap adjustment
        transform = affine * Affine.translation(x, y) * Affine.translation(-overlap, -overlap)

        # Create output GeoTIFF file
        output_path = f'{output_dir}/linga_{row}_{col}_{absolute_num}.tif'
        with rasterio.open(output_path, 'w', 
                         driver='GTiff', 
                         height=height, 
                         width=width,
                         count=3, 
                         dtype='int8', 
                         crs=crs, 
                         transform=transform) as dst:
            dst.write(image_array)

    total_records += batch_num + 1
    print(f"Processed {batch_num + 1} records from file {n}")

print(f'Linga conversion complete. Total records processed: {total_records}')