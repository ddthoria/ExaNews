import json, re, html, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

# country code: (name, [(lang label, hl, ceid language)])
COUNTRIES = {
 "IN": ("India", [("English","en-IN","en"),("Gujarati","gu","gu"),("Hindi","hi","hi"),("Marathi","mr","mr"),("Tamil","ta","ta"),("Telugu","te","te"),("Bengali","bn","bn")]),
 "US": ("United States", [("English","en-US","en"),("Spanish","es-419","es-419")]),
 "GB": ("United Kingdom", [("English","en-GB","en")]),
 "CA": ("Canada", [("English","en-CA","en"),("French","fr-CA","fr")]),
 "AU": ("Australia", [("English","en-AU","en")]),
 "AE": ("United Arab Emirates", [("English","en","en"),("Arabic","ar","ar")]),
 "DE": ("Germany", [("German","de","de")]),
 "FR": ("France", [("French","fr","fr")]),
 "JP": ("Japan", [("Japanese","ja","ja")]),
 "BR": ("Brazil", [("Portuguese","pt-BR","pt-419")]),
}

def related(desc, main_title):
    out = []
    for m in re.finditer(r'<a href="([^"]+)"[^>]*>(.*?)</a>(?:&nbsp;|\s)*<font[^>]*>(.*?)</font>', desc or "", re.S):
        t = html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        src = html.unescape(m.group(3)).strip()
        if t and t != main_title and not main_title.startswith(t[:40]):
            out.append({"title": t, "source": src, "link": html.unescape(m.group(1))})
    return out[:4]

def fetch(gl, hl, lang):
    url = f"https://news.google.com/rss?hl={hl}&gl={gl}&ceid={gl}:{lang}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        root = ET.fromstring(r.read())
    items = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        src = (it.findtext("source") or "").strip()
        if src and title.endswith(" - " + src):
            title = title[: -len(src) - 3]
        try:
            ts = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc).isoformat()
        except Exception:
            ts = ""
        items.append({"title": title, "link": it.findtext("link"), "source": src, "published": ts,
                      "related": related(it.findtext("description"), title)})
        if len(items) >= 30:
            break
    return items

out = {"updated": datetime.now(timezone.utc).isoformat(), "countries": {}}
for gl, (name, langs) in COUNTRIES.items():
    out["countries"][gl] = {"name": name, "languages": {}}
    for label, hl, lang in langs:
        try:
            items = fetch(gl, hl, lang)
        except Exception as e:
            print("fail", gl, hl, e)
            items = []
        out["countries"][gl]["languages"][label] = items

with open("data/news.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False)
