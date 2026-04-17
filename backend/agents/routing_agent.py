from typing import Any
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from backend.core.config import settings
from backend.tools.map_tools import calculate_distance_matrix
import json

def get_llm():
    if not settings.GROQ_API_KEY:
        raise ValueError("Groq API key not configured")
    return ChatGroq(
        model="llama3-70b-8192", 
        temperature=0,
        api_key=settings.GROQ_API_KEY
    )

ROUTING_PROMPT = """You are the Routing & Geography Agent in a Multi-Agent logistics system.
Your objective is to evaluate the physical feasibility of routes based on coordinate locations.
Analyze the provided unassigned orders and return insights on distances and potential physical constraints.
(Note: Once Phase 4 tools are bound, you will actively query external matrix APIs.)
"""

def routing_node(state: dict) -> dict[str, Any]:
    print("--- ROUTING AGENT ---")
    orders = state.get("orders", [])
    
    if not orders:
        return {"route_matrix": {"status": "no_orders"}}

    try:
        llm = get_llm()
        messages = [
            SystemMessage(content=ROUTING_PROMPT),
            HumanMessage(content=f"Evaluate the physical feasibility for these orders: {json.dumps(orders)}")
        ]
        
        # Bind the tools to the LLM so it can execute them
        llm_with_tools = get_llm().bind_tools([calculate_distance_matrix])
        
        response = llm_with_tools.invoke(messages)
        
        # We mock the route_matrix object until we set up automatic ToolNode execution
        return {
            "route_matrix": {
                "status": "evaluated", 
                "distances": "mocked",
                "durations": "mocked"
            },
            "messages": [response]
        }
    except Exception as e:
        print(f"Routing fallback triggered due to: {e}")
        return {"route_matrix": {"status": "error", "error": str(e)}}
