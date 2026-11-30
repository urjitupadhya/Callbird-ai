import os
import httpx
from typing import List, Dict

KEENABLE_API_KEY = os.getenv("KEENABLE_API_KEY", "")

async def search(query: str, num_results: int = 5) -> List[Dict]:
    """
    Search the web using Keenable API.
    
    Args:
        query: Search query string
        num_results: Number of results to return (default: 5)
        
    Returns:
        List of search results with title, url, and snippet
    """
    if not KEENABLE_API_KEY:
        # Mock results for development
        return [{
            "title": f"Result {i+1} for: {query}",
            "url": f"https://example.com/result{i+1}",
            "snippet": f"This is mock result {i+1}"
        } for i in range(num_results)]
    
    async with httpx.AsyncClient() as client:
        response = await client.get(
            "https://api.keenable.com/search",
            params={"q": query, "num": num_results},
            headers={"Authorization": f"Bearer {KEENABLE_API_KEY}"}
        )
        return response.json().get("results", [])

async def search_web_node(state):
    """
    Graph node for web search integration.
    
    Args:
        state: Agent state dict containing search_query or last_user_message
        
    Returns:
        Dict with search_results and context
    """
    query = state.get("search_query") or state.get("last_user_message")
    results = await search(query)
    return {
        "search_results": results,
        "context": f"Found {len(results)} results for: {query}"
    }
