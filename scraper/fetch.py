"""Fetch kredit.ae credit card detail pages listed in the sitemap.

Each detail page has a markdown version at <url>.md. Saves it to
raw/<slug>.md. Respects robots.txt and waits between requests.
"""
import pathlib
import re
import sys
import time
import urllib.robotparser

import httpx

BASE = "https://kredit.ae"
UA = "Mozilla/5.0 (X11; Linux x86_64) personal-card-tracker/0.1"
DELAY = 2.0
OUT = pathlib.Path(__file__).resolve().parent.parent / "raw"


def card_urls(client):
    xml = client.get(f"{BASE}/sitemap.xml").text
    locs = re.findall(r"<loc>([^<]+)</loc>", xml)
    urls = sorted({u.strip() for u in locs if re.search(r"/credit-cards/[^/]+/details/?$", u)})
    return urls


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    OUT.mkdir(exist_ok=True)
    rp = urllib.robotparser.RobotFileParser()
    with httpx.Client(headers={"User-Agent": UA}, timeout=30, follow_redirects=True) as client:
        rp.parse(client.get(f"{BASE}/robots.txt").text.splitlines())
        urls = card_urls(client)
        print(f"{len(urls)} card detail URLs in sitemap")
        if limit:
            urls = urls[:limit]
        failed = []
        for i, url in enumerate(urls, 1):
            if not rp.can_fetch(UA, url):
                print(f"skip (robots): {url}")
                continue
            slug = url.rstrip("/").split("/")[-2]
            url = url.rstrip("/") + ".md"
            try:
                r = client.get(url)
                r.raise_for_status()
            except httpx.HTTPError as e:
                print(f"fail {url}: {e}")
                failed.append(url)
                continue
            (OUT / f"{slug}.md").write_bytes(r.content)
            print(f"[{i}/{len(urls)}] {slug} {len(r.content)} bytes")
            time.sleep(DELAY)
        if failed:
            print(f"{len(failed)} failed")


if __name__ == "__main__":
    main()
