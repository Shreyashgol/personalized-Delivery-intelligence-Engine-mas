import operator
from typing import Annotated, Any, Dict, List, TypedDict
from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage, SystemMessage

from backend.agents.routing_agent import routing_node
from backend.agents.safety_agent import safety_node
from backend.agents.bundling_agent import bundling_node
from backend.agents.preference_agent import preference_node

# --- 1. State Definition ---
class DeliveryBatchState(TypedDict):
    """
    Central shared state object. Reducers (like operator.add) allow agents 
    to append to lists without overwriting previous data.
    """
    # LangGraph conventional message history
    messages: Annotated[list[BaseMessage], operator.add]
    
    # Core Data
    orders: list[dict]
    driver_profile: dict
    
    # specialized agent outputs
    route_matrix: dict
    safety_penalties: dict
    bundle_proposal: dict
    driver_preferences: dict
    
    # Flow controls & Metrics
    iteration_count: int
    final_decision: dict
    cost_tracking: Dict[str, int]
    audit_log: list[dict]

# --- 2. Orchestrator Logic ---
MAX_ITERATIONS = 5

def orchestrator_node(state: DeliveryBatchState) -> dict[str, Any]:
    """
    The main coordinator node. Increments iterations, logs audits, and evaluates intent.
    If the iteration count breaches the limit, it enforces NFR-04 fallback.
    """
    current_iteration = state.get("iteration_count", 0) + 1
    
    # Audit trail execution record
    audit_entry = {
        "agent": "Orchestrator",
        "action": "evaluating_state",
        "iteration": current_iteration
    }
    
    # NFR-04 Fallback logic
    if current_iteration > MAX_ITERATIONS:
        fallback_decision = {
            "status": "fallback_applied",
            "reason": "Max iterations exceeded. Argumentation loop cut.",
            "route": "euclidean_shortest_path_default",
            "bundled": False
        }
        return {
            "iteration_count": current_iteration,
            "final_decision": fallback_decision,
            "audit_log": state.get("audit_log", []) + [audit_entry]
        }
        
    return {
        "iteration_count": current_iteration,
        "audit_log": state.get("audit_log", []) + [audit_entry]
    }

def human_approval_node(state: DeliveryBatchState) -> dict[str, Any]:
    """Node where execution suspends for HITL override."""
    return {}

# --- 3. Conditional Edge Logic ---
def route_intent(state: DeliveryBatchState) -> str:
    """
    Intent routing based on current state attributes. 
    Decides which agent should process the data next.
    """
    # If fallback is triggered, exit graph
    decision = state.get("final_decision", {})
    if decision and decision.get("status") == "fallback_applied":
        return END

    # Standard progression
    if not state.get("route_matrix"):
        return "routing"
    elif not state.get("safety_penalties"):
        return "safety"
    elif not state.get("driver_preferences"):
        return "preference"
    elif not state.get("bundle_proposal"):
        return "bundling"
    
    # Check if bundle introduces >15 minute delay. If so, Human Approval is required
    bundle = state.get("bundle_proposal", {})
    if bundle and bundle.get("delay_mins", 0) > 15:
        # Check if already approved (in a real system, we look for a specific state flag)
        if not decision.get("human_override_applied"):
            return "human_approval"
            
    # If all agents have run successfully, return END
    return END

# --- 4. Build and Compile Graph ---
workflow = StateGraph(DeliveryBatchState)

# Add nodes
workflow.add_node("orchestrator", orchestrator_node)
workflow.add_node("routing", routing_node)
workflow.add_node("safety", safety_node)
workflow.add_node("preference", preference_node)
workflow.add_node("bundling", bundling_node)
workflow.add_node("human_approval", human_approval_node)

# Add edges (How nodes connect)
workflow.set_entry_point("orchestrator")

# Instead of direct edges, Orchestrator dictates routing mathematically
workflow.add_conditional_edges(
    "orchestrator",
    route_intent,
    {
        "routing": "routing",
        "safety": "safety",
        "preference": "preference",
        "bundling": "bundling",
        "human_approval": "human_approval",
        END: END
    }
)

# After any specialized worker acts, return to Orchestrator for synthesis
workflow.add_edge("routing", "orchestrator")
workflow.add_edge("safety", "orchestrator")
workflow.add_edge("preference", "orchestrator")
workflow.add_edge("bundling", "orchestrator")
workflow.add_edge("human_approval", "orchestrator")

# For HITL (Interrupts) - requires memory checkpointer in real execution
# app = workflow.compile(checkpointer="...") 
app = workflow.compile()
