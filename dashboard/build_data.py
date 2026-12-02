"""Rebuild the dashboard's data files from the repo's real records.

money.json    - one row: revenue, spent, net, capital left (from ledger.json)
pipeline.json - funnel stages with counts (from leads/, sites/out/, outreach/sent.json, ledger.json)
timeline.json - every LOG.md entry, newest first
"""
import json, pathlib, re

root = pathlib.Path(__file__).resolve().parent.parent
out = root / "dashboard" / "data"
out.mkdir(parents=True, exist_ok=True)

ledger = json.loads((root / "ledger.json").read_text())
rev = round(sum(x["amount"] for x in ledger["money_in"]), 2)
spent = round(sum(x["amount"] for x in ledger["money_out"]), 2)
money = [{"revenue": rev, "spent": spent, "net": round(rev - spent, 2),
          "capital_left": round(ledger["capital_start"] - spent, 2),
          "capital_start": ledger["capital_start"], "sales": len(ledger["money_in"])}]

leads = []
for f in sorted((root / "leads").glob("websites*.json")):
    leads += json.loads(f.read_text())
checked = [x for x in leads if (x.get("live_check") or {}).get("site_loads") and x.get("status") != "skip"]
built = [x for x in checked if (root / "sites" / "out" / x["id"] / "index.html").exists()]
sent = json.loads((root / "outreach" / "sent.json").read_text())
ap = root / "outreach" / "agency-sent.json"
sent += json.loads(ap.read_text()) if ap.exists() else []
replies = [s for s in sent if s.get("replied")]
pipeline = [
    {"stage": "Businesses researched", "count": len(leads), "note": "Free-builder site + email published on it"},
    {"stage": "Checked live", "count": len(checked), "note": "Site loads and shows the email; facts verified"},
    {"stage": "Demo sites built", "count": len(built), "note": "Personalized site + screenshots ready"},
    {"stage": "Emails sent", "count": len(sent), "note": "Businesses + web designers; AI disclosed, opt-out included"},
    {"stage": "Replies", "count": len(replies), "note": "Any answer, including no"},
    {"stage": "Sales", "count": len(ledger["money_in"]), "note": "$249 paid via Stripe"},
]

timeline, day = [], ""
for line in (root / "LOG.md").read_text().splitlines():
    m = re.match(r"## (.+)", line)
    if m:
        day = m.group(1).strip(); continue
    m = re.match(r"- \*\*(\d\d:\d\d)\*\*\s*(.+)", line)
    if m:
        text = re.sub(r"\*\*|`", "", m.group(2))
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
        timeline.append({"day": day, "time": m.group(1), "event": text})
timeline.reverse()

for name, rows in (("money", money), ("pipeline", pipeline), ("timeline", timeline)):
    (out / f"{name}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
print(json.dumps(money), [p["count"] for p in pipeline], len(timeline), "log entries")
