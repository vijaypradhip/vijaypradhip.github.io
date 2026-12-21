"""Collect the latest AI, cybersecurity and tech headlines into news/news.json.

Standard library only, so it runs anywhere (locally or in GitHub Actions).
Only headlines, a short teaser, source and link are stored; every item links
back to the original publisher.

Usage:  python tools/fetch_news.py
"""
import concurrent.futures as cf
import datetime as dt
import email.utils
import hashlib
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "news", "news.json")
MAX_AGE_HOURS = 96
MAX_ITEMS = 360
PER_FEED = 30
UA = "Mozilla/5.0 (compatible; TechNewsAggregator/1.0; +https://github.com)"

# (source name, category, feed url)
FEEDS = [
    # AI
    ("TechCrunch AI", "ai", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("The Verge AI", "ai", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
    ("MIT Technology Review", "ai", "https://www.technologyreview.com/topic/artificial-intelligence/feed"),
    ("Ars Technica AI", "ai", "https://arstechnica.com/ai/feed/"),
    ("Google AI Blog", "ai", "https://blog.google/technology/ai/rss/"),
    ("OpenAI News", "ai", "https://openai.com/news/rss.xml"),
    ("Hugging Face Blog", "ai", "https://huggingface.co/blog/feed.xml"),
    ("AWS Machine Learning", "ai", "https://aws.amazon.com/blogs/machine-learning/feed/"),
    ("NVIDIA Blog", "ai", "https://blogs.nvidia.com/feed/"),
    # Hacking & cybersecurity
    ("The Hacker News", "security", "https://feeds.feedburner.com/TheHackersNews"),
    ("BleepingComputer", "security", "https://www.bleepingcomputer.com/feed/"),
    ("Krebs on Security", "security", "https://krebsonsecurity.com/feed/"),
    ("Dark Reading", "security", "https://www.darkreading.com/rss.xml"),
    ("SecurityWeek", "security", "https://www.securityweek.com/feed/"),
    ("The Record", "security", "https://therecord.media/feed"),
    ("CISA Advisories", "security", "https://www.cisa.gov/cybersecurity-advisories/all.xml"),
    ("Schneier on Security", "security", "https://www.schneier.com/feed/atom/"),
    # Global tech
    ("Hacker News", "tech", "https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=40"),
    ("Ars Technica", "tech", "https://feeds.arstechnica.com/arstechnica/index"),
    ("Wired", "tech", "https://www.wired.com/feed/rss"),
    ("Rest of World", "tech", "https://restofworld.org/feed/latest"),
    ("The Register", "tech", "https://www.theregister.com/headlines.atom"),
    ("TechCrunch", "tech", "https://techcrunch.com/feed/"),
]

AI_WORDS = re.compile(r"\b(AI|A\.I\.|LLMs?|GPT-?[\d.o]*|GenAI|generative|machine learning|deep learning|neural|"
                      r"OpenAI|Anthropic|Claude|Gemini|Copilot|ChatGPT|Llama|Mistral|DeepSeek|agentic|AI agents?|"
                      r"chatbots?|transformers?|diffusion models?|foundation models?|language models?|"
                      r"artificial intelligence|superintelligence|AGI)\b", re.I)
SEC_STRONG = re.compile(r"\b(hack(ed|ers?)|breach(es|ed)?|ransomware|malware|phishing|exploited|exploits?|"
                        r"zero-day|0-day|CVE-\d{4}-\d+|cyber-?attacks?|cybersecurity|cybercrim\w*|botnets?|spyware|"
                        r"backdoors?|DDoS|infostealers?|threat actors?|APT\d+|data leak|stolen data|"
                        r"post-quantum|cryptograph\w*)\b", re.I)
SEC_WEAK = re.compile(r"\b(hacking|vulnerabilit(y|ies)|flaws?|patch(es|ed)?|leak(s|ed)?|security|encryption|"
                      r"privacy|surveillance|CISA|authentication|passwords?)\b", re.I)

NS = {"atom": "http://www.w3.org/2005/Atom", "content": "http://purl.org/rss/1.0/modules/content/",
      "dc": "http://purl.org/dc/elements/1.1/"}


def clean(text, limit=None):
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"(The post .* appeared first on .*|Continue reading.*|Read more.*)$", "", text).strip()
    if limit and len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0].rstrip(",;:.-") + "…"
    return text


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = email.utils.parsedate_to_datetime(s)
    except (TypeError, ValueError):
        d = None
    if d is None:
        try:
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc)


