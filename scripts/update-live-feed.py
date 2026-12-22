#!/usr/bin/env python3
"""Sync the Live Shipping Feed section in README.md from savvy.jeezlabs.io sitemap and GitHub public repos."""

from __future__ import annotations

import html
import json
import os
from pathlib import Path
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

START_MARKER = "<!-- LIVE-FEED:START -->"
END_MARKER = "<!-- LIVE-FEED:END -->"
SITEMAP_URL = "https://savvy.jeezlabs.io/sitemap.xml"
OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "jh1nresh")


def fetch_text(url: str, headers: dict[str, str] | None = None, timeout: int = 12) -> str:
    req_headers = {"User-Agent": "jh1nresh-profile-sync/1.0"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def clean_title_from_slug(url: str) -> str:
    slug = url.rstrip("/").split("/")[-1]
    return slug.replace("-", " ").title()


def fetch_page_title(url: str) -> str:
    try:
        body = fetch_text(url, timeout=8)
        m = re.search(r"<title[^>]*>(.*?)</title>", body, re.IGNORECASE | re.DOTALL)
        if m:
            title = html.unescape(re.sub(r"\s+", " ", m.group(1))).strip()
            # Trim trailing site suffix if redundant
            title = re.sub(r"\s*[|｜–—-]\s*Savvy.*$", "", title).strip()
            if title:
                return title
    except Exception:
        pass
    return clean_title_from_slug(url)


def fetch_savvy_guides(limit: int = 3) -> list[tuple[str, str]]:
    xml_text = fetch_text(SITEMAP_URL, timeout=12)
    root = ET.fromstring(xml_text)
    urls: list[str] = []
    for loc in root.iter():
        if loc.tag.endswith("loc") and loc.text:
            u = loc.text.strip()
            if "/zh-tw/guides/" in u and not u.endswith("/guides"):
                urls.append(u)
    selected = urls[:limit]
    return [(fetch_page_title(u), u) for u in selected]


def fetch_recent_public_repos(limit: int = 4) -> list[tuple[str, str, str]]:
    headers: dict[str, str] = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    raw = fetch_text(
        f"https://api.github.com/users/{OWNER}/repos?type=owner&sort=pushed&per_page=20",
        headers=headers,
        timeout=12,
    )
    items = json.loads(raw)
    out: list[tuple[str, str, str]] = []
    for repo in items:
        name = repo.get("name", "")
        if repo.get("private") or repo.get("fork") or name in {OWNER, ".github"}:
            continue
        pushed = (repo.get("pushed_at") or "")[:10]
        url = repo.get("html_url") or f"https://github.com/{OWNER}/{name}"
        out.append((name, url, pushed))
        if len(out) >= limit:
            break
    return out


def build_feed_markdown(
    guides: list[tuple[str, str]],
    repos: list[tuple[str, str, str]],
) -> str:
    lines: list[str] = []
    if guides:
        lines.append("**Latest Savvy Guides (`savvy.jeezlabs.io`)**")
        for title, url in guides:
            safe_title = title.replace("[", "\\[").replace("]", "\\]")
            lines.append(f"- [{safe_title}]({url})")
    if repos:
        if lines:
            lines.append("")
        repo_links = " · ".join(
            f"[`{name}`]({url}) ({pushed})" if pushed else f"[`{name}`]({url})"
            for name, url, pushed in repos
        )
        lines.append(f"**Recent Public Repos:** {repo_links}")
    return "\n".join(lines)


def main() -> int:
    root_dir = Path(__file__).resolve().parent.parent
    readme_path = root_dir / "README.md"
    content = readme_path.read_text(encoding="utf-8")

    if START_MARKER not in content or END_MARKER not in content:
        print("LIVE-FEED markers missing from README.md", file=sys.stderr)
        return 1

    try:
        guides = fetch_savvy_guides(3)
        repos = fetch_recent_public_repos(4)
    except Exception as exc:
        print(f"Skipping live feed refresh due to network error: {exc}", file=sys.stderr)
        return 0

    if not guides and not repos:
        print("No feed items returned; leaving README unchanged.")
        return 0

    block = f"{START_MARKER}\n{build_feed_markdown(guides, repos)}\n{END_MARKER}"
    updated = re.sub(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        block,
        content,
        count=1,
        flags=re.DOTALL,
    )
    if updated != content:
        readme_path.write_text(updated, encoding="utf-8")
        print(f"Updated README live feed ({len(guides)} guides, {len(repos)} repos)")
    else:
        print("README live feed already up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
