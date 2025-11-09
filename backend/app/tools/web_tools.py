"""
Lightweight web search and browsing tools.

This module intentionally avoids depending on LangChain to keep the
test and runtime environment simple. It exposes `web_search` and
`browse_webpage` as objects with an `.invoke()` method so they behave
similarly to LangChain tools used elsewhere in the project.
"""
import os
import re
from typing import List, Dict, Any
import requests
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS


def _web_search_impl(query: str, num_results: int = 5) -> List[Dict[str, str]]:
    """
    Search the web for information.
    
    Note: Free automated search is increasingly restricted. This implementation
    tries DuckDuckGo first, then falls back to SearXNG public instances,
    and finally provides manual search links.
    
    Args:
        query: Search query
        num_results: Number of results to return (default: 5)
    
    Returns:
        List of search results with title, url, and snippet.
    """
    # Try duckduckgo-search library first
    try:
        with DDGS() as ddgs:
            results = []
            for result in ddgs.text(query, max_results=num_results):
                results.append({
                    'title': result.get('title', ''),
                    'url': result.get('href', result.get('link', '')),
                    'snippet': result.get('body', result.get('snippet', ''))
                })
            
            if results:
                return results
    except Exception:
        pass  # Fall through to SearXNG
    
    # Try SearXNG public instance as fallback
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        # Use a public SearXNG instance
        searxng_instances = [
            'https://searx.be',
            'https://search.sapti.me',
            'https://searx.work'
        ]
        
        for instance in searxng_instances:
            try:
                response = requests.get(
                    f'{instance}/search',
                    params={
                        'q': query,
                        'format': 'json',
                        'categories': 'general'
                    },
                    headers=headers,
                    timeout=10
                )
                
                if response.status_code == 200:
                    data = response.json()
                    results = []
                    
                    for item in data.get('results', [])[:num_results]:
                        results.append({
                            'title': item.get('title', ''),
                            'url': item.get('url', ''),
                            'snippet': item.get('content', '')
                        })
                    
                    if results:
                        return results
            except Exception:
                continue  # Try next instance
    
    except Exception:
        pass
    
    # Final fallback: return search links for manual use
    return [{
        'title': f'Search: {query}',
        'url': f'https://www.google.com/search?q={requests.utils.quote(query)}',
        'snippet': 'Automated search is rate-limited. Use this link to search manually, or configure a paid search API.'
    }]


def _browse_webpage_impl(url: str) -> Dict[str, str]:
    """
    Fetch and extract main content from a webpage.
    
    Args:
        url: URL of the webpage to browse
    
    Returns:
        Dictionary with url, title, and content.
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract title
        title = soup.title.string.strip() if soup.title else 'No title found'
        
        # Remove script, style, and other non-content elements
        for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside', 'iframe']):
            element.decompose()
        
        # Try to find main content area
        main_content = None
        
        # Common content containers
        content_selectors = [
            ('article', {}),
            ('main', {}),
            ('div', {'class': re.compile(r'content|article|post|entry', re.I)}),
            ('div', {'id': re.compile(r'content|article|post|entry', re.I)}),
        ]
        
        for tag, attrs in content_selectors:
            main_content = soup.find(tag, attrs)
            if main_content:
                break
        
        # Fallback to body if no main content found
        if not main_content:
            main_content = soup.body if soup.body else soup
        
        # Extract text content
        text_content = main_content.get_text(separator='\n', strip=True)
        
        # Clean up whitespace
        lines = [line.strip() for line in text_content.split('\n')]
        lines = [line for line in lines if line]  # Remove empty lines
        content = '\n'.join(lines)
        
        # Truncate if too long (keep first 5000 chars)
        if len(content) > 5000:
            content = content[:5000] + '\n\n[Content truncated...]'
        
        return {
            'url': url,
            'title': title,
            'content': content
        }
        
    except requests.Timeout:
        return {
            'url': url,
            'title': 'Error',
            'content': 'Request timed out while fetching the webpage.'
        }
    except requests.RequestException as e:
        return {
            'url': url,
            'title': 'Error',
            'content': f'Failed to fetch webpage: {str(e)}'
        }
    except Exception as e:
        return {
            'url': url,
            'title': 'Error',
            'content': f'Error parsing webpage: {str(e)}'
        }


# Lightweight tool wrapper so callers can use `.invoke({...})` like
# they would with LangChain's tool objects in tests and other code.
class LocalTool:
    def __init__(self, func):
        self._func = func
        self.name = getattr(func, '__name__', 'tool')

    def invoke(self, args=None):
        """Invoke the underlying function.

        Accepts either a dict of keyword args (common in our tests) or
        positional args.
        """
        if args is None:
            return self._func()
        if isinstance(args, dict):
            return self._func(**args)
        if isinstance(args, (list, tuple)):
            return self._func(*args)
        # Single scalar argument -> pass as first positional
        return self._func(args)


# Expose tool-like objects expected by tests / higher-level code
web_search = LocalTool(_web_search_impl)
browse_webpage = LocalTool(_browse_webpage_impl)

