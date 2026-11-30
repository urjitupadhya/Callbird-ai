"""
Test script for Keenable search integration.
Runs in mock mode without requiring API key.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from integrations.keenable import search, search_web_node


async def test_basic_search():
    """Test basic search functionality."""
    print("Testing basic search...")
    results = await search("voice agent technology", num_results=3)
    
    assert len(results) == 3, f"Expected 3 results, got {len(results)}"
    assert all("title" in r for r in results), "Missing title in results"
    assert all("url" in r for r in results), "Missing url in results"
    assert all("snippet" in r for r in results), "Missing snippet in results"
    
    print("✓ Basic search works")
    for i, result in enumerate(results, 1):
        print(f"  {i}. {result['title']}")
        print(f"     {result['url']}")
        print(f"     {result['snippet']}")
    print()


async def test_search_web_node():
    """Test graph node integration."""
    print("Testing search_web_node...")
    
    # Test with search_query
    state = {"search_query": "AI agents"}
    result = await search_web_node(state)
    
    assert "search_results" in result, "Missing search_results in result"
    assert "context" in result, "Missing context in result"
    assert len(result["search_results"]) > 0, "No search results returned"
    
    print("✓ search_web_node works")
    print(f"  Context: {result['context']}")
    print(f"  Results: {len(result['search_results'])} items")
    print()
    
    # Test with last_user_message fallback
    state = {"last_user_message": "hackathon projects"}
    result = await search_web_node(state)
    assert len(result["search_results"]) > 0, "Fallback didn't work"
    print("✓ Fallback to last_user_message works")
    print()


async def test_different_num_results():
    """Test requesting different numbers of results."""
    print("Testing different result counts...")
    
    for count in [1, 5, 10]:
        results = await search("test query", num_results=count)
        assert len(results) == count, f"Expected {count} results, got {len(results)}"
        print(f"✓ Requesting {count} results works")
    print()


async def main():
    """Run all tests."""
    print("=" * 60)
    print("KEENABLE SEARCH INTEGRATION TEST")
    print("Running in MOCK MODE (no API key required)")
    print("=" * 60)
    print()
    
    try:
        await test_basic_search()
        await test_search_web_node()
        await test_different_num_results()
        
        print("=" * 60)
        print("✅ ALL TESTS PASSED")
        print("=" * 60)
        print()
        print("Mock mode works! To use real API:")
        print("1. Get API key from https://keenable.com")
        print("2. Add to .env: KEENABLE_API_KEY=your_key_here")
        print("3. Restart the application")
        
    except AssertionError as e:
        print(f"❌ TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
