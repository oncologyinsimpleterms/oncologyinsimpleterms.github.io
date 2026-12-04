#!/usr/bin/env python3
"""Build the static site from templates/ and data/videos.json. Standard library only.

Writes: index.html (English), es/index.html (Spanish), v/<id>.html for every
video and short, sitemap.xml, robots.txt, 404.html.
All absolute URLs come from site.json "baseUrl", so moving to a custom domain
is a one-line change there.

Usage (from the repo folder): python3 scripts/build.py
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TPL = ROOT / "templates"
SITE = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
BASE = SITE["baseUrl"].rstrip("/")
GA = SITE.get("ga")
GOATCOUNTER = SITE.get("goatcounter")
CHANNEL_URL = "https://www.youtube.com/@Oncologyinsimpleterms"
OG_IMAGE = BASE + "/assets/og-image.jpg"

# Display order. Series with no videos are left out of the site automatically.
SERIES = [
    {"key": "channel", "color": "#2E8B9A", "en": "Introduction", "es": "Introducción"},
    {"key": "lung", "color": "#B8C7D6", "en": "Lung cancer", "es": "Cáncer de pulmón"},
    {"key": "breast", "color": "#E84A8A", "en": "Breast cancer", "es": "Cáncer de mama"},
    {"key": "myeloma", "color": "#C04A7C", "en": "Multiple myeloma", "es": "Mieloma múltiple"},
    {"key": "cervical", "color": "#14B3A8", "en": "Cervical cancer", "es": "Cáncer de cuello uterino"},
    {"key": "blood", "color": "#E04545", "en": "Blood donation", "es": "Donación de sangre"},
    {"key": "other", "color": "#88A795", "en": "More topics", "es": "Otros temas"},
]
META = {s["key"]: s for s in SERIES}

S = {
    "en": {
        "title": "Oncology in Simple Terms | Cancer explained in plain words",
        "description": "Short videos about cancer in plain words, in English and Spanish, from a hematologist and oncologist with more than 20 years of experience. Pick a diagnosis and start watching.",
        "brand_small": "in simple terms", "nav_videos": "Videos", "nav_shorts": "Shorts", "subscribe": "Subscribe",
        "skip": "Skip to content", "nav_label": "Main",
        "tag": "#oncology in simple terms",
        "lede": "An oncologist explains cancer in plain words. Short videos in English and Spanish.",
        "cta1": "Find your diagnosis", "cta2": "Watch the reels",
        "wordmark_alt": "The word CANCER, crossed out",
        "intro_title": "New here? Start with the introduction",
        "diag_title": "Pick a diagnosis",
        "diag_sub": "Pick a diagnosis in English or in Spanish. Every new upload shows up here on its own.",
        "idle_hint": "Choose a diagnosis to see its videos",
        "sync": "Every video and reel posted on YouTube shows up here on its own.",
        "full_videos": "Full videos", "short_reels": "Short reels", "close": "Close",
        "videos": "videos", "video1": "video", "reels": "reels", "reel1": "reel",
        "lang_name": "English",
        "identity": "From a hematologist and oncologist with more than 20 years of experience.",
        "disclaimer": "These videos are for education. They are not medical advice for you. Talk with your own doctor.",
        "home_label": "Home", "watch_on_yt": "Watch on YouTube", "play": "Play video",
        "episode": "Video {n}", "short": "Short", "more_videos": "More {series} videos", "more_shorts": "{series} shorts",
        "other_lang": "Ver en español",
        "video_desc": "{title}. {series}, from Oncology in Simple Terms: cancer explained in plain words. For education only, not medical advice.",
        "series_line": "{series}, from Oncology in Simple Terms.",
        "og_alt": "Oncology in Simple Terms logo: the word CANCER crossed out, with awareness ribbons",
    },
    "es": {
        "title": "Oncología en términos sencillos | El cáncer explicado con palabras sencillas",
        "description": "Videos cortos sobre el cáncer con palabras sencillas, en español y en inglés, de un hematólogo y oncólogo con más de 20 años de experiencia. Escoja un diagnóstico y empiece.",
        "brand_small": "en términos sencillos", "nav_videos": "Videos", "nav_shorts": "Shorts", "subscribe": "Suscribirse",
        "skip": "Ir al contenido", "nav_label": "Principal",
        "tag": "#oncología en términos sencillos",
        "lede": "Un oncólogo explica el cáncer con palabras sencillas. Videos cortos en español y en inglés.",
        "cta1": "Buscar por diagnóstico", "cta2": "Ver los reels",
        "wordmark_alt": "La palabra CANCER, tachada",
        "intro_title": "¿Es nuevo aquí? Empiece con la introducción",
        "diag_title": "Escoja un diagnóstico",
        "diag_sub": "Escoja un diagnóstico en inglés o en español. Cada video nuevo aparece aquí solo.",
        "idle_hint": "Escoja un diagnóstico para ver sus videos",
        "sync": "Cada video y reel que se publica en YouTube aparece aquí solo.",
        "full_videos": "Videos completos", "short_reels": "Reels cortos", "close": "Cerrar",
        "videos": "videos", "video1": "video", "reels": "reels", "reel1": "reel",
        "lang_name": "Español",
        "identity": "De un hematólogo y oncólogo con más de 20 años de experiencia.",
        "disclaimer": "Estos videos son para educación. No son consejo médico para usted. Hable con su propio doctor.",
        "home_label": "Inicio", "watch_on_yt": "Ver en YouTube", "play": "Reproducir video",
        "episode": "Video {n}", "short": "Short", "more_videos": "Más videos: {series}", "more_shorts": "Shorts: {series}",
        "other_lang": "Watch in English",
        "video_desc": "{title}. {series}, de Oncología en términos sencillos: el cáncer explicado con palabras sencillas. Solo para educación, no es consejo médico.",
        "series_line": "{series}, de Oncología en términos sencillos.",
        "og_alt": "Logo de Oncología en términos sencillos: la palabra CANCER tachada, con listones de colores",
    },
}

# Ribbon positions in the 1872x1248 logo: x, y, width (px).
RIBBONS = [("navy", 1070, 98, 224), ("white", 625, 113, 226), ("burgundy", 301, 195, 175),
           ("green", 1642, 203, 124), ("lavender", 911, 247, 101), ("gray", 1435, 265, 141),
           ("gold", 152, 531, 120), ("purple", 1613, 558, 201), ("lightblue", 618, 812, 244),
           ("teal", 349, 827, 128), ("orange", 928, 834, 195), ("pink", 1256, 857, 269)]
RIBBON_SIZES = {"navy": (224, 320), "white": (226, 287), "burgundy": (175, 202), "green": (124, 180),
                "lavender": (101, 167), "gray": (141, 166), "gold": (120, 163), "purple": (201, 205),
                "lightblue": (244, 325), "teal": (128, 189), "orange": (195, 214), "pink": (269, 306)}

e = html.escape


def ink(hex_color):
    """Dark text on light series colors, white on dark ones."""
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return "#14273A" if lum > 0.4 else "#FFFFFF"


for s in SERIES:
    s["ink"] = ink(s["color"])


def css_vars(s):
    c = s["color"]
    return ";".join(["--c:" + c] + ["--c%s:%s%s" % (a, c, a) for a in ("22", "26", "33", "55", "66", "88")] + ["--ink:" + s["ink"]])


_cache = {}


def render(name, **ctx):
    if name not in _cache:
        _cache[name] = (TPL / name).read_text(encoding="utf-8")

    def sub(m):
        key = m.group(1)
        if key not in ctx:
            raise KeyError("template %s needs {{%s}}" % (name, key))
        return str(ctx[key])
    return re.sub(r"\{\{(\w+)\}\}", sub, _cache[name])


def write(rel, text):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    old = p.read_text(encoding="utf-8") if p.exists() else None
    if old != text:
        p.write_text(text, encoding="utf-8")
        return 1
    return 0


def jsonld(obj):
    s = json.dumps(obj, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return '<script type="application/ld+json">\n' + s + "\n</script>\n"


def ga_snippet():
    """Visitor counting: GoatCounter (no cookies) and/or Google Analytics, each only when set in site.json."""
    out = ""
    if GOATCOUNTER:
        out += ('<script data-goatcounter="https://%s.goatcounter.com/count" async '
                'src="https://gc.zgo.at/count.js"></script>\n') % e(GOATCOUNTER)
    if GA:
        out += ('<script async src="https://www.googletagmanager.com/gtag/js?id=%s"></script>\n'
                "<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}"
                "gtag('js',new Date());gtag('config','%s',{anonymize_ip:true});</script>\n") % (e(GA), e(GA))
    return out


def sort_key(v):
    return (v.get("order") or 0, v.get("published") or "", v["id"])


def group(videos, series, lang=None, vtype=None):
    return sorted([v for v in videos if v["series"] == series and (lang is None or v["lang"] == lang)
                   and (vtype is None or v["type"] == vtype)], key=sort_key)


def head(lang, title, description, canonical, prefix, og_type="website", alternates="", ld="",
         image=OG_IMAGE, image_size=(1200, 630), image_alt=None):
    return render("_head.html", title=e(title), description=e(description), canonical=e(canonical),
                  alternates=alternates, og_type=og_type, og_image=e(image), og_w=image_size[0], og_h=image_size[1],
                  og_alt=e(image_alt or S[lang]["og_alt"]), og_locale="es_US" if lang == "es" else "en_US",
                  prefix=prefix, jsonld=ld, ga=ga_snippet())


def nav(lang, home, lang_switch):
    t = S[lang]
    return render("_nav.html", skip=e(t["skip"]), nav_label=e(t["nav_label"]), home=home,
                  brand_small=e(t["brand_small"]), nav_videos=e(t["nav_videos"]), nav_shorts=e(t["nav_shorts"]),
                  lang_switch=lang_switch, subscribe=e(t["subscribe"]))


def footer(lang):
    t = S[lang]
    return render("_footer.html", identity=e(t["identity"]), disclaimer=e(t["disclaimer"]))


# ---------------------------------------------------------------- homepage
def counts(n, r, lang):
    t = S[lang]
    return "%d %s · %d %s" % (n, t["video1"] if n == 1 else t["videos"], r, t["reel1"] if r == 1 else t["reels"])


def home_page(lang, videos):
    t = S[lang]
    prefix = "" if lang == "en" else "../"
    canonical = BASE + ("/" if lang == "en" else "/es/")
    alternates = ('<link rel="alternate" hreflang="en" href="%s/">\n<link rel="alternate" hreflang="es" href="%s/es/">\n'
                  '<link rel="alternate" hreflang="x-default" href="%s/">\n') % (BASE, BASE, BASE)
    ld = jsonld({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": BASE + "/#website", "url": BASE + "/",
             "name": "Oncology in Simple Terms", "alternateName": "Oncología en términos sencillos",
             "inLanguage": ["en", "es"], "publisher": {"@id": BASE + "/#org"}},
            {"@type": "Organization", "@id": BASE + "/#org", "name": "Oncology in Simple Terms",
             "alternateName": "Oncología en términos sencillos", "url": BASE + "/",
             "logo": BASE + "/assets/og-image.jpg", "sameAs": [CHANNEL_URL]},
        ],
    })
    toggle = ('<div class="lang-toggle" role="group" aria-label="Language / Idioma">'
              '<button type="button" data-lang="en" lang="en" aria-pressed="%s">EN</button>'
              '<button type="button" data-lang="es" lang="es" aria-pressed="%s">ES</button></div>') % (
        str(lang == "en").lower(), str(lang == "es").lower())

    ribbons = []
    for i, (name, x, y, w) in enumerate(RIBBONS):
        iw, ih = RIBBON_SIZES[name]
        ribbons.append('    <img class="rib" src="%sassets/img/%s.webp" width="%d" height="%d" alt="" '
                       'style="left:%.2f%%;top:%.2f%%;width:%.2f%%;animation-delay:-%.1fs;animation-duration:%ds">'
                       % (prefix, name, iw, ih, x / 18.72, y / 12.48, w / 18.72, i * 0.8, 6 + i % 4))

    # Static markup (same as the script renders), so the page has real links before JS runs.
    intro = sorted(group(videos, "channel", vtype="video"), key=lambda v: v["lang"] != "en")
    intro_cards = "".join(
        '<a class="intro-card" href="%sv/%s.html" lang="%s"><span class="play" aria-hidden="true"><svg width="22" height="22" viewBox="0 0 24 24">'
        '<path d="M8 5l11 7-11 7z" fill="#fff"/></svg></span><span><span class="kicker">%s</span><span class="t">%s</span></span></a>'
        % (prefix, v["id"], v["lang"], S[v["lang"]]["lang_name"], e(v["title"])) for v in intro)

    lists = {}
    for L in ("en", "es"):
        out = []
        for s in SERIES:
            if s["key"] == "channel":
                continue
            n, r = len(group(videos, s["key"], L, "video")), len(group(videos, s["key"], L, "short"))
            if n or r:
                out.append('<button type="button" class="dx" lang="%s" style="%s" data-key="%s" data-lang="%s" aria-expanded="false" '
                           'aria-controls="panel"><span>%s</span><span class="n">%s</span></button>'
                           % (L, css_vars(s), s["key"], L, e(s[L]), counts(n, r, L)))
        lists[L] = "".join(out)

    shorts = []
    for s in SERIES:
        for v in group(videos, s["key"], lang, "short"):
            shorts.append('<li><a class="short" href="%sv/%s.html" style="%s"><span class="k">%s</span><span class="t">%s</span></a></li>'
                          % (prefix, v["id"], css_vars(s), e(s[lang]), e(v["title"])))

    data = {
        "lang": lang, "prefix": prefix, "dataUrl": prefix + "data/videos.json",
        "series": [{k: s[k] for k in ("key", "color", "ink", "en", "es")} for s in SERIES],
        "strings": S, "videos": videos,
    }
    data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    return render("home.html", lang=lang,
                  head=head(lang, t["title"], t["description"], canonical, prefix, alternates=alternates, ld=ld),
                  nav=nav(lang, "", toggle), prefix=prefix, ribbons="\n".join(ribbons),
                  wordmark_alt=e(t["wordmark_alt"]), tag=e(t["tag"]), lede=e(t["lede"]), cta1=e(t["cta1"]), cta2=e(t["cta2"]),
                  intro_title=e(t["intro_title"]), intro_cards=intro_cards, diag_title=e(t["diag_title"]),
                  diag_sub=e(t["diag_sub"]), list_en=lists["en"], list_es=lists["es"], idle_hint=e(t["idle_hint"]),
                  shorts="".join(shorts), footer=footer(lang), data=data_json)


# ---------------------------------------------------------------- video pages
def counterpart(v, videos):
    """Same series, type and episode number in the other language."""
    other = "es" if v["lang"] == "en" else "en"
    for o in videos:
        if (o["series"], o["type"], o["lang"]) == (v["series"], v["type"], other) and o.get("order") == v.get("order"):
            return o
    return None


def video_page(v, videos):
    lang, t = v["lang"], S[v["lang"]]
    s = META.get(v["series"], META["other"])
    sname = s[lang]
    prefix = "../"
    home = "../index.html" if lang == "en" else "../es/index.html"
    canonical = "%s/v/%s.html" % (BASE, v["id"])
    is_short = v["type"] == "short"
    same = group(videos, v["series"], lang, v["type"])
    pos = next((i for i, o in enumerate(same) if o["id"] == v["id"]), 0) + 1
    kind_line = t["short"] if is_short else t["episode"].format(n=pos)
    desc = t["video_desc"].format(title=v["title"].rstrip(". "), series=sname)
    embed = "https://www.youtube-nocookie.com/embed/" + v["id"]

    video_obj = {
        "@type": "VideoObject", "@id": canonical + "#video", "name": v["title"],
        "description": v["title"] + ". " + t["series_line"].format(series=sname),
        "thumbnailUrl": [v["thumbnail"]], "embedUrl": embed, "contentUrl": v["url"],
        "inLanguage": lang, "publisher": {"@type": "Organization", "name": "Oncology in Simple Terms", "url": BASE + "/"},
    }
    if v.get("published"):
        video_obj["uploadDate"] = v["published"]
    ld = jsonld({"@context": "https://schema.org", "@graph": [
        {"@type": "MedicalWebPage", "@id": canonical, "url": canonical, "name": v["title"], "inLanguage": lang,
         "description": desc, "audience": {"@type": "Patient"},
         "isPartOf": {"@type": "WebSite", "name": "Oncology in Simple Terms", "url": BASE + "/"},
         "mainEntity": {"@id": canonical + "#video"}},
        video_obj,
    ]})

    cp = counterpart(v, videos)
    if cp:
        cp_link = '<a class="btn ghost" href="%s.html" lang="%s" hreflang="%s">%s</a>' % (cp["id"], cp["lang"], cp["lang"], e(t["other_lang"]))
        switch = ('<div class="lang-toggle"><a href="%s" %s>EN</a><a href="%s" %s>ES</a></div>' % (
            "#" if lang == "en" else cp["id"] + ".html", 'class="on" aria-current="true"' if lang == "en" else 'lang="en" hreflang="en"',
            "#" if lang == "es" else cp["id"] + ".html", 'class="on" aria-current="true"' if lang == "es" else 'lang="es" hreflang="es"'))
    else:
        cp_link = ""
        switch = ('<div class="lang-toggle"><a href="../index.html" lang="en" %s>EN</a><a href="../es/index.html" lang="es" %s>ES</a></div>' % (
            'class="on"' if lang == "en" else "", 'class="on"' if lang == "es" else ""))

    def listing(items, heading, numbered):
        if len(items) < 2:
            return ""
        tag = "ol" if numbered else "ul"
        rows = []
        for i, o in enumerate(items, 1):
            cur = ' aria-current="page"' if o["id"] == v["id"] else ""
            num = '<span class="num">%d</span>' % i if numbered else ""
            rows.append('<li><a href="%s.html"%s>%s<span>%s</span></a></li>' % (o["id"], cur, num, e(o["title"])))
        return '  <section class="more"><h2>%s</h2><%s>%s</%s></section>\n' % (e(heading), tag, "".join(rows), tag)

    lower = sname.lower() if lang == "en" else sname
    more = listing(group(videos, v["series"], lang, "video"), t["more_videos"].format(series=lower), True)
    more += listing(group(videos, v["series"], lang, "short"), t["more_shorts"].format(series=sname), False)

    title_tag = "%s | %s" % (v["title"], "Oncology in Simple Terms" if lang == "en" else "Oncología en términos sencillos")
    return render("video.html", lang=lang,
                  head=head(lang, title_tag, desc, canonical, prefix, og_type="video.other", ld=ld),
                  nav=nav(lang, home, switch), vars=css_vars(s), home=home, home_label=e(t["home_label"]),
                  series_name=e(sname), title=e(v["title"]), kind_line=e(kind_line),
                  vertical=" vertical" if is_short else "", yt_url=e(v["url"]), embed=embed, title_attr=e(v["title"]),
                  play_label=e(t["play"] + ": " + v["title"]), thumb=e(v["thumbnail"]), watch_on_yt=e(t["watch_on_yt"]),
                  counterpart=cp_link, disclaimer=e(t["disclaimer"]), more=more, footer=footer(lang), prefix=prefix)


def not_found_page():
    t = S["en"]
    prefix = BASE + "/"
    switch = ('<div class="lang-toggle"><a href="%s/" lang="en" class="on">EN</a><a href="%s/es/" lang="es">ES</a></div>' % (BASE, BASE))
    return render("404.html", head=head("en", "Page not found | Oncology in Simple Terms", "This page is not on the site. Go to the home page to find a video.", BASE + "/404.html", prefix),
                  nav=nav("en", BASE + "/", switch), base=BASE, footer=footer("en"))


def sitemap(videos):
    urls = []
    alt = ('    <xhtml:link rel="alternate" hreflang="en" href="%s/"/>\n    <xhtml:link rel="alternate" hreflang="es" href="%s/es/"/>\n'
           '    <xhtml:link rel="alternate" hreflang="x-default" href="%s/"/>\n') % (BASE, BASE, BASE)
    for loc in (BASE + "/", BASE + "/es/"):
        urls.append("  <url>\n    <loc>%s</loc>\n%s  </url>" % (loc, alt))
    for v in videos:
        lm = "\n    <lastmod>%s</lastmod>" % v["published"][:10] if v.get("published") else ""
        urls.append("  <url>\n    <loc>%s/v/%s.html</loc>%s\n  </url>" % (BASE, v["id"], lm))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>\n")


def main():
    data = json.loads((ROOT / "data" / "videos.json").read_text(encoding="utf-8"))
    videos = [v for v in data["videos"] if re.fullmatch(r"[A-Za-z0-9_-]{11}", v.get("id", ""))]
    if len(videos) != len(data["videos"]):
        print("warning: skipped entries with a bad video id", file=sys.stderr)
    changed = 0
    changed += write("index.html", home_page("en", videos))
    changed += write("es/index.html", home_page("es", videos))
    keep = set()
    for v in videos:
        keep.add(v["id"] + ".html")
        changed += write("v/%s.html" % v["id"], video_page(v, videos))
    # Remove pages for videos that left the data file.
    for p in (ROOT / "v").glob("*.html"):
        if p.name not in keep:
            p.unlink()
            changed += 1
    changed += write("sitemap.xml", sitemap(videos))
    changed += write("robots.txt", "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE)
    changed += write("404.html", not_found_page())
    changed += write(".nojekyll", "")
    print("built %d video pages, %d files changed" % (len(videos), changed))


if __name__ == "__main__":
    main()
