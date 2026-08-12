import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

ML_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(ML_DIR, "crop_model.joblib")
DATASET_PATH = os.path.join(ML_DIR, "real_soil_dataset.csv")

def assign_crop_based_on_real_soil(row):
    """
    Agronomic rules to assign a suitable crop to real soil data.
    This creates our labeled dataset from the real SoilGrids API data.
    """
    clay = row.get("clay", 0)
    sand = row.get("sand", 0)
    ph = row.get("phh2o", 7.0)
    soc = row.get("soc", 0)
    
    if clay > 40 and 5.5 <= ph <= 7.0:
        return "Rice"
    elif sand > 50 and 6.0 <= ph <= 7.5:
        return "Cotton"
    elif 6.0 <= ph <= 7.5 and soc > 1.5:
        return "Wheat"
    elif 5.5 <= ph <= 7.0 and clay < 30:
        return "Maize"
    else:
        return "Soybeans"

def load_training_data():
    """
    Loads real data from the SoilGrids CSV. NO RANDOM DATA GENERATION.
    """
    if not os.path.exists(DATASET_PATH):
        raise FileNotFoundError(f"Real dataset not found at {DATASET_PATH}. Please wait for generate_dataset.py to finish.")
        
    df = pd.read_csv(DATASET_PATH)
    
    # If the real dataset doesn't have crop labels yet, assign them based on real soil properties
    if "target_crop" not in df.columns:
        df["target_crop"] = df.apply(assign_crop_based_on_real_soil, axis=1)
        # Save it back so we have a permanent labeled dataset
        df.to_csv(DATASET_PATH, index=False)
        
    return df

def train_models():
    """
    Trains a Random Forest model on the REAL dataset and saves it.
    """
    print("Loading real dataset for training...")
    df = load_training_data()
    
    # The API fetches many columns, we only train on the real soil features available
    input_cols = ["clay", "sand", "silt", "phh2o", "soc", "nitrogen"]
    
    # Ensure columns exist, fill any NaNs with 0
    for col in input_cols:
        if col not in df.columns:
            df[col] = 0.0
    df = df.fillna(0)
            
    X = df[input_cols]
    y = df["target_crop"]
    
    print(f"Training model on {len(df)} real data points...")
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X, y)
    
    joblib.dump(model, MODEL_PATH)
    print(f"Model trained successfully and saved to {MODEL_PATH}")

def predict(features: dict) -> dict:
    """
    Runs inference using the trained model on real data.
    """
    if not os.path.exists(MODEL_PATH):
        train_models()
        
    model = joblib.load(MODEL_PATH)
    
    # Must match the training columns exactly
    input_cols = ["clay", "sand", "silt", "phh2o", "soc", "nitrogen"]
    
    row = []
    for col in input_cols:
        val = features.get(col, 0)
        if val is None or val == 0:
            if col == "phh2o": val = 7.0
            elif col == "clay": val = 30.0
            elif col == "sand": val = 40.0
            else: val = 1.0
        row.append(val)
        
    df_pred = pd.DataFrame([row], columns=input_cols)
    
    prediction = model.predict(df_pred)[0]
    probabilities = model.predict_proba(df_pred)[0]
    confidence = max(probabilities)
    
    return {
        "recommended_crop": prediction,
        "confidence_score": round(float(confidence), 2)
    }

if __name__ == "__main__":
    train_models()
