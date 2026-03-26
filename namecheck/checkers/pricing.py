import asyncio
import re
import httpx
from bs4 import BeautifulSoup
from namecheck.config import TLD_PRICING


async def fetch_tld_price(client: httpx.AsyncClient, tld: str) -> tuple[float | None, float | None]:
    """Fetch cheapest registration and renewal price for a TLD from tld-list.com.
    Returns (cheapest_reg, cheapest_renew)."""
    tld_name = tld.lstrip(".")
    url = f"https://tld-list.com/tld/{tld_name}"
    try:
        resp = await client.get(
            url,
            headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"},
            timeout=10,
            follow_redirects=True,
        )
        if resp.status_code != 200:
            return None, None

        soup = BeautifulSoup(resp.text, "lxml")

        best_reg = None
        best_renew = None

        for tr in soup.select("tr"):
            tds = tr.select("td")
            if len(tds) < 3:
                continue
            # Column 1 = registration price, Column 2 = renewal price
            reg_text = tds[1].get_text(strip=True)
            renew_text = tds[2].get_text(strip=True)

            reg_match = re.search(r"\$(\d+\.?\d*)", reg_text)
            renew_match = re.search(r"\$(\d+\.?\d*)", renew_text)

            if reg_match:
                val = float(reg_match.group(1))
                if best_reg is None or val < best_reg:
                    best_reg = val
            if renew_match:
                val = float(renew_match.group(1))
                if best_renew is None or val < best_renew:
                    best_renew = val

        return best_reg, best_renew
    except Exception:
        return None, None


async def fetch_prices(client: httpx.AsyncClient, tlds: list[str]) -> dict[str, float]:
    """Fetch live prices for multiple TLDs. Returns {tld: price} using renewal price."""
    sem = asyncio.Semaphore(3)

    async def throttled(tld):
        async with sem:
            reg, renew = await fetch_tld_price(client, tld)
            await asyncio.sleep(0.5)
            # Prefer renewal price (ongoing cost), fall back to registration
            price = renew or reg
            return tld, price

    tasks = [throttled(tld) for tld in tlds]
    results = await asyncio.gather(*tasks)

    prices = {}
    for tld, price in results:
        if price is not None:
            prices[tld] = round(price, 2)
        elif tld in TLD_PRICING:
            prices[tld] = TLD_PRICING[tld]
    return prices
