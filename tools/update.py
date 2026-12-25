"""Update index.html.
  python3 tools/update.py check 2026-12-31
      record that the press releases were checked on this date
  python3 tools/update.py add 2026-12-31 DIESEL_Z1 GASOLINE_Z1 DIESEL_Z2 GASOLINE_Z2
      add one price change (whole VND/liter)
"""
import datetime, json, pathlib, re, sys

PAGE = pathlib.Path(__file__).resolve().parent.parent / "index.html"
html = PAGE.read_text(encoding="utf-8")
if len(sys.argv) < 3 or sys.argv[1] not in ("check", "add"):
    sys.exit(__doc__)
command, day, *values = sys.argv[1:]
datetime.date.fromisoformat(day)

if command == "check":
    html, n = re.subn(r'(id="chk" datetime=")[^"]*', rf"\g<1>{day}", html)
    if n != 1:
        sys.exit("The last-checked date was not found.")
else:
    prices = [int(v) for v in values]
    if len(prices) != 4:
        sys.exit(__doc__)
    block = re.search(r'(<script id="data" type="application/json">)(.*?)(\n?</script>)', html, re.S)
    last = json.loads(block[2])[-1]
    if day <= last[0]:
        sys.exit(f"{day} is not after the last date on the page, {last[0]}.")
    for name, new, old in (("Diesel", prices[0], last[1]), ("Gasoline", prices[1], last[2])):
        if abs(new - old) > old * 0.35:
            sys.exit(f"{name} moves from {old} to {new}, more than 35%. Check the release.")
    if not (prices[0] < prices[2] < prices[0] * 1.05 and prices[1] < prices[3] < prices[1] * 1.05):
        sys.exit("Zone 2 should be slightly above Zone 1. Check the order of the numbers.")
    rows = block[2].rstrip()[:-1].rstrip()
    data = f"{rows},\n{json.dumps([day, *prices])}\n]"
    json.loads(data)
    html = html[: block.start(2)] + data + html[block.end(2):]

PAGE.write_text(html, encoding="utf-8")
