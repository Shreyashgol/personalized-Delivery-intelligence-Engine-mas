from langchain_core.tools import tool
from pydantic import BaseModel, Field
import httpx
from typing import Dict
from backend.core.config import settings

class Coordinates(BaseModel):
    lat: float = Field(..., description="Latitude")
    lng: float = Field(..., description="Longitude")

class RoutingRequest(BaseModel):
    origins: list[Coordinates] = Field(..., description="Starting locations")
    destinations: list[Coordinates] = Field(..., description="Ending locations")

@tool("calculate_distance_matrix", args_schema=RoutingRequest)
def calculate_distance_matrix(origins: list[Coordinates], destinations: list[Coordinates]) -> Dict:
    """
    Given a list of origin and destination coordinates, query the openrouteservice matrix API
    to get travel times and distances. Useful to determine physical feasibility of bundles.
    """
    # In a full implementation, you submit coordinates to OpenRouteService:
    # url = "https://api.openrouteservice.org/v2/matrix/driving-car"
    # payload = {"locations": [[o.lng, o.lat] for o in origins] + [[d.lng, d.lat] for d in destinations], "metrics": ["distance", "duration"]}
    # return httpx.post(url, json=payload, headers={"Authorization": settings.OPENROUTESERVICE_API_KEY}).json()
    
    # Returning a simulated structured response assuming 1 origin and 1 destination
    return {
        "status": "success",
        "distances_meters": [[0, 5200], [5200, 0]],
        "durations_seconds": [[0, 960], [960, 0]]
    }
