"""Deploy every built preview (sites/out/<id>/index.html with the preview banner)
to https://alc-site-previews.netlify.app/<slug>/ . Slugs are unguessable;
the site is noindex everywhere and has no listing page."""
import io, json, pathlib, subprocess, zipfile
root = pathlib.Path(__file__).resolve().parent.parent
SITE = "08463b6c-f32c-414b-a3a0-7a2b02352324"
slugs = json.loads((root / "outreach/preview-slugs.json").read_text())
buf = io.BytesIO(); z = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
z.writestr("index.html", "<!doctype html><meta name=robots content=noindex><title>Previews</title><p>Nothing here.</p>")
z.writestr("robots.txt", "User-agent: *\nDisallow: /\n")
z.writestr("_headers", "/*\n  X-Robots-Tag: noindex, nofollow\n")
PAY = json.loads((root / "outreach/payment.json").read_text())["stripe_payment_link"]
BUY_BAR = """<div id="alc-buy" style="position:fixed;left:0;right:0;bottom:0;z-index:2147483647;background:#14213d;color:#fff;font:600 15px/1.3 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;padding:12px max(16px,env(safe-area-inset-right)) calc(12px + env(safe-area-inset-bottom)) max(16px,env(safe-area-inset-left));display:flex;gap:12px;align-items:center;justify-content:center;flex-wrap:wrap;box-shadow:0 -8px 24px rgba(0,0,0,.25)">
<span>Like it? Make it yours: $249 one-time, on your own web address, no monthly fee.</span>
<a href="{pay}?client_reference_id={ref}" style="background:#f2b134;color:#14213d;text-decoration:none;padding:10px 18px;border-radius:10px;font-weight:700">Make it mine</a>
<span style="font-weight:400;opacity:.8;font-size:13px">Questions? Just reply to the email.</span></div>
<div style="height:76px" aria-hidden="true"></div>"""
live = {}
for d in sorted((root / "sites/out").iterdir()):
    html = d / "index.html"
    if d.name.startswith("sample-") or not html.exists() or d.name not in slugs:
        continue
    text = html.read_text()
    if "not the official website" not in text:
        print("SKIP (no preview banner):", d.name); continue
    bar = BUY_BAR.replace("{pay}", PAY).replace("{ref}", d.name)
    text = text.replace("</body>", bar + "</body>", 1) if "alc-buy" not in text else text
    z.writestr(f"{slugs[d.name]}/index.html", text)
    live[d.name] = f"https://alc-site-previews.netlify.app/{slugs[d.name]}/"
z.close()
r = subprocess.run(["curl", "-s", "-m", "90", "-X", "POST", "-H", "Content-Type: application/zip",
    "--data-binary", "@-", f"https://api.netlify.com/api/v1/sites/{SITE}/deploys"],
    input=buf.getvalue(), capture_output=True)
dep = json.loads(r.stdout)
(root / "outreach/preview-urls.json").write_text(json.dumps(live, indent=1))
print(dep.get("id"), dep.get("state"), len(live), "previews")
