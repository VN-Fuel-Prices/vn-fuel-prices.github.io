"""Save the page's own Excel export into backup/. Needs Google Chrome or Chromium.
  python3 tools/backup.py
"""
import base64, pathlib, re, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
chrome = next((p for p in map(shutil.which, ("google-chrome", "chromium", "chromium-browser", "chrome")) if p), None)
if not chrome:
    sys.exit("Chrome or Chromium is needed.")

# Stand in for the download, so that the file ends up in the page's HTML
stub = """<script>window.claude={use:async()=>({save:async o=>{const u=new Uint8Array(await o.data.arrayBuffer());
let s='';u.forEach(c=>s+=String.fromCharCode(c));const p=document.createElement('pre');p.id='out';
p.textContent=o.filename+'|'+btoa(s);document.body.append(p)}})}</script>"""
click = "<script>setTimeout(()=>document.getElementById('dl').click(),400)</script>"
html = (ROOT / "index.html").read_text(encoding="utf-8")
html = html.replace('src="lib/', f'src="{ROOT.as_uri()}/lib/').replace("'lib/", f"'{ROOT.as_uri()}/lib/")
html = html.replace("<body>", "<body>" + stub).replace("</body>", click + "</body>")
with tempfile.TemporaryDirectory() as tmp:
    page = pathlib.Path(tmp) / "page.html"
    page.write_text(html, encoding="utf-8")
    dom = subprocess.run(
        [chrome, "--headless", "--no-sandbox", "--disable-gpu", f"--user-data-dir={tmp}/profile",
         "--allow-file-access-from-files", "--virtual-time-budget=20000", "--dump-dom", page.as_uri()],
        capture_output=True, text=True, timeout=120).stdout
found = re.search(r'id="out"[^>]*>([^|<]*)\|([^<]*)<', dom)
if not found:
    sys.exit("The export did not finish.")
target = ROOT / "backup" / found[1]
target.parent.mkdir(exist_ok=True)
target.write_bytes(base64.b64decode(found[2]))
print(target)
