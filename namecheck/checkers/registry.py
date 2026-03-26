import httpx


async def check_crates_io(client: httpx.AsyncClient, name: str) -> dict:
    """Check crates.io availability. 404 = available."""
    try:
        resp = await client.get(
            f"https://crates.io/api/v1/crates/{name}",
            headers={"User-Agent": "namecheck (https://github.com/namecheck)"},
            timeout=10,
        )
        if resp.status_code == 404:
            return {"registry": "crates.io", "available": True, "error": None}
        elif resp.status_code == 200:
            return {"registry": "crates.io", "available": False, "error": None}
        else:
            return {"registry": "crates.io", "available": None, "error": f"http_{resp.status_code}"}
    except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPError) as e:
        return {"registry": "crates.io", "available": None, "error": str(type(e).__name__)}


async def check_npm(client: httpx.AsyncClient, name: str) -> dict:
    """Check npm availability. 404 = available."""
    try:
        resp = await client.get(
            f"https://registry.npmjs.org/{name}",
            timeout=10,
        )
        if resp.status_code == 404:
            return {"registry": "npm", "available": True, "error": None}
        elif resp.status_code == 200:
            return {"registry": "npm", "available": False, "error": None}
        else:
            return {"registry": "npm", "available": None, "error": f"http_{resp.status_code}"}
    except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPError) as e:
        return {"registry": "npm", "available": None, "error": str(type(e).__name__)}


async def check_pypi(client: httpx.AsyncClient, name: str) -> dict:
    """Check PyPI availability. 404 = available."""
    try:
        resp = await client.get(
            f"https://pypi.org/pypi/{name}/json",
            timeout=10,
        )
        if resp.status_code == 404:
            return {"registry": "pypi", "available": True, "error": None}
        elif resp.status_code == 200:
            return {"registry": "pypi", "available": False, "error": None}
        else:
            return {"registry": "pypi", "available": None, "error": f"http_{resp.status_code}"}
    except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPError) as e:
        return {"registry": "pypi", "available": None, "error": str(type(e).__name__)}


async def check_registries(client: httpx.AsyncClient, name: str) -> list[dict]:
    """Check all package registries concurrently."""
    import asyncio
    return await asyncio.gather(
        check_crates_io(client, name),
        check_npm(client, name),
        check_pypi(client, name),
    )
