import ee
import logging

logger = logging.getLogger(__name__)

import os

SERVICE_ACCOUNT = 'id-31400106-737@fluid-house-438508-q8.iam.gserviceaccount.com'
KEY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gee_key.json')

# Initialize Earth Engine with high-level try/except
try:
    if os.path.exists(KEY_FILE):
        # Authenticate using the Service Account JSON key
        credentials = ee.ServiceAccountCredentials(SERVICE_ACCOUNT, KEY_FILE)
        ee.Initialize(credentials)
    else:
        # Fallback to local user authentication if key file isn't found
        ee.Initialize()
    GEE_INITIALIZED = True
except Exception as e:
    logger.error(f"Failed to initialize Earth Engine: {e}")
    logger.error("Please place your gee_key.json file in the backend/gis/ folder, or run `earthengine authenticate`.")
    GEE_INITIALIZED = False

def get_gee_data(lat: float, lon: float) -> dict:
    """
    Queries Google Earth Engine for Sentinel-2 imagery.
    Calculates NDVI and returns a thumbnail URL for visualization.
    """
    if not GEE_INITIALIZED:
        return {"error": "Google Earth Engine is not initialized or authenticated.", "thumbnail_url": None, "ndvi": None}

    try:
        point = ee.Geometry.Point([lon, lat])
        
        # Define a region around the point (roughly 1km box)
        region = point.buffer(500).bounds()

        # Get the most recent Sentinel-2 Surface Reflectance image (less than 20% cloud cover)
        collection = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
                      .filterBounds(point)
                      .filterDate('2023-01-01', '2030-01-01') # Broad date range to ensure we get *something* recent
                      .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
                      .sort('system:time_start', False)) # Most recent first
                      
        image = collection.first()
        
        if image is None:
            return {"error": "No recent cloud-free Sentinel-2 images found for this location.", "thumbnail_url": None, "ndvi": None}

        # Calculate NDVI: (NIR - RED) / (NIR + RED) -> (B8 - B4) / (B8 + B4)
        ndvi = image.normalizedDifference(['B8', 'B4']).rename('NDVI')
        
        # Get mean NDVI value for the region
        ndvi_mean_dict = ndvi.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=region,
            scale=10,
            maxPixels=1e9
        ).getInfo()
        
        mean_ndvi_value = ndvi_mean_dict.get('NDVI', 0)
        if mean_ndvi_value is not None:
            mean_ndvi_value = round(float(mean_ndvi_value), 3)

        # Generate a true-color composite thumbnail URL
        vis_params = {
            'bands': ['B4', 'B3', 'B2'],
            'min': 0,
            'max': 3000,
            'gamma': 1.4,
            'region': region.getInfo(),
            'dimensions': 512,
            'format': 'jpg'
        }
        
        thumbnail_url = image.getThumbURL(vis_params)
        
        return {
            "thumbnail_url": thumbnail_url,
            "ndvi": mean_ndvi_value,
            "error": None
        }

    except Exception as e:
        logger.error(f"Error querying GEE: {e}")
        return {"error": str(e), "thumbnail_url": None, "ndvi": None}
