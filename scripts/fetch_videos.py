#!/usr/bin/env python3
"""Refresh data/videos.json from the YouTube channel. Standard library only.

With the environment variable YT_API_KEY set, it reads every upload through the
YouTube Data API v3 (uploads playlist UU..., Shorts playlist UUSH...).
Without a key it reads the public RSS feed (newest 15 uploads only) and merges
them into the existing file. Old entries are never dropped in RSS mode.

Series and language come from title keywords. data/overrides.json always wins:
    {"VIDEO_ID": {"series": "breast", "lang": "es", "type": "short", "order": 3}}

The file is written only when something changed, so the scheduled job does not
make empty commits.

Usage (from the repo folder):
    python3 scripts/fetch_videos.py                     # API if YT_API_KEY, else RSS
    python3 scripts/fetch_videos.py --feed-file x.xml   # offline test with a saved feed
    python3 scripts/fetch_videos.py --dry-run           # show changes, write nothing
    python3 scripts/fetch_videos.py --seed-catalog rows.json   # rebuild from a catalog export
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIDEOS_PATH = ROOT / "data" / "videos.json"
OVERRIDES_PATH = ROOT / "data" / "overrides.json"

CHANNEL_ID = "UC-0ubGb9KNY-KcndQBPIQ3Q"
SUFFIX = CHANNEL_ID[2:]
UPLOADS_PLAYLIST = "UU" + SUFFIX
SHORTS_PLAYLIST = "UUSH" + SUFFIX
RSS_URL = "https://www.youtube.com/feeds/videos.xml?channel_id=" + CHANNEL_ID
API = "https://www.googleapis.com/youtube/v3/"
UA = "Mozilla/5.0 (compatible; site-video-sync/1.0)"
NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}

# First match wins. "channel" is last so "Introduction to lung cancer" stays lung.
SERIES_RULES = [
    ("myeloma", r"myeloma|mieloma|plasma"),
    ("breast", r"breast|\bmamas?\b|\bsenos?\b|mamograf|mammogra|tamox|letrozol|anastrozol|exemestan|aromata[sz]|"
               r"antihormon|hot flash|bochorno|sofoco"),
    ("lung", r"\blungs?\b|pulm[oó]n"),
    ("cervical", r"cervical|cervix|cuello uterino|\bvph\b|\bhpv\b|papanicolaou|\bpap\b"),
    ("blood", r"blood donation|donate blood|donar sangre|donaci[oó]n de sangre|\bdonors?\b|\bdonantes?\b"),
    # Anemia series (11 episodes). The "N/11" fallback catches English titles that leave out the word.
    ("anemia", r"an[eé]mia|hemoglobin|ferritin|\biron\b|hierro|\bb12\b|[aá]cido f[oó]lico|\bfolate\b|\b\d{1,2}\s*/\s*11\b"),
    ("channel", r"\bintro\b|introduction|introducci[oó]n"),
]

ES_WORDS = set("""el la los las del de que qué como cómo cuando cuándo con para por su sus una un uno y es
se lo le sobre mi usted cáncer cancer seno senos mama mieloma pulmón pulmon etapa tratamiento vida después
antes según debe saber hacer tiene tener puede señales síntomas qué parte nunca fumó culpa pastillas terapia
dirigidas quimioterapia recién diagnosticado diagnosticada cirugía radiación mejor opción médula células
hematólogo responde años mujeres buena noticia detectar tiempo entender salir adelante durante efectos
secundarios diaria prevenir dejar fumar hierro hemoglobina baja bajo médula ósea sangre cansado cansada""".split())
EN_WORDS = set("""the and of to a an is are your you what how when why with for in on it it's its after
before do does did i my me cancer breast lung should know every family finding early just diagnosed tests
that guide treatment surgery radiation better choice can be removed year screening explained start self
exam step making sense hormone therapy targeted pills type getting through side effects daily life
never smoked not fault warning signs ignore often found late women will get good news insurance means
called need right away cause answers rule diagnosed iron low blood tired""".split())
ACCENTS = re.compile(r"[ñáéíóúü¿¡]", re.I)
WORD = re.compile(r"[a-záéíóúüñ']+", re.I)


# ---------------------------------------------------------------- classify
def guess_series(title):
    for key, pattern in SERIES_RULES:
        if re.search(pattern, title, re.I):
            return key
    return "other"


def guess_lang(title):
    words = [w.lower() for w in WORD.findall(title)]
    es = sum(1 for w in words if w in ES_WORDS) + 2 * len(ACCENTS.findall(title))
    en = sum(1 for w in words if w in EN_WORDS)
    # Words in both lists ("cancer") cancel out; ties go to English.
    return "es" if es > en else "en"


ORDER_PATTERNS = [
    r"\b(\d{1,2})\s*/\s*\d{1,2}\b",            # 3/10
    r"\bEp(?:isodio|isode)?\.?\s*(\d{1,2})\b",  # Ep. 3, Episode 3
    r"\bPart[e]?\s*(\d{1,2})\s*(?:of|de)\b",    # Part 1 of 3, Parte 1 de 3
]


def parse_order(title):
    for pat in ORDER_PATTERNS:
        m = re.search(pat, title, re.I)
        if m:
            return int(m.group(1))
    return None


def video_url(vid, vtype):
    if vtype == "short":
        return "https://www.youtube.com/shorts/" + vid
    return "https://www.youtube.com/watch?v=" + vid


def make_item(vid, title, vtype, lang, series, published, order):
    return {
        "id": vid,
        "title": title,
        "type": vtype,
        "lang": lang,
        "series": series,
        "url": video_url(vid, vtype),
        "thumbnail": "https://i.ytimg.com/vi/%s/hqdefault.jpg" % vid,
        "published": published,
        "order": order,
    }


# ---------------------------------------------------------------- io
def load_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def http_get(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# ---------------------------------------------------------------- sources
def from_rss(xml_bytes):
    """Return list of dicts: id, title, published, short (True/False/None)."""
    root = ET.fromstring(xml_bytes)
    out = []
    for e in root.findall("atom:entry", NS):
        vid = e.findtext("yt:videoId", default="", namespaces=NS).strip()
        if not vid:
            continue
        link = e.find("atom:link[@rel='alternate']", NS)
        href = link.get("href", "") if link is not None else ""
        out.append({
            "id": vid,
            "title": (e.findtext("atom:title", default="", namespaces=NS) or "").strip(),
            "published": (e.findtext("atom:published", default="", namespaces=NS) or "").strip() or None,
            "short": True if "/shorts/" in href else None,
        })
    return out


def api_playlist(key, playlist_id):
    items, token = [], None
    while True:
        q = {"part": "snippet,contentDetails,status", "playlistId": playlist_id,
             "maxResults": "50", "key": key}
        if token:
            q["pageToken"] = token
        data = json.loads(http_get(API + "playlistItems?" + urllib.parse.urlencode(q)))
        items.extend(data.get("items", []))
        token = data.get("nextPageToken")
        if not token:
            return items


def from_api(key):
    uploads = api_playlist(key, UPLOADS_PLAYLIST)
    try:
        shorts = {i["contentDetails"]["videoId"] for i in api_playlist(key, SHORTS_PLAYLIST)}
        shorts_known = True
    except urllib.error.HTTPError as e:
        print("warning: Shorts playlist not readable (%s); keeping known types" % e.code, file=sys.stderr)
        shorts, shorts_known = set(), False
    out = []
    for it in uploads:
        if it.get("status", {}).get("privacyStatus", "public") != "public":
            continue
        vid = it["contentDetails"]["videoId"]
        out.append({
            "id": vid,
            "title": it["snippet"]["title"].strip(),
            "published": it["contentDetails"].get("videoPublishedAt") or it["snippet"].get("publishedAt"),
            "short": (vid in shorts) if shorts_known else None,
        })
    return out


# ---------------------------------------------------------------- merge
def merge(existing, fetched, overrides, prune=False):
    by_id = {v["id"]: dict(v) for v in existing}
    notes = []
    new_ids = []
    for f in fetched:
        old = by_id.get(f["id"])
        if old is None:
            vtype = "short" if f["short"] else "video"
            series = guess_series(f["title"])
            item = make_item(f["id"], f["title"], vtype, guess_lang(f["title"]), series,
                             f["published"], parse_order(f["title"]))
            by_id[f["id"]] = item
            new_ids.append(f["id"])
            notes.append("new %s: %s" % (vtype, f["title"]))
            continue
        if old["title"] != f["title"]:
            notes.append("renamed: %r -> %r" % (old["title"], f["title"]))
            old["title"] = f["title"]
            n = parse_order(f["title"])
            if n is not None:
                old["order"] = n
            if old.get("series") == "other":
                old["series"] = guess_series(f["title"])
        if f["published"] and old.get("published") != f["published"]:
            old["published"] = f["published"]
        if f["short"] is not None:
            vtype = "short" if f["short"] else "video"
            if old["type"] != vtype:
                notes.append("type %s -> %s: %s" % (old["type"], vtype, old["title"]))
                old["type"] = vtype
        by_id[f["id"]] = old

    if prune and fetched:
        seen = {f["id"] for f in fetched}
        gone = [i for i in by_id if i not in seen]
        if len(seen) >= 0.5 * len(existing):
            for i in gone:
                notes.append("removed (no longer public): %s" % by_id[i]["title"])
                del by_id[i]
        elif gone:
            print("warning: API returned far fewer videos than before; not removing anything", file=sys.stderr)

    # Anything still filed under "other" gets another look, so a new series rule
    # (like anemia) also picks up videos that were already on the site.
    for v in by_id.values():
        if v.get("series") == "other" and "series" not in overrides.get(v["id"], {}):
            s = guess_series(v["title"])
            if s != "other":
                notes.append("series other -> %s: %s" % (s, v["title"]))
                v["series"] = s
                v["order"] = parse_order(v["title"])

    # Overrides win.
    for vid, ov in overrides.items():
        if vid in by_id and isinstance(ov, dict):
            for k in ("series", "lang", "type", "order", "title"):
                if k in ov:
                    by_id[vid][k] = ov[k]

    # Fill missing episode numbers: after the highest number in the same group, by publish date.
    new_set = set(new_ids)
    pending = sorted((v for v in by_id.values() if v.get("order") is None),
                     key=lambda v: (v.get("published") or "9999", v["id"] in new_set, v["id"]))
    for v in pending:
        group = [o["order"] for o in by_id.values()
                 if o is not v and o.get("order") is not None and
                 (o["series"], o["lang"], o["type"]) == (v["series"], v["lang"], v["type"])]
        v["order"] = (max(group) if group else 0) + 1

    for v in by_id.values():
        v["url"] = video_url(v["id"], v["type"])
        v["thumbnail"] = "https://i.ytimg.com/vi/%s/hqdefault.jpg" % v["id"]
        if v["series"] == "other":
            print("warning: could not tell the series for %s %r; add it to data/overrides.json"
                  % (v["id"], v["title"]), file=sys.stderr)

    keep_order = {v["id"]: n for n, v in enumerate(existing)}
    items = sorted(by_id.values(), key=lambda v: (keep_order.get(v["id"], 10 ** 6), v.get("published") or "", v["id"]))
    return items, notes


def seed_from_catalog(path):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    series_map = {"channel": "channel", "lung": "lung", "breast": "breast", "myeloma": "myeloma",
                  "cervical": "cervical", "blood donation": "blood", "blood": "blood"}
    items, counters = [], {}
    for series, lang, kind, title, link, vid in rows:
        vid = vid.lstrip("'").strip()
        s = series_map.get(series.strip().lower(), "other")
        lg = "es" if lang.strip().lower().startswith("span") else "en"
        vtype = "short" if kind.strip().lower() in ("reel", "short") else "video"
        n = parse_order(title)
        key = (s, lg, vtype)
        if n is None:
            n = counters.get(key, 0) + 1
        counters[key] = max(counters.get(key, 0), n)
        items.append(make_item(vid, title.strip(), vtype, lg, s, None, n))
    return items


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feed-file", help="read RSS from a local file (offline test)")
    ap.add_argument("--seed-catalog", help="rebuild videos.json from a catalog rows JSON export")
    ap.add_argument("--videos", default=str(VIDEOS_PATH))
    ap.add_argument("--overrides", default=str(OVERRIDES_PATH))
    ap.add_argument("--dry-run", action="store_true", help="print changes, write nothing")
    args = ap.parse_args()

    out_path = Path(args.videos)
    before = load_json(out_path, {"channelId": CHANNEL_ID, "videos": []})
    overrides = load_json(args.overrides, {})

    if args.seed_catalog:
        items = seed_from_catalog(args.seed_catalog)
        items, notes = merge(items, [], overrides)
        notes = ["seeded %d items from catalog" % len(items)]
    else:
        key = os.environ.get("YT_API_KEY", "").strip()
        prune = False
        try:
            if args.feed_file:
                fetched = from_rss(Path(args.feed_file).read_bytes())
                source = "feed file"
            elif key:
                fetched = from_api(key)
                source, prune = "YouTube Data API", True
            else:
                fetched = from_rss(http_get(RSS_URL))
                source = "RSS feed (newest 15 only)"
        except (urllib.error.URLError, ET.ParseError, ValueError, KeyError) as e:
            print("error: could not read the channel (%s). Nothing changed." % e, file=sys.stderr)
            return 0  # don't fail the scheduled job; the site keeps the last good data
        print("source: %s, %d items" % (source, len(fetched)))
        items, notes = merge(before.get("videos", []), fetched, overrides, prune=prune)

    after = {"channelId": CHANNEL_ID, "videos": items}
    for n in notes:
        print(" -", n)
    if dump(after) == dump(before):
        print("no change")
        return 0
    if args.dry_run:
        print("dry run: would write %s (%d items)" % (out_path, len(items)))
        return 0
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(dump(after), encoding="utf-8")
    print("wrote %s (%d items)" % (out_path, len(items)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
