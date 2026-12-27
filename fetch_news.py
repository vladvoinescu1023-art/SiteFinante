"""Colectează știri RSS din ultimele 7 zile (maximum 5 pe țară) în news.json."""
import json, re, sys, html, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

# Verifică termenii fiecărei surse înainte de folosire comercială.
FEEDS = {
    "România": [("Ziarul Financiar", "https://www.zf.ro/rss"), ("Profit.ro", "https://www.profit.ro/rss")],
    "SUA": [("Federal Reserve", "https://www.federalreserve.gov/feeds/press_all.xml"), ("CNBC", "https://www.cnbc.com/id/20910258/device/rss/rss.html")],
    "Marea Britanie": [("BBC", "https://feeds.bbci.co.uk/news/business/rss.xml"), ("Bank of England", "https://www.bankofengland.co.uk/rss/news")],
    "Franța": [("Le Monde", "https://www.lemonde.fr/economie/rss_full.xml")],
    "Germania": [("Tagesschau", "https://www.tagesschau.de/wirtschaft/index~rss2.xml")],
    "Spania": [("El País", "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/economia/portada")],
    "Italia": [("ANSA", "https://www.ansa.it/sito/notizie/economia/economia_rss.xml")],
}
ATOM = "{http://www.w3.org/2005/Atom}"

def parse(xml, source, country, since):
    out = []
    root = ET.fromstring(xml)
    for it in root.findall(".//item") + root.findall(f".//{ATOM}entry"):
        title = (it.findtext("title") or it.findtext(ATOM + "title") or "").strip()
        link = (it.findtext("link") or "").strip()
        if not link and it.find(ATOM + "link") is not None:
            link = it.find(ATOM + "link").get("href", "")
        raw = it.findtext("pubDate") or it.findtext(ATOM + "updated") or ""
        try:
            try:
                when = parsedate_to_datetime(raw)
            except (ValueError, TypeError):
                when = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if title and link.startswith("https://") and since <= when:
            out.append({"when": when, "country": country, "source": source, "url": link,
                        "title": html.unescape(re.sub(r"<[^>]+>", "", title))})
    return out

def main():
    since = datetime.now(timezone.utc) - timedelta(days=7)
    news = []
    for country, feeds in FEEDS.items():
        found = []
        for source, url in feeds:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "APEX-news/1.0"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    found += parse(r.read(), source, country, since)
            except Exception as e:
                print(f"EROARE {source}: {e}", file=sys.stderr)
        seen, keep = set(), []
        for n in sorted(found, key=lambda n: n["when"], reverse=True):
            if n["title"].lower() not in seen:
                seen.add(n["title"].lower())
                keep.append(n)
        print(country, len(keep[:5]))
        news += keep[:5]
    if not news:
        sys.exit("Nicio știre colectată; rămâne versiunea publicată anterior.")
    for n in news:
        n["date"] = n.pop("when").strftime("%d.%m.%Y")
    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(news, f, ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