def fetch(feed):
    name, cat, url = feed
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = r.read()
    items = []
    if "hn.algolia.com" in url:
        for h in json.loads(data).get("hits", []):
            items.append({"title": h.get("title"), "summary": "",
                          "url": h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}",
                          "date": h.get("created_at")})
        root = None
    else:
        root = ET.fromstring(data)
    if root is None:
        pass
    elif root.tag.endswith("rss") or root.find("channel") is not None:
        for it in root.iter("item"):
            link = (it.findtext("link") or "").strip()
            if not link:
                g = it.find("guid")
                link = (g.text or "").strip() if g is not None else ""
            items.append({
                "title": it.findtext("title"),
                "url": link,
                "summary": it.findtext("description") or it.findtext("content:encoded", namespaces=NS),
                "date": it.findtext("pubDate") or it.findtext("dc:date", namespaces=NS),
            })
    else:
        for e in root.iter("{http://www.w3.org/2005/Atom}entry"):
            link = ""
            for l in e.findall("atom:link", NS):
                if l.get("rel", "alternate") == "alternate":
                    link = l.get("href", "")
                    break
            items.append({
                "title": e.findtext("atom:title", namespaces=NS),
                "url": link,
                "summary": e.findtext("atom:summary", namespaces=NS) or e.findtext("atom:content", namespaces=NS),
                "date": e.findtext("atom:published", namespaces=NS) or e.findtext("atom:updated", namespaces=NS),
            })
    out = []
    for it in items[:PER_FEED]:
        title, link = clean(it["title"], 200), (it["url"] or "").strip()
        if not title or not link.startswith(("http://", "https://")):
            continue
        d = parse_date(it["date"])
        if d is None:
            continue
        summary = clean(it["summary"], 220)
        if summary.lower().startswith(("article url:", "comments url:")):
            summary = ""
        text = title + " " + summary
        cats = {cat}
        if AI_WORDS.search(text):
            cats.add("ai")
        if cat == "security" or SEC_STRONG.search(text) or len(SEC_WEAK.findall(text)) >= 2:
            cats.add("security")
        out.append({
            "id": hashlib.sha1(link.encode()).hexdigest()[:12],
            "title": title,
            "url": link,
            "source": name,
            "domain": re.sub(r"^www\.", "", urllib.parse.urlparse(link).netloc),
            "cat": cat,
            "tags": sorted(cats),
            "published": d.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "summary": summary,
        })
    return name, out


def main():
    now = dt.datetime.now(dt.timezone.utc)
    cutoff = now - dt.timedelta(hours=MAX_AGE_HOURS)
    results, ok, failed = [], [], []
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(fetch, f): f for f in FEEDS}
        for fut in cf.as_completed(futs):
            name = futs[fut][0]
            try:
                _, items = fut.result()
                results.extend(items)
                ok.append(f"{name} ({len(items)})")
            except Exception as e:  # noqa: BLE001 - one bad feed must never stop the build
                failed.append(f"{name}: {type(e).__name__}")

    seen, items = set(), []
    for it in sorted(results, key=lambda x: x["published"], reverse=True):
        key = re.sub(r"[^a-z0-9]", "", it["title"].lower())[:70]
        pub = dt.datetime.strptime(it["published"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        if key in seen or it["id"] in seen or pub < cutoff or pub > now + dt.timedelta(hours=1):
            continue
        seen.update((key, it["id"]))
        items.append(it)
    items = items[:MAX_ITEMS]

    if not items and os.path.exists(OUT):
        print("No items fetched; keeping the previous news.json", file=sys.stderr)
        return
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    payload = {
        "updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sources": sorted({i["source"] for i in items}),
        "counts": {c: sum(c in i["tags"] for i in items) for c in ("ai", "security", "tech")},
        "items": items,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(items)} items from {len(ok)} feeds -> {OUT}")
    print("OK:", ", ".join(sorted(ok)))
    if failed:
        print("FAILED:", ", ".join(sorted(failed)))


if __name__ == "__main__":
    main()
