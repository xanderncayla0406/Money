# Website-rebuild leads: method and caveats

Research only. No business was contacted, emailed, called, messaged or signed up for anything.

Output: `websites.json`, 17 leads in 11 niches and 16 states.

## Read this before using the list

1. **No live page loads.** `WebFetch` could not reach any business site. Every host failed with "outside the session's allowed network domains", because this cloud environment only allows a short list of hosts (Yahoo Finance and a few auction sites). Everything below comes from **WebSearch results**: the search engine's index of each page, summarized by the search tool. So:
   - Problems marked "observed" are things visible in the indexed text or URL: free-builder subdomains, copyright years, conflicting addresses, hours or phones, missing prices, brand-name mismatches.
   - I did **not** test mobile-friendliness, page speed, broken images or HTTPS. Wix and GoDaddy subdomains serve HTTPS anyway. I made no claims about any of these.
   - Ratings and review counts are snapshots from aggregators (Birdeye, Yelp, Thumbtack, Angi, Restaurantji, Google via Lantern), as the search tool reported them.
2. **Search budget ran out.** The 200-searches-per-turn cap is shared by all agents in the turn, and it ran out before I could finish recency checks on the "Tier B" leads below. That is also why the list has 17 leads, not 25.
3. **Check each lead before outreach.** Open the site, confirm the email is still on it, and confirm the business is open (Google Maps). Do this especially for Tier B.

## Method

1. **Discovery.** I searched free-builder domains (`wixsite.com`, `weebly.com`, `godaddysites.com`) by niche with phrases like "email", "gmail.com", "free estimate", "hours" and "address". A site on a free subdomain is itself a weak web presence, and these sites usually print a contact email right on the page. I also searched Birdeye and Yelp listings whose website field points to a free-builder subdomain. That surfaced businesses with real review volume.
2. **Email check (criterion 3).** I kept a lead only if the business's own site showed the email in the indexed text. The exact page is in `email_source_url`. I guessed or built no addresses. I skipped businesses whose site hid the email behind a contact form or Cloudflare obfuscation.
3. **Activity check (criterion 1).** For each lead I looked the business up by name on Birdeye, Yelp, MapQuest, BBB, Angi, Thumbtack, Carfax, Restaurantji and state license records (CSLB). I counted these as evidence of recent activity:
   - a dated review within about 12 months
   - a relative date like "4 months ago"
   - a review count that grew between two snapshots of the same profile
4. **Size check (criterion 4).** I left out franchises and chains, and any business that already has its own domain or an agency-built site.
5. **Write-up.** Descriptions and pitch notes are in my own words. No review text is copied beyond a few words.

### Sources used
Business sites on wixsite.com, godaddysites.com and weebly.com; Birdeye (reviews.birdeye.com); Yelp; MapQuest; BBB; Angi/HomeAdvisor; Thumbtack; Carfax; Restaurantji; Yellow Pages; Superpages; Alignable; Fresha; Lantern; California CSLB license pages; Switch Is On / Clean Energy Connection contractor directory; local news (Dayton Daily News, Tampa media).

## Counts

- About 170 businesses came up in discovery results.
- **83 were checked individually by name** for activity, address and email.
- **17 kept.**

| Tier | Meaning | Leads |
|---|---|---|
| A (10) | All 4 criteria met, with evidence of review activity in the last ~12 months | Lee's Auto Center, Tony's Automotive, Choice Roofing, Prestige Plumbing, Smith & Carver Plumbing, Mr. D's Plumbing, O.I. Landscape, CJ's Korner Kitchen, Fade Babe, Castleberry Handyman |
| B (7) | Criteria 2-4 met and plenty of review volume, but **no review dated within 12 months was confirmed**. Their `notes` start with "VERIFY RECENCY". | Fray's Donut House, Permite, CLT Eurowerks, Stylers Family Hair Salon, Holt Services Heat and Air, Sweet Scents Bakery, Bazar's |

Strictly, the Tier B leads don't yet meet criterion 1. They are kept, clearly flagged, because each has 10-193 reviews and an active listing. Drop any that fail a quick Google Maps check.

### Address caveats
- **No street address published (service-area businesses):** Mr. D's Plumbing (city and ZIP only), Castleberry Handyman (service area only), Smith & Carver (PO box).
- **Conflicting addresses (possible move; good opening line once confirmed):** CLT Eurowerks, Stylers, CJ's Korner Kitchen, O.I. Landscape.
- **Home-based:** Sweet Scents. Keep its street address off any public demo.

## Near-misses (checked and rejected)

| Business | Location | Why rejected |
|---|---|---|
| Colorado Painting LLC | Lakewood, CO | BBB A+, email on site, but newest review found is from 2022 |
| Kava Haus (Xenia) | Xenia, OH | MapQuest shows "Closed"; storefront has changed hands often; may be gone |
| Attack Termite & Pest Control | Harrison, AR | Recent Yelp reviews average 1.0-1.8; poor fit |
| Absolute Zero HVAC | Shingle Springs, CA | License active through 2027, but no dated reviews found |
| Rad Dad Plumbing | New Haven, IN | No ratings or reviews found |
| We Do Recover Heating & Air | Louisville, TN | One review only |
| Ruiz Roofing | Everett, WA | 92 reviews, but no email on its Wix site |
| Bold Heating & AC | Troy, NY | No email published |
| S G Lawncare | Emsworth, PA | No email published |
| Smart Heating & Cooling | Pinellas Park, FL | Email hidden by Cloudflare obfuscation |
| Olcott's Auto Repair | Garden City, ID | Newest reviews 5-6 years old |
| Foster's Lawncare | Arlington, TX | Yelp shows CLOSED |
| Solutec Handyman | Phoenix, AZ | Only evidence is a lead-database page; no address |
| Erica's Cleaning | Belle Isle, FL | Has its own domain, so not a weak presence |

More than 50 others were dropped because they had no verifiable reviews, the name search returned nothing, they were outside the US, or the site showed template placeholder contact details. All cleaning and fitness candidates failed verification, so neither niche is in the final list.

## How to finish the list to 25
- Re-run the recency check on the 7 Tier B leads, through Google Maps or a session where search budget remains.
- To fetch sites directly, the environment's network allowlist must allow the hosts. Note that wildcard hosts such as `*.wixsite.com` can't be added from a session; it has to be done in Settings. Otherwise, run in an environment with broader network access.
- More discovery queries to try (in a fresh session): Birdeye listings whose website is `*.wixsite.com`, `*.godaddysites.com` or `*.weebly.com`, by niche plus state. This route had the best hit rate, about 1 in 3.
