# Personalized Delivery Intelligence Engine — Implementation Plan

## Goal

Build a production-grade Multi-Agent System for last-mile delivery optimization. The system uses a **Hierarchical Manager-Worker** LangGraph architecture where an Orchestrator delegates to four specialized worker agents (Routing, Safety, Bundling, Driver Preference), all sharing a centralized `DeliveryBatchState`. The backend is FastAPI, the frontend is Next.js, and the data layer is Supabase (PostgreSQL + pgvector).

> [!IMPORTANT]
> This plan is structured into **9 sequential phases**. I will implement one phase at a time and **ask for your approval** before moving to the next. This gives you full control over the direction.

---

## Proposed Changes

### Phase 1: Project Scaffolding & Core Config

Sets up the monorepo skeleton, Python dependencies, environment config, and the Supabase database schema. Everything else builds on top of this.

#### [NEW] [requirements.txt](file:///Users/shreyashgolhani/Desktop/sp_mas/requirements.txt)
Pinned dependencies:
```
langgraph==0.4.1
langchain-google-genai==2.1.2
langchain-core==0.3.51
fastapi==0.115.12
uvicorn==0.34.2
pydantic==2.11.1
supabase==2.13.0
redis==5.3.0
python-dotenv==1.1.0
httpx==0.28.1
```

#### [NEW] [.env.example](file:///Users/shreyashgolhani/Desktop/sp_mas/.env.example)
Template for secrets: `GOOGLE_API_KEY`, `SUPABASE_URL`, `SUPABASE_KEY`, `REDIS_URL`, `LANGSMITH_API_KEY`.

#### [NEW] [backend/core/config.py](file:///Users/shreyashgolhani/Desktop/sp_mas/backend/core/config.py)
Pydantic `BaseSettings` class that loads `.env` and exposes typed config to all modules.

#### [NEW] [infra/supabase_schema.sql](file:///Users/shreyashgolhani/Desktop/sp_mas/infra/supabase_schema.sql)
Full SQL migration:
- `orders`, `drivers`, `routes` tables with `tenant_id` column + RLS policies.
- `memories` schema with restricted `memories_role` for scoped AI access.
- `driver_notes` table with `embedding vector(768)` column for pgvector similarity search.
- `match_driver_notes` RPC function for cosine similarity queries.

#### [NEW] Directory skeleton
```
sp_mas/
├── backend/
│   ├── __init__.py
│   ├── main.py
│   ├── core/
│   │   ├── __init__.py
│   │   └── config.py
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── orchestrator.py
│   │   ├── routing_agent.py
│   │   ├── safety_agent.py
│   │   ├── bundling_agent.py
│   │   └── preference_agent.py
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── map_tools.py
│   │   ├── weather_tools.py
│   │   └── cache.py
│   ├── memory/
│   │   ├── __init__.py
│   │   └── vector_store.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── api_models.py
│   └── middleware/
│       ├── __init__.py
│       ├── audit.py
│       └── cost_tracker.py
├── frontend/           # Phase 7
├── infra/
│   ├── supabase_schema.sql
│   ├── Dockerfile
│   └── docker-compose.yml
├── tests/
│   ├── __init__.py
│   ├── test_orchestrator.py
│   └── test_agents.py
├── requirements.txt
├── .env.example
└── README.md
```

---

### Phase 2: LangGraph State & Orchestrator Agent

The core of the system. Maps directly to **your LangGraph State Management diagram** (the second image).

#### [NEW] [backend/agents/orchestrator.py](file:///Users/shreyashgolhani/Desktop/sp_mas/backend/agents/orchestrator.py)

