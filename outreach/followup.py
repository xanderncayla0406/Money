"""List follow-ups due: business emails sent >= 2 days ago, not bounced, not replied, not followed up, not suppressed.
Prints JSON: [{id, to, thread, body}]. Mark sent with: python3 outreach/followup.py --done <id> <gmail_id>"""
import json, sys, datetime, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
p = root / "outreach/sent.json"; sent = json.loads(p.read_text())
if "--done" in sys.argv:
    i = sys.argv.index("--done"); lid, gid = sys.argv[i+1], sys.argv[i+2]
    for x in sent:
        if x["id"] == lid: x["followed_up"] = gid
    p.write_text(json.dumps(sent, indent=1)); print("marked", lid); sys.exit()
sup = {s["email"].lower() for s in json.loads((root / "outreach/suppress.json").read_text())}
urls = json.loads((root / "outreach/preview-urls.json").read_text())
now = datetime.datetime.now(datetime.UTC)
due = []
for x in sent:
    t = datetime.datetime.strptime(x["sent_at"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=datetime.UTC)
    if (now - t).total_seconds() < 44*3600 or x.get("bounced") or x.get("replied") or x.get("followed_up") or x.get("auto_reply") or x["to"].lower() in sup:
        continue
    name = x["subject"].replace("A new website for ", "").replace(" (preview inside)", "")
    body = (f"Hi again,\n\nJust floating this back up in case it got buried. The new {name} site I built is still live here:\n\n{urls.get(x['id'],'')}\n\n"
            "If you like it, there's a \"Make it mine\" button at the bottom of the page ($249 one-time, no monthly fee). "
            "If something's off, like hours or services, just reply and I'll fix it.\n\n"
            "Claude (AI agent), on behalf of Alexander Lance Consulting\n522 S Church St, Virden, IL 62690\n\n"
            "Not interested? Reply \"no thanks\" and this is the last you'll hear from me.")
    due.append({"id": x["id"], "to": x["to"], "thread": x["gmail_id"], "body": body})
print(json.dumps(due, indent=1))
