# Site generator

Turns business records (JSON) into polished, single-file websites for small local businesses, plus screenshots for outreach.

- `generate.py`: Python 3, standard library only. Writes `out/<id>/index.html`.
- `screenshot.js`: Playwright. Writes `desktop.png`, `mobile.png` and `desktop-full.png` next to each page.
- `samples/`: clearly fictional test businesses (`samples.json` has 3, `more-samples.json` covers the other themes and a mostly-null record).

## Quick start

```bash
# build previews (banner + noindex) for every business in a file
python3 sites/generate.py sites/samples/samples.json --preview

# screenshot one site, or every site in sites/out
node sites/screenshot.js sites/out/sample-plumbing-co
node sites/screenshot.js sites/out
```

Open `sites/out/<id>/index.html` directly in a browser. There is nothing to install or serve.

## generate.py

```
python3 sites/generate.py INPUT.json [--preview] [--out DIR] [--only ID ...] [--base-url URL]
```

| Flag | What it does |
|---|---|
| `--preview` | Adds a slim top banner, "Preview concept for <Name>, not the official website", a matching footer note, a `Preview:` title prefix and `<meta name="robots" content="noindex">`. **Use this for anything sent in outreach.** |
| `--out DIR` | Output folder (default `sites/out`). Each business gets `DIR/<id>/index.html`. |
| `--only ID ...` | Build only these ids. |
| `--base-url URL` | Where the sites will live, e.g. `https://example.com/sites`. Adds `og:url`, `og:image` (`<url>/<id>/desktop.png`) and, for non-preview builds, a canonical link. |

Input can be one object, an array, or `{"businesses": [...]}`. It prints one line per site plus `note:` lines for anything that needs a human look, for example:

```
built sites/out/sample-sparse-roofing/index.html  [trades, 39 KB]
  note: no usable email: quote form replaced by a call card
  note: no services in data: used generic niche defaults (review before sending)
```

### Input schema

Every field is optional except that a page without `name` falls back to "Your Business". `null`, `""`, `"n/a"`, `"unknown"` and similar all count as missing.

