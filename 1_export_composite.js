// [file name]: 1_export_composite.js
// Simplified Linga Data Export for Google Earth Engine

var START_DATE = '2023-01-01';
var END_DATE = '2023-12-31';
var CLOUD_FILTER = 20;

// Define your Area of Interest (Replace this!)
var aoi = ee.FeatureCollection('FAO/GAUL/2015/level0').filterMetadata('ADM0_NAME', 'equals', 'YourCountryName'); // EXAMPLE

// Get a simple median composite
var image = ee.ImageCollection('COPERNICUS/S2_SR')
  .filterBounds(aoi)
  .filterDate(START_DATE, END_DATE)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', CLOUD_FILTER))
  .median()
  .select('B4', 'B3', 'B2'); // RGB bands for SAM

// Visualize for inspection
Map.addLayer(image, {min: 0, max: 3000, bands: ['B4', 'B3', 'B2']}, 'Sentinel-2 RGB Composite');
Map.centerObject(aoi, 8);

// Export the image, chopped into patches for the Linga pipeline
Export.image.toDrive({
  image: image,
  description: "Linga_Export",
  folder: 'Linga_Exports',
  fileNamePrefix: "linga_patch",
  region: aoi.geometry(),
  scale: 10,
  crs: "EPSG:4326", // Use a CRS appropriate for your area
  maxPixels: 1e13,
  fileFormat: 'GeoTIFF',
  formatOptions: {
    patchDimensions: [512, 512], // Match expected input size
    compressed: true
  }
});