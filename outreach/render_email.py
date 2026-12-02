"""Render outreach/drafts/<id>.md into {to, subject, body, html} with the live preview link.
Usage: python3 outreach/render_email.py <id>      -> prints JSON
       python3 outreach/render_email.py <id> --sent <gmail_message_id>  -> logs the send"""
import html, json, pathlib, re, sys, datetime
root = pathlib.Path(__file__).resolve().parent.parent
lid = sys.argv[1]
md = (root / f"outreach/drafts/{lid}.md").read_text()
to = re.search(r"\*\*To:\*\*\s*(\S+@\S+?)[\s(]", md).group(1)
subject = re.search(r"\*\*Subject:\*\*\s*(.+)", md).group(1).strip()
body = md.split("\n---\n")[1].strip()
url = json.loads((root / "outreach/preview-urls.json").read_text())[lid]
body = re.sub(r"Here's how it looks on a computer and on a phone:\s*\n\s*\[desktop screenshot\] \[phone screenshot\]",
              "You can tap through it here, on your phone or computer:\n\n" + url, body)
body = body.replace("{PREVIEW_URL}", url).replace("**", "")
# Seasonal add-on for food businesses (December): a holiday pre-order form.
FOOD = {"restaurant", "cafe", "bakery"}
lead = next((x for f in sorted((root / "leads").glob("websites*.json")) for x in json.loads(f.read_text()) if x["id"] == lid), {})
if lead.get("niche") in FOOD and "holiday pre-order" not in body:
    what = "trays, pies or cakes" if lead.get("niche") == "bakery" else "party trays or catering"
    body = body.replace("\n\nIf you want it, it's $249",
        f"\n- for December: a holiday pre-order form, so customers can order {what} online and each order lands in your inbox\n\nIf you want it, it's $249", 1)
assert url in body and "[desktop" not in body and "{" not in body, "template not filled"
if "--sent" in sys.argv:
    p = root / "outreach/sent.json"; sent = json.loads(p.read_text())
    sent.append({"id": lid, "to": to, "subject": subject, "gmail_id": sys.argv[sys.argv.index("--sent") + 1],
                 "sent_at": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "replied": False, "followed_up": False})
    p.write_text(json.dumps(sent, indent=1)); print("logged", lid); sys.exit()
# HTML version
paras, out = body.split("\n\n"), []
for p in paras:
    p = p.strip()
    if p == url:
        out.append(f'<p style="margin:22px 0"><a href="{url}" style="background:#0e7c66;color:#fff;text-decoration:none;font-weight:bold;padding:12px 20px;border-radius:6px;display:inline-block">See your new website</a></p>')
    elif all(l.startswith("- ") for l in p.splitlines()):
        out.append("<ul>" + "".join(f"<li>{html.escape(l[2:])}</li>" for l in p.splitlines()) + "</ul>")
    elif p.startswith("Not interested"):
        out.append(f'<p style="font-size:13px;color:#667">{html.escape(p)}</p>')
    else:
        h = "<br>".join(html.escape(l) for l in p.splitlines())
        h = h.replace("$249 one-time", "<b>$249 one-time</b>").replace("alexanderlance-consulting.netlify.app",
            '<a href="https://alexanderlance-consulting.netlify.app">alexanderlance-consulting.netlify.app</a>')
        out.append(f"<p>{h}</p>")
htmlbody = '<div style="font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.55;color:#1d2433;max-width:640px">' + "".join(out) + "</div>"
print(json.dumps({"to": to, "subject": subject, "body": body, "html": htmlbody}, ensure_ascii=False))
