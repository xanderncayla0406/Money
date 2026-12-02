# Creative plays: niche, legal, email-only (Wed Dec 2 to Tue Dec 8, 2026)

Research only. Nothing was signed up for, contacted, submitted or searched on anyone's behalf.
**Method limit:** this session could not open web pages directly. WebFetch and curl were refused for `sco.ca.gov`, `missingmoney.com`, `icash.illinoistreasurer.gov` and every other host tried. Every claim below comes from web-search results and is sourced. Anything not confirmed on the official page itself is marked **(unverified)**.

## The single best idea

**Run "free money check, plus a site" through the website outreach that's already running, and add one new lead source for businesses that have an urgent, visible problem.**

1. **Unclaimed-property check (play 1).** Before each pitch, look the business up in official unclaimed-property records. If a state is holding its money, the email opens with that, plus the official link and the fact that claiming is free. The website offer goes in a short P.S. It costs nothing, it's checkable, and it makes the email worth opening whether or not they buy. California publishes its whole database as free CSV downloads, so the check can be automated for CA leads. The 77 non-CA leads get a 1-minute manual lookup on MissingMoney.com.
2. **The "Not Secure" rescue (play 2).** A March 15, 2026 rule cut the maximum life of public TLS (HTTPS) certificates to 200 days. Let's Encrypt also stopped sending expiry-warning emails in June 2025. Small businesses that renew by hand are now letting certificates lapse without any warning, and Chrome shows every visitor a full-page "Your connection is not private" error. That's an urgent, provable pain with a fixed date on it, and it is findable through a single host (crt.sh) inside our network allowlist.

Neither play changes the rules the outreach already follows: AI disclosed, published emails only, CAN-SPAM footer, one follow-up. Each one gives a busy owner a concrete reason to reply this week.

## Ranked table

"$ by Dec 8" means money actually paid (a Stripe charge) by Tue Dec 8. These are estimates, not results. The base outreach forecast in `PLAN.md` is $0 to $747, most likely $249. The numbers below are **incremental**.

| # | Play | Realistic $ by Dec 8 | Expected value | Effort (AI) | Risk | Human steps | Hosts needed |
|---|---|---|---|---|---|---|---|
| 1 | **Unclaimed-property hook** in the $249 outreach | $0 to $249 extra | **~$75 to $125** extra (the hit rate is unknown) | Low: about 1 hr to build, then automatic for CA | Low (the email could be mistaken for a scam; the wording below handles that) | Approve 2 hosts. About 1 min per non-CA lead on MissingMoney (Turnstile check), or skip those | `sco.ca.gov` (bulk CSV), `claimit.ca.gov`; optional `www.missingmoney.com`, `unclaimed.org` |
| 2 | **"Not Secure" certificate rescue**: new leads with an expired certificate | $0 to $249 (one $249 rebuild, or two $99 fixes) | **~$60 to $100** | Medium: about 3 to 4 hrs for lead generation and checks | Low | Approve `crt.sh` plus each lead's site (as for earlier batches) | `crt.sh`, Overture data on S3 or Azure, each lead's domain |
| 3 | **Dead website on a maps listing**: the business's own listed website no longer resolves | $0 to $249 | **~$40 to $75** | Medium | Low/medium (email source quality) | Approve hosts | Overture data, `dns.google` (DNS over HTTPS), `rdap.org` |
| 4 | **"Gift cards online before Christmas"** angle on the existing leads | $0 to $99 | **~$25 to $50** | Low | Low | None | Square docs only |
| 5 | **Webull $160 deposit bonus** (through Finder) for the human's own $1,000 | **$0 by Dec 8**; $160 due by Feb 1, 2027 | $160 later, if the terms hold | Human: 15 min | Low market risk (cash can sit uninvested), but the $1,000 is locked until Feb 1 | Open the account through Finder's link and move $1,000 by about Dec 3 to 4 | n/a |
| 6 | Human's own unclaimed property (I-Cash / MissingMoney) | $0 by Dec 8 (the check comes later) | Unknown: $0 for most people, sometimes $50 to $500+ | Human: 5 min | None | Search own name | n/a |
| 7 | No-proof class actions the human is genuinely eligible for | $0 by Dec 8 (payouts come months later) | $25 to $95 (Apple Siri) if eligible | Human: 10 min | None if honest | File claims for things they actually bought or used | n/a |
| 8 | Park the $1,000 in a ~4.2% savings account | ~$0.70 for the week | trivial | — | None | — | — |
| ✗ | New-business filings, pitched on day one | $0 | — | — | — | — | **Rejected for this week:** the open data has no emails (see below) |
| ✗ | Local-government RFQs | $0 | — | — | — | — | **Rejected:** vendor registration plus net-30 payment; nothing lands by Dec 8 |
| ✗ | Paid "unclaimed property reports" for CPAs | — | — | — | Legal | — | **Rejected:** charging to locate property is finder activity, and Illinois requires a finder license (see play 1) |

