import os
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from io import BytesIO

def generate_pdf_report(data: dict) -> BytesIO:
    """
    Generates a PDF report for the given soil analysis data.
    """
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    
    # Title
    p.setFont("Helvetica-Bold", 20)
    p.drawString(50, 750, "AI Soil Intelligence Report")
    
    p.setFont("Helvetica", 12)
    p.drawString(50, 720, "Location Coordinates:")
    
    lat = data.get("location", {}).get("lat", "N/A")
    lon = data.get("location", {}).get("lon", "N/A")
    p.drawString(200, 720, f"{lat}, {lon}")
    
    # Predictions
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, 680, "AI Predictions")
    
    p.setFont("Helvetica", 12)
    preds = data.get("predictions", {})
    y = 650
    for key, val in preds.items():
        formatted_key = key.replace("_", " ").title()
        p.drawString(50, y, f"{formatted_key}:")
        p.drawString(200, y, str(val))
        y -= 20
        
    # Features
    y -= 20
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y, "Soil & Environmental Features")
    y -= 30
    
    p.setFont("Helvetica", 12)
    features = data.get("features", {})
    for key, val in features.items():
        formatted_key = key.replace("_", " ").title()
        p.drawString(50, y, f"{formatted_key}:")
        p.drawString(200, y, str(val))
        y -= 20
        if y < 50:
            p.showPage()
            y = 750
            p.setFont("Helvetica", 12)
            
    p.save()
    buffer.seek(0)
    return buffer
