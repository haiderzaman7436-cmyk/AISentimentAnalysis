import httpx
import logging

logger = logging.getLogger(__name__)

SOILGRIDS_API_URL = "https://rest.isric.org/soilgrids/v2.0/properties/query"

async def fetch_soilgrids_data(lat: float, lon: float) -> dict:
    """
    Fetches soil properties from ISRIC SoilGrids REST API.
    Source: https://soilgrids.org/
    Documentation: https://rest.isric.org/
    Properties:
    - bdod: Bulk density
    - cec: Cation Exchange Capacity at ph 7
    - clay: Clay content
    - nitrogen: Nitrogen
    - phh2o: Soil pH
    - sand: Sand content
    - silt: Silt content
    - soc: Soil organic carbon
    """
    properties = ["bdod", "cec", "clay", "nitrogen", "phh2o", "sand", "silt", "soc"]
    depths = ["0-5cm", "5-15cm", "15-30cm"]
    values = ["mean"]

    params = {
        "lon": lon,
        "lat": lat,
        "property": properties,
        "depth": depths,
        "value": values
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(SOILGRIDS_API_URL, params=params, timeout=10.0)
            response.raise_for_status()
            data = response.json()
            return parse_soilgrids_response(data)
    except Exception as e:
        logger.error(f"Error fetching SoilGrids data: {e}")
        return {}

def parse_soilgrids_response(data: dict) -> dict:
    """
    Parses the complex SoilGrids JSON response into a flat, usable dictionary.
    Takes the 0-5cm depth mean value as the primary surface value for simplicity.
    """
    parsed = {}
    try:
        layers = data.get("properties", {}).get("layers", [])
        for layer in layers:
            prop_name = layer.get("name")
            unit = layer.get("unit_measure", {}).get("target_units")
            # Get depths
            depths = layer.get("depths", [])
            for d in depths:
                if d.get("label") == "0-5cm":
                    val = d.get("values", {}).get("mean")
                    if val is not None:
                        # Convert SoilGrids integer encoding back to actual floats based on conversion factor
                        # bdod: cg/cm3 -> g/cm3 (x0.01)
                        # cec: mmol(c)/kg -> cmol(c)/kg (x0.1)
                        # clay: g/kg -> % (x0.1)
                        # nitrogen: cg/kg -> g/kg (x0.01)
                        # phh2o: pHx10 -> pH (x0.1)
                        # sand: g/kg -> % (x0.1)
                        # silt: g/kg -> % (x0.1)
                        # soc: dg/kg -> g/kg (x0.1)
                        
                        if prop_name in ["clay", "sand", "silt", "phh2o", "cec", "soc"]:
                            val = val * 0.1
                        elif prop_name in ["bdod", "nitrogen"]:
                            val = val * 0.01
                            
                        parsed[prop_name] = round(val, 2)
                    break
    except Exception as e:
        logger.error(f"Error parsing soilgrids data: {e}")
    return parsed
