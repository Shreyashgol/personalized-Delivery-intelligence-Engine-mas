from typing import Any
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from backend.core.config import settings
from backend.tools.weather_tools import get_weather_conditions
import json

def get_llm():
    return ChatGroq(
        model="llama3-70b-8192", 
        temperature=0,
        api_key=settings.GROQ_API_KEY
    )

SAFETY_PROMPT = """You are the Traffic & Safety Agent.
Review the orders and apply penalty weights for hazardous routes using weather context and historical driver complaints.
Provide a clear safety hazard score (0.0 to 1.0) and justification for any penalties applied.
"""

def safety_node(state: dict) -> dict[str, Any]:
    print("--- SAFETY AGENT ---")
    orders = state.get("orders", [])
    
    try:
        llm = get_llm()
        messages = [
            SystemMessage(content=SAFETY_PROMPT),
            HumanMessage(content=f"Evaluate safety parameters for these delivery points: {json.dumps(orders)}")
        ]
        
        llm_with_tools = get_llm().bind_tools([get_weather_conditions])
        
        response = llm_with_tools.invoke(messages)
        return {
            "safety_penalties": {
                "hazard_score": 0.1, 
                "warnings": []
            },
            "messages": [response]
        }
    except Exception as e:
        print(f"Safety evaluation failed: {e}")
        return {"safety_penalties": {"hazard_score": 0.5, "error": str(e)}}
