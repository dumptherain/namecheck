import json
import os
from rich.console import Console
from rich.table import Table
from rich.text import Text


def _avail(available):
    if available is True:
        return Text("✓", style="green")
    elif available is False:
        return Text("✗", style="red")
    return Text("?", style="yellow")


def _seo(overlap):
    if overlap == "low":
        return Text("low", style="green")
    elif overlap == "medium":
        return Text("med", style="yellow")
    elif overlap == "high":
        return Text("high", style="red")
    return Text("?", style="yellow")


def _score(r, tlds):
    """Simple score: count how many checks are available."""
    avail_count = 0
    total = 0
    for tld in tlds:
        d = r["domains"].get(tld, {})
        if d.get("available") is not None:
            total += 1
            if d["available"]:
                avail_count += 1
    for key in ["github"]:
        v = r.get(key, {}).get("available")
        if v is not None:
            total += 1
            if v:
                avail_count += 1
    for reg in ["crates.io", "npm", "pypi"]:
        v = r.get("registries", {}).get(reg, {}).get("available")
        if v is not None:
            total += 1
            if v:
                avail_count += 1
    seo = r.get("seo", {}).get("overlap")
    if seo == "low":
        avail_count += 1
    if seo is not None:
        total += 1
    return avail_count, total


def print_rich_table(results: list[dict], tlds: list[str]):
    """Print one block per name — fits any terminal width."""
    console = Console()
    try:
        term_width = os.get_terminal_size().columns
    except OSError:
        term_width = 80

    # Sort by score (best first)
    scored = [(r, *_score(r, tlds)) for r in results]
    scored.sort(key=lambda x: x[1] / max(x[2], 1), reverse=True)

    console.print()

    for r, avail_count, total in scored:
        name = r["name"]
        pct = int(100 * avail_count / total) if total else 0

        if pct >= 80:
            score_style = "bold green"
        elif pct >= 50:
            score_style = "bold yellow"
        else:
            score_style = "bold red"

        # Name header with score
        console.print(f"  [{score_style}]{name}[/{score_style}]  [dim]({avail_count}/{total} available)[/dim]")

        # Domains: split into available and taken for clarity
        avail_doms = []
        taken_doms = []
        unknown_doms = []
        for tld in tlds:
            d = r["domains"].get(tld, {})
            if d.get("available") is True:
                price = d.get("price")
                avail_doms.append(f"{tld}(${ price})" if price else tld)
            elif d.get("available") is False:
                taken_doms.append(tld)
            else:
                unknown_doms.append(tld)

        if avail_doms:
            console.print(f"    [green]✓ domains:[/green]  {' '.join(avail_doms)}")
        if taken_doms:
            console.print(f"    [red]✗ taken:[/red]    {' '.join(taken_doms)}")
        if unknown_doms:
            console.print(f"    [yellow]? unknown:[/yellow]  {' '.join(unknown_doms)}")

        # Services row
        svc_parts = []
        gh = r.get("github", {}).get("available")
        svc_parts.append(f"[green]✓gh[/green]" if gh is True else
                         f"[red]✗gh[/red]" if gh is False else
                         f"[yellow]?gh[/yellow]")
        for reg_name, label in [("crates.io", "crate"), ("npm", "npm"), ("pypi", "pypi")]:
            v = r.get("registries", {}).get(reg_name, {}).get("available")
            svc_parts.append(f"[green]✓{label}[/green]" if v is True else
                             f"[red]✗{label}[/red]" if v is False else
                             f"[yellow]?{label}[/yellow]")
        seo_val = r.get("seo", {}).get("overlap")
        svc_parts.append(_seo_text(seo_val))
        console.print(f"    services: {'  '.join(svc_parts)}")
        console.print()

    # Pricing footer
    prices = {tld: r.get("domains", {}).get(tld, {}).get("price")
              for r in results[:1] for tld in tlds}
    price_parts = [f"{tld}~${p}" for tld, p in prices.items() if p]
    if price_parts:
        console.print(f"[dim]  Approx prices/yr: {'  '.join(price_parts)}[/dim]")
    console.print("[dim]  ✓ = available  ✗ = taken  ? = check failed  │  SEO = search overlap[/dim]\n")


def _seo_text(overlap):
    if overlap == "low":
        return "[green]✓ seo[/green]"
    elif overlap == "medium":
        return "[yellow]~ seo[/yellow]"
    elif overlap == "high":
        return "[red]✗ seo[/red]"
    return "[yellow]? seo[/yellow]"


def print_json(results: list[dict]):
    print(json.dumps(results, indent=2, default=str))


def print_markdown(results: list[dict], tlds: list[str]):
    def avail(v):
        if v is True:
            return "✓"
        elif v is False:
            return "✗"
        return "?"

    headers = ["Name"] + tlds + ["GH", "crate", "npm", "pypi", "SEO"]
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join(["---"] * len(headers)) + " |")

    for r in results:
        row = [r["name"]]
        for tld in tlds:
            d = r["domains"].get(tld, {})
            row.append(avail(d.get("available")))
        row.append(avail(r.get("github", {}).get("available")))
        for reg in ["crates.io", "npm", "pypi"]:
            row.append(avail(r.get("registries", {}).get(reg, {}).get("available")))
        seo = r.get("seo", {}).get("overlap", "?")
        row.append(seo or "?")
        print("| " + " | ".join(row) + " |")
