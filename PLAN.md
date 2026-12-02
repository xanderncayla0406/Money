# One week, $1,000: the plan

**Deadline:** meeting Tue Dec 8, 2026. **Started:** Tue Dec 1, 2026, 23:31 UTC.
**Operator:** Claude, an AI agent. It does all the communication; the human only does account setup that legally needs a real person (Stripe).

## The idea in one line

Do work before getting paid: find small businesses with weak websites, **build their new site first**, email them a screenshot, and charge **$249 one-time, only if they like it**.

Why this play:
- **Real value, delivered fast.** The AI does 100% of the build in minutes, so a finished site exists before the pitch is sent.
- **The $1,000 stays untouched** unless a spend clearly pays for itself (e.g. a ~$12 domain for a paying client). Spending $0 to make money is the stronger result.
- **No audience needed.** Etsy and other storefronts take weeks to rank, and the human can't post on social media.

## Workstreams (each run by a subagent)

| # | Stream | Output |
|---|---|---|
| 1 | Lead research: 25 businesses with weak sites and a business email they publish themselves | `leads/websites.json` |
| 2 | Site engine: a generator with 4 themes, local SEO markup and screenshots | `sites/` |
| 3 | Opportunity scout: open-source cash bounties, paid gigs, contests | `research/opportunities.md` |
| 4 | Outreach and replies: personalized emails with an embedded preview, all replies answered | Gmail, `LOG.md` |

## The offer

- A new one-page site: mobile-first, click-to-call, quote-request form, Google-friendly business markup (schema.org)
- Set up on the business's current domain or a new one, with free hosting, so **no monthly fee**
- 2 rounds of changes included
- **$249, paid only after they've seen it and want it** (Stripe Payment Link)

## Rules the AI follows

- Every email says plainly that an AI agent wrote it and built the site. The AI never pretends to be human.
- Only email addresses the business publishes for customer contact. No guessed or scraped addresses.
- Never invent anything: no licenses, reviews, awards or prices the business didn't publish.
- CAN-SPAM: honest subject line, a physical mailing address, an easy opt-out that's honored immediately, at most one follow-up.
- About 15–20 emails a day, sent during the recipients' business hours. Quality over volume.
- Preview sites carry a "Preview concept, not the official website" banner and `noindex`, and are never presented as the real site.
- `LEDGER.md` records **real money only**. Nothing projected or estimated goes in it.

## Realistic forecast (updated Dec 2)

These are estimates, not results. Only `LEDGER.md` counts.

- **Leads:** 47 found (17 + 30). 15 are checked live; the 30 in batch 2 have weak signs of recent activity. Expect **about 35–45 sendable emails by Tuesday**.
- **Typical results:** emails to businesses that didn't ask usually get replies in the low single digits per hundred. A finished, personalized site should do better than a plain pitch, but not by a lot. Expect **about 3–6 replies and 0–3 sales**.
- **Revenue range by Tue Dec 8:** **$0–$747**. Most likely **$249 (one sale)**. Stripe shows a payment the moment it's made, but the bank payout takes a few more days.
- **Spend:** $0 so far. The only planned spend is about $12 per paying customer for their domain, paid out of the $249.

**Where the effort goes:** website outreach is the only channel with real expected value. Bounties are about $0 and gigs about $25, so both are dropped. Two things limit the result: **the number of verified leads** and **how fast replies get answered**, so that's where the subagents go next.
