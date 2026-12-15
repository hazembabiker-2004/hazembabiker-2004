#!/usr/bin/env python3
"""Refresh the public repositories area as a compact, polished project-card grid."""
from __future__ import annotations

import html
import json
import os
import re
import urllib.request
from pathlib import Path
from urllib.parse import quote

OWNER = "hazembabiker-2004"
PROFILE_REPO = OWNER
ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
START = "<!-- PROJECTS:START -->"
END = "<!-- PROJECTS:END -->"
LANGUAGE_BADGES = {
    "JavaScript": ("javascript", "F7DF1E"),
    "TypeScript": ("typescript", "3178C6"),
    "Python": ("python", "3776AB"),
    "Dart": ("dart", "0175C2"),
    "C++": ("cplusplus", "00599C"),
    "HTML": ("html5", "E34F26"),
    "CSS": ("css3", "1572B6"),
    "PHP": ("php", "777BB4"),
    "Java": ("openjdk", "437291"),
    "C#": ("sharp", "512BD4"),
    "Go": ("go", "00ADD8"),
    "Rust": ("rust", "DEA584"),
    "Shell": ("gnubash", "4EAA25"),
}


def get_repositories() -> list[dict]:
    url = f"https://api.github.com/users/{OWNER}/repos?type=owner&per_page=100&sort=updated"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme-project-refresh"}
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        repos = json.load(response)
    return [
        repo for repo in repos
        if not repo.get("private")
        and repo.get("owner", {}).get("login", "").lower() == OWNER
        and repo.get("name", "").lower() != PROFILE_REPO.lower()
    ]


def image_badge(src: str, alt: str, height: int = 20) -> str:
    return f'<img src="{html.escape(src, quote=True)}" alt="{html.escape(alt, quote=True)}" height="{height}" />'


def repository_card(repo: dict) -> str:
    name = html.escape(str(repo.get("name") or "Repository"), quote=True)
    url = html.escape(str(repo.get("html_url") or "#"), quote=True)
    slug = quote(str(repo.get("name") or "repository"), safe="-_.")
    description = html.escape(" ".join(str(repo.get("description") or "Public repository; description not added yet.").split()))
    language = str(repo.get("language") or "")
    badges = []
    if language:
        icon, color = LANGUAGE_BADGES.get(language, ("", "334155"))
        badge_url = f"https://img.shields.io/badge/{quote(language, safe='')}-{color}?style=flat-square"
        if icon:
            badge_url += f"&logo={quote(icon, safe='')}&logoColor=white"
        badges.append(image_badge(badge_url, language))
    owner_slug = quote(OWNER, safe="-_.")
    badges.append(image_badge(
        f"https://img.shields.io/github/stars/{owner_slug}/{slug}?style=flat-square&label=stars&logo=github&labelColor=182230&color=2d4052",
        f"GitHub stars for {name}",
    ))
    if repo.get("fork"):
        badges.append(image_badge("https://img.shields.io/badge/FORK-334155?style=flat-square", "Fork"))
    badge_row = " ".join(badges)
    return (
        f'<td width="50%" valign="top">'
        f'<strong><a href="{url}">↗ {name}</a></strong>'
        f'<p>{description}</p>'
        f'<p>{badge_row}</p>'
        f'</td>'
    )


def render(repos: list[dict]) -> str:
    if not repos:
        return "_No public projects found yet. | لا توجد مشاريع عامة ظاهرة حاليًا._"
    rows = []
    for start in range(0, len(repos), 2):
        left = repository_card(repos[start])
        right = repository_card(repos[start + 1]) if start + 1 < len(repos) else '<td width="50%"></td>'
        rows.append(f"<tr>\n{left}\n{right}\n</tr>")
    table = "<table>\n" + "\n".join(rows) + "\n</table>"
    browse = f'<p align="center"><a href="https://github.com/{OWNER}?tab=repositories"><strong>Browse all repositories on GitHub →</strong></a></p>'
    return table + "\n\n" + browse


def main() -> None:
    text = README.read_text(encoding="utf-8")
    if text.count(START) != 1 or text.count(END) != 1:
        raise RuntimeError("README must contain exactly one project section marker pair")
    projects = render(get_repositories())
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    updated = pattern.sub(f"{START}\n{projects}\n{END}", text)
    if updated != text:
        README.write_text(updated, encoding="utf-8")
        print("Updated public project cards.")
    else:
        print("Public project cards are already current.")


if __name__ == "__main__":
    main()
