from langchain_core.tools import tool
from pydantic import BaseModel, Field
import httpx
from typing import Dict

class LocationParam(BaseModel):
    lat: float = Field(..., description="Latitude for weather lookup")
    lng: float = Field(..., description="Longitude for weather lookup")

@tool("get_weather_conditions", args_schema=LocationParam)
def get_weather_conditions(lat: float, lng: float) -> Dict:
    """
    Fetch current weather anomalies (rain, snow, visibility) for a given point.
    Crucial for applying safety penalties to physical routes.
    """
    # Full implementation: calls OpenMeteo (no API key needed for basic usage)
    # url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lng}&current_weather=true"
    # return httpx.get(url).json()
    
    # Mock return
    return {
        "status": "success",
        "current_weather": {
            "temperature": 15.0,
            "windspeed": 12.5,
            "weathercode": 61, # Represents Rain
            "hazard_level": "moderate"
        }
    }
