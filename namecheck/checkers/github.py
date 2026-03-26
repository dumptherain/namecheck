import httpx
import os


async def check_github(client: httpx.AsyncClient, name: str) -> dict:
    """Check if a GitHub user/org with this name exists. 404 = available."""
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        resp = await client.get(
            f"https://api.github.com/users/{name}",
            headers=headers,
            timeout=10,
        )
        if resp.status_code == 404:
            return {"available": True, "error": None}
        elif resp.status_code == 200:
            return {"available": False, "error": None}
        elif resp.status_code == 403:
            return {"available": None, "error": "rate_limited"}
        else:
            return {"available": None, "error": f"http_{resp.status_code}"}
    except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPError) as e:
        return {"available": None, "error": str(type(e).__name__)}