**My Thinking:** The Orchestrator is the Manager in the Hierarchical pattern. It must:
1. Define `DeliveryBatchState` as a `TypedDict` with reducer annotations (matching your diagram's blue state block: order details, safety constraints, financial tallies, message history).
2. Implement a `route_by_domain` conditional edge function (matching the diamond decision node in your first diagram).
3. Enforce **NFR-04** (infinite loop termination) via a hardcoded `MAX_ITERATIONS = 5` counter in state.
4. Implement **FR-04** fallback: if iterations exhaust, return a deterministic Euclidean shortest-path result.
5. Compile the full `StateGraph` with all edges.

Key state fields:
```python
class DeliveryBatchState(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]
    orders: list[dict]
    driver_profile: dict
    route_matrix: dict            # Routing Agent output
    safety_penalties: dict        # Safety Agent output
    bundle_proposal: dict         # Bundling Agent output
    driver_preferences: dict      # Preference Agent output
    iteration_count: int          # NFR-04 loop guard
    final_decision: str
    cost_tracking: dict           # NFR-05 token costs
    audit_log: list[dict]         # NFR-03 decision trail
```

---

### Phase 3: Worker Agents

Each worker reads state, performs its task, and returns updates merged by reducer logic (matching the green "Reducer Logic" block in your second diagram).

#### [NEW] [backend/agents/routing_agent.py](file:///Users/shreyashgolhani/Desktop/sp_mas/backend/agents/routing_agent.py)
- Binds `calculate_distance_matrix` tool to Gemini 1.5 Pro.
- Calls OpenRouteService API (free, no Google Maps billing required for MVP).
- Returns `route_matrix` with distance/duration pairs.
- **Fallback**: If API times out, computes Haversine distances locally.

#### [NEW] [backend/agents/safety_agent.py](file:///Users/shreyashgolhani/Desktop/sp_mas/backend/agents/safety_agent.py)
- Queries weather API (OpenMeteo — free, no key required) for precipitation/visibility.
- Performs pgvector semantic search on `driver_notes` for historical safety complaints on the route.
- Returns `safety_penalties` dict with per-segment penalty weights.

#### [NEW] [backend/agents/bundling_agent.py](file:///Users/shreyashgolhani/Desktop/sp_mas/backend/agents/bundling_agent.py)
- Evaluates time-to-payout ratios for all permutations of the current order set.
- Uses Gemini to reason about which subset maximizes `earnings_per_hour` while respecting SLA windows.
- Returns `bundle_proposal` with included order IDs, projected extra pay, and delay minutes.

#### [NEW] [backend/agents/preference_agent.py](file:///Users/shreyashgolhani/Desktop/sp_mas/backend/agents/preference_agent.py)
- Fetches long-term driver preferences from pgvector (semantic retrieval).
- Acts as the driver's proxy — advocates for constraints like "avoid stairs" or "end shift near home".
- Returns `driver_preferences` adjustments to the proposed route.

---

### Phase 4: Tools & Caching Layer

Implements **FR-02** (API integrations) and the **Semantic Caching** risk mitigation.

#### [NEW] [backend/tools/map_tools.py](file:///Users/shreyashgolhani/Desktop/sp_mas/backend/tools/map_tools.py)
- `@tool` decorated Pydantic function for `calculate_distance_matrix`.
- Under the hood, calls OpenRouteService `/v2/matrix` endpoint via `httpx`.

#### [NEW] [backend/tools/weather_tools.py](file:///Users/shreyashgolhani/Desktop/sp_mas/backend/tools/weather_tools.py)
- `@tool` decorated function for `get_weather_conditions`.
- Calls OpenMeteo forecast API for a given lat/lng.

#### [NEW] [backend/tools/cache.py](file:///Users/shreyashgolhani/Desktop/sp_mas/backend/tools/cache.py)
- Redis-based semantic cache. Embeds the query, checks cosine similarity against cached embeddings. If similarity > 0.95, returns cached result. Cuts redundant LLM calls for repeated routes.

---

### Phase 5: Memory Layer (Supabase pgvector)

Implements the **Vector Embeddings** and **Scoped AI Memory** from Section 5.3 of the spec.

#### [NEW] [backend/memory/vector_store.py](file:///Users/shreyashgolhani/Desktop/sp_mas/backend/memory/vector_store.py)
- `store_driver_note(driver_id, text)` — embeds with `models/embedding-001`, inserts into `driver_notes`.
- `search_similar_notes(query, threshold=0.8, limit=5)` — calls `match_driver_notes` RPC.
- `get_shift_context(driver_id, shift_id)` — retrieves episodic memory for active shift.

---

### Phase 6: FastAPI Backend

#### [NEW] [backend/main.py](file:///Users/shreyashgolhani/Desktop/sp_mas/backend/main.py)
- FastAPI app with CORS, WebSocket endpoint for real-time agent status.
- `POST /api/v1/optimize-bundle` — triggers the LangGraph pipeline.
- `POST /api/v1/driver-feedback` — ingests driver notes into pgvector.
- `GET /api/v1/health` — health check.

#### [NEW] [backend/schemas/api_models.py](file:///Users/shreyashgolhani/Desktop/sp_mas/backend/schemas/api_models.py)
- Pydantic request/response models for all endpoints.

#### [NEW] [backend/middleware/cost_tracker.py](file:///Users/shreyashgolhani/Desktop/sp_mas/backend/middleware/cost_tracker.py)
- **NFR-05**: Intercepts LangGraph callbacks to sum prompt + completion tokens per execution. Logs to `cost_tracking` state field.

#### [NEW] [backend/middleware/audit.py](file:///Users/shreyashgolhani/Desktop/sp_mas/backend/middleware/audit.py)
- **NFR-03**: Logs agent name, timestamp, LLM version, reasoning, and trigger source to `audit_log`.

---

### Phase 7: Next.js Frontend (Agentic UI)

> [!NOTE]
> This phase will be scoped and detailed when we reach it. The core focus is the **Real-Time Run Visibility** and **HITL approval flow** from Section 5.4.

---

### Phase 8: Infra & Deployment

#### [NEW] [infra/Dockerfile](file:///Users/shreyashgolhani/Desktop/sp_mas/infra/Dockerfile)
- Multi-stage Python 3.12 slim image for FastAPI + LangGraph.

#### [NEW] [infra/docker-compose.yml](file:///Users/shreyashgolhani/Desktop/sp_mas/infra/docker-compose.yml)
- Services: `backend`, `redis`, `postgres` (with pgvector extension).

---

### Phase 9: Verification

> [!IMPORTANT]
> Since this is a greenfield project with no existing tests, all tests will be newly written.

---

## Verification Plan

### Automated Tests

#### Unit Tests — `tests/test_agents.py`
- Test each agent node function in isolation by passing a mock `DeliveryBatchState` and asserting the correct state keys are returned.
- Test the `should_continue` conditional edge returns the correct next node for each scenario (normal, high_delay, max_iterations_exceeded).
- **Run command:** `cd /Users/shreyashgolhani/Desktop/sp_mas && python -m pytest tests/ -v`

#### Integration Test — `tests/test_orchestrator.py`
- Compile the full LangGraph and invoke it with a sample payload.
- Assert the graph terminates (NFR-04), the `final_decision` field is populated, and `audit_log` contains entries from all 4 worker agents.
- **Run command:** `cd /Users/shreyashgolhani/Desktop/sp_mas && python -m pytest tests/test_orchestrator.py -v`

#### API Test
- Start the FastAPI server and hit `/api/v1/optimize-bundle` with `httpx`.
- Assert 200 response with valid JSON containing `proposed_bundle`.
- **Run command:** `cd /Users/shreyashgolhani/Desktop/sp_mas && python -m pytest tests/test_api.py -v`

### Manual Verification
- **Latency Check (NFR-01):** After starting the server with `uvicorn backend.main:app`, manually `curl` the optimize endpoint and observe response time is under 1 second for the mock/cached flow.
- **Cost Tracking (NFR-05):** Inspect the response JSON for `cost_tracking` field showing token counts.
