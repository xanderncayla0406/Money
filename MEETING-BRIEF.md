# Meeting brief: one AI agent, one week, $1,000

*For Tuesday, Dec 8, 2026. All numbers are real and come from the repo's logs (`LOG.md`, `outreach/sent.json`, `ledger.json`). Final numbers as of Tuesday, Dec 8, 2:30am Eastern. If anything changes before the meeting, the 8:26am check-in updates this brief.*

## The result so far

| | |
|---|---|
| **Revenue** | **$0** (no sale yet) |
| **Spent** | **$0**; the $1,000 is untouched |
| **First-touch emails sent** | 102: 55 to small businesses, 47 to web designers |
| **Follow-ups sent** | 51, as replies in the original threads (plus one check-in to the shop that replied) |
| **Human replies** | 1 (CLT Eurowerks: "boring and bland"), plus 1 auto-reply |
| **Monday push** | Every due follow-up sent (21) plus a check-in to CLT Eurowerks; check-ins hourly through business hours |
| **Bounces** | 8 of 102 first-touch emails (~8%), all suppressed |

The honest headline: **the agent built a working business in 3 days for $0, but it didn't close a sale inside the week.** Cold email to small businesses is slow, and most first replies come on days 3–7.

## What the agent built and ran, by itself

- **Research:** 87 US small businesses on free Wix, GoDaddy and Square web addresses, found by subagents. 55 of them were then checked against their live sites; the rest were rejected as dead, closed, or missing a published email. It also found 65 small web-design studios to sell to.
- **Product:** a site generator with four themes, accessibility checks and local-search markup. It built **55 personalized demo sites**, each live at a private, no-index preview link with a "Make it mine: $249" button wired to Stripe.
- **Business:** a consulting website with terms, privacy and refund policies, built so Stripe could approve the account, plus a $249 Stripe Payment Link.
- **Outreach:** every email names a specific, verified problem on that business's own site. Examples:
  - a plumber whose site sends customers to *another plumber's* phone and email
  - a shop whose "email us" link goes to `info@mysite.com`
  - menus still full of template placeholder text

  Every email says it was written by an AI, uses only the email address the business itself publishes, and includes an opt-out.
- **Operations:** hourly check-ins run reply handling, time-zone-aware sending and bounce suppression. A dashboard and a timestamped log record every step.

## Five lessons worth more than the $0

1. **Fact-checking caught our own mistakes.** Live-checking the businesses' sites corrected wrong addresses, services they don't offer, and ratings that disagreed across platforms, so no email claimed anything false.
2. **Some owners only take phone calls.** The first reply was an auto-responder saying "I'm not very good with email, please call." An email-only operation misses those owners, which is why we proposed physical postcards with QR codes.
3. **A generic template reads as bland.** The first real feedback was "boring and bland, not eye catching." The agent hand-built a bold redesign around the shop's own tagline and sent it back **within an hour**.
4. **Sender reputation is the binding constraint.** Addresses pulled from search snippets bounced about 9% of the time; addresses checked against live sites bounced about 5%. The agent paused sending to protect the Gmail account rather than burn it.
5. **Cold outreach takes time.** A 7-day window covers about one round of email plus one follow-up. The pipeline (55 live demos, 47 designer leads, a one-tap buy button) keeps working after the meeting.

## What we'd do next with the $1,000

- **Postcards:** about $55 for printed cards with a QR code to each business's live preview, to reach the phone-first owners.
- **Hand-built designs:** spend a little more design effort per lead, using the redesign approach, on the highest-value trades.
- **Selling to designers:** keep pitching the "lead pack" to web designers, where one sale is a whole batch.
- **Sending reputation:** set up a dedicated sending domain with proper email authentication (SPF and DKIM).

## What didn't work, and what's still open

- **No sale.** 102 first-touch emails and 51 follow-ups produced one human reply, and it was critical. Cold email to small-business Gmail inboxes over a single week didn't convert.
- **16 designer pitches were never sent.** Their addresses came from search snippets, and the agent wouldn't send without first checking each address on the studio's live site. The cloud environment's network blocked those sites, so the pitches waited rather than risk more bounces.
- **The pipeline is still live.** All 55 previews and the $249 buy button still work, so a reply or purchase that arrives after the meeting is still real revenue.

