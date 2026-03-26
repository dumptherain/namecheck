import json
import os
import subprocess
from pathlib import Path

from namecheck.config import PROJECT_FILES, MAX_CONTEXT_CHARS


def gather_project_context(path: str) -> str:
    """Read project files from a directory to build context for name generation."""
    p = Path(path)
    if p.is_file():
        text = p.read_text(errors="replace")[:MAX_CONTEXT_CHARS]
        return f"# {p.name}\n{text}"

    if not p.is_dir():
        raise FileNotFoundError(f"Not a file or directory: {path}")

    parts = []
    total = 0
    for fname in PROJECT_FILES:
        fpath = p / fname
        if fpath.exists():
            content = fpath.read_text(errors="replace")
            remaining = MAX_CONTEXT_CHARS - total
            if remaining <= 0:
                break
            chunk = content[:remaining]
            parts.append(f"# {fname}\n{chunk}")
            total += len(chunk)
    if not parts:
        raise FileNotFoundError(f"No project files found in {path}. Looked for: {', '.join(PROJECT_FILES)}")
    return "\n\n".join(parts)


def generate_names_claude(context: str, count: int = 15) -> list[str]:
    """Generate name candidates using the claude CLI."""
    prompt = f"""You are a naming consultant. Based on the project description below, generate {count} short, \
memorable name candidates suitable for a domain name, GitHub repo, and software brand.

Rules:
- Each name must be a single word or two words joined (no hyphens, no spaces)
- Under 12 characters preferred
- Pronounceable and easy to spell
- Should evoke the project's purpose or feel without being too generic
- Avoid names that are already well-known software brands

Return ONLY a JSON array of strings, no explanation. Example: ["name1", "name2", "name3"]

Project description:
{context}"""

    try:
        result = subprocess.run(
            ["claude", "--print", "-p", prompt],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode != 0:
            raise RuntimeError(f"claude CLI failed: {result.stderr.strip()}")

        output = result.stdout.strip()
        # Find JSON array in the output
        start = output.index("[")
        end = output.rindex("]") + 1
        names = json.loads(output[start:end])
        return [n.lower().strip() for n in names if isinstance(n, str)]
    except FileNotFoundError:
        raise RuntimeError("claude CLI not found. Install it or use --names to provide names manually.")
    except (json.JSONDecodeError, ValueError) as e:
        raise RuntimeError(f"Failed to parse claude output: {e}\nRaw output: {result.stdout[:500]}")


def generate_similar_names(like: list[str], count: int = 15) -> list[str]:
    """Generate names similar in style/feel to the given examples."""
    examples = ", ".join(like)
    prompt = f"""Generate {count} software project name candidates similar in style and feel to: {examples}

Rules:
- Each name must be a single word or two words joined (no hyphens, no spaces)
- Under 12 characters preferred
- Pronounceable and easy to spell
- Similar vibe/style to the examples but distinct names

Return ONLY a JSON array of strings, no explanation. Example: ["name1", "name2", "name3"]"""

    try:
        result = subprocess.run(
            ["claude", "--print", "-p", prompt],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode != 0:
            raise RuntimeError(f"claude CLI failed: {result.stderr.strip()}")

        output = result.stdout.strip()
        start = output.index("[")
        end = output.rindex("]") + 1
        names = json.loads(output[start:end])
        return [n.lower().strip() for n in names if isinstance(n, str)]
    except FileNotFoundError:
        raise RuntimeError("claude CLI not found. Install it or use --names to provide names manually.")
    except (json.JSONDecodeError, ValueError) as e:
        raise RuntimeError(f"Failed to parse claude output: {e}\nRaw output: {result.stdout[:500]}")
