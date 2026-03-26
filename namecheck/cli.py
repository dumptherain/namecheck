import argparse
import asyncio
import sys

import httpx
from rich.console import Console

from namecheck.config import DEFAULT_TLDS, TLD_PRICING
from namecheck.checkers.domain import check_domains
from namecheck.checkers.github import check_github
from namecheck.checkers.registry import check_registries
from namecheck.checkers.seo import check_seo
from namecheck.checkers.pricing import fetch_prices
from namecheck.generator import gather_project_context, generate_names_claude, generate_similar_names
from namecheck.report import print_rich_table, print_json, print_markdown


console = Console()


async def check_name(client: httpx.AsyncClient, name: str, tlds: list[str], prices: dict) -> dict:
    """Run all checks for a single name concurrently."""
    domain_task = check_domains(client, name, tlds, prices)
    github_task = check_github(client, name)
    registry_task = check_registries(client, name)
    seo_task = check_seo(client, name)

    domains, github, registries, seo = await asyncio.gather(
        domain_task, github_task, registry_task, seo_task
    )

    domain_map = {}
    for d in domains:
        domain_map[d["tld"]] = d

    reg_map = {}
    for r in registries:
        reg_map[r["registry"]] = r

    return {
        "name": name,
        "domains": domain_map,
        "github": github,
        "registries": reg_map,
        "seo": seo,
    }


async def run_checks(names: list[str], tlds: list[str], live_prices: bool) -> list[dict]:
    """Run all checks for all names."""
    async with httpx.AsyncClient(http2=True) as client:
        # Fetch live pricing if requested
        if live_prices:
            console.print("[dim]Fetching live TLD prices...[/dim]")
            prices = await fetch_prices(client, tlds)
        else:
            prices = {tld: TLD_PRICING.get(tld) for tld in tlds}

        sem = asyncio.Semaphore(5)

        async def throttled_check(name):
            async with sem:
                return await check_name(client, name, tlds, prices)

        tasks = [throttled_check(n) for n in names]
        return await asyncio.gather(*tasks)


def get_names(args) -> list[str]:
    """Resolve names from the various input modes."""
    if args.names:
        return [n.strip().lower() for n in args.names.split(",") if n.strip()]

    if args.stdin:
        return [line.strip().lower() for line in sys.stdin if line.strip()]

    if args.like:
        likes = [n.strip() for n in args.like.split(",") if n.strip()]
        console.print(f"[dim]Generating names similar to: {', '.join(likes)}...[/dim]")
        return generate_similar_names(likes)

    if args.source:
        context = gather_project_context(args.source)
        console.print(f"[dim]Generating names from: {args.source}...[/dim]")
        return generate_names_claude(context)

    return []


def main():
    parser = argparse.ArgumentParser(
        prog="namecheck",
        description="Check project name availability across domains, GitHub, registries, and SEO.",
    )
    parser.add_argument(
        "source",
        nargs="?",
        help="Project directory or description file (auto-detected)",
    )
    parser.add_argument(
        "--names",
        help="Comma-separated list of names to check (skips generation)",
    )
    parser.add_argument(
        "--like",
        help="Generate names similar to these comma-separated examples",
    )
    parser.add_argument(
        "--stdin",
        action="store_true",
        help="Read names from stdin (one per line)",
    )
    parser.add_argument(
        "--tlds",
        help=f"Comma-separated TLDs to check (default: {','.join(DEFAULT_TLDS)})",
    )
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    parser.add_argument("--markdown", action="store_true", help="Output as markdown table")
    parser.add_argument("--live-prices", action="store_true", help="Fetch live prices from tld-list.com (slower)")
    parser.add_argument("--verbose", action="store_true", help="Show detailed check info")

    args = parser.parse_args()

    tlds = DEFAULT_TLDS
    if args.tlds:
        tlds = [t.strip() if t.strip().startswith(".") else f".{t.strip()}" for t in args.tlds.split(",")]

    names = get_names(args)
    if not names:
        if not args.source and not args.names and not args.like and not args.stdin:
            parser.print_help()
            sys.exit(1)
        console.print("[red]No names to check.[/red]")
        sys.exit(1)

    console.print(f"[dim]Checking {len(names)} name(s) across {len(tlds)} TLDs...[/dim]")

    results = asyncio.run(run_checks(names, tlds, args.live_prices))

    if args.json:
        print_json(results)
    elif args.markdown:
        print_markdown(results, tlds)
    else:
        print_rich_table(results, tlds)


if __name__ == "__main__":
    main()
