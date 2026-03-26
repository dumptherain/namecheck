import asyncio
import httpx


async def check_seo(client: httpx.AsyncClient, name: str) -> dict:
    """Check SEO overlap by searching DuckDuckGo instant answer API and web.
    Returns {overlap: low/medium/high, top_results: [...], error}."""
    try:
        # DuckDuckGo instant answer API (always works, no blocking)
        resp = await client.get(
            "https://api.duckduckgo.com/",
            params={"q": f"{name} software", "format": "json", "no_html": "1", "skip_disambig": "1"},
            headers={"User-Agent": "namecheck/0.1"},
            timeout=10,
            follow_redirects=True,
        )
        if resp.status_code != 200:
            return {"overlap": None, "top_results": [], "error": f"http_{resp.status_code}"}

        data = resp.json()

        results = []
        # Check if there's an abstract (Wikipedia/known entity)
        if data.get("Abstract"):
            results.append(data["Abstract"][:100])
        # Check related topics
        for topic in data.get("RelatedTopics", [])[:3]:
            if isinstance(topic, dict) and topic.get("Text"):
                results.append(topic["Text"][:100])

        # Also check the DuckDuckGo suggestions API
        try:
            sugg_resp = await client.get(
                "https://duckduckgo.com/ac/",
                params={"q": name, "type": "list"},
                headers={"User-Agent": "namecheck/0.1"},
                timeout=5,
            )
            if sugg_resp.status_code == 200:
                suggestions = sugg_resp.json()
                if isinstance(suggestions, list) and len(suggestions) > 1:
                    # suggestions[1] contains the suggestion strings
                    for s in (suggestions[1] if len(suggestions) > 1 else [])[:5]:
                        if "software" in s.lower() or "app" in s.lower():
                            results.append(s)
        except Exception:
            pass

        # Heuristic scoring
        name_lower = name.lower()
        has_abstract = bool(data.get("Abstract"))
        has_definition = bool(data.get("Definition"))
        infobox = data.get("Infobox", {})
        has_infobox = bool(isinstance(infobox, dict) and infobox.get("content"))
        related_count = len(data.get("RelatedTopics", []))

        # If DDG has a full abstract about this name, it's a known entity
        if has_abstract and name_lower in data.get("Abstract", "").lower():
            overlap = "high"
        elif has_abstract or has_infobox:
            overlap = "medium"
        elif related_count > 5:
            overlap = "medium"
        else:
            overlap = "low"

        return {"overlap": overlap, "top_results": results[:3], "error": None}
    except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPError) as e:
        return {"overlap": None, "top_results": [], "error": str(type(e).__name__)}
