from typing import Any
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from backend.core.config import settings
import json

def get_llm():
    return ChatGroq(
        model="llama3-70b-8192", 
        temperature=0.2, # slight temp to allow bundle permutations exploring
        api_key=settings.GROQ_API_KEY
    )

BUNDLING_PROMPT = """You are the Bundling & Economics Agent.
Evaluate time-to-payout ratios and calculate efficiency of combined delivery orders.
You MUST consider the safety_penalties and route_matrix provided by previous agents.
Suggest a bundle_proposal that maximizes earnings per hour while respecting delivery SLAs.
"""

def bundling_node(state: dict) -> dict[str, Any]:
    print("--- BUNDLING AGENT ---")
    
    route_data = state.get("route_matrix", {})
    safety_data = state.get("safety_penalties", {})
    pref_data = state.get("driver_preferences", {})
    
    try:
        llm = get_llm()
        messages = [
            SystemMessage(content=BUNDLING_PROMPT),
            HumanMessage(content=f"Optimize bundles with these constraints:\nRoutes: {json.dumps(route_data)}\nSafety: {json.dumps(safety_data)}\nPreferences: {json.dumps(pref_data)}")
        ]
        
        response = llm.invoke(messages)
        
        # We mock a high-delay bundle to trigger the Orchestrator's HITL condition
        return {
            "bundle_proposal": {
                "status": "proposed",
                "delay_mins": 16, # > 15 triggers human_approval in Orchestrator
                "extra_pay_usd": 6.50
            },
            "messages": [response]
        }
    except Exception as e:
        print(f"Bundling failed: {e}")
        return {"bundle_proposal": {"status": "error", "error": str(e)}}
