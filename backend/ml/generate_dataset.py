import sys
import os
import asyncio
import random
import pandas as pd
import logging

# Add project root to path so we can import backend modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

from backend.soilgrids.client import fetch_soilgrids_data

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def generate_real_dataset(num_samples=50, output_file="real_soil_dataset.csv"):
    """
    Generates a real dataset by sampling random coordinates and querying the ISRIC SoilGrids API.
    """
    logger.info(f"Starting to generate dataset with {num_samples} samples...")
    dataset = []
    attempts = 0
    
    while len(dataset) < num_samples:
        attempts += 1
        
        # Generate random coordinates. 
        # To avoid querying the ocean (where SoilGrids has no data), 
        # we confine this to a bounding box. 
        # Currently set to roughly cover Pakistan (Lat: 24 to 37, Lon: 61 to 76)
        lat = random.uniform(24.0, 37.0)
        lon = random.uniform(61.0, 76.0)
        
        print(f"Fetching data for Lat: {lat:.4f}, Lon: {lon:.4f} (Collected: {len(dataset)}/{num_samples})")
        
        try:
            data = await fetch_soilgrids_data(lat, lon)
            
            # If the API returns a valid response with soil properties
            if data and "clay" in data:
                data["lat"] = round(lat, 4)
                data["lon"] = round(lon, 4)
                dataset.append(data)
                
            # Important: Sleep for 1 second between requests so we don't get blocked/banned by ISRIC!
            await asyncio.sleep(1)
            
        except Exception as e:
            logger.error(f"Failed at {lat}, {lon}: {e}")
            await asyncio.sleep(2)
            
    # Convert list of dictionaries to a Pandas DataFrame
    df = pd.DataFrame(dataset)
    
    # Reorder columns to put lat/lon at the beginning
    cols = ['lat', 'lon'] + [c for c in df.columns if c not in ['lat', 'lon']]
    df = df[cols]
    
    # Save the dataframe to a CSV file
    output_path = os.path.join(os.path.dirname(__file__), output_file)
    df.to_csv(output_path, index=False)
    
    print(f"\nSuccessfully saved {num_samples} real records to: {output_path}")

if __name__ == "__main__":
    # Let's generate a quick batch of 10 samples so the model can train immediately.
    # You can increase this to 5000 later when you leave the server running overnight.
    asyncio.run(generate_real_dataset(num_samples=10))
