import json
import hashlib
from redis import Redis
from backend.core.config import settings

def get_redis_client():
    return Redis.from_url(settings.REDIS_URL, decode_responses=True)

def _generate_key(prompt_str: str) -> str:
    """Hash the prompt or state deterministically."""
    return "query_cache:" + hashlib.md5(prompt_str.encode('utf-8')).hexdigest()

def get_cached_response(prompt_str: str):
    """
    NFR-05 Risk Mitigation: Semantic/Exact Caching.
    Checks if a nearly identical bundle or geographic query was recently evaluated.
    """
    try:
        r = get_redis_client()
        cached = r.get(_generate_key(prompt_str))
        if cached:
            return json.loads(cached)
        return None
    except Exception as e:
        print(f"Redis cache Error (Ignoring cache checks): {e}")
        return None

def set_cached_response(prompt_str: str, response_data: dict, ttl_seconds: int = 3600):
    """Store the complex evaluation for repeated requests (e.g., driver refreshes)."""
    try:
        r = get_redis_client()
        r.setex(_generate_key(prompt_str), ttl_seconds, json.dumps(response_data))
    except Exception as e:
        print(f"Redis cache Error (Ignoring cache set): {e}")
