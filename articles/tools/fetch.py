"""Fetch the full article lists from note.com and Substack into raw JSON.

Usage: python3 fetch.py OUTDIR
Writes OUTDIR/note_raw.json and OUTDIR/substack_raw.json (title, url, date,
publish time, excerpt, hashtags, word count). These are inputs to update.py; they are not
served on the site.
"""
import json, sys, time, re, urllib.request, urllib.parse

UA = {"User-Agent": "Mozilla/5.0 (articles-index fetcher)"}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def utc(stamp):
    """Publish time as UTC 'YYYY-MM-DDTHH:MM:SS', for ordering posts made on the same day."""
    from datetime import datetime, timezone
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")

def strip(html):
    t = re.sub(r"<[^>]+>", " ", html or "")
    return re.sub(r"\s+", " ", t).strip()

def fetch_note():
    out, page = [], 1
    while True:
        d = get(f"https://note.com/api/v2/creators/ttmori/contents?kind=note&page={page}")["data"]
        for c in d["contents"]:
            out.append({
                "src": "note", "lang": "ja", "id": c["key"], "title": c["name"],
                "url": c["noteUrl"], "date": c["publishAt"][:10], "ts": utc(c["publishAt"]),
                "excerpt": strip(c.get("body") or c.get("description") or "")[:400],
                "tags": [h["hashtag"]["name"].lstrip("#") for h in (c.get("hashtags") or [])],
                "pinned": bool(c.get("isPinned")),
            })
        if d.get("isLastPage") or not d["contents"]:
            break
        page += 1
        time.sleep(1)
    return out

def fetch_substack():
    out, cursor = [], None
    while True:
        url = "https://ttmori.substack.com/api/v1/archive?sort=new"
        if cursor:
            url += "&cursor=" + urllib.parse.quote(cursor)
        d = get(url)
        for p in d["posts"]:
            if p.get("type") != "newsletter":
                continue
            out.append({
                "src": "substack", "lang": "en", "id": p["slug"], "title": p["title"],
                "url": p["canonical_url"], "date": p["post_date"][:10], "ts": utc(p["post_date"]),
                "excerpt": (p.get("subtitle") or p.get("description") or p.get("truncated_body_text") or "")[:400],
                "tags": [t.get("name") for t in (p.get("postTags") or [])],
                "words": p.get("wordcount"),
            })
        cursor = d.get("nextCursor")
        if not cursor or not d["posts"]:
            break
        time.sleep(1)
    return out

def fetch_top_links():
    """For series listed in overrides.json "_series_top", read the order of note links in the
    Top article, so the series can be shown in the order the Top article gives."""
    import os
    ov = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "overrides.json")))
    out = {}
    for series, key in ov.get("_series_top", {}).items():
        body = get(f"https://note.com/api/v3/notes/{key}")["data"].get("body") or ""
        seen = []
        for k in re.findall(r"note\.com/ttmori/n/(n[0-9a-f]+)", body):
            if k not in seen:
                seen.append(k)
        out[series] = {"top": key, "links": seen}
        time.sleep(1)
    return out

if __name__ == "__main__":
    od = sys.argv[1]
    n = fetch_note(); s = fetch_substack()
    json.dump(n, open(f"{od}/note_raw.json", "w"), ensure_ascii=False, indent=1)
    json.dump(s, open(f"{od}/substack_raw.json", "w"), ensure_ascii=False, indent=1)
    t = fetch_top_links()
    json.dump(t, open(f"{od}/top_links.json", "w"), ensure_ascii=False, indent=1)
    print("note", len(n), "substack", len(s), "series following a Top article", len(t))
