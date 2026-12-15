#!/usr/bin/env python3
"""Refresh the all-public-repositories section in the profile README."""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

OWNER = "hazembabiker-2004"
PROFILE_REPO = OWNER
ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
START = "<!-- PROJECTS:START -->"
END = "<!-- PROJECTS:END -->"


def get_repositories() -> list[dict]:
    url = f"https://api.github.com/users/{OWNER}/repos?type=owner&per_page=100&sort=updated"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme-project-refresh"}
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        repos = json.load(response)
    return [r for r in repos if not r.get("private") and r.get("owner", {}).get("login", "").lower() == OWNER and r.get("name", "").lower() != PROFILE_REPO.lower()]


def escape_markdown(text: str) -> str:
    text = " ".join((text or "").split())
    return text.replace("[", "\\[").replace("]", "\\]").replace("|", "\\|")


def render(repos: list[dict]) -> str:
    if not repos:
        return "_No public projects found yet. | لا توجد مشاريع عامة ظاهرة حاليًا._"
    rows = []
    for repo in repos:
        name = escape_markdown(repo.get("name", "Repository"))
        url = repo.get("html_url", "#")
        description = escape_markdown(repo.get("description") or "Public repository; description not added yet.")
        language = escape_markdown(repo.get("language") or "")
        suffix = f" · `{language}`" if language else ""
        fork = " · Fork" if repo.get("fork") else ""
        rows.append(f"- **[{name}]({url})** — {description}{suffix}{fork}")
    rows.append(f"\n[Browse all repositories on GitHub](https://github.com/{OWNER}?tab=repositories)")
    return "\n".join(rows)


def main() -> None:
    text = README.read_text(encoding="utf-8")
    if text.count(START) != 1 or text.count(END) != 1:
        raise RuntimeError("README must contain exactly one project section marker pair")
    projects = render(get_repositories())
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    updated = pattern.sub(f"{START}\n{projects}\n{END}", text)
    if updated != text:
        README.write_text(updated, encoding="utf-8")
        print("Updated public projects section.")
    else:
        print("Public projects section is already current.")


if __name__ == "__main__":
    main()
