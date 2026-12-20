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
