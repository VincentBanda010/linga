# [file name]: README.md
<p align="center">
  <img src="linga_logo.png" alt="Linga Logo" width="300"/>
</p>

### Linga - Field Delineation System

Linga is an automated field boundary detection system built upon Meta's Segment Anything Model (SAM). This pipeline processes satellite imagery to create accurate vector maps of agricultural fields.

## Pipeline Overview

The Linga pipeline consists of the following sequential steps:

1.  **Data Acquisition** (`1_export_composite.js`): Google Earth Engine script to export satellite imagery. Can export as either:
    - **GeoTIFF patches** (Recommended - simpler pipeline)
    - **TFRecord format** (Advanced - for efficient data transfer)

2.  **Format Conversion** (`2_tfrecord_to_tiff.py`): *Optional*. Converts TFRecord files to GeoTIFF format. Only needed if using TFRecord export from Step 1.

3.  **SAM Inference** (`3_sam_inference.py`): Processes imagery patches with SAM to create field boundary predictions.

4.  **Vectorization** (`4_vectorise_predictions.py`): Converts raster predictions to vector polygons and merges results into a final unified map.

## Quick Start

### Prerequisites
- Google Earth Engine account
- Python 3.8+
- Conda package manager

### Installation

1.  Create and activate the environment:
    ```bash
    conda env create -f environment.yml
    conda activate linga
    ```

2.  Download SAM model weights:
    ```bash
    wget https://dl.fbaipublicfiles.com/segment_anything/sam_vit_h_4b8939.pth
    ```

### Running the Pipeline

#### Option A: Simple GeoTIFF Workflow (Recommended)
1.  Run `1_export_composite.js` in Google Earth Engine to export GeoTIFF patches
2.  Download the exported patches to `linga_downloads/` directory
3.  Run SAM inference: `python 3_sam_inference.py`
4.  Vectorize results: `python 4_vectorise_predictions.py`

#### Option B: TFRecord Workflow (Advanced)
1.  Modify `1_export_composite.js` to export as TFRecord format
2.  Run the script in Google Earth Engine
3.  Download TFRecord files to `tfrecords/` directory
4.  Convert to GeoTIFF: `python 2_tfrecord_to_tiff.py`
5.  Run SAM inference: `python 3_sam_inference.py`
6.  Vectorize results: `python 4_vectorise_predictions.py`

## Output

The final output is `linga_fields.gpkg` (GeoPackage) containing all detected field boundaries, ready for use in:
- GIS applications (QGIS, ArcGIS)
- Web mapping applications
- Agricultural planning systems
- Resource management tools

## File Structure