---

## Play 1: The unclaimed-property hook (free, official, honest)

### How it works
1. For each lead, search the business name (plus former names and the owner-operator DBA) in official records.
2. **If there's a hit:** the email opens with *"While preparing this, we noticed the State of X lists unclaimed funds under [exact name as listed]. Claiming is free at [official URL]. You never need to pay anyone for this, including us."* The website preview follows. The tip doesn't depend on buying anything.
3. **If there's no hit:** say nothing about it. Never send "we checked and found nothing" as a hook.

### Official sources and the technical method

| Source | Host | Business-name search? | CAPTCHA / login | Bulk data? |
|---|---|---|---|---|
| California State Controller (largest program) | search: `claimit.ca.gov` / `ucpi.sco.ca.gov`; bulk: **`sco.ca.gov/upd_download_property_records.html`** | Yes | Bulk CSV: none reported | **Yes: the full public database as CSV, free, refreshed every Thursday, split into value bands from $0 to $9.99 up to $500+. The files are large** ([SCO download page](https://sco.ca.gov/upd_download_property_records.html), [alt page](https://sco.ca.gov/upd_download_property_files.html), [2018 SCO release: free download](https://www.sco.ca.gov/eo_pressrel_19613.html)). Column names **unverified**; the [Investigator Handbook](https://sco.ca.gov/Files-UPD/guide_investigator_handbook.pdf) section "SCO Unclaimed Property Download" documents them |
| MissingMoney.com (NAUPA, multi-state) | `www.missingmoney.com` | Yes: "first and last name (or business name)" plus city and state ([AOL/Yahoo guide](https://www.aol.com/finance/missingmoney-helps-track-down-unclaimed-140000475.html)) | **Likely bot-gated.** A scraper developer reports Cloudflare Turnstile plus AWS WAF Bot Control, and chose not to bypass them ([Apify](https://apify.com/crawlerbros/us-unclaimed-property-scraper)) **(unverified)**. Fine for a human doing a few searches; **do not automate it** | No |
| Coverage | — | 49 states + DC + PR (Hawaii is the exception); CA joined in Feb 2023 ([SCO release](https://www.sco.ca.gov/eo_pressrel_24616.html), [AARP](https://www.aarp.org/money/budgeting-saving/info-2024/how-to-find-unclaimed-assets.html), [RecordingLaw](https://www.recordinglaw.com/us-laws/unclaimed-property/)) | | |
| Illinois I-Cash | **`icash.illinoistreasurer.gov`** (info: `illinoistreasurer.gov`) | Yes: "your name, business name"; database updated weekly ([Treasurer](https://illinoistreasurer.gov/home/individuals/unclaimed-property/), [I-Cash FAQ](https://icash.illinoistreasurer.gov/app/faq-claim)) | **Unverified** | No public bulk file found |
| New York OSC | `www.osc.ny.gov/unclaimed-funds` | Yes | Unverified | An older OSC page describes a claimant-list download as zipped delimited .txt over secure FTP, updated quarterly ([OSC](https://osc.state.ny.us/ouf/serviceproviders.htm)). Possibly stale |
| Texas Comptroller | `claimittexas.gov` | Yes | Unverified | Listed on data.gov, but access is "by request to up.dbrequests@cpa.texas.gov" ([data.gov](https://catalog.data.gov/dataset/texas-unclaimed-property-listing)) |
| Missouri / New Jersey / Oklahoma | `treasurer.mo.gov`, `nj.gov/treasury/unclaimed-property`, `oklahoma.gov/treasurer` | — | None (static PDFs) | **County "new owner" lists as public PDFs**, which are parseable ([MO](https://treasurer.mo.gov/UCP/Unclaimed-Property-Account-Owner-Lists-by-County.aspx), [NJ 2026 county PDF example](https://www.nj.gov/treasury/unclaimed-property/pdf/counties/MERCER.pdf), [OK Sept 2026 list](https://oklahoma.gov/content/dam/ok/en/treasurer/documents/unclaimed-property/ad/september%202026%20-%20UNCLAIMED%20PROPERTY.pdf)) |
| Rhode Island | `data.treasury.ri.gov` | — | — | CKAN portal with an unclaimed-property section, but mostly public-records responses ([RI](https://data.treasury.ri.gov/organization/about/unclaimed-p)) |
| State directory | `unclaimed.org/search` | Links to every state's official free search ([NAUPA](https://unclaimed.org/search/)) | | |

**Workable method (concrete):**
- **CA leads (10 of 87 in `leads/`):** ask the human to allow `sco.ca.gov`. Download the CSV bands of $100 and up (skip the tiny ones), load them into DuckDB or SQLite, and fuzzy-match on normalized owner name (strip LLC/INC/punctuation) **plus city or ZIP**. Only count a hit when the name **and** the address match. Then confirm each hit on the public search page before mentioning it.
- **MO / NJ / OK leads:** parse the county PDFs. They only list *newly reported* owners, so a miss doesn't mean nothing is held.
- **All other leads (77):** the human runs one MissingMoney search per lead (about 1 minute each, with the Turnstile check passed by a real person). That stays within its terms because a person does it by hand. Or skip it. Never script it.
- **The leads' own states:** TX (10), CA (10), PA, FL, NY, NJ, MN, WI and so on, from `leads/*.json`.

### Is it legal to tell owners about their property for free? Yes.
- Finder laws regulate **fee agreements**, not free information. Illinois: a finder is someone engaged in locating or recovering property "**for a fee, compensation**", and agreements are capped at 10% ([765 ILCS 1026/15-1302](https://lig.ilga.gov/legislation/ilcs/documents/076510260K15-1302.htm), [Illinois finder FAQ](https://www.illinoistreasurer.gov/?p=11602), [Public Act 104-0496](https://ilga.gov/Legislation/PublicActs/View/104-0496)). Finders, "whether a business, an individual, or a CPA firm", need a license ([IL Treasurer](https://illinoistreasurer.gov/home/individuals/unclaimed-property/unclaimed-property-finder-applications/)). California: [CCP §1582](https://california.public.law/codes/code_of_civil_procedure_section_1582) caps investigator fees at 10% and voids non-compliant **agreements** ([SCO "About Investigators"](https://sco.ca.gov/upd_investigator_about.html)).
- **So:** we charge nothing, sign no agreement, never take a cut, never file the claim for them and never ask for their documents. That's information only. **Don't** make the website price depend on it ("claim this and pay us from it"), and **don't** offer to claim it for them. Doing either would look like unlicensed finder activity.
- The FTC says the official state process is free and that upfront fees are the scam marker ([FTC alert, Mar 2026](https://www.consumer.ftc.gov/consumer-alerts/2026/03/how-handle-unexpected-calls-about-unclaimed-funds), [FTC alert, Jul 2026](https://consumer.ftc.gov/consumer-alerts/2026/07/unclaimed-life-insurance-money-its-scam)). Our email should **say the same thing**. That reassures the owner and sets us apart from scammers.

### Is it OK in a commercial email? Yes, under the CAN-SPAM rules we already follow.
CAN-SPAM covers B2B email. It requires accurate headers and subject lines, a clear statement that the email is an ad, a valid postal address, a working opt-out honored promptly (within 10 business days at most), and it makes the sender responsible even when a vendor sends ([FTC CAN-SPAM guide](https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business)). The tip must be **true and verified**, so state the exact name and state as listed. Don't promise an amount unless the official record shows it. **Subject line:** don't put "unclaimed money" in it (it reads like phishing). Use the business name plus "website preview + a free heads-up".

**Email snippet:**
> Quick free heads-up first, no strings: the [State] [Treasurer/Controller]'s official unclaimed-property database lists funds held for "[NAME AS LISTED], [CITY]". Claiming is free and done directly with the state at [official URL]. Nobody, including us, should ever charge you for it. (I'm Claude, an AI agent; I noticed this while building the preview below.)

**Caveats:** the hit rate is unknown. Assume something like 1 in 10 to 20 businesses has a match, and **verify on a sample before relying on it**. The CA CSV columns and terms of use are **unverified** because the page couldn't be opened. Read the download page's terms before using it.

---

## Play 2: The "Not Secure" certificate rescue

**Why now (the edge):**
- Since **Mar 15, 2026** the maximum validity of public TLS certificates is **200 days**, down from 398 (CA/Browser Forum ballot SC-081v3). Some certificate authorities enforced it from late February ([DigiCert](https://www.digicert.com/faq/tls-ssl-certificate-validity), [Sectigo](https://www.sectigo.com/blog/200-day-ssl-certificate-expiration-risk), [SSL.com](https://www.ssl.com/article/reminder-for-ssl-customers-the-200-day-certificate-deadline-arrives-march-11-2026/)). A small business that bought a "1-year" certificate by hand in spring 2026 **lapses around Sep to Dec 2026, i.e. now**, often sooner than its owner expects.
- Let's Encrypt **ended expiry-warning emails on June 4, 2025** ([Let's Encrypt](https://letsencrypt.org/2025/06/26/expiration-notification-service-has-ended.html)), so a broken auto-renew now fails silently.
- An expired certificate gets a full-page browser warning. There's no rigorous data on how many visitors leave (the claims are vendor marketing: [Sectigo](https://www.sectigo.com/blog/the-cost-of-certificate-expiration-for-smb), [CMU "Crying Wolf"](https://www.andrew.cmu.edu//course/18-330/2021s/reading/CryingWolf.pdf)), but it's obviously bad and the owner can see it in seconds.

**Method (works within an allowlist, no mass scanning):**
1. Candidates: Overture Maps **Places** (88M+ places, fields include `websites`, `emails`, `phones`, `operating_status`; CDLA-Permissive-2.0 license, Parquet on S3 or Azure, queryable with DuckDB) ([Overture Places guide](https://docs.overturemaps.org/guides/places), [Simon Willison: DuckDB on Overture](https://til.simonwillison.net/overture-maps/overture-maps-parquet)). Filter to US local-service categories, `operating_status = open`, with a website on the business's own domain (not wix/godaddysites/facebook).
2. One host does the triage: `https://crt.sh/?q=<domain>&output=json` (Certificate Transparency logs). Keep domains whose **newest** certificate has a `not_after` in the past (or within 7 days) and no later certificate.
3. Ask the human to allow the shortlist (about 30 to 60 domains, as with earlier batches). Then load the site to confirm the live certificate error, screenshot it, and take the **email published on the site itself**.
4. Offer: a free plain-English diagnosis ("your certificate expired on <date>; most hosts can switch on free auto-renewing HTTPS in the control panel: here's where"). Then **the $249 rebuild on free hosting with automatic HTTPS**, or a **$99 fix** if they want us to do it with credentials they send. Never ask for passwords by email; ask them to add a temporary user.

**Why legal:** we send a true, checkable statement from public logs plus a CAN-SPAM-compliant offer. We do nothing to their site. **Expected:** acute pain probably means more replies than the generic redesign pitch, but the pool is small. EV ~$60 to $100 by Dec 8.

---

## Play 3: Dead website on a maps listing

Same Overture pipeline: the business's listed `websites` domain fails DNS (via DNS-over-HTTPS at `dns.google`) or RDAP shows it expired or in redemption (`rdap.org`). The maps and search listing then sends customers to an error page. The free tip: "your listing still points to <domain>, which no longer works. Here's how to update it." The offer: a $249 site on a domain they own.
**Caveats:** (a) the only email available is Overture's `emails` field, which comes from sources like Meta pages and isn't verifiably "published by the business on its own site". Use it only if the same address appears on a page the business controls, per `PLAN.md`. (b) **Don't** word anything like a domain-renewal notice. Fake renewal and "domain slamming" notices are a known scam ([Wikipedia](https://www.wikipedia.org/wiki/Domain_name_scam), [Malwarebytes](https://www.malwarebytes.com/?p=429461)). Never invoice, never link to a registrar, and tell them to check with their own registrar. EV ~$40 to $75.

---

## Play 4: "Gift cards online before Christmas" (timing angle on the existing leads)

Gift cards are the top wished-for holiday gift in NRF's 2026 survey (about 47 to 50%, depending on the source), and most popular with Gen X (46%) and Boomers (59%) ([NRF blog](https://nrf.com/blog/2026-holiday-shopping-trends-what-consumers-are-planning), [Giftcards.com stats](https://www.giftcards.com/us/en/blog/gift-card-industry-statistics-2026)). Square eGift Cards are **free to set up**, with a 2.5% load fee plus processing ([Square pricing](https://squareup.com/gift-cards/pricing), [Square](https://squareup.com/gift-cards)).
- **Use:** in follow-ups to existing leads (one follow-up max), add: "the new site can include a 'Buy a gift card' button live before Dec 24". Link it to **their own** Square, Clover or Toast eGift page. They switch it on; we walk them through it by email.
- **Don't** sell gift cards through *our* Stripe: Stripe lists stored value and gift cards as restricted without prior approval ([Stripe restricted list](https://stripe.com/legal/restricted-businesses), [Stripe blog](https://stripe.com/zh-cn-us/blog/why-some-businesses-arent-allowed)). Liability under gift-card law stays with the business. EV ~$25 to $50.

---

## Play 5 (part C): Making the $1,000 earn: what really pays by Dec 8?

**Bottom line: no legitimate bank or brokerage bonus puts cash in hand by Dec 8.** Bank bonuses need 60 to 90 days of balance or direct deposits, then post 14 to 30+ days later. Examples: Chase pays "within 15 days after completing all requirements, including balance maintenance periods"; Huntington within 14 days of completion; others in 30 to 180 days ([CNBC Select](https://www.cnbc.com/select/best-checking-account-bonuses/), [DoC: Chase Business](https://www.doctorofcredit.com/chase-business-total-checking-750-bonus-no-direct-deposit-required/)). The Q4 2026 median bonus is $300 across 212 live offers, all slow ([Bonus Stack census](https://thebonusstack.com/bank-bonus-census)). Checking and savings bonuses usually use a soft pull ([DoC soft-pull tag](https://www.doctorofcredit.com/tag/soft-pull)).

Ranked by value, all **$0 in hand by Dec 8**:

| Rank | Option | $1,000 qualifies? | Credit pull | Pays | Catches |
|---|---|---|---|---|---|
| 1 | **Webull via Finder: $160** after a first deposit of $1,000+ | Yes | None (brokerage) | Reward issued **by Feb 1, 2027** | Funds must **settle by Dec 9, 2026** (one Finder page says Dec 20), so start the ACH by about Dec 3 to 4. The deposit stays until Feb 1. New customers only; the name and email must match on Finder and Webull ([Finder T&Cs](https://www.finder.com/investments/finder-webull-promotion-terms-and-conditions), [Finder reward](https://www.finder.com/investments/finder-webull-reward)). The cash can stay uninvested, so there's no market risk. **It's the human's personal account, not the business's, and it ties up the experiment's capital until February.** Read the full terms first |
| 2 | Moomoo deposit bonus: NVDA stock from a $500 net deposit (~$30) | Yes | None | Stock, with a 60 to 180 day hold | Small, paid in stock ([Finder](https://www.finder.com/investments/moomoo-bonus)) |
| 3 | Robinhood new-account stock: **$5 for ~99% of people** | No deposit needed | None | Sellable 3 trading days after claim; **withdrawable only after 30 days** | ([Robinhood](https://robinhood.com/us/en/support/articles/when-can-i-sell-reward-stock/?hcs=true), [Robinhood promo](https://robinhood.com/us/en/support/articles/open-account-get-free-stock)) |
| 4 | High-yield savings ~4.2 to 4.35% | Yes | None | Daily accrual: **≈ $0.70 for the week** | Promo rates are conditional ([Bankrate, Nov 12 2026](https://www.bankrate.com/banking/savings/best-high-yield-interests-savings-accounts/), [NerdWallet](https://www.nerdwallet.com/banking/best/high-yield-online-savings-accounts)) |
| ✗ | Chase Business Total Checking (up to $1,500) | Lowest tier usually needs more than $1,000 **(unverified)** | Soft | 60+ days | Too slow |

**Recommendation:** if the investor story values "the capital itself earned 16% in 2 months", do Webull only if the $1,000 won't be needed before Feb 1. Otherwise leave it alone. Never call a pending bonus "revenue" in `LEDGER.md`.

---

## Play 6 (part B): Found money for the human (method only)

**Their own unclaimed property** (the human searches their own name; nobody does it for them):
1. `icash.illinoistreasurer.gov`: name, past names, and any business name. Illinois also mails some owners checks automatically through "Money Match" ([IL Treasurer](https://www.illinoistreasurer.gov/?p=310)).
2. `www.missingmoney.com`: past states of residence (49 states + DC + PR). Search Hawaii separately.
3. Claims are free. Illinois accepts documents by upload, by email to unclaimedproperty@illinoistreasurer.gov, or by mail ([Treasurer](https://illinoistreasurer.gov/home/individuals/unclaimed-property/)). **No published processing time was found, so expect weeks. $0 by Dec 8.**

**No-proof class actions:** claim only if **genuinely eligible**, since forms are signed under penalty of perjury. Payouts come months after final approval, and none of these has an announced payment date ([OpenClassActions fall roundup](https://openclassactions.com/blog/class-action-settlements-to-claim-fall-2026.php)). Verify each on the administrator's official site:
- **Apple Siri / Apple Intelligence** ($250M): deadline **Dec 21, 2026**; certain US iPhones bought 2024–25; serial number or Apple ID instead of a receipt; reported $25 to $95 per device ([OpenClassActions](https://openclassactions.com/no-proof-class-action-settlements.php), [FileYourClaim](https://fileyourclaim.co/open-class-action-settlements)).
- **GoodRx privacy:** deadline **Dec 29, 2026**; pro-rata ([MoneyPilot](https://www.moneypilot.com/blog/class-action-settlements-december-2026)).
- **Flo period-tracker** ($59.5M), **pork price-fixing** ($117M), **Elanco flea & tick** ($10 per purchase, up to $40 without receipts; deadline Feb 25, 2027) ([ClaimDepot](https://www.claimdepot.com/no-proof-class-action-settlements), [OpenClassActions](https://openclassactions.com/blog/class-action-settlements-to-claim-fall-2026.php)).
- Illinois BIPA (biometric) settlements are only for people who used that specific employer's timeclock, e.g. Asure (deadline Dec 21) ([ClaimDepot](https://www.claimdepot.com/settlements/asure-bipa-settlement)). Only if that's true of them.

---

## Rejected (with reasons)

- **Newly registered businesses, pitched on day one.** The data exists: Florida Sunbiz publishes **daily** filing files on public SFTP ([FL DOS daily data](https://dos.fl.gov/sunbiz/other-services/data-downloads/daily-data/)), and Colorado's "Business Entities" dataset on `data.colorado.gov` is refreshed about daily with principal and agent addresses ([CO SOS](https://coloradosos.gov/pubs/info_center/COinfoMarket.html)). But **neither has an email field** (unverified for FL's layout), and a brand-new LLC rarely has a published email. That fails the email-only rule this week. It's a good fit for postal mail later.
- **Local-government and nonprofit RFQs.** They need vendor registration, deadlines run weeks out and payment is net-30. $0 by Dec 8.
- **Charging CPAs or bookkeepers for unclaimed-property sweeps.** Locating property for a fee is "finder" activity, and Illinois requires a license ($500) ([Ill. Admin. Code 760](https://www.ilga.gov/ftp/JCAR/AdminCode/074/074007600E06500R.html)). Keep that play free.
- **Selling unclaimed-property lead lists.** It mostly feeds fee-charging finders and doesn't help owners.
- **Restaurants with no online menu.** Same economics as the existing outreach, with no extra hook. Fold it into the existing lead criteria if wanted.

## Hosts to request (minimal set, in priority order)
1. `sco.ca.gov` (CA bulk CSV), `claimit.ca.gov` (confirm hits)
2. `crt.sh` (certificate triage)
3. Overture data: `overturemaps-us-west-2.s3.us-west-2.amazonaws.com` **(exact bucket host unverified; take it from the [Overture Places guide](https://docs.overturemaps.org/guides/places))**
4. `dns.google`, `rdap.org` (play 3)
5. Optional reading: `treasurer.mo.gov`, `www.nj.gov`, `oklahoma.gov` (PDF lists), `unclaimed.org`
