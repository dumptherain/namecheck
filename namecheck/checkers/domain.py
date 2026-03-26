import asyncio
import httpx
from namecheck.config import RDAP_SERVERS


async def check_rdap(client: httpx.AsyncClient, name: str, tld: str, price: float | None) -> dict:
    """Check domain availability via RDAP. Returns {tld, available, price, error}."""
    domain = f"{name}{tld}"
    base_url = RDAP_SERVERS.get(tld)
    if not base_url:
        return {"tld": tld, "available": None, "price": price, "error": "no_rdap"}

    url = f"{base_url}/domain/{domain}"
    try:
        resp = await client.get(url, follow_redirects=True, timeout=10)
        if resp.status_code == 404:
            return {"tld": tld, "available": True, "price": price, "error": None}
        elif resp.status_code == 200:
            return {"tld": tld, "available": False, "price": price, "error": None}
        else:
            return {"tld": tld, "available": None, "price": price, "error": f"http_{resp.status_code}"}
    except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPError) as e:
        return {"tld": tld, "available": None, "price": price, "error": str(type(e).__name__)}


async def check_whois(name: str, tld: str, price: float | None) -> dict:
    """Check domain availability via python-whois. Fallback for TLDs without RDAP."""
    domain = f"{name}{tld}"
    try:
        import whois
        import logging
        logging.getLogger("whois").setLevel(logging.CRITICAL)
        loop = asyncio.get_event_loop()
        w = await loop.run_in_executor(None, whois.whois, domain)
        if w.domain_name is None:
            return {"tld": tld, "available": True, "price": price, "error": None}
        else:
            return {"tld": tld, "available": False, "price": price, "error": None}
    except Exception as e:
        error_msg = str(e).lower()
        if "no match" in error_msg or "not found" in error_msg or "no entries" in error_msg:
            return {"tld": tld, "available": True, "price": price, "error": None}
        return {"tld": tld, "available": None, "price": price, "error": str(type(e).__name__)}


async def check_domain(client: httpx.AsyncClient, name: str, tld: str, price: float | None) -> dict:
    """Check a single domain, using RDAP if available, WHOIS as fallback."""
    if RDAP_SERVERS.get(tld) is not None:
        result = await check_rdap(client, name, tld, price)
        if result["error"] is None:
            return result
    return await check_whois(name, tld, price)


async def check_domains(client: httpx.AsyncClient, name: str, tlds: list[str], prices: dict) -> list[dict]:
    """Check domain availability across multiple TLDs concurrently."""
    tasks = [check_domain(client, name, tld, prices.get(tld)) for tld in tlds]
    return await asyncio.gather(*tasks)
