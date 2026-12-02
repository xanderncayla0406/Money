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
live = {}
for d in sorted((root / "sites/out").iterdir()):
    html = d / "index.html"
    if d.name.startswith("sample-") or not html.exists() or d.name not in slugs:
        continue
    text = html.read_text()
    if "not the official website" not in text:
        print("SKIP (no preview banner):", d.name); continue
    z.writestr(f"{slugs[d.name]}/index.html", text)
    live[d.name] = f"https://alc-site-previews.netlify.app/{slugs[d.name]}/"
z.close()
r = subprocess.run(["curl", "-s", "-m", "90", "-X", "POST", "-H", "Content-Type: application/zip",
    "--data-binary", "@-", f"https://api.netlify.com/api/v1/sites/{SITE}/deploys"],
    input=buf.getvalue(), capture_output=True)
dep = json.loads(r.stdout)
(root / "outreach/preview-urls.json").write_text(json.dumps(live, indent=1))
print(dep.get("id"), dep.get("state"), len(live), "previews")
