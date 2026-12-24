import json, re, html, os, time, urllib.request, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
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
 "AR": ("Argentina", [("Spanish","es-419","es-419")]),
 "AT": ("Austria", [("German","de","de")]),
 "BD": ("Bangladesh", [("Bengali","bn","bn")]),
 "BE": ("Belgium", [("French","fr","fr"),("Dutch","nl","nl")]),
 "CH": ("Switzerland", [("German","de","de"),("French","fr","fr")]),
 "CL": ("Chile", [("Spanish","es-419","es-419")]),
 "CO": ("Colombia", [("Spanish","es-419","es-419")]),
 "ZA": ("South Africa", [("English","en-ZA","en")]),
 "EG": ("Egypt", [("Arabic","ar","ar")]),
 "ES": ("Spain", [("Spanish","es","es")]),
 "GH": ("Ghana", [("English","en-GH","en")]),
 "GR": ("Greece", [("Greek","el","el")]),
 "HK": ("Hong Kong", [("Chinese","zh-HK","zh-Hant")]),
 "HU": ("Hungary", [("Hungarian","hu","hu")]),
 "ID": ("Indonesia", [("Indonesian","id","id")]),
 "IE": ("Ireland", [("English","en-IE","en")]),
 "IL": ("Israel", [("Hebrew","iw","he"),("English","en-IL","en")]),
 "IT": ("Italy", [("Italian","it","it")]),
 "KE": ("Kenya", [("English","en-KE","en")]),
 "KR": ("South Korea", [("Korean","ko","ko")]),
 "MA": ("Morocco", [("French","fr","fr")]),
 "MX": ("Mexico", [("Spanish","es-419","es-419")]),
 "MY": ("Malaysia", [("English","en-MY","en")]),
 "NG": ("Nigeria", [("English","en-NG","en")]),
 "NL": ("Netherlands", [("Dutch","nl","nl")]),
 "NO": ("Norway", [("Norwegian","no","no")]),
 "NZ": ("New Zealand", [("English","en-NZ","en")]),
 "PE": ("Peru", [("Spanish","es-419","es-419")]),
 "PH": ("Philippines", [("English","en-PH","en")]),
 "PK": ("Pakistan", [("English","en-PK","en")]),
 "PL": ("Poland", [("Polish","pl","pl")]),
 "PT": ("Portugal", [("Portuguese","pt-PT","pt-150")]),
 "VN": ("Vietnam", [("Vietnamese","vi","vi")]),
 "RU": ("Russia", [("Russian","ru","ru")]),
 "SA": ("Saudi Arabia", [("Arabic","ar","ar")]),
 "SE": ("Sweden", [("Swedish","sv","sv")]),
 "SG": ("Singapore", [("English","en-SG","en")]),
 "TH": ("Thailand", [("Thai","th","th")]),
 "TR": ("Turkey", [("Turkish","tr","tr")]),
 "TW": ("Taiwan", [("Chinese","zh-TW","zh-Hant")]),
 "UA": ("Ukraine", [("Ukrainian","uk","uk"),("Russian","ru","ru")]),
}

def related(desc, main_title):
    out = []
    for m in re.finditer(r'<a href="([^"]+)"[^>]*>(.*?)</a>(?:&nbsp;|\s)*<font[^>]*>(.*?)</font>', desc or "", re.S):
        t = html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        src = html.unescape(m.group(3)).strip()
        if t and t != main_title and not main_title.startswith(t[:40]):
            out.append({"title": t, "source": src, "link": html.unescape(m.group(1))})
    return out[:3]

TOPICS = {"top": None, "business": "BUSINESS", "technology": "TECHNOLOGY", "entertainment": "ENTERTAINMENT",
          "sports": "SPORTS", "science": "SCIENCE", "health": "HEALTH"}

def fetch(gl, hl, lang, topic):
    base = f"https://news.google.com/rss/headlines/section/topic/{topic}" if topic else "https://news.google.com/rss"
    url = f"{base}?hl={hl}&gl={gl}&ceid={gl}:{lang}"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                root = ET.fromstring(r.read())
            break
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2)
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
        item = {"title": title, "link": it.findtext("link"), "source": src, "published": ts}
        if not topic:
            item["related"] = related(it.findtext("description"), title)
        items.append(item)
        if len(items) >= (30 if not topic else 15):
            break
    return items

def work(job):
    gl, label, hl, lang, cat = job
    try:
        return job, fetch(gl, hl, lang, TOPICS[cat])
    except Exception as e:
        print("fail", gl, hl, cat, e)
        return job, None

def load_old(gl):
    try:
        with open(f"data/{gl}.json", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

os.makedirs("data", exist_ok=True)
jobs = [(gl, label, hl, lang, cat) for gl, (_, langs) in COUNTRIES.items()
        for label, hl, lang in langs for cat in TOPICS]
with ThreadPoolExecutor(8) as ex:
    results = list(ex.map(work, jobs))

got = {}
for (gl, label, hl, lang, cat), items in results:
    got[(gl, label, cat)] = items

now = datetime.now(timezone.utc).isoformat()
for gl, (name, langs) in COUNTRIES.items():
    old = load_old(gl)
    feeds = {}
    for label, hl, lang in langs:
        feeds[label] = {}
        for cat in TOPICS:
            items = got[(gl, label, cat)]
            if items is None:
                items = old.get("feeds", {}).get(label, {}).get(cat, [])
            feeds[label][cat] = items
    if feeds != old.get("feeds"):
        with open(f"data/{gl}.json", "w", encoding="utf-8") as f:
            json.dump({"updated": now, "feeds": feeds}, f, ensure_ascii=False)

index = {"countries": {gl: {"name": n, "languages": [l[0] for l in langs]} for gl, (n, langs) in COUNTRIES.items()}}
with open("data/index.json", "w", encoding="utf-8") as f:
    json.dump(index, f, ensure_ascii=False)
