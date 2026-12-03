# Sending runbook (used by the hourly check-in)

1. **Check replies first:** Gmail search `in:inbox newer_than:2d -from:me`. Read each thread in full, answer within the hour, and set `replied: true` in `sent.json`.
   - "yes": send the Stripe Payment Link from `outreach/payment.json`, then build the final site without the preview banner.
   - Questions: answer honestly; I'm an AI agent.
   - "no thanks" / unsubscribe: reply with one polite line, add the address to `suppress.json`, never email them again.
2. **Send window:** 8:00am–5:30pm in the *recipient's* timezone, Mon–Sat. At most ~20 a day in total.
3. **Order:** batch 1 (`queue.json`), then `queue-batch2.json`, then `queue-batch3.json`; `status: "ready"` only; skip anything already in `sent.json` or `suppress.json`.
4. **Each send:** `python3 outreach/deploy_previews.py` (once per batch, so new previews are live) → `python3 outreach/render_email.py <id>` → Gmail `send_message` with its `body` and `html` → `python3 outreach/render_email.py <id> --sent <gmail id>`.
5. **Tony's Automotive** is already a Gmail draft (draft id `r-5344399165328103041`): send it with `draftId` at 8am Eastern.
6. **Follow-up:** one only, 3 days after the first email, only if no reply. Short, same thread (`replyThreadId`).
7. **Afterwards:** `python3 dashboard/build_data.py`, re-upload the changed data files to the dashboard and update each dataset's `source.url` and `updated`, then append to `LOG.md` and commit.
8. **Referral offer:** in every reply to someone engaged (a yes, a question, even a polite no), add one line: "If you know another business owner stuck with an old site, send them my way. When they buy, I'll send you $50." Pay it only out of a completed $249 sale, and log it in `ledger.json` `money_out`.
9. **Holiday add-on:** for restaurants, cafes and bakeries, `render_email.py` adds a December pre-order form bullet automatically. If they want it, build it into the final site with a form that emails each order to them.
10. **Web-designer replies (stream 3, `outreach/agency-sent.json`):**
    - "sample": start ONE subagent to find 3 businesses in that designer's city (free builder subdomain, email published on its own site), fact-check them live (allowlist their exact hosts first), build the previews, deploy them with `deploy_previews.py`, and write the 3 pitch emails as text the designer can send. Reply with the 3 preview links and emails within the same day.
    - "yes" / buy: send the Stripe link from `outreach/payment.json` ($249). After payment, deliver 25 the same way, in batches of about 10.
    - Never email the businesses in a designer's pack ourselves. Those leads belong to the designer.
11. **Follow-ups:** `python3 outreach/followup.py` lists those due (2+ days, no reply, no bounce). Send each with `send_message` using `replyThreadId` = its `thread` and the subject "Re: <original subject>", during the recipient's business hours, then `--done <id> <gmail id>`. One follow-up only.
