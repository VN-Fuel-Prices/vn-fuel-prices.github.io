"""Collect recent fuel price headlines from publishers' own RSS feeds into index.html.
Run daily by GitHub Actions.
  python3 tools/news.py

Only the headline, date, publisher and link are kept. A feed that fails is skipped.
"""
import datetime, email.utils, html as H, json, pathlib, re, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

PAGE = pathlib.Path(__file__).resolve().parent.parent / "index.html"
KEEP, DAYS = 5, 30
OIL = r"\b(oil|brent|crude|diesel|gasoline|fuel)\b"
MOVE = r"\b(prices?|rise[sn]?|falls?|fell|gains?|jumps?|surges?|slides?|drops?|rall(y|ies)|settles?|wavers?|premium|glut|oversupply|supply|opec\+?|hormuz)\b"
WORLD = rf"(?=.*{OIL})(?=.*{MOVE})|\bopec\+?|(?=.*\bhormuz\b)(?=.*\b(tankers?|shipping|flows?)\b)"
VIETNAM = r"(?=.*\b(vietnam\w*|domestic|e5|e10)\b)(?=.*\b(gasoline|petrol|diesel|fuel)\b)(?=.*\b(prices?|tax|vat)\b)"
TRONG_NUOC = r"(?=.*\bxăng\b)(?=.*(\bgiá\b|thuế|\bvat\b|quỹ bình ổn))(?!.*(ô tô|xe máy|cây xăng))"
FEEDS = [
    ("world", "CNBC", "en", "https://www.cnbc.com/id/19836768/device/rss/rss.html", WORLD),
    ("world", "OilPrice.com", "en", "https://oilprice.com/rss/main", WORLD),
    ("world", "Rigzone", "en", "https://www.rigzone.com/news/rss/rigzone_latest.aspx", WORLD),
    ("vietnam", "VnExpress International", "en", "https://e.vnexpress.net/rss/business.rss", VIETNAM),
    ("vietnam", "VnExpress", "vi", "https://vnexpress.net/rss/kinh-doanh.rss", TRONG_NUOC),
    ("vietnam", "Dân trí", "vi", "https://dantri.com.vn/rss/kinh-doanh.rss", TRONG_NUOC),
]
VIETNAM_TIME = datetime.timezone(datetime.timedelta(hours=7))


def read(group, source, lang, url, pattern):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as reply:
        root = ET.fromstring(reply.read())
    site = ".".join(urllib.parse.urlparse(url).hostname.split(".")[-2:])
    for item in root.iter("item"):
        title = " ".join(H.unescape(item.findtext("title") or "").split())
        link = (item.findtext("link") or "").strip()
        address = urllib.parse.urlparse(link)
        if address.scheme != "https" or not (address.hostname or "").endswith(site):
            continue
        if not title or not re.search(pattern, title, re.I):
            continue
        when = email.utils.parsedate_to_datetime(item.findtext("pubDate"))
        yield {"g": group, "s": source, "l": lang, "d": when.astimezone(VIETNAM_TIME).date().isoformat(), "t": title[:200], "u": link}


page = PAGE.read_text(encoding="utf-8")
block = re.search(r'(<script id="news" type="application/json">)(.*?)(</script>)', page, re.S)
found = {n["u"]: n for n in json.loads(block[2])}
for feed in FEEDS:
    try:
        new = list(read(*feed))
        found.update((n["u"], n) for n in new)
        print(feed[1], len(new))
    except Exception as error:
        print(feed[1], "skipped:", error)

today = datetime.datetime.now(VIETNAM_TIME).date()
news, count = [], {}
for n in sorted(found.values(), key=lambda n: (n["d"], n["l"] == "en", n["u"]), reverse=True):
    age = (today - datetime.date.fromisoformat(n["d"])).days
    # Many papers cover the same change, so keep at most two headlines per day in each group
    same_day = sum(m["g"] == n["g"] and m["d"] == n["d"] for m in news)
    if 0 <= age <= DAYS and same_day < 2 and count.get(n["g"], 0) < KEEP:
        news.append(n)
        count[n["g"]] = count.get(n["g"], 0) + 1
text = ",\n".join(json.dumps(n, ensure_ascii=False).replace("<", "\\u003c") for n in news)
PAGE.write_text(page[: block.start(2)] + f"[\n{text}\n]" + page[block.end(2):], encoding="utf-8")
