"""Check Petrolimex for new prices and update index.html. Run daily by GitHub Actions.
  python3 tools/fetch.py

The price list on the Petrolimex home page comes from this public feed. The source link
in the page footer points to the press releases, which show the same prices as a picture.
"""
import base64, datetime, json, pathlib, re, subprocess, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILTER = {
    "FilterBy": {"And": [
        {"SystemID": {"Equals": "6783dc1271ff449e95b74a9520964169"}},
        {"RepositoryID": {"Equals": "a95451e23b474fe5886bfb7cf843f53c"}},
        {"RepositoryEntityID": {"Equals": "3801378fe1e045b1afa10de7c5776124"}},
        {"Status": {"Equals": "Published"}},
    ]},
    "SortBy": {"LastModified": "Descending"},
    "Pagination": {"TotalRecords": -1, "TotalPages": 0, "PageSize": 0, "PageNumber": 0},
}
VIETNAM = datetime.timezone(datetime.timedelta(hours=7))


def update(*args):
    subprocess.run([sys.executable, str(ROOT / "tools/update.py"), *map(str, args)], check=True)


def pick(items, title):
    found = [i for i in items if i["Title"].strip() == title]
    if len(found) != 1:
        sys.exit(f"'{title}' was found {len(found)} times. Titles now: {[i['Title'] for i in items]}")
    return found[0]


code = base64.urlsafe_b64encode(json.dumps(FILTER).encode()).decode().rstrip("=")
url = f"https://portals.petrolimex.com.vn/~apis/portals/cms.item/search?object-identity=search&x-request={code}"
with urllib.request.urlopen(url, timeout=60) as reply:
    items = json.load(reply)["Objects"]
diesel, gasoline = pick(items, "DO 0,05S-II"), pick(items, "Xăng E10 RON 95-III")
prices = [int(diesel["Zone1Price"]), int(gasoline["Zone1Price"]), int(diesel["Zone2Price"]), int(gasoline["Zone2Price"])]
changed = max(datetime.datetime.fromisoformat(i["LastModified"].replace("Z", "+00:00")) for i in (diesel, gasoline))
day = changed.astimezone(VIETNAM).date().isoformat()

html = (ROOT / "index.html").read_text(encoding="utf-8")
last = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)[1])[-1]
print("Feed:", day, prices, "Page:", last)
if prices != last[1:]:
    update("add", day, *prices)
    subprocess.run([sys.executable, str(ROOT / "tools/backup.py")], check=True)
update("check", datetime.datetime.now(VIETNAM).date().isoformat())