| Field | Accepted forms | Used for |
|---|---|---|
| `id` | string | Folder name (slugified). Falls back to the slugified name. |
| `name` | string | Everywhere. |
| `niche` | `plumbing hvac roofing landscaping cleaning painting pest handyman auto restaurant cafe bakery salon barber fitness other` (a few aliases like `gym` or `barbershop` work too) | Theme, headline, icons, schema type. Unknown values become `other`. |
| `city`, `state` | strings | Headline, copy, schema address. |
| `address` | one line, e.g. `"123 Main St, Dayton, OH 45402"` | Visit card, directions link, schema `streetAddress`/`postalCode`. |
| `phone` | any US format, `ext.` supported | Click-to-call everywhere (`tel:+1...`). |
| `email` | address | The quote form (opens a pre-filled `mailto:`). Without a valid email the form becomes a "Call us" card. |
| `other_profiles` | URLs, or `{name,url}` objects | Footer links and schema `sameAs`. Facebook, Instagram, Yelp, Google, Nextdoor and others are recognized by domain. A booking or ordering link (Vagaro, Booksy, Square, DoorDash, ...) also shows up in the contact list. A profile matching `rating_source` becomes the "Read the reviews" button. |
| `services` | strings, `{name, description}` objects, or a comma-separated string | Services grid (max 12) with an icon picked by keyword. Descriptions are shown only if provided. |
| `hours` | string (`"Mon-Fri 8am-5pm; Sat 9-1"`), object (`{"Monday": "7:00 AM - 3:00 PM"}` or `{"Mon": {"open","close"}}`), or a list of strings/objects | Hours table, "Open today" chip (computed in the visitor's browser), schema `openingHours`. |
| `service_area` | list or comma-separated string | Area chips, copy, schema `areaServed`. |
| `years_in_business` | a count (`12`) or a founding year (`1998`) | Facts strip, about points, schema `foundingDate`. |
| `about` | text; blank lines split paragraphs | About section. Otherwise a plain factual sentence is generated. |
| `rating`, `review_count`, `rating_source` | `4.8`, `"1,204"`, `"Google"` | Reviews section (omitted entirely when `rating` is null), hero proof line, facts strip. |
| `owner_name` | string | "Owned by ..." point in the about section. |
| `brand_colors` | list, `{primary, secondary}`, or a string of hex/basic color names | Replaces the theme's brand/accent colors. Neutrals (black, white, gray) are ignored. On dark themes the most vivid color becomes the accent and a very dark brand color tints the page background. All text colors are re-checked for contrast. |
| `current_site`, `site_problems`, `notes`, `fit_score` | anything | Not shown on the page (outreach data). |

## Themes

The theme is chosen by niche. Each one has its own type pairing, layout, illustration and section styling, not just a color swap.

| Theme | Niches | Look |
|---|---|---|
| **Groundwork** | plumbing, hvac, roofing, landscaping, cleaning, painting, pest, handyman, other | Bricolage Grotesque + Plus Jakarta Sans. Deep branded hero with a blueprint grid, a line-drawn house illustration with a niche-specific detail (pipes, AC unit, shingles + ladder, trees and lawn, sparkles, fresh paint, inspection lens, toolbox), floating rating/service-area cards, an overlapping facts strip, compact service cards. Each niche has its own palette. |
| **Hearth** | restaurant, cafe, bakery | Fraunces + DM Sans on warm paper with grain. Arched illustration (coffee cup / loaf and wheat / plated dish), rotating text badge, an "Open today" ticket, a scrolling services ribbon, a framed menu card, a chalkboard-style hours card with dotted leaders. |
| **Atelier** | salon (light) and barber (dark) | Salon: Cormorant Garamond + Jost, ivory and mauve, arched abstract art, numbered editorial service list. Barber: DM Serif Display, charcoal and brass, an illustrated barber pole. |
| **Torque** | auto, fitness | Barlow Condensed + Barlow, dark and high-contrast. HUD-style panel with a tachometer (auto) or activity rings (fitness), big-number stats bar, cards with outlined index numbers. |

Every page has the same sections, in a theme-specific order: sticky header with click-to-call; hero (headline from niche + city, subhead built from the services and area, call button, quote/request button); facts strip (trades/auto/fitness, only with at least 2 real facts); services; about; reviews summary; service area + hours + map card with **Get directions** (a Google Maps search URL); contact with the quote form; footer. A section with no data behind it is left out.

## Copy rules (what the generator will and won't say)

- Every factual statement comes from the record: services, area, hours, rating, review count, years, owner. If a field is missing, the sentence that needs it is left out.
- It never invents licenses, insurance, awards, guarantees, warranties, "free estimates", 24/7 or same-day service, prices, staff names or years in business. During development a fuzz test rendered 1,200 randomized and malformed records and checked the output for these words, plus HTML well-formedness, valid JSON-LD and escaping.
- Reviews show only the star rating, count and source, plus "as of <month year>". Review text is never written or copied.
- The rest is generic and true by construction, like "Serving Dayton and nearby towns", "Call to talk it through, or send a quick quote request" and "Hours can change on holidays".
- The only exception is that **if `services` is empty**, the grid shows 2-3 broad niche defaults (e.g. roofing: repairs / replacement / inspections). The hero and about copy never name them, and the build prints a `note:`. Check those before sending, or add real services.
- Schema JSON-LD deliberately has **no `aggregateRating`**. Google's guidelines don't allow marking up ratings collected on other sites (Google, Yelp), so the rating is shown on the page but kept out of structured data.

## SEO

`<title>` (`Name | Niche in City, ST`), meta description, Open Graph and Twitter tags, `theme-color`, an inline SVG favicon with the business initials, and schema.org JSON-LD using the most specific type available (`Plumber`, `HVACBusiness`, `RoofingContractor`, `HousePainter`, `AutoRepair`, `Restaurant`, `CafeOrCoffeeShop`, `Bakery`, `HairSalon`/`BeautySalon`/`NailSalon`, `ExerciseGym`, else `HomeAndConstructionBusiness`/`LocalBusiness`). The JSON-LD includes address, phone, email, `areaServed`, `openingHours` (only when every hours row parses cleanly; otherwise it is omitted rather than guessed), `sameAs`, and the service list.

## Output and performance

- One `index.html`, about 40-55 KB, with inline CSS, an inline SVG icon sprite (only the icons used), inline illustrations and about 1.5 KB of JS (mailto form, "Open today", service-to-form preselect). No images and no frameworks.
- The only external request is the Google Fonts stylesheet (`display=swap`, preconnected). Pages are readable with system fonts if it is blocked.
- Accessible: landmarks, a skip link, one `h1`, labelled form fields, visible focus states, `aria-label`s on icon-only controls, decorative SVG hidden from screen readers, and support for `prefers-reduced-motion`. All samples pass axe-core (WCAG 2.1 AA + best practice) with zero violations at 1440 px and 390 px, and have no horizontal scroll down to 360 px.
- The quote form needs no backend. Submitting opens the visitor's email app with a pre-filled subject and body addressed to the business. Without JS it falls back to a plain `mailto:` form post.

## screenshot.js

```
node sites/screenshot.js <site-folder | sites/out> [...] [--retina]
```

Waits for web fonts, freezes animations, then saves into each folder:

- `desktop.png`: 1440×900 viewport
- `mobile.png`: 390×844, emulated phone (touch, mobile UA). `--retina` saves it at 3× pixel density.
- `desktop-full.png`: full-page desktop capture

It also warns about horizontal overflow and JavaScript errors. It needs Playwright with Chromium available to `require('playwright')`.

## Before sending a preview

1. Build with `--preview` and read the `note:` lines.
2. Look at `desktop.png` and `mobile.png`, and check the services, hours and phone against the business's real listing.
3. If the business has no email, the page has no form, only call buttons. That is expected.
