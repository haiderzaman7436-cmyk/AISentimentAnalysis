import httpx
import logging

logger = logging.getLogger(__name__)

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_ELEVATION_URL = "https://api.open-meteo.com/v1/elevation"

async def fetch_weather_and_elevation(lat: float, lon: float) -> dict:
    """
    Fetches current weather, soil moisture, and elevation from Open-Meteo API.
    """
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": ["temperature_2m", "relative_humidity_2m", "precipitation", "soil_temperature_0cm", "soil_moisture_0_to_1cm"],
        "timezone": "auto"
    }
    
    elevation_params = {
        "latitude": lat,
        "longitude": lon
    }
    
    result = {}
    try:
        async with httpx.AsyncClient() as client:
            # Fetch Weather
            w_resp = await client.get(OPEN_METEO_URL, params=params, timeout=10.0)
            if w_resp.status_code == 200:
                data = w_resp.json().get("current", {})
                result["temperature"] = data.get("temperature_2m")
                result["humidity"] = data.get("relative_humidity_2m")
                result["precipitation"] = data.get("precipitation")
                result["soil_moisture"] = data.get("soil_moisture_0_to_1cm")
                
            # Fetch Elevation
            e_resp = await client.get(OPEN_ELEVATION_URL, params=elevation_params, timeout=10.0)
            if e_resp.status_code == 200:
                elev = e_resp.json().get("elevation", [0])[0]
                result["elevation"] = elev
                
    except Exception as e:
        logger.error(f"Error fetching weather/elevation data: {e}")
        
    return result
