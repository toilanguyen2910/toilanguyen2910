"""Auto-update assets/neofetch-dark.svg with live GitHub stats (stdlib only)."""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import urllib.request
from pathlib import Path

USERNAME = "toilanguyen2910"
FLAGSHIP_REPO = "GVAKey"
SVG_PATH = Path(__file__).resolve().parent.parent / "assets" / "neofetch-mono.svg"
GVAKEY_CARD_PATH = Path(__file__).resolve().parent.parent / "assets" / "gvakey-card.svg"


def gh_get(url: str) -> dict | list:
    headers = {"User-Agent": f"{USERNAME}-profile-updater"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def format_uptime(created_at_iso: str) -> str:
    created = dt.datetime.fromisoformat(created_at_iso.replace("Z", "+00:00")).date()
    today = dt.datetime.now(dt.timezone.utc).date()
    years = today.year - created.year
    months = today.month - created.month
    days = today.day - created.day
    if days < 0:
        prev_month_end = today.replace(day=1) - dt.timedelta(days=1)
        days += prev_month_end.day
        months -= 1
    if months < 0:
        months += 12
        years -= 1
    return f"{years} year{'s' if years != 1 else ''}, {months} month{'s' if months != 1 else ''}, {days} day{'s' if days != 1 else ''}"


def replace_tspan(svg: str, element_id: str, value: str) -> str:
    pattern = rf'(<tspan[^>]*id="{re.escape(element_id)}"[^>]*>).*?(</tspan>)'
    return re.sub(pattern, rf"\g<1>{value}\g<2>", svg, count=1)


def main() -> None:
    user = gh_get(f"https://api.github.com/users/{USERNAME}")
    repos = gh_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100")

    total_repos = int(user["public_repos"])
    own_repos = sum(1 for r in repos if not r.get("fork"))
    stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
    followers = int(user["followers"])
    uptime = format_uptime(user["created_at"])

    release_tag = "latest"
    try:
        rel = gh_get(f"https://api.github.com/repos/{USERNAME}/{FLAGSHIP_REPO}/releases/latest")
        release_tag = str(rel.get("tag_name", "latest"))
    except Exception:
        pass

    svg = SVG_PATH.read_text(encoding="utf-8")
    svg = replace_tspan(svg, "uptime", uptime)
    svg = replace_tspan(svg, "repos", str(total_repos))
    svg = replace_tspan(svg, "own_repos", str(own_repos))
    svg = replace_tspan(svg, "stars", str(stars))
    svg = replace_tspan(svg, "followers", str(followers))
    svg = re.sub(r"GVAKey\s+v[\d.]+", f"GVAKey {release_tag}", svg, count=1)

    SVG_PATH.write_text(svg, encoding="utf-8")
    print(f"Updated {SVG_PATH.name}: repos={total_repos} ({own_repos} own), stars={stars}, followers={followers}, {FLAGSHIP_REPO}={release_tag}")


if __name__ == "__main__":
    main()
