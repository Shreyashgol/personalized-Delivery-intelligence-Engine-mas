from typing import Any
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from backend.core.config import settings
import json

def get_llm():
    return ChatGroq(
        model="llama3-8b-8192", # Use Flash/smaller equivalent for speed on simple context parsing
        temperature=0.1,
        api_key=settings.GROQ_API_KEY
    )

PREF_PROMPT = """You are the Driver Preference Agent.
Act as a proxy for the human driver. Evaluate their profile and contextual memory.
Extract and identify key constraints (e.g., "avoid stairs", "end shift near zip code X").
Returns the structured preferences to be respected by the Bundling Agent.
"""

def preference_node(state: dict) -> dict[str, Any]:
    print("--- PREFERENCE AGENT ---")
    driver_profile = state.get("driver_profile", {})
    
    try:
        llm = get_llm()
        messages = [
            SystemMessage(content=PREF_PROMPT),
            HumanMessage(content=f"Extract route constraints for this profile: {json.dumps(driver_profile)}")
        ]
        
        response = llm.invoke(messages)
        
        # Mocking structured output until vector db retrieval is wired in Phase 4/5
        return {
            "driver_preferences": {
                "avoidants": ["stairs", "unlit alleys"],
                "preferred_end_location": None
            }, 
            "messages": [response]
        }
    except Exception as e:
        print(f"Preference extraction failed: {e}")
        return {"driver_preferences": {"error": str(e)}}
