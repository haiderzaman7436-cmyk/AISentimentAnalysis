from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

class LocationRequest(BaseModel):
    lat: float
    lon: float

from backend.soilgrids.client import fetch_soilgrids_data
from backend.weather.client import fetch_weather_and_elevation
from backend.ml.pipeline import predict

@router.post("/predict")
async def predict_soil_properties(request: LocationRequest):
    """
    Main endpoint for the AI Agent workflow.
    Takes coordinates and orchestrates data fetching and ML prediction.
    """
    lat = request.lat
    lon = request.lon
    
    # Fetch Data Concurrently (for a real prod setup we'd use asyncio.gather)
    soil_data = await fetch_soilgrids_data(lat, lon)
    weather_data = await fetch_weather_and_elevation(lat, lon)
    
    # Import locally to avoid crashing if GEE isn't installed during startup
    try:
        from backend.gis.earth_engine import get_gee_data
        gee_data = get_gee_data(lat, lon)
    except Exception as e:
        print(f"Skipping Earth Engine data (not authenticated): {e}")
        gee_data = {}
    
    # Merge Features
    features = {**soil_data, **weather_data, "ndvi": gee_data.get("ndvi")}
    
    # Run ML Model
    ml_result = predict(features)
    
    # Determine Soil Type based on texture (Simplified USDA triangle heuristic)
    clay = features.get("clay", 0)
    sand = features.get("sand", 0)
    if clay > 40: soil_type = "Clay"
    elif sand > 50: soil_type = "Sandy"
    else: soil_type = "Loamy"
    
    return {
        "status": "success",
        "location": {"lat": lat, "lon": lon},
        "features": features,
        "gee_imagery": gee_data,
        "predictions": {
            "soil_type": soil_type,
            "recommended_crop": ml_result["recommended_crop"],
            "confidence_score": ml_result["confidence_score"]
        }
    }

from fastapi.responses import StreamingResponse
from backend.reports.generator import generate_pdf_report

@router.post("/report")
async def download_report(request: dict):
    """
    Takes the prediction JSON data and returns a generated PDF report.
    """
    pdf_buffer = generate_pdf_report(request)
    headers = {'Content-Disposition': 'attachment; filename="soil_report.pdf"'}
    return StreamingResponse(pdf_buffer, media_type="application/pdf", headers=headers)
