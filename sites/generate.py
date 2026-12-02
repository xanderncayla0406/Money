#!/usr/bin/env python3
"""
generate.py - build a polished, single-file website for each small business in a JSON file.

    python3 sites/generate.py businesses.json            # writes sites/out/<id>/index.html
    python3 sites/generate.py businesses.json --preview  # adds "preview concept" banner + noindex

Python 3 standard library only. Each page is one self-contained index.html with inline CSS,
inline SVG icons/illustrations and a few lines of inline JS. Google Fonts is the only external
request. See sites/README.md for the input schema and the copy rules this script follows.
"""
from __future__ import annotations

import argparse
import colorsys
import datetime
import html
import json
import math
import re
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
TODAY = datetime.date.today()

# --------------------------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------------------------

EMPTY = {"", "n/a", "na", "none", "null", "unknown", "-", "--", "tbd", "?", "nil"}


def clean(v):
    """Stripped single-spaced string, or None for empty-ish values."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return None if (isinstance(v, float) and math.isnan(v)) else str(v)
    if not isinstance(v, str):
        return None
    s = re.sub(r"\s+", " ", v).strip()
    return None if s.lower() in EMPTY else s


def as_list(v):
    """Accept list / comma- or newline-separated string / single dict; drop empties."""
    if v is None:
        return []
    if isinstance(v, str):
        if not clean(v):
            return []
        sep = r"[;\n|]" if re.search(r"[;\n|]", v) else r","
        return [p for p in (clean(x) for x in re.split(sep, v)) if p]
    if isinstance(v, dict):
        return [v]
    if isinstance(v, (list, tuple)):
        out = []
        for x in v:
            if isinstance(x, (dict, list)):
                out.append(x)
            elif clean(x):
                out.append(clean(x))
        return out
    return []


def esc(s):
    return "" if s is None else html.escape(str(s), quote=True)


def slugify(s):
    s = re.sub(r"[^a-zA-Z0-9]+", "-", str(s or "")).strip("-").lower()
    return s[:80] or "business"


def join_words(items, conj="and"):
    items = [i for i in items if i]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} {conj} {items[1]}"
    return ", ".join(items[:-1]) + f", {conj} {items[-1]}"


def soft_lower(s):
    """Lower-case a service name for use mid-sentence, but keep acronyms (AC, HVAC) and brands."""
    words = []
    for w in s.split(" "):
        core = re.sub(r"[^A-Za-z]", "", w)
        if len(core) >= 2 and (core.isupper() or re.search(r"[a-z][A-Z]", core)):
            words.append(w)
        else:
            words.append(w.lower())
    return " ".join(words)


def num(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().lower().replace(",", "")
    m = re.search(r"(\d+(?:\.\d+)?)\s*(k)?", s)
    if not m:
        return None
    n = float(m.group(1))
    return n * 1000 if m.group(2) else n


def safe_url(u):
    u = clean(u)
    if not u:
        return None
    if not re.match(r"^https?://", u, re.I):
        if re.match(r"^(www\.)?[\w-]+(\.[\w-]+)+(/\S*)?$", u, re.I):
            u = "https://" + u
        else:
            return None
    p = urllib.parse.urlsplit(u)
    if p.scheme.lower() not in ("http", "https") or not p.netloc or " " in u:
        return None
    return u


def valid_email(e):
    e = clean(e)
    if e and e.lower().startswith("mailto:"):
        e = e[7:]
    return e if e and re.fullmatch(r"[^@\s<>\"'(),;:]+@[^@\s<>\"'(),;:]+\.[A-Za-z]{2,}", e) else None


def phone_info(raw):
    s = clean(raw)
    if not s:
        return None
    m = re.search(r"\s*(?:ext\.?|extension|x|#)\s*(\d{1,6})\s*$", s, re.I)
    main = s[: m.start()] if m else s
    digits = re.sub(r"\D", "", main)
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) == 10:
        display = f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
        tel = "+1" + digits
        schema = f"+1-{digits[:3]}-{digits[3:6]}-{digits[6:]}"
    elif len(digits) >= 7:
        display = main.strip()
        tel = ("+" if main.strip().startswith("+") else "") + digits
        schema = display
    else:
        return None
    if m:
        display += f" ext. {m.group(1)}"
        tel += f",{m.group(1)}"
    return {"display": display, "tel": tel, "schema": schema}


# --------------------------------------------------------------------------------------------
# Color
# --------------------------------------------------------------------------------------------

NAMED_COLORS = {
    "black": "#111111", "white": "#ffffff", "red": "#d62828", "blue": "#1f5fd6", "navy": "#1b2a4a",
    "green": "#2e7d32", "dark green": "#1f5130", "forest green": "#22543d", "teal": "#0f8f86",
    "orange": "#f07c1b", "yellow": "#f5c518", "gold": "#c9a227", "purple": "#6b3fa0",
    "maroon": "#7b1e2b", "burgundy": "#7a1f33", "pink": "#e05a8a", "brown": "#7a4b2a",
    "gray": "#6b7280", "grey": "#6b7280", "silver": "#a8adb5", "sky blue": "#3fa7e0",
    "royal blue": "#2448c2", "lime": "#8cc63f", "olive": "#6b7a2a", "coral": "#f26b5b",
    "turquoise": "#1fb5ad", "charcoal": "#2b2f36", "cream": "#f3ead8", "tan": "#c8a97e",
}


def hex_norm(h):
    h = h.strip().lower()
    if not h.startswith("#"):
        h = "#" + h
    if re.fullmatch(r"#[0-9a-f]{3}", h):
        h = "#" + "".join(c * 2 for c in h[1:])
    return h if re.fullmatch(r"#[0-9a-f]{6}", h) else None


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i: i + 2], 16) for i in (0, 2, 4))


def to_hex(r, g, b):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(x))) for x in (r, g, b))


def rgb_str(h):
    return "%d %d %d" % rgb(h)


def mix(a, b, t):
    """t=0 -> a, t=1 -> b."""
    ra, rb = rgb(a), rgb(b)
    return to_hex(*[ra[i] + (rb[i] - ra[i]) * t for i in range(3)])


def lum(h):
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def hls(h):
    r, g, b = (x / 255 for x in rgb(h))
    return colorsys.rgb_to_hls(r, g, b)


def from_hls(hh, ll, ss):
    r, g, b = colorsys.hls_to_rgb(hh, max(0.0, min(1.0, ll)), ss)
    return to_hex(r * 255, g * 255, b * 255)


def ensure_contrast(fg, bg, ratio):
    """Lighten (dark bg) or darken (light bg) fg, keeping its hue, until it reaches ratio on bg."""
    if contrast(fg, bg) >= ratio:
        return fg
    up = lum(bg) < 0.25
    hh, ll, ss = hls(fg)
    for i in range(1, 101):
        c = from_hls(hh, ll + (1 - ll) * i / 100 if up else ll * (1 - i / 100), ss)
        if contrast(c, bg) >= ratio:
            return c
    return "#ffffff" if up else "#000000"


def best_text(bg, dark="#101318", light="#ffffff"):
    return light if contrast(light, bg) >= contrast(dark, bg) or contrast(light, bg) >= 4.6 else dark


def saturation(h):
    r, g, b = (x / 255 for x in rgb(h))
    _, l, s = colorsys.rgb_to_hls(r, g, b)
    return s, l


def parse_brand_colors(v):
    """Return chromatic brand colors in priority order (neutrals such as black/white/gray dropped)."""
    vals = []
    if isinstance(v, dict):
        for k in ("primary", "brand", "main", "secondary", "accent"):
            if v.get(k):
                vals.append(v[k])
        vals += [x for k, x in v.items() if k not in ("primary", "brand", "main", "secondary", "accent")]
    elif isinstance(v, (list, tuple)):
        vals = list(v)
    elif isinstance(v, str):
        vals = re.findall(r"#?[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", v) or [x.strip() for x in re.split(r",|/|\band\b", v)]
    out = []
    for x in vals:
        if not isinstance(x, str):
            continue
        x = x.strip()
        h = NAMED_COLORS.get(x.lower()) or (hex_norm(x) if re.fullmatch(r"#?[0-9a-fA-F]{3}([0-9a-fA-F]{3})?", x) else None)
        if not h or h in out:
            continue
        s, l = saturation(h)
        if s < 0.18 or l < 0.06 or l > 0.94:  # neutral: logo text colors, not a brand hue
            continue
        out.append(h)
    return out


# --------------------------------------------------------------------------------------------
# Hours
# --------------------------------------------------------------------------------------------

DAY_WORDS = {
    "mon": 0, "monday": 0, "mo": 0, "tue": 1, "tues": 1, "tuesday": 1, "tu": 1, "wed": 2, "weds": 2,
    "wednesday": 2, "we": 2, "thu": 3, "thur": 3, "thurs": 3, "thursday": 3, "th": 3, "fri": 4,
    "friday": 4, "fr": 4, "sat": 5, "saturday": 5, "sa": 5, "sun": 6, "sunday": 6, "su": 6,
}
DAY_CODES = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
DAY_SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def parse_days(label):
    """'Mon-Fri' / 'Sat & Sun' / 'Weekdays' / 'Daily' -> sorted weekday indexes (Mon=0), or None."""
    if not label:
        return None
    s = label.lower().replace("–", "-").replace("—", "-")
    s = re.sub(r"\b(open|hours|from)\b", " ", s)
    s = re.sub(r"\s+(thru|through|to|until)\s+", "-", s)
    s = s.replace(".", " ").strip(" :,")
    if re.fullmatch(r"\s*(daily|every ?day|7 days( a week)?|all week|mon(day)?\s*-\s*sun(day)?)\s*", s):
        return list(range(7))
    if re.fullmatch(r"\s*weekdays?\s*", s):
        return [0, 1, 2, 3, 4]
    if re.fullmatch(r"\s*weekends?\s*", s):
        return [5, 6]
    days = []
    for part in re.split(r"\s*(?:,|&|/|\band\b|\s)\s*", s):
        if not part:
            continue
        m = re.fullmatch(r"([a-z]+)\s*-\s*([a-z]+)", part)
        if m and m.group(1) in DAY_WORDS and m.group(2) in DAY_WORDS:
            a, b = DAY_WORDS[m.group(1)], DAY_WORDS[m.group(2)]
            rng = list(range(a, b + 1)) if a <= b else list(range(a, 7)) + list(range(0, b + 1))
            days += rng
        elif part in DAY_WORDS:
            days.append(DAY_WORDS[part])
        elif part == "-":
            continue
        else:
            return None
    # handle "mon - fri" split by spaces into ["mon", "-", "fri"]
    return sorted(set(days)) or None


def parse_days_loose(label):
    if not label:
        return None
    s = re.sub(r"\s*-\s*", "-", label.lower().replace("–", "-").replace("—", "-"))
    return parse_days(s)


TIME_RE = r"(\d{1,2})(?:[:.](\d{2}))?\s*(a\.?m\.?|p\.?m\.?|a|p|noon|midnight)?"


def _to24(h, m, mer):
    h, m = int(h), int(m or 0)
    if mer:
        mer = mer.replace(".", "")
        if mer == "noon":
            return 12, 0
        if mer == "midnight":
            return 0, 0
        if mer.startswith("p") and h != 12:
            h += 12
        if mer.startswith("a") and h == 12:
            h = 0
    return h, m


def parse_time_range(v):
    """'8am-5pm' -> ('08:00', '17:00'); 'Closed' -> 'closed'; unparseable -> None."""
    if not v:
        return None
    s = v.lower().strip()
    if re.search(r"\bclosed\b", s):
        return "closed"
    if re.search(r"24\s*(hours|hrs|h|/7)", s) or "open 24" in s:
        return ("00:00", "23:59")
    s = s.replace("noon", "12pm").replace("midnight", "12am")
    m = re.fullmatch(r"\s*" + TIME_RE + r"\s*(?:-|–|—|to|until)\s*" + TIME_RE + r"\s*", s)
    if not m:
        return None
    h1, m1, a1, h2, m2, a2 = m.groups()
    if int(h1) > 24 or int(h2) > 24:
        return None
    if a2 and not a1:
        p2 = a2.startswith("p")
        a1 = ("a" if int(h1) > int(h2) or int(h1) == 12 else a2) if p2 else a2
    if not a1 and not a2:
        if int(h1) > 12 or int(h2) > 12 or (m1 and m2 and int(h2) > int(h1)) and int(h1) >= 12:
            pass  # looks like 24h
        elif int(h1) >= 5 and int(h2) <= int(h1):
            a1, a2 = "am", "pm"  # 8-5 -> 8am-5pm
        else:
            return None
    H1, M1 = _to24(h1, m1, a1)
    H2, M2 = _to24(h2, m2, a2)
    return (f"{H1:02d}:{M1:02d}", f"{H2:02d}:{M2:02d}")


def tidy_hours_text(s):
    s = re.sub(r"\s*(?<=[\dmM])\s*[-–—]\s*(?=\d)", "–", s)  # 8am-5pm -> 8am–5pm
    s = re.sub(r"(?<=[a-z])\s*-\s*(?=[A-Z][a-z])", "–", s)  # Mon-Fri -> Mon–Fri
    s = re.sub(r"\b(\d{1,2}):00\s*([AaPp])\.?[Mm]\.?", lambda m: m.group(1) + m.group(2).lower() + "m", s)
    s = re.sub(r"\b(\d{1,2}(?::\d{2})?)\s*([AaPp])\.?[Mm]\.?\b", lambda m: m.group(1) + m.group(2).lower() + "m", s)
    return s


def split_label_value(text):
    m = re.search(r"\d|\bclosed\b|\bby appointment\b|\b24\s*h", text, re.I)
    if not m or m.start() == 0:
        return "", text
    label = text[: m.start()].strip(" :-–—,")
    return label, text[m.start():].strip()


def hours_rows(raw):
    """Normalize many hours formats to [{'label','value','days','range'}]."""
    rows = []

    def add(label, value):
        label, value = clean(label) or "", clean(value) or ""
        if not label and not value:
            return
        if not label:
            label, value = split_label_value(value)
        days = parse_days_loose(label) if label else None
        rows.append({"label": tidy_hours_text(label.rstrip(":")), "value": tidy_hours_text(value),
                     "days": days, "range": parse_time_range(value)})

    if isinstance(raw, dict):
        for k, v in raw.items():
            if isinstance(v, dict):
                o, c = clean(v.get("open")), clean(v.get("close"))
                v = f"{o}–{c}" if o and c else ("Closed" if v.get("closed") else clean(v.get("hours")))
            elif isinstance(v, (list, tuple)):
                v = ", ".join(x for x in (clean(i) for i in v) if x)
            add(str(k).strip().capitalize() if len(str(k)) > 3 else str(k), clean(v) if not isinstance(v, str) else v)
    elif isinstance(raw, (list, tuple)):
        for item in raw:
            if isinstance(item, dict):
                label = item.get("day") or item.get("days") or item.get("label") or ""
                if isinstance(label, list):
                    label = ", ".join(map(str, label))
                o, c = clean(item.get("open") or item.get("opens")), clean(item.get("close") or item.get("closes"))
                val = item.get("hours") or (f"{o}–{c}" if o and c else ("Closed" if item.get("closed") else ""))
                add(label, val)
            elif clean(item):
                add("", item)
    elif clean(raw):
        s = str(raw)
        parts = [p for p in re.split(r"\s*(?:;|\n|\||<br\s*/?>)\s*", s) if clean(p)]
        if len(parts) == 1:
            comma = [p for p in re.split(r"\s*,\s*", parts[0]) if clean(p)]
            if len(comma) > 1 and all(re.search(r"\d|closed", p, re.I) for p in comma):
                parts = comma
        for p in parts:
            add("", p)
    return rows


def schema_hours(rows):
    """schema.org openingHours strings, only if every open row parsed cleanly (else none at all)."""
    out = []
    for r in rows:
        if r["range"] == "closed":
            continue
        if not r["days"] or not isinstance(r["range"], tuple):
            return []
        d = r["days"]
        if d == list(range(d[0], d[-1] + 1)) and len(d) > 2:
            spec = f"{DAY_CODES[d[0]]}-{DAY_CODES[d[-1]]}"
        else:
            spec = ",".join(DAY_CODES[i] for i in d)
        out.append(f"{spec} {r['range'][0]}-{r['range'][1]}")
    return out


# --------------------------------------------------------------------------------------------
# Niches and themes
# --------------------------------------------------------------------------------------------

# h1 templates: text in [brackets] gets the accent treatment. (with city, without city)
NICHES = {
    "plumbing": dict(label="Plumbing", theme="trades", schema="Plumber", mark="wrench",
                     h1=("Plumbing help, right here in [{city}].", "Plumbing help, [close to home]."),
                     work="plumbing repairs and installs", art="plumbing",
                     defaults=["Plumbing repairs", "Leaks & drains", "Fixtures & installs"],
                     icons=["wrench", "droplet", "drain"]),
    "hvac": dict(label="Heating & Cooling", theme="trades", schema="HVACBusiness", mark="thermo",
                 h1=("Stay comfortable in [{city}], every season.", "Stay comfortable, [every season]."),
                 work="heating and cooling work", art="hvac",
                 defaults=["Heating", "Cooling", "Maintenance"], icons=["flame", "snow", "wind"]),
    "roofing": dict(label="Roofing", theme="trades", schema="RoofingContractor", mark="roof",
                    h1=("A solid roof over your [{city}] home.", "A solid roof over [your home]."),
                    work="roofing work", art="roofing",
                    defaults=["Roof repairs", "Roof replacement", "Roof inspections"], icons=["roof", "hammer", "search"]),
    "landscaping": dict(label="Landscaping", theme="trades", schema="HomeAndConstructionBusiness", mark="leaf",
                        h1=("Landscaping and yard care in [{city}].", "Landscaping and [yard care]."),
                        work="landscaping and yard care", art="landscaping",
                        defaults=["Lawn care", "Landscape projects", "Seasonal cleanups"], icons=["grass", "tree", "leaf"]),
    "cleaning": dict(label="Cleaning", theme="trades", schema="HomeAndConstructionBusiness", mark="sparkle",
                     h1=("A cleaner space in [{city}], without the hassle.", "A cleaner space, [without the hassle]."),
                     work="cleaning", art="cleaning",
                     defaults=["Regular cleaning", "Deep cleaning", "One-time cleans"], icons=["sparkle", "home", "calendar"]),
    "painting": dict(label="Painting", theme="trades", schema="HousePainter", mark="roller",
                     h1=("Fresh paint for [{city}] homes and spaces.", "Fresh paint for [homes and spaces]."),
                     work="painting projects", art="painting",
                     defaults=["Interior painting", "Exterior painting", "Prep & touch-ups"], icons=["roller", "brush", "palette"]),
    "pest": dict(label="Pest Control", theme="trades", schema="HomeAndConstructionBusiness", mark="bug",
                 h1=("Pest problems, handled in [{city}].", "Pest problems, [handled]."),
                 work="pest problems", art="pest",
                 defaults=["Pest inspections", "Treatment", "Prevention"], icons=["bug", "search", "shield"]),
    "handyman": dict(label="Handyman", theme="trades", schema="HomeAndConstructionBusiness", mark="hammer",
                     h1=("Fix-it help for [{city}] homes.", "Fix-it help [around the house]."),
                     work="repairs and odd jobs around the house", art="handyman",
                     defaults=["Repairs", "Installations", "Small projects"], icons=["hammer", "wrench", "ruler"]),
    "auto": dict(label="Auto Repair", theme="torque", variant="auto", schema="AutoRepair", mark="car",
                 h1=("Keep your car running right in [{city}].", "Keep your car [running right]."),
                 work="car repair and maintenance", art="auto",
                 defaults=["Diagnostics", "Maintenance", "Repairs"], icons=["gauge", "wrench", "car"]),
    "restaurant": dict(label="Restaurant", theme="food", variant="restaurant", schema="Restaurant", mark="utensils",
                       h1=("Pull up a chair in [{city}].", "Pull up a [chair]."), noun="restaurant", art="restaurant",
                       defaults=["Dine in", "Takeout"], icons=["utensils", "bag", "glass"]),
    "cafe": dict(label="Cafe", theme="food", variant="cafe", schema="CafeOrCoffeeShop", mark="cup",
                 h1=("Your [{city}] coffee stop.", "Your neighborhood [coffee stop]."), noun="cafe", art="cafe",
                 defaults=["Coffee & espresso", "Drinks", "Bites"], icons=["cup", "bread", "leaf"]),
    "bakery": dict(label="Bakery", theme="food", variant="bakery", schema="Bakery", mark="wheat",
                   h1=("Fresh from the oven in [{city}].", "Fresh from [the oven]."), noun="bakery", art="bakery",
                   defaults=["Fresh-baked goods", "Sweet treats", "Grab-and-go"], icons=["bread", "cake", "wheat"]),
    "salon": dict(label="Salon", theme="beauty", variant="salon", schema="BeautySalon", mark="scissors",
                  h1=("Look and feel your best in [{city}].", "Look and feel [your best]."), noun="salon", art="salon",
                  defaults=["Cuts & styling", "Color", "Treatments"], icons=["scissors", "palette", "sparkle"]),
    "barber": dict(label="Barbershop", theme="beauty", variant="barber", schema="HairSalon", mark="razor",
                   h1=("Sharp cuts in [{city}].", "Sharp cuts, [clean lines]."), noun="barbershop", art="barber",
                   defaults=["Haircuts", "Beard trims", "Fades & tapers"], icons=["scissors", "razor", "comb"]),
    "fitness": dict(label="Fitness", theme="torque", variant="fitness", schema="ExerciseGym", mark="dumbbell",
                    h1=("Get stronger in [{city}].", "Get [stronger]."), art="fitness",
                    defaults=["Training", "Classes", "Memberships"], icons=["dumbbell", "heart", "users"]),
    "other": dict(label="Local Business", theme="trades", schema="LocalBusiness", mark="star",
                  h1=("Here to help in [{city}].", "Here to help, [close to home]."), work="", art="other",
                  defaults=[], icons=["check", "star", "sparkle"]),
}

TRADES_PAL = {  # brand, accent, deep
    "plumbing": ("#1e5bd8", "#ff8a3d", "#0a1630"),
    "hvac": ("#0b78b4", "#ff7a45", "#071b2b"),
    "roofing": ("#b0461f", "#f4b23e", "#1c1512"),
    "landscaping": ("#2e7d36", "#b9e05a", "#0c2113"),
    "cleaning": ("#0e8a82", "#ffd166", "#082524"),
    "painting": ("#4f46e5", "#ff6b6b", "#121133"),
    "pest": ("#4d7c0f", "#f7c548", "#131c0a"),
    "handyman": ("#d9480f", "#ffc53d", "#17181c"),
    "other": ("#2f5bd3", "#2ec4a6", "#0d1526"),
}

PALETTES = {
    "trades": dict(dark=False, bg="#ffffff", surface="#ffffff", ink="#0e1726", ink_soft="#4a5567", line="#e2e7ee"),
    "food:cafe": dict(dark=False, bg="#f6efe4", bg_alt="#efe3d1", surface="#fffaf2", ink="#2b1d14", ink_soft="#6a5343",
                      line="#e0cfb7", brand="#a94f2a", accent="#4e6b4c", deep="#2b1d14"),
    "food:bakery": dict(dark=False, bg="#fbf3e6", bg_alt="#f3e2c8", surface="#fffbf4", ink="#3a2415", ink_soft="#74573e",
                        line="#e8d3b4", brand="#b5651d", accent="#9b3d4a", deep="#3a2415"),
    "food:restaurant": dict(dark=False, bg="#f5efe6", bg_alt="#ebe0d0", surface="#fffaf3", ink="#1f1a17", ink_soft="#625a52",
                            line="#dccfbd", brand="#a23121", accent="#3d5a40", deep="#1f1a17"),
    "beauty:salon": dict(dark=False, bg="#faf5f1", bg_alt="#f3e8e1", surface="#ffffff", ink="#2a2125", ink_soft="#6d5f64",
                         line="#e7dad2", brand="#8a4f63", accent="#b8916a", deep="#2a2125"),
    "beauty:barber": dict(dark=True, bg="#121110", bg_alt="#191715", surface="#1f1c19", ink="#f1e9dc", ink_soft="#b3a795",
                          line="#35302a", brand="#c9a46a", accent="#c2433a", deep="#0b0a09"),
    "torque:auto": dict(dark=True, bg="#0b0d10", bg_alt="#101318", surface="#151920", ink="#f3f5f8", ink_soft="#9ba5b4",
                        line="#262c35", brand="#ff5232", accent="#ffb627", deep="#07080a"),
    "torque:fitness": dict(dark=True, bg="#0b0c0f", bg_alt="#111318", surface="#161920", ink="#f3f5f8", ink_soft="#9ca3af",
                           line="#262a33", brand="#c6f135", accent="#3db8ff", deep="#060709"),
}

FONTS = {
    "trades": ("family=Bricolage+Grotesque:opsz,wght@12..96,600..800&family=Plus+Jakarta+Sans:wght@400..700",
               "'Bricolage Grotesque', 'Plus Jakarta Sans', system-ui, sans-serif",
               "'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif"),
    "food": ("family=Fraunces:ital,opsz,wght@0,9..144,400..700;1,9..144,400..700&family=DM+Sans:wght@400..700",
             "'Fraunces', Georgia, 'Times New Roman', serif",
             "'DM Sans', system-ui, -apple-system, 'Segoe UI', sans-serif"),
    "beauty:salon": ("family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&family=Jost:wght@400..600",
                     "'Cormorant Garamond', 'Cormorant', Georgia, serif",
                     "'Jost', system-ui, -apple-system, 'Segoe UI', sans-serif"),
    "beauty:barber": ("family=DM+Serif+Display:ital@0;1&family=Jost:wght@400..600",
                      "'DM Serif Display', Georgia, serif",
                      "'Jost', system-ui, -apple-system, 'Segoe UI', sans-serif"),
    "torque": ("family=Barlow+Condensed:wght@600;700;800&family=Barlow:wght@400;500;600;700",
               "'Barlow Condensed', 'Arial Narrow', system-ui, sans-serif",
               "'Barlow', system-ui, -apple-system, 'Segoe UI', sans-serif"),
}

# Per-theme words. {city} / {phone} are filled in later.
COPY = {
    "trades": dict(svc_kicker="Services", svc_h2="What we can help with",
                   svc_p="Tap a service to start a quote request, or call to talk it through.",
                   about_kicker="About", reviews_word="Customers", visit_kicker="Service area & hours",
                   visit_h2="Where we work", contact_kicker="Get a quote", contact_h2="Tell us what's going on",
                   form_subject="Quote request", form_cta="Send quote request", second_cta="Get a quote",
                   svc_link="Ask about this", msg_label="What's going on?",
                   msg_ph="A few details help: what you need, roughly where, and any timing.", nav_svc="Services",
                   nav_visit="Service area"),
    "food": dict(svc_kicker="What's good", svc_h2="What we serve", svc_p="",
                 about_kicker="About us", reviews_word="Guests", visit_kicker="Visit", visit_h2="Come say hello",
                 contact_kicker="Contact", contact_h2="Questions? Send us a note", form_subject="Message",
                 form_cta="Send message", second_cta="Send a message", svc_link="", msg_label="Your message",
                 msg_ph="Ask us anything.", nav_svc="Food & drink", nav_visit="Hours"),
    "beauty": dict(svc_kicker="Services", svc_h2="The menu", svc_p="Not sure what to book? Send a note and ask.",
                   about_kicker="About", reviews_word="Clients", visit_kicker="Visit", visit_h2="Find us",
                   contact_kicker="Appointments", contact_h2="Request an appointment",
                   form_subject="Appointment request", form_cta="Send request", second_cta="Request an appointment",
                   svc_link="Book this", msg_label="Anything we should know?",
                   msg_ph="Hair length, what you'd like done, questions...", nav_svc="Services", nav_visit="Visit"),
    "torque": dict(svc_kicker="Services", svc_h2="What we work on", svc_p="Tap a service to request it, or call to talk it through.",
                   about_kicker="About", reviews_word="Customers", visit_kicker="Hours & location",
                   visit_h2="Come see us", contact_kicker="Request service", contact_h2="Tell us what you need",
                   form_subject="Service request", form_cta="Send request", second_cta="Request service",
                   svc_link="Request this", msg_label="Details",
                   msg_ph="Year, make and model, and what's going on.", nav_svc="Services", nav_visit="Hours"),
}

FITNESS_COPY = dict(svc_h2="What we offer", svc_p="Tap anything to ask about it, or just call.",
                    contact_kicker="Get started", contact_h2="Ask us anything", form_subject="Question",
                    second_cta="Send a message", svc_link="Ask about this", msg_label="Your message",
                    msg_ph="Your goals, schedule, questions...", reviews_word="")


# --------------------------------------------------------------------------------------------
# Icons (24x24, stroke). Several paths adapted from Feather Icons (MIT, (c) Cole Bemis).
# --------------------------------------------------------------------------------------------

ICONS = {
    "phone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/>',
    "mail": '<rect x="2.5" y="4.5" width="19" height="15" rx="2.5"/><path d="M3 7l9 6.5L21 7"/>',
    "pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0z"/><circle cx="12" cy="10" r="3"/>',
    "clock": '<circle cx="12" cy="12" r="9.5"/><path d="M12 6.5V12l3.5 2"/>',
    "star": '<path fill="currentColor" stroke="none" d="M12 2.5l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.4l-5.9 3.1 1.2-6.5L2.5 9.4l6.6-.9z"/>',
    "check": '<path d="M20 6.5L9.5 17 4 11.5"/>',
    "check-circle": '<circle cx="12" cy="12" r="9.5"/><path d="M7.5 12.5l3 3 6-6.5"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "nav": '<path d="M3 11l18-8-8 18-2-8z"/>',
    "wrench": '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
    "droplet": '<path d="M12 2.7l5.66 5.66a8 8 0 1 1-11.32 0z"/>',
    "drain": '<circle cx="12" cy="12" r="9.5"/><path d="M12 12.5a1 1 0 0 1-1-1 2 2 0 0 1 2-2 3 3 0 0 1 3 3 4 4 0 0 1-4 4 5 5 0 0 1-5-5"/>',
    "faucet": '<path d="M4 13h9a3 3 0 0 1 3 3v1h4v-1a7 7 0 0 0-7-7H4z"/><path d="M8 9V5M5 5h6M18 20.5v.5"/>',
    "heater": '<rect x="6" y="2.5" width="12" height="17" rx="3"/><path d="M9 22h6M12 9.5c-1.6 1.6-1.6 3.4 0 4.5 1.6-1.1 1.6-2.9 0-4.5z"/>',
    "flame": '<path d="M12 22a7 7 0 0 0 7-7c0-4-3-6.5-4.5-9.5-.6 2.2-1.7 3.4-3 4C11.5 6.5 10 4 7.5 2.5c.3 3.5-2.5 6.5-2.5 12.5a7 7 0 0 0 7 7z"/><path d="M12 22a3 3 0 0 1-3-3c0-2 1.5-3 3-5 1.5 2 3 3 3 5a3 3 0 0 1-3 3z"/>',
    "snow": '<path d="M12 2v20M3.3 7l17.4 10M20.7 7L3.3 17M9 3.5l3 2 3-2M9 20.5l3-2 3 2M3.6 10.6l3.1-1.5-.2-3.5M20.4 13.4l-3.1 1.5.2 3.5M20.4 10.6l-3.1-1.5.2-3.5M3.6 13.4l3.1 1.5-.2 3.5"/>',
    "thermo": '<path d="M14 14.76V4.5a2 2 0 0 0-4 0v10.26a4.5 4.5 0 1 0 4 0z"/><path d="M12 9v8"/>',
    "wind": '<path d="M9.6 4.6A2 2 0 1 1 11 8H2M12.6 19.4A2 2 0 1 0 14 16H2M17.7 7.7A2.5 2.5 0 1 1 19.5 12H2"/>',
    "ac": '<rect x="2.5" y="4" width="19" height="10" rx="2"/><path d="M6 10.5h12M7.5 18l-1 2.5M12 18v3M16.5 18l1 2.5"/>',
    "home": '<path d="M3 10.5L12 3l9 7.5"/><path d="M5 9v11.5h14V9"/><path d="M10 20.5v-6h4v6"/>',
    "roof": '<path d="M1.5 12.5L12 4l10.5 8.5"/><path d="M5 10.5v10h14v-10"/><path d="M8 14h8M8 17.5h8"/>',
    "hammer": '<path d="M4 20l9.2-9.2"/><path d="M11.3 6.8l3.6-3.6 5.9 5.9-3.6 3.6z"/><path d="M13.6 4.5l-2-1.5"/>',
    "roller": '<rect x="3" y="3" width="15" height="6" rx="1.5"/><path d="M18 6h2.5v5H11v3"/><rect x="9.5" y="14" width="3" height="7.5" rx="1"/>',
    "brush": '<path d="M18.5 2.5l3 3-8.5 8.5-3-3z"/><path d="M10 11c-2.8 0-4.5 1.7-4.5 4.2 0 2-.8 3.3-3 4.3 4.8 1.4 10.5.3 10.5-5.5z"/>',
    "palette": '<path d="M12 21.5a9.5 9.5 0 1 1 9.5-9.5c0 2.6-2 3.8-4.2 3.8h-1.8a1.9 1.9 0 0 0-1.4 3.2 1.5 1.5 0 0 1-1.1 2.5z"/><circle cx="7.5" cy="11.5" r="1" fill="currentColor"/><circle cx="10" cy="7" r="1" fill="currentColor"/><circle cx="15" cy="7" r="1" fill="currentColor"/>',
    "bug": '<path d="M8 10a4 4 0 0 1 8 0v4a4 4 0 0 1-8 0z"/><path d="M9.5 6.5a2.5 2.5 0 0 1 5 0M12 10v8M3 13h5M16 13h5M4 7.5l4.2 2.3M20 7.5l-4.2 2.3M4 19.5l4.4-2.8M20 19.5l-4.4-2.8"/>',
    "leaf": '<path d="M4.5 19.5C4.5 10.5 10.5 4 20.5 3.5c.5 10-6 16-16 16z"/><path d="M4.5 19.5L14 10"/>',
    "tree": '<path d="M12 22v-5"/><path d="M12 2.5l6.5 8.5h-3l4 6h-15l4-6h-3z"/>',
    "grass": '<path d="M2 21h20M5 21c0-3.5-.8-6.5-2.5-8.5M9 21c0-5 1-9 3.5-12.5M14 21c0-4 1.4-7.5 4.5-9.5M18.5 21c0-2.5.9-4.5 3-5.5"/>',
    "sparkle": '<path d="M11 3l1.8 5.2L18 10l-5.2 1.8L11 17l-1.8-5.2L4 10l5.2-1.8z"/><path d="M18.5 14.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8z"/>',
    "calendar": '<rect x="3" y="4.5" width="18" height="17" rx="2.5"/><path d="M16 2.5v4M8 2.5v4M3 10h18"/>',
    "search": '<circle cx="10.5" cy="10.5" r="7"/><path d="M21 21l-5.5-5.5"/>',
    "clipboard": '<rect x="8" y="2.5" width="8" height="4" rx="1"/><path d="M16 4.5h2a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-13a2 2 0 0 1 2-2h2"/><path d="M8.5 14l2.5 2.5 4.5-5"/>',
    "bolt": '<path d="M13 2L3.5 14H12l-1 8 9.5-12H12z"/>',
    "building": '<rect x="4" y="2.5" width="16" height="19" rx="1.5"/><path d="M9 7h.01M15 7h.01M9 11h.01M15 11h.01M9 15h.01M15 15h.01M10 21.5v-3h4v3"/>',
    "shield": '<path d="M12 21.5s8-3.8 8-10v-6l-8-3-8 3v6c0 6.2 8 10 8 10z"/>',
    "layers": '<path d="M12 2.5L2 7.5l10 5 10-5z"/><path d="M2 16.5l10 5 10-5M2 12l10 5 10-5"/>',
    "fence": '<path d="M4 21V7l2-3 2 3v14M10 21V7l2-3 2 3v14M16 21V7l2-3 2 3v14M2.5 10.5h19M2.5 16h19"/>',
    "window": '<rect x="4" y="3" width="16" height="18" rx="1.5"/><path d="M12 3v18M4 12h16"/>',
    "truck": '<rect x="1.5" y="5.5" width="13" height="11" rx="1"/><path d="M14.5 9.5h4l3 3.5v3.5h-7"/><circle cx="6" cy="18" r="2"/><circle cx="17.5" cy="18" r="2"/>',
    "trash": '<path d="M3 6h18M8.5 6V3.5h7V6M5.5 6l1 15h11l1-15M10 10.5v6M14 10.5v6"/>',
    "ruler": '<path d="M3 16.5L16.5 3 21 7.5 7.5 21z"/><path d="M7 12.5l2 2M10 9.5l2 2M13 6.5l2 2"/>',
    "key": '<circle cx="7.5" cy="15.5" r="4.5"/><path d="M10.7 12.3L20.5 2.5M17.5 5.5l3 3M15 8l2.5 2.5"/>',
    "car": '<path d="M3 16.5V13l2-5a2 2 0 0 1 1.9-1.4h10.2A2 2 0 0 1 19 8l2 5v3.5"/><path d="M3 13h18"/><circle cx="7" cy="16.5" r="2.2"/><circle cx="17" cy="16.5" r="2.2"/><path d="M9.2 16.5h5.6"/>',
    "tire": '<circle cx="12" cy="12" r="9.5"/><circle cx="12" cy="12" r="3.5"/><path d="M12 2.5v6M12 15.5v6M2.5 12h6M15.5 12h6"/>',
    "gauge": '<path d="M4.2 18.5a9.5 9.5 0 1 1 15.6 0"/><path d="M12 14l4.5-5"/><circle cx="12" cy="14" r="1.6"/>',
    "disc": '<circle cx="12" cy="12" r="9.5"/><circle cx="12" cy="12" r="3"/><path d="M12 6v.01M18 12h.01M12 18v.01M6 12h.01"/>',
    "battery": '<rect x="2" y="7" width="17" height="10" rx="2"/><path d="M22 11v2M6 10.5v3M9.5 10.5v3"/>',
    "oil": '<path d="M3 10h10l3-2 5 2-4 4-2-1H6a3 3 0 0 1-3-3z"/><path d="M8 10V7M6 7h4M20 16.5c0 1-.7 1.5-1.5 1.5S17 17.5 17 16.5c0-1 1.5-2.5 1.5-2.5s1.5 1.5 1.5 2.5z"/>',
    "cup": '<path d="M4 8.5h12.5v5.5a5 5 0 0 1-5 5h-2.5a5 5 0 0 1-5-5z"/><path d="M16.5 10h1.5a2.5 2.5 0 0 1 0 5h-1.5M3 21.5h15M8 2.5c-.7.8-.7 1.7 0 2.5M12 2.5c-.7.8-.7 1.7 0 2.5"/>',
    "bread": '<path d="M4.5 12A3 3 0 0 1 4 6.3C5.6 4.2 8.6 3 12 3s6.4 1.2 8 3.3a3 3 0 0 1-.5 5.7V20a1.5 1.5 0 0 1-1.5 1.5H6A1.5 1.5 0 0 1 4.5 20z"/><path d="M9 9l1.5 1.5M13 8l1.5 1.5"/>',
    "wheat": '<path d="M12 22V6"/><path d="M12 10c-2.6 0-4.2-1.5-4.2-4 2.6 0 4.2 1.5 4.2 4zM12 10c2.6 0 4.2-1.5 4.2-4-2.6 0-4.2 1.5-4.2 4zM12 15c-2.6 0-4.2-1.5-4.2-4 2.6 0 4.2 1.5 4.2 4zM12 15c2.6 0 4.2-1.5 4.2-4-2.6 0-4.2 1.5-4.2 4zM12 6c-1-1-1-2.5 0-3.5 1 1 1 2.5 0 3.5z"/>',
    "cake": '<path d="M3.5 21.5h17M5 21.5V14a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v7.5"/><path d="M5 16c1.2 1 2.5 1 3.5 0s2.3-1 3.5 0 2.3 1 3.5 0 2.3-1 3.5 0M12 12V9M12 6.5c.9-.8.9-2 0-3.2-.9 1.2-.9 2.4 0 3.2z"/>',
    "utensils": '<path d="M7 2.5v19M4 2.5v5.5a3 3 0 0 0 6 0V2.5M17 21.5v-19c-2.6 1.5-3.5 4-3.5 7.5v4h3.5"/>',
    "bag": '<path d="M5 8h14l-1 13.5H6z"/><path d="M9 10.5V7a3 3 0 0 1 6 0v3.5"/>',
    "glass": '<path d="M7.5 2.5h9l-.5 6.5a4 4 0 0 1-8 0z"/><path d="M12 13v8.5M8.5 21.5h7"/>',
    "egg": '<path d="M12 21.5c-4 0-6.5-2.8-6.5-6.8C5.5 9.5 8.6 2.5 12 2.5s6.5 7 6.5 12.2c0 4-2.5 6.8-6.5 6.8z"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2.5M12 19.5V22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M2 12h2.5M19.5 12H22M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/>',
    "gift": '<rect x="3" y="8" width="18" height="4.5" rx="1"/><path d="M5 12.5v9h14v-9M12 8v13.5M12 8c-1.5-3.5-5.5-4.5-5.5-2s3 2 5.5 2zM12 8c1.5-3.5 5.5-4.5 5.5-2s-3 2-5.5 2z"/>',
    "scissors": '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4L8.1 15.9M14.5 14.5L20 20M8.1 8.1L12 12"/>',
    "comb": '<rect x="2.5" y="5" width="19" height="4.5" rx="1.2"/><path d="M5 9.5v8M8 9.5v9M11 9.5v9M14 9.5v9M17 9.5v9M20 9.5v8"/>',
    "razor": '<rect x="4.5" y="3" width="15" height="5" rx="1.5"/><path d="M12 8v13.5M10.5 12.5h3M10.5 15.5h3M10.5 18.5h3"/>',
    "nail": '<path d="M9 21.5V12a3 3 0 0 1 6 0v9.5z"/><path d="M10 8.5V5a2 2 0 0 1 4 0v3.5"/>',
    "face": '<circle cx="12" cy="12" r="9.5"/><path d="M8.5 14.5c1.8 2 5.2 2 7 0M9 9.5h.01M15 9.5h.01"/>',
    "dumbbell": '<path d="M6.5 6.5v11M17.5 6.5v11M3.5 9v6M20.5 9v6M6.5 12h11"/>',
    "heart": '<path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8l1 1.1L12 21.2l7.8-7.7 1-1.1a5.5 5.5 0 0 0 0-7.8z"/>',
    "pulse": '<path d="M22 12h-4l-3 9-6-18-3 9H2"/>',
    "timer": '<circle cx="12" cy="13.5" r="8"/><path d="M12 9.5v4l2.5 1.5M9.5 2.5h5M12 2.5v3"/>',
    "users": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20.5a6.5 6.5 0 0 1 13 0M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14.2a6.5 6.5 0 0 1 3.5 6.3"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21.5a8 8 0 0 1 16 0"/>',
    "message": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    "globe": '<circle cx="12" cy="12" r="9.5"/><path d="M2.5 12h19M12 2.5c2.5 2.8 3.8 6 3.8 9.5S14.5 18.7 12 21.5C9.5 18.7 8.2 15.5 8.2 12S9.5 5.3 12 2.5z"/>',
    "ext": '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 19V7.5A1.5 1.5 0 0 1 5.5 6H10"/>',
}

# keyword regex -> icon, grouped by domain. A business is matched against its own domain first, then
# the general rules, then its niche's fallback icons (so "group classes" at a gym never gets a catering icon).
ICON_RULES = {
    "trades": [
        (r"water heater|tankless|boiler", "heater"), (r"drain|sewer|clog|rooter|septic", "drain"),
        (r"faucet|fixture|sink|toilet|disposal|shower|\btubs?\b", "faucet"), (r"leak|water|pipe|repip|sump|plumb", "droplet"),
        (r"furnace|\bheat\b|heating", "flame"), (r"\bac\b|a/c|air condition|cooling|mini.?split|heat pump", "snow"),
        (r"duct|air quality|ventilat|filter|indoor air", "wind"), (r"thermostat", "thermo"),
        (r"gutter|siding|shingle|roof", "roof"), (r"storm|hail|damage|emergenc|24/7|urgent", "bolt"),
        (r"lawn|mow|turf|\bsod\b|grass|aerat", "grass"), (r"tree|shrub|hedge|prun|trimming|stump", "tree"),
        (r"garden|plant|mulch|landscap|flower|yard|leaf|leaves", "leaf"), (r"fence|deck|patio|hardscape|paver", "fence"),
        (r"window|glass|screen", "window"), (r"clean|maid|janitor|sanit|disinfect|pressure wash|power wash", "sparkle"),
        (r"move.?in|move.?out|moving|haul|junk|removal|delivery", "truck"), (r"trash|debris", "trash"),
        (r"paint|stain|coating", "roller"), (r"cabinet|trim|touch.?up|drywall|plaster|patch|caulk", "brush"),
        (r"color|colour", "palette"),
        (r"termite|rodent|\bmice\b|\brats?\b|\bants?\b|roach|bed ?bug|mosquito|wasp|\bbees?\b|pest|wildlife|\bbugs?\b|insect|spider|extermin", "bug"),
        (r"prevent|protect|seal|guard", "shield"), (r"assembl|mount|install|hang", "hammer"),
        (r"remodel|renovat|carpent|build|construct|framing", "hammer"),
        (r"electric|outlet|wiring|lighting|panel|generator", "bolt"), (r"commercial|business|office|retail", "building"),
        (r"residential|home|house|apartment|condo", "home"), (r"measure|layout|design|plan", "ruler"),
    ],
    "auto": [
        (r"\boil\b|fluid|lube", "oil"), (r"brake|rotor", "disc"), (r"tire|wheel|alignment|rotation", "tire"),
        (r"battery|batteries|charging|alternator|starter", "battery"), (r"engine|diagnos|computer|scan|gauge", "gauge"),
        (r"\bac\b|a/c|air condition|cooling", "snow"), (r"heat|radiator", "flame"),
        (r"transmission|clutch|suspension|steering|exhaust|muffler", "wrench"), (r"\bkeys?\b|lock", "key"),
        (r"\btow(ing)?\b|fleet|truck", "truck"), (r"detail|wash|wax", "sparkle"), (r"inspection|emission", "clipboard"),
        (r"\bcars?\b|auto|vehicle", "car"),
    ],
    "food": [
        (r"coffee|espresso|latte|cappuccino|\btea\b|brew|cafe|mocha|chai", "cup"), (r"breakfast|brunch|\beggs?\b", "egg"),
        (r"cake|cupcake|dessert|sweet|cookie|treat|\bpies?\b", "cake"),
        (r"bread|loaf|sourdough|pastr|croissant|bagel|bake|muffin|donut|doughnut|biscuit", "bread"),
        (r"wine|beer|cocktail|\bbar\b|drink|juice|smoothie|beverage", "glass"),
        (r"takeout|take.?out|to.?go|pickup|pick.?up|order|grab|delivery", "bag"), (r"cater|event|party|private", "gift"),
        (r"lunch|dinner|dine|menu|kitchen|plate|meal|food|bite|sandwich|pizza|burger|taco|salad|soup", "utensils"),
        (r"wheat|grain|gluten", "wheat"), (r"fresh|seasonal|local|farm|organic|vegan|vegetarian|leaf", "leaf"),
    ],
    "beauty": [
        (r"beard|shave|razor|lineup|line.?up|edge", "razor"), (r"fade|taper|comb", "comb"),
        (r"color|colour|highlight|balayage|ombre|tint|gloss", "palette"),
        (r"\bcuts?\b|haircut|trim|style|styling|blowout|blow.?dry|updo|hair", "scissors"),
        (r"nail|manicure|pedicure|polish|\bgel\b", "nail"),
        (r"facial|skin|wax|brow|lash|makeup|spa|massage", "face"), (r"treatment|conditioning|keratin|perm|extension", "sparkle"),
        (r"bridal|wedding|event|occasion", "sparkle"),
    ],
    "fitness": [
        (r"nutrition|meal plan|diet", "leaf"), (r"personal train|coach|1.?on.?1|one.?on.?one|private session", "user"),
        (r"class|group|bootcamp|team", "users"), (r"cardio|spin|cycl|\brun|hiit|conditioning", "heart"),
        (r"strength|weight|lift|power|barbell", "dumbbell"), (r"yoga|pilates|stretch|mobility|recovery", "leaf"),
        (r"membership|open gym|access|day pass", "key"), (r"timer|interval|crossfit|wod", "timer"),
    ],
    "general": [
        (r"inspect|estimate|assessment|diagnos|check.?up|consult|quote", "search"),
        (r"maintenan|tune.?up|service plan|seasonal|recurring|regular|weekly|monthly", "calendar"),
        (r"repair|fix|replace|replacement|service", "wrench"), (r"gift|voucher", "gift"),
        (r"emergenc|same.?day|urgent", "bolt"), (r"warranty", "shield"),
    ],
}
NICHE_ICON_GROUP = {"auto": "auto", "restaurant": "food", "cafe": "food", "bakery": "food", "salon": "beauty",
                    "barber": "beauty", "fitness": "fitness"}


def icon_for(name, niche, idx):
    s = name.lower()
    group = NICHE_ICON_GROUP.get(niche, "trades")
    groups = [group, "general"] + ([g for g in ICON_RULES if g not in (group, "general")] if niche == "other" else [])
    for g in groups:
        for pat, ic in ICON_RULES[g]:
            if re.search(pat, s):
                return ic
    fb = NICHES[niche]["icons"]
    return fb[idx % len(fb)]


class Sprite:
    """Collects used icons and emits a single <svg><symbol/></svg> sprite."""

    def __init__(self):
        self.used = []

    def use(self, name, cls="ico", label=None):
        if name not in ICONS:
            name = "check"
        if name not in self.used:
            self.used.append(name)
        aria = f' role="img" aria-label="{esc(label)}"' if label else ' aria-hidden="true" focusable="false"'
        return f'<svg class="{cls}"{aria}><use href="#i-{name}"/></svg>'

    def render(self):
        syms = "".join(f'<symbol id="i-{n}" viewBox="0 0 24 24">{ICONS[n]}</symbol>' for n in self.used)
        return f'<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><defs>{syms}</defs></svg>'


# --------------------------------------------------------------------------------------------
# Illustrations (decorative SVG, aria-hidden). Colors come from CSS classes / custom properties.
# --------------------------------------------------------------------------------------------

def art_trades(kind):
    tree_left = ('<path class="ln" d="M70 330v-40M70 306l-12-12"/>'
                 '<circle class="ln fl-body" cx="70" cy="262" r="34"/>')
    tree_right = ('<path class="ln" d="M452 330v-34"/><circle class="ln fl-body" cx="452" cy="270" r="26"/>'
                  '<circle class="ln fl-body" cx="436" cy="248" r="20"/>')
    defs, under, over, tree = "", "", "", tree_left
    if kind == "plumbing":
        p = "M380 298H440V352H300V400"
        over = (f'<path class="pipe-o" d="{p}"/><path class="pipe-i" d="{p}"/>'
                '<rect class="fl-ac" x="431" y="289" width="18" height="18" rx="4"/>'
                '<rect class="fl-ac" x="431" y="343" width="18" height="18" rx="4"/>'
                '<rect class="fl-ac" x="291" y="343" width="18" height="18" rx="4"/>'
                '<circle class="ln-ac" cx="350" cy="352" r="11"/><path class="ln-ac" d="M350 341v-12M342 329h16"/>'
                '<circle class="ring" cx="450" cy="150" r="52"/>'
                '<path class="fl-ac" d="M450 104c19 25 30 41 30 57a30 30 0 0 1-60 0c0-16 11-32 30-57z"/>'
                '<path class="shine" d="M437 165a14 14 0 0 0 10 13"/>')
    elif kind == "hvac":
        over = ('<path class="ln" d="M380 300h16"/>'
                '<rect class="ln fl-body" x="396" y="264" width="86" height="66" rx="8"/>'
                '<circle class="ln-ac" cx="439" cy="297" r="23"/>'
                '<path class="fl-ac" d="M439 297c-2-10 2-17 9-17 4 6-1 13-9 17zM439 297c9-4 17-1 18 6-7 3-13 0-18-6zM439 297c3 9-1 17-8 17-3-7 1-13 8-17z"/>'
                '<circle class="fl-deep" cx="439" cy="297" r="4"/>'
                '<path class="wave" d="M398 236q10-10 20 0t20 0 20 0 20 0"/><path class="wave" d="M408 214q10-10 20 0t20 0 20 0"/>'
                '<g transform="translate(440 128)"><circle class="ring" r="42"/><path class="ln-ac" d="M0-22v44M-19-11l38 22M19-11l-38 22"/></g>')
    elif kind == "roofing":
        rows = "".join(
            f'<path class="shingle" d="M100 {y}' + "".join("q8 9 16 0" for _ in range(20)) + '"/>'
            for y in range(112, 214, 13))
        over = (f'<g clip-path="url(#roofclip)">{rows}</g>'
                '<path class="ln" d="M116 206L260 94l144 112"/>'
                '<path class="ln-ac" d="M414 330L378 176M440 330L404 176M384 202h26M390 228h26M396 254h26M402 280h26M408 306h26"/>')
        defs = '<defs><clipPath id="roofclip"><path d="M116 206L260 94l144 112z"/></clipPath></defs>'
    elif kind == "landscaping":
        tree = ('<path class="ln" d="M70 330v-46"/><circle class="ln-ac fl-ac2" cx="70" cy="256" r="36"/>'
                '<circle class="ln-ac fl-ac2" cx="96" cy="282" r="20"/>'
                '<path class="ln" d="M456 330v-40"/><path class="ln-ac fl-ac2" d="M456 200l30 52h-16l22 38h-72l22-38h-16z"/>')
        over = ('<path class="ln-ac fl-ac2" d="M142 330a15 15 0 0 1 30 0a15 15 0 0 1 30 0a12 12 0 0 1 24 0"/>'
                '<path class="ln-ac fl-ac2" d="M294 330a12 12 0 0 1 24 0a15 15 0 0 1 30 0a15 15 0 0 1 30 0"/>'
                '<path class="stripe" d="M40 350H480M70 370H450M100 390H420"/>')
    elif kind == "cleaning":
        def spark(x, y, s, cls="fl-ac"):
            return (f'<path class="{cls}" transform="translate({x} {y}) scale({s})" '
                    'd="M0-20C2-6 6-2 20 0 6 2 2 6 0 20-2 6-6 2-20 0-6-2-2-6 0-20z"/>')
        over = (spark(448, 150, 1.6) + spark(414, 206, .8) + spark(104, 168, .9) + spark(222, 236, .55)
                + '<path class="shine" d="M172 262l14-14M180 268l22-22M310 262l14-14M318 268l22-22"/>'
                '<path class="ln fl-body" d="M410 290h48l-6 40h-36z"/><path class="ln" d="M414 290c0-18 40-18 40 0"/>'
                '<circle class="ln-ac" cx="430" cy="276" r="6"/><circle class="ln-ac" cx="446" cy="270" r="4"/>')
    elif kind == "painting":
        under = ('<path class="fl-ac" d="M141 197h150v108c0 6-4 9-7 4l-3-6-3 22c-1 6-6 6-7 0l-2-16-3 12c-1 5-5 5-6 0V331H141z"/>')
        over = ('<rect class="ln fl-ac" x="286" y="150" width="22" height="70" rx="8"/>'
                '<path class="ln" d="M308 185h18v70h-21v20"/><rect class="ln fl-body" x="298" y="274" width="14" height="56" rx="5"/>'
                '<circle class="ring" cx="446" cy="150" r="46"/>'
                '<circle class="fl-ac" cx="432" cy="140" r="14"/><circle class="fl-br" cx="458" cy="140" r="14"/>'
                '<circle class="fl-wh" cx="445" cy="162" r="14"/>')
    elif kind == "pest":
        over = ('<path class="dash" d="M108 342H412"/>'
                '<circle class="ln-ac fl-deep" cx="432" cy="250" r="36"/><path class="handle" d="M458 276l26 26"/>'
                '<g transform="translate(420 238) scale(1)" class="ln-ac">'
                '<path d="M4 6a8 8 0 0 1 16 0v8a8 8 0 0 1-16 0z"/><path d="M12 6v16M-2 10h6M20 10h6M-1 2l5 3M25 2l-5 3M-1 22l5-4M25 22l-5-4"/></g>'
                '<circle class="ring" cx="432" cy="250" r="54"/>')
    elif kind == "handyman":
        over = ('<path class="ln-ac" d="M414 330L378 176M440 330L404 176M384 202h26M390 228h26M396 254h26M402 280h26M408 306h26"/>'
                '<rect class="ln fl-body" x="300" y="300" width="70" height="30" rx="4"/>'
                '<path class="ln" d="M322 300v-8h26v8"/><path class="ln-ac" d="M300 312h70"/>'
                '<g transform="translate(450 140) rotate(-30)"><rect class="fl-ac" x="-26" y="-12" width="40" height="22" rx="3"/>'
                '<rect class="ln fl-body" x="-6" y="10" width="10" height="64" rx="4"/></g>')
    else:
        over = ('<path class="fl-ac" transform="translate(446 150) scale(1.5)" d="M0-20C2-6 6-2 20 0 6 2 2 6 0 20-2 6-6 2-20 0-6-2-2-6 0-20z"/>'
                '<circle class="ring" cx="446" cy="150" r="48"/>')
    if kind == "hvac":
        tree = tree_left
    return f'''<svg class="art-svg" viewBox="24 74 492 326" aria-hidden="true" focusable="false">{defs}
<ellipse class="glow" cx="262" cy="331" rx="210" ry="12"/>
<path class="ln-soft" d="M30 330H490"/>
{tree}
<rect class="ln fl-deep" x="318" y="104" width="30" height="74"/>
<rect class="ln fl-body" x="140" y="196" width="240" height="134"/>
{under}
<rect class="ln win" x="166" y="226" width="50" height="46" rx="3"/><path class="ln-thin" d="M191 226v46M166 249h50"/>
<rect class="ln win" x="304" y="226" width="50" height="46" rx="3"/><path class="ln-thin" d="M329 226v46M304 249h50"/>
<rect class="ln door" x="236" y="258" width="48" height="72" rx="4"/><circle class="fl-wh" cx="274" cy="296" r="2.6"/>
<path class="ln fl-deep" d="M116 206L260 94l144 112z"/>
<circle class="ln win" cx="260" cy="164" r="15"/><path class="ln-thin" d="M260 149v30M245 164h30"/>
<path class="ln-soft" d="M140 356H380M140 350v12M380 350v12"/>
<circle class="fl-ac" cx="260" cy="94" r="5"/>
{over}
</svg>'''


def art_food(kind):
    if kind == "cafe":
        body = '''
<g class="steam"><path d="M162 214c-16-24 16-36 0-62s14-30 0-50"/><path d="M200 206c-16-24 16-36 0-62s14-34 0-58"/><path d="M238 214c-16-24 16-36 0-62s14-30 0-50"/></g>
<ellipse class="f-surf s-ink" cx="200" cy="400" rx="150" ry="32"/>
<ellipse class="s-ink-soft" cx="200" cy="396" rx="92" ry="16"/>
<path class="s-ink-thick" d="M300 286c62-8 66 76-8 74"/><path class="s-surf-thick" d="M300 286c62-8 66 76-8 74"/>
<path class="f-surf s-ink" d="M92 262c0 106 46 138 108 138s108-32 108-138z"/>
<path class="f-shade" d="M244 268c0 80-16 118-50 130 66-2 102-36 108-130z"/>
<ellipse class="f-surf s-ink" cx="200" cy="262" rx="108" ry="26"/>
<ellipse class="f-coffee" cx="200" cy="265" rx="92" ry="19"/>
<path class="f-crema" d="M200 281c-30-16-40-30-22-34 9-2 17 3 22 10 5-7 13-12 22-10 18 4 8 18-22 34z"/>
<g class="f-bean"><ellipse cx="62" cy="460" rx="17" ry="12" transform="rotate(-24 62 460)"/><ellipse cx="236" cy="470" rx="17" ry="12" transform="rotate(30 236 470)"/><ellipse cx="318" cy="150" rx="13" ry="9" transform="rotate(-40 318 150)"/></g>
<g class="s-crema-line"><path d="M50 466c8-4 16-8 24-12"/><path d="M226 464c7 3 14 7 20 12"/><path d="M310 156c6-4 11-8 16-12"/></g>'''
    elif kind == "bakery":
        grains = "".join(
            f'<ellipse class="f-gold s-ink" cx="0" cy="{-y}" rx="7" ry="13" transform="rotate({r} 0 {-y}) translate({dx} 0)"/>'
            for y, r, dx in [(40, -30, -8), (40, 30, 8), (66, -30, -8), (66, 30, 8), (92, -30, -8), (92, 30, 8), (116, 0, 0)])
        body = f'''
<g transform="translate(110 330) rotate(-22)"><path class="s-ink" d="M0 0V-110"/>{grains}</g>
<g transform="translate(296 330) rotate(20)"><path class="s-ink" d="M0 0V-110"/>{grains}</g>
<path class="f-gold s-ink" d="M58 414c-6-96 54-150 142-150s148 54 142 150z"/>
<path class="f-shade" d="M260 280c54 22 80 70 76 134h-64c22-40 18-96-12-134z"/>
<g class="s-ink-soft-thick"><path d="M120 340c26-36 66-50 100-50"/><path d="M146 380c30-34 70-46 110-42"/><path d="M178 410c26-24 62-32 100-28"/></g>
<path class="f-surf s-ink" d="M40 414h320"/>
<g class="f-flour"><circle cx="150" cy="318" r="3"/><circle cx="230" cy="300" r="2.5"/><circle cx="196" cy="350" r="2"/><circle cx="268" cy="336" r="3"/><circle cx="118" cy="372" r="2.5"/></g>
<g transform="translate(320 452)"><circle class="f-gold s-ink" r="40"/><path class="s-ink-soft-thick" d="M0 0c6-3 10 4 4 9-8 6-19-1-17-11 2-14 19-19 30-11 14 10 11 32-4 39"/></g>'''
    else:  # restaurant
        body = '''
<circle class="f-surf s-ink" cx="200" cy="278" r="148"/>
<circle class="f-surf2 s-ink-soft" cx="200" cy="278" r="104"/>
<path class="f-brand" d="M150 262c18-42 92-46 112-6 14 28-14 60-52 58-44-2-74-22-60-52z"/>
<path class="f-shade" d="M244 248c22 22 8 56-24 64 34 0 54-26 40-56z"/>
<g class="f-leaf"><path d="M168 236c10-20 32-24 40-18-6 14-24 24-40 18z"/><path d="M226 300c18-6 36 2 38 12-14 6-32 2-38-12z"/><path d="M152 296c2-16 16-26 26-24-2 12-14 22-26 24z"/></g>
<g class="f-ink"><circle cx="204" cy="262" r="3"/><circle cx="222" cy="276" r="2.5"/><circle cx="188" cy="284" r="2.5"/><circle cx="236" cy="254" r="2"/></g>
<g class="s-ink-thick-round"><path d="M28 130v70M44 130v70M60 130v70"/><path d="M28 200c0 18 32 18 32 0"/><path d="M44 214v226"/></g>
<path class="f-ink" d="M362 128c-22 30-24 92-8 118h10v196a7 7 0 0 0 14 0V128z"/>'''
    return f'<svg class="art-svg" viewBox="0 0 400 500" aria-hidden="true" focusable="false">{body}</svg>'


def art_beauty(kind):
    if kind == "barber":
        return f'''<svg class="art-svg" viewBox="0 0 360 480" aria-hidden="true" focusable="false">
<defs><pattern id="pole" width="84" height="84" patternUnits="userSpaceOnUse" patternTransform="rotate(-34)"><rect class="pole-w" width="84" height="84"/><rect class="pole-r" width="84" height="21"/><rect class="pole-b" y="42" width="84" height="21"/></pattern></defs>
<circle class="f-brand" cx="180" cy="66" r="18"/>
<path class="f-brand" d="M128 108c0-22 23-34 52-34s52 12 52 34z"/>
<rect class="f-brand" x="122" y="100" width="116" height="16" rx="5"/>
<rect x="140" y="112" width="80" height="250" fill="url(#pole)"/>
<rect class="f-hi" x="152" y="112" width="10" height="250"/>
<rect class="f-shadow" x="198" y="112" width="22" height="250"/>
<rect class="f-brand" x="122" y="358" width="116" height="16" rx="5"/>
<path class="f-brand" d="M128 374h104l-10 24h-84z"/>
<rect class="f-brand" x="150" y="398" width="60" height="10" rx="3"/>
<g class="s-brand"><path d="M56 170l46 46M56 216l46-46"/><circle cx="50" cy="164" r="9"/><circle cx="50" cy="222" r="9"/></g>
<g class="s-brand"><rect x="268" y="150" width="54" height="16" rx="4"/><path d="M274 166v24M283 166v28M292 166v28M301 166v28M310 166v28M318 166v24"/></g>
</svg>'''
    waves = "".join(
        f'<path class="wave-l" style="--d:{i*0.4}s" d="M-20 {150+i*28}C70 {90+i*28} 140 {250+i*28} 220 {200+i*28}S330 {120+i*28} 390 {170+i*28}"/>'
        for i in range(7))
    return f'''<svg class="art-svg" viewBox="0 0 360 480" aria-hidden="true" focusable="false">
<circle class="f-sun" cx="236" cy="150" r="74"/>
{waves}
<g class="sprig"><path class="s-white" d="M270 470c-10-60 0-110 40-150"/>
<path class="f-leaf" d="M282 418c-26-6-40-24-38-40 20 2 36 18 38 40zM290 386c22-14 42-12 50 0-14 12-34 12-50 0zM296 356c-22-10-30-30-24-44 18 6 28 24 24 44zM310 334c18-18 38-20 48-10-10 14-30 18-48 10z"/></g>
</svg>'''


def art_torque(kind, city_label):
    if kind == "fitness":
        def ring(r, frac, cls):
            c = 2 * math.pi * r
            return (f'<circle class="ring-bg" cx="220" cy="210" r="{r}"/>'
                    f'<circle class="{cls}" cx="220" cy="210" r="{r}" stroke-dasharray="{c*frac:.1f} {c:.1f}" transform="rotate(-90 220 210)"/>')
        return f'''<svg class="art-svg" viewBox="0 0 440 440" aria-hidden="true" focusable="false">
{ring(168, .78, "ring-a")}{ring(128, .62, "ring-b")}{ring(88, .88, "ring-c")}
<g transform="translate(220 210)" class="s-brand-thick"><path d="M-34-22v44M34-22v44M-50-12v24M50-12v24M-34 0h68"/></g>
<path class="pulse-line" d="M10 404H120l14-30 18 52 22-82 20 60 14-24h18l10-14 12 14H430"/>
</svg>'''
    ticks, labels = [], []
    for i in range(0, 81):
        v = i / 10
        a = math.radians(135 + v / 8 * 270)
        major = i % 10 == 0
        mid = i % 5 == 0
        r1 = 188 if major else (180 if mid else 176)
        r2 = 164 if major else (170 if mid else 170)
        cls = "tick-red" if v >= 6.5 else ("tick-major" if major else "tick")
        ticks.append(f'<line class="{cls}" x1="{220+r1*math.cos(a):.1f}" y1="{220+r1*math.sin(a):.1f}" x2="{220+r2*math.cos(a):.1f}" y2="{220+r2*math.sin(a):.1f}"/>')
        if major:
            labels.append(f'<text class="gauge-num" x="{220+130*math.cos(a):.1f}" y="{220+130*math.sin(a)+8:.1f}">{i//10}</text>')

    def arc(v1, v2, r):
        a1, a2 = math.radians(135 + v1 / 8 * 270), math.radians(135 + v2 / 8 * 270)
        large = 1 if (v2 - v1) / 8 * 270 > 180 else 0
        return (f"M{220+r*math.cos(a1):.1f} {220+r*math.sin(a1):.1f}"
                f"A{r} {r} 0 {large} 1 {220+r*math.cos(a2):.1f} {220+r*math.sin(a2):.1f}")
    na = math.radians(135 + 5.6 / 8 * 270)
    nx, ny = 220 + 158 * math.cos(na), 220 + 158 * math.sin(na)
    px, py = 7 * math.cos(na + math.pi / 2), 7 * math.sin(na + math.pi / 2)
    return f'''<svg class="art-svg" viewBox="0 0 440 440" aria-hidden="true" focusable="false">
<defs><linearGradient id="gsweep" x1="0" y1="1" x2="1" y2="0"><stop offset="0" class="stop-a"/><stop offset="1" class="stop-b"/></linearGradient></defs>
<circle class="dial-ring" cx="220" cy="220" r="204"/>
<circle class="dial-face" cx="220" cy="220" r="196"/>
<path class="sweep" d="{arc(0, 5.6, 154)}"/>
<path class="redzone" d="{arc(6.5, 8, 192)}"/>
{''.join(ticks)}{''.join(labels)}
<text class="gauge-unit" x="220" y="300">RPM x1000</text>
<rect class="readout" x="140" y="326" width="160" height="40" rx="6"/>
<text class="readout-t" x="220" y="352">{esc(city_label)}</text>
<path class="needle" d="M{220+px:.1f} {220+py:.1f}L{nx:.1f} {ny:.1f}L{220-px:.1f} {220-py:.1f}z"/>
<circle class="hub" cx="220" cy="220" r="20"/><circle class="hub-dot" cx="220" cy="220" r="6"/>
</svg>'''


MAP_SVG = '''<svg class="map-svg" viewBox="0 0 480 220" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">
<rect class="m-bg" width="480" height="220"/>
<path class="m-water" d="M-10 176C70 150 130 206 220 190S380 140 490 168V230H-10z"/>
<rect class="m-park" x="330" y="96" width="90" height="48" rx="10"/>
<g class="m-block"><rect x="18" y="14" width="86" height="52" rx="8"/><rect x="124" y="14" width="64" height="52" rx="8"/><rect x="238" y="14" width="74" height="52" rx="8"/><rect x="330" y="14" width="132" height="52" rx="8"/><rect x="18" y="96" width="56" height="48" rx="8"/><rect x="92" y="96" width="96" height="48" rx="8"/><rect x="238" y="96" width="74" height="48" rx="8"/><rect x="436" y="96" width="40" height="48" rx="8"/></g>
<g class="m-road"><path d="M-10 82H490M213 -10V230"/></g>
<g class="m-road-s"><path d="M112 -10V160M323 -10V160M-10 154C120 154 160 150 260 156S420 158 490 150"/></g>
<g class="m-pin"><circle class="m-pulse" cx="213" cy="82" r="26"/><path d="M213 84c-10-13-18-21-18-31a18 18 0 1 1 36 0c0 10-8 18-18 31z"/><circle class="m-pin-dot" cx="213" cy="53" r="6.5"/></g>
</svg>'''


def badge_svg(label, city, icon_name, sprite):
    text = f"{label} • {city} • " if city else f"{label} • "
    text = text.upper()
    reps = max(1, 44 // len(text)) if len(text) <= 44 else 0
    ring_text = (text * reps) if reps else (label.upper() + " • ") * max(1, 44 // (len(label) + 3))
    sprite.use(icon_name)
    return f'''<svg class="badge" viewBox="0 0 160 160" aria-hidden="true" focusable="false">
<defs><path id="badge-c" d="M80 80m-58 0a58 58 0 1 1 116 0a58 58 0 1 1-116 0"/></defs>
<circle class="badge-bg" cx="80" cy="80" r="78"/>
<g class="badge-spin"><text class="badge-t"><textPath href="#badge-c" textLength="360" lengthAdjust="spacing">{esc(ring_text)}</textPath></text></g>
<svg x="58" y="58" width="44" height="44" viewBox="0 0 24 24" class="badge-ico"><use href="#i-{icon_name}"/></svg>
</svg>'''


# --------------------------------------------------------------------------------------------
# CSS
# --------------------------------------------------------------------------------------------

BASE_CSS = r"""
*,*::before,*::after{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;text-size-adjust:100%;scroll-behavior:smooth;scroll-padding-top:var(--scroll-pad,92px)}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--font-body);font-size:17px;line-height:1.65;-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale;overflow-x:clip;text-rendering:optimizeLegibility}
svg{display:block}
a{color:inherit;text-underline-offset:3px;text-decoration-thickness:1px}
h1,h2,h3{margin:0;font-family:var(--font-display);font-weight:var(--display-weight,700);line-height:1.08;letter-spacing:var(--display-tracking,-.02em);text-wrap:balance}
p{margin:0}
ul,ol{margin:0;padding:0;list-style:none}
address{font-style:normal}
table{border-collapse:collapse}
.wrap{width:min(var(--wrap,1180px),calc(100% - 2*var(--gutter,24px)));margin-inline:auto}
.sr-only{position:absolute!important;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.skip-link{position:absolute;left:12px;top:-200px;z-index:1000;background:var(--ink);color:var(--bg);padding:12px 18px;border-radius:10px;font-weight:600;text-decoration:none}
.skip-link:focus{top:12px}
:focus-visible{outline:3px solid var(--focus);outline-offset:3px}
.ico{width:20px;height:20px;flex:none;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.preview-bar{background:#16181d;color:#d9dce3;font:500 13px/1.35 var(--font-body);text-align:center;padding:7px 16px;letter-spacing:.01em}
.preview-bar b{color:#fff;font-weight:600}
.preview-bar .pv-tag{display:inline-block;font-size:10.5px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;border:1px solid rgb(255 255 255/.3);border-radius:4px;padding:1px 6px;margin-right:8px;vertical-align:1px}
.masthead{position:sticky;top:0;z-index:50}
.site-header{background:var(--header-bg);-webkit-backdrop-filter:saturate(1.6) blur(14px);backdrop-filter:saturate(1.6) blur(14px);border-bottom:1px solid var(--header-line);color:var(--header-ink)}
.hdr{display:flex;align-items:center;gap:28px;min-height:74px}
.brand{display:flex;align-items:center;gap:12px;text-decoration:none;min-width:0;margin-right:auto}
.brand-name{display:block;font-family:var(--font-display);font-weight:700;font-size:20px;line-height:1.15;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mark{flex:none;display:grid;place-items:center}
.nav ul{display:flex;gap:30px}
.nav a{text-decoration:none;font-size:15px;font-weight:500;color:var(--header-ink-soft);transition:color .15s}
.nav a:hover{color:var(--header-ink)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:10px;min-height:52px;padding:0 24px;border-radius:var(--btn-radius,12px);font-family:var(--font-body);font-weight:650;font-size:16px;line-height:1.1;text-decoration:none;border:1.5px solid transparent;cursor:pointer;transition:transform .15s ease,box-shadow .2s ease,background-color .2s ease,color .2s ease,border-color .2s ease;white-space:nowrap;-webkit-tap-highlight-color:transparent}
.btn:hover{transform:translateY(-1px)}
.btn:active{transform:translateY(0)}
.btn .ico{width:18px;height:18px}
.btn-cta{background:var(--cta);color:var(--on-cta)}
.btn-ghost{background:transparent;color:inherit;border-color:currentColor}
.btn-call{min-height:46px;padding:0 18px;font-size:15px;background:var(--cta);color:var(--on-cta)}
.call-short{display:none}
.cta-row{display:flex;flex-wrap:wrap;gap:12px}
.hero{position:relative}
.hero-copy{position:relative;min-width:0}
.hero-proof{display:flex;flex-wrap:wrap;align-items:center;gap:12px 26px;font-size:15px}
.hero-proof li{display:flex;align-items:center;gap:9px}
.hero-proof .ico{width:18px;height:18px}
.stars{--s:17px;position:relative;display:inline-block;flex:none;width:calc(var(--s)*5);height:var(--s);background:var(--star-empty) repeat-x 0 0/var(--s) var(--s)}
.stars-fill{position:absolute;inset:0 auto 0 0;background:var(--star-full) repeat-x 0 0/var(--s) var(--s)}
.stars-lg{--s:28px}
.section{position:relative;padding:clamp(76px,10vw,128px) 0}
.sec-head{max-width:700px;margin:0 0 clamp(36px,5vw,56px)}
.sec-head h2{font-size:clamp(34px,4.6vw,56px)}
.sec-sub{margin-top:18px;font-size:18px;color:var(--ink-soft)}
.kicker{display:inline-flex;align-items:center;gap:10px;margin-bottom:16px;font-family:var(--font-body);font-size:13px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:var(--brand-text)}
.svc-grid{display:grid;grid-template-columns:repeat(var(--cols,3),minmax(0,1fr));gap:20px}
.svc-banner{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:20px 32px;margin-top:20px}
.svc-banner h3{font-size:24px}
.svc-banner p{margin-top:6px;font-size:16px}
.svc{position:relative;min-width:0}
.svc h3{overflow-wrap:anywhere}
.svc-link{display:inline-flex;align-items:center;gap:6px;text-decoration:none;font-weight:600;font-size:15px}
.svc-link::after{content:"";position:absolute;inset:0;border-radius:inherit}
.svc-link .ico{width:16px;height:16px;transition:transform .2s}
.svc:hover .svc-link .ico{transform:translateX(4px)}
.svc-link:focus-visible{outline:none}
.svc:focus-within{outline:3px solid var(--focus);outline-offset:3px}
.about-grid{display:grid;grid-template-columns:1fr 1fr;gap:clamp(40px,6vw,88px);align-items:start}
.about-grid.solo{grid-template-columns:1fr;max-width:760px;text-align:center;justify-items:center}
.about-text{margin-top:22px;font-size:18px;color:var(--ink-soft)}
.about-text p+p{margin-top:14px}
.owner{margin-top:22px;font-weight:600}
.points{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.point h3{font-size:19px;margin:14px 0 6px;line-height:1.2}
.point p{font-size:15.5px;color:var(--ink-soft);line-height:1.55}
.point-ico{display:grid;place-items:center;width:44px;height:44px;border-radius:12px}
.rating-card{position:relative;display:grid;grid-template-columns:auto 1fr;gap:clamp(28px,5vw,64px);align-items:center}
.rating-num{display:flex;align-items:baseline;gap:8px;font-family:var(--font-display);line-height:.9}
.rating-num .big{font-size:clamp(88px,12vw,150px);font-weight:var(--display-weight,800);letter-spacing:-.04em}
.rating-num .of{font-size:clamp(22px,2.4vw,30px);opacity:.78}
.rating-meta h2{font-size:clamp(28px,3.6vw,44px);margin-top:16px}
.rating-meta p{margin-top:12px;font-size:16.5px}
.rating-meta .btn{margin-top:24px}
.visit-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:20px;align-items:stretch}
.card{position:relative;border-radius:var(--card-radius,22px);padding:28px}
.card h3{display:flex;align-items:center;gap:10px;font-size:22px;margin-bottom:16px}
.card h3 .ico{width:22px;height:22px;color:var(--brand-text)}
.map-card{padding:0;overflow:hidden;display:flex;flex-direction:column}
.map-art{height:190px;overflow:hidden}
.map-svg{width:100%;height:100%}
.map-body{padding:24px 28px 28px;display:flex;flex-direction:column;gap:16px;flex:1}
.map-body address{font-size:17px;line-height:1.5}
.map-body .btn{align-self:flex-start;margin-top:auto}
.m-bg{fill:var(--map-bg)}.m-water{fill:var(--map-water)}.m-park{fill:var(--map-park)}.m-block{fill:var(--map-block)}
.m-road path{stroke:var(--map-road);stroke-width:14;fill:none;stroke-linecap:round}
.m-road-s path{stroke:var(--map-road);stroke-width:6;fill:none;stroke-linecap:round}
.m-pin path{fill:var(--map-pin)}.m-pin-dot{fill:#fff}
.m-pulse{fill:var(--map-pin);opacity:.18;transform-origin:213px 82px;animation:pulse 2.6s ease-out infinite}
@keyframes pulse{0%{transform:scale(.5);opacity:.35}100%{transform:scale(1.6);opacity:0}}
.hours{width:100%;font-size:15.5px;font-variant-numeric:tabular-nums}
.hours th{text-align:left;font-weight:600;padding:10px 12px 10px 0;vertical-align:top}
.hours td{text-align:right;padding:10px 0;color:var(--ink-soft)}
.hours tr+tr th,.hours tr+tr td{border-top:1px dashed var(--line)}
.hours tr.is-today th,.hours tr.is-today td{color:var(--brand-text);font-weight:700}
.hours tr.is-today th::after{content:"Today";margin-left:8px;font-size:11px;letter-spacing:.08em;text-transform:uppercase;padding:2px 7px;border-radius:999px;background:var(--brand);color:var(--on-brand);vertical-align:2px}
.hours-note{margin-top:14px;font-size:14px;color:var(--ink-soft)}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.chips li{padding:7px 14px;border-radius:999px;font-size:14.5px;font-weight:500;line-height:1.4}
.contact-grid{display:grid;grid-template-columns:.9fr 1.1fr;gap:clamp(40px,6vw,88px);align-items:start}
.contact-copy h2{font-size:clamp(34px,4.6vw,56px)}
.contact-copy>p{margin-top:18px;font-size:18px}
.contact-list{margin-top:32px}
.contact-list a,.contact-list div{display:flex;align-items:center;gap:16px;padding:16px 0;text-decoration:none}
.contact-list small{display:block;font-size:12.5px;font-weight:600;letter-spacing:.1em;text-transform:uppercase;opacity:.7}
.contact-list span{font-size:17.5px;font-weight:600;line-height:1.35;overflow-wrap:anywhere}
.ci{display:grid;place-items:center;flex:none;width:48px;height:48px;border-radius:14px}
.quote-form{display:grid;grid-template-columns:1fr 1fr;gap:18px;padding:clamp(24px,4vw,40px)}
.form-title{grid-column:1/-1;font-size:24px}
.field{display:flex;flex-direction:column;gap:7px;min-width:0}
.span-2{grid-column:1/-1}
.field label{font-size:14px;font-weight:600}
.field .opt{font-weight:400;opacity:.65}
.field input,.field select,.field textarea{font:inherit;font-size:16px;color:var(--field-ink);background:var(--field-bg);border:1.5px solid var(--field-line);border-radius:var(--field-radius,12px);padding:12px 14px;min-height:52px;width:100%;transition:border-color .15s,box-shadow .15s}
.field textarea{min-height:120px;resize:vertical;line-height:1.5}
.field select{appearance:none;-webkit-appearance:none;background-image:var(--chev);background-repeat:no-repeat;background-position:right 14px center;background-size:16px;padding-right:42px}
.field input::placeholder,.field textarea::placeholder{color:var(--field-ph)}
.field input:focus,.field select:focus,.field textarea:focus{outline:none;border-color:var(--brand);box-shadow:0 0 0 4px rgb(var(--brand-rgb)/.2)}
.btn-block{grid-column:1/-1;width:100%;min-height:56px;font-size:17px}
.form-note{grid-column:1/-1;font-size:13.5px;line-height:1.5;text-align:center;color:var(--field-note)}
.call-card{display:flex;flex-direction:column;gap:16px;align-items:flex-start;padding:clamp(24px,4vw,40px)}
.call-card p{color:var(--field-note)}
.site-footer{padding:72px 0 36px;font-size:15.5px}
.foot-grid{display:grid;grid-template-columns:1.4fr 1fr 1fr 1fr;gap:40px}
.foot-h{font-family:var(--font-body);font-size:12.5px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;margin-bottom:16px;opacity:.65}
.foot-grid ul li+li{margin-top:8px}
.foot-grid a{text-decoration:none}
.foot-grid a:hover{text-decoration:underline}
.foot-brand p{margin-top:16px;max-width:28em;opacity:.8}
.foot-bottom{display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px;margin-top:56px;padding-top:24px;border-top:1px solid var(--foot-line);font-size:14px;opacity:.75}
.foot-hours{display:grid;grid-template-columns:auto 1fr;gap:6px 14px}
.marquee{overflow:hidden}
.marquee-track{display:flex;width:max-content;animation:marquee 50s linear infinite}
.marquee-track>span{display:inline-flex;align-items:center;gap:28px;padding-right:28px;white-space:nowrap}
@keyframes marquee{to{transform:translateX(-50%)}}
.badge-spin{transform-origin:80px 80px;animation:spin 36s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*,*::before,*::after{animation:none!important;transition:none!important}}
@media (max-width:1020px){.nav{display:none}.foot-grid{grid-template-columns:1fr 1fr}.svc-grid{grid-template-columns:repeat(auto-fill,minmax(260px,1fr))}}
@media (max-width:900px){.about-grid,.contact-grid{grid-template-columns:1fr}.rating-card{grid-template-columns:1fr}}
@media (max-width:560px){
 :root{--gutter:20px}
 body{font-size:16.5px}
 .hdr{min-height:64px;gap:14px}
 .brand-name{white-space:normal;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;font-size:16px;line-height:1.15}
 .call-full{display:none}.call-short{display:inline}
 .btn-call{min-height:44px;padding:0 16px}
 .cta-row .btn{flex:1 1 100%}
 .points{grid-template-columns:1fr;gap:12px}
 .t-trades .point,.t-food .point,.t-torque .point{display:grid;grid-template-columns:auto 1fr;column-gap:16px;align-items:start;padding:18px}
 .t-trades .point-ico,.t-food .point-ico,.t-torque .point-ico{grid-row:span 2;width:40px;height:40px}
 .t-trades .point h3,.t-food .point h3,.t-torque .point h3{margin:2px 0 4px}
 .quote-form{grid-template-columns:1fr}
 .foot-grid{grid-template-columns:1fr}
 .sec-sub,.contact-copy>p,.about-text{font-size:17px}
 .preview-bar{font-size:12px;padding:6px 12px}
}
"""

THEME_CSS = {}

THEME_CSS["trades"] = r"""
.t-trades{--btn-radius:12px;--display-tracking:-.035em;--display-weight:750;--card-radius:22px}
.t-trades .mark{width:42px;height:42px;border-radius:12px;background:var(--brand);color:var(--on-brand);box-shadow:0 8px 18px -8px rgb(var(--brand-rgb)/.7)}
.t-trades .mark .ico{width:22px;height:22px;stroke-width:2}
.t-trades .brand-name{font-weight:750;letter-spacing:-.02em}
.t-trades .art-svg .ln.win{fill:rgb(var(--accent-rgb)/.2)}
.t-trades .art-svg .ln.door{fill:rgb(255 255 255/.07)}
.t-trades .art-svg .glow{fill:rgb(var(--accent-rgb)/.14)}
.t-trades .btn-call{box-shadow:0 8px 20px -10px rgb(var(--accent-rgb)/.9)}
.t-trades .hero{color:#fff;overflow:hidden;background:radial-gradient(1000px 560px at 92% -10%,rgb(var(--brand-rgb)/.6),transparent 62%),radial-gradient(760px 460px at -8% 115%,rgb(var(--accent-rgb)/.16),transparent 60%),var(--deep);padding:clamp(52px,7vw,100px) 0 clamp(72px,9vw,120px)}
.t-trades.has-facts .hero{padding-bottom:clamp(112px,12vw,170px)}
.t-trades .hero-deco{position:absolute;inset:0;background-image:linear-gradient(rgb(255 255 255/.055) 1px,transparent 1px),linear-gradient(90deg,rgb(255 255 255/.055) 1px,transparent 1px);background-size:46px 46px;-webkit-mask-image:radial-gradient(ellipse 75% 75% at 72% 30%,#000 15%,transparent 78%);mask-image:radial-gradient(ellipse 75% 75% at 72% 30%,#000 15%,transparent 78%)}
.t-trades .hero-grid{position:relative;display:grid;grid-template-columns:1.08fr .92fr;gap:clamp(40px,6vw,84px);align-items:center}
.t-trades .eyebrow{display:inline-flex;align-items:center;gap:10px;max-width:100%;padding:7px 15px 7px 11px;border:1px solid rgb(255 255 255/.16);background:rgb(255 255 255/.06);border-radius:999px;font-size:14px;font-weight:600;color:rgb(255 255 255/.9);margin-bottom:26px}
.t-trades .eyebrow .dot{flex:none;width:8px;height:8px;border-radius:50%;background:var(--accent-hi);box-shadow:0 0 0 4px rgb(var(--accent-rgb)/.22)}
.t-trades h1{font-size:clamp(42px,5.7vw,78px);line-height:1.0;font-weight:800;letter-spacing:-.03em;color:#fff}
.t-trades h1 em{font-style:normal;color:var(--accent-hi);background:var(--swoosh) no-repeat 0 96%/100% .3em;padding-bottom:.08em;-webkit-box-decoration-break:clone;box-decoration-break:clone}
.t-trades .lede{margin-top:26px;font-size:clamp(17px,1.45vw,19.5px);color:rgb(255 255 255/.76);max-width:34em}
.t-trades .cta-row{margin-top:36px}
.t-trades .hero .btn-cta{box-shadow:0 16px 32px -14px rgb(var(--accent-rgb)/.85)}
.t-trades .hero .btn-ghost{color:#fff;border-color:rgb(255 255 255/.3)}
.t-trades .hero .btn-ghost:hover{background:rgb(255 255 255/.08);border-color:rgb(255 255 255/.5)}
.t-trades .hero-proof{margin-top:36px;color:rgb(255 255 255/.82)}
.t-trades .hero-proof .ico{color:var(--accent-hi)}
.t-trades .hero-proof strong{color:#fff}
.t-trades .hero-art{position:relative;margin:10px 10px 10px 0}
.t-trades .art-card{position:relative;border-radius:28px;padding:34px 22px 44px;background:linear-gradient(155deg,rgb(255 255 255/.13),rgb(255 255 255/.035) 60%);border:1px solid rgb(255 255 255/.15);box-shadow:0 50px 90px -40px rgb(0 0 0/.75),inset 0 1px 0 rgb(255 255 255/.12);overflow:hidden}
.t-trades .art-card::before{content:"";position:absolute;inset:0;background-image:linear-gradient(rgb(255 255 255/.06) 1px,transparent 1px),linear-gradient(90deg,rgb(255 255 255/.06) 1px,transparent 1px);background-size:23px 23px;opacity:.7}
.t-trades .art-cap{position:absolute;z-index:1;left:24px;bottom:18px;display:flex;gap:12px;font-size:11px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:rgb(255 255 255/.5)}
.t-trades .art-svg{position:relative;width:100%;height:auto}
.t-trades .art-svg .ln{fill:none;stroke:rgb(255 255 255/.9);stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round}
.t-trades .art-svg .ln-thin{fill:none;stroke:rgb(255 255 255/.55);stroke-width:1.6}
.t-trades .art-svg .ln-soft{fill:none;stroke:rgb(255 255 255/.32);stroke-width:1.6;stroke-dasharray:3 6;stroke-linecap:round}
.t-trades .art-svg .ln-ac{fill:none;stroke:var(--accent-hi);stroke-width:3;stroke-linecap:round;stroke-linejoin:round}
.t-trades .art-svg .fl-body{fill:var(--art-body)}
.t-trades .art-svg .fl-deep{fill:var(--art-deep)}
.t-trades .art-svg .fl-ac{fill:var(--accent-hi)}
.t-trades .art-svg .fl-ac2{fill:rgb(var(--accent-rgb)/.22)}
.t-trades .art-svg .fl-br{fill:var(--brand-hi)}
.t-trades .art-svg .fl-wh{fill:#fff}
.t-trades .art-svg .pipe-o{fill:none;stroke:var(--accent-hi);stroke-width:14;stroke-linejoin:round}
.t-trades .art-svg .pipe-i{fill:none;stroke:var(--art-deep);stroke-width:7;stroke-linejoin:round}
.t-trades .art-svg .ring{fill:none;stroke:rgb(var(--accent-rgb)/.45);stroke-width:1.6;stroke-dasharray:4 7}
.t-trades .art-svg .shine{fill:none;stroke:rgb(255 255 255/.75);stroke-width:3;stroke-linecap:round}
.t-trades .art-svg .wave{fill:none;stroke:var(--accent-hi);stroke-width:2.6;stroke-linecap:round;opacity:.85}
.t-trades .art-svg .shingle{fill:none;stroke:rgb(var(--accent-rgb)/.75);stroke-width:1.8}
.t-trades .art-svg .stripe{fill:none;stroke:rgb(var(--accent-rgb)/.5);stroke-width:2;stroke-dasharray:14 10;stroke-linecap:round}
.t-trades .art-svg .dash{fill:none;stroke:var(--accent-hi);stroke-width:3;stroke-dasharray:2 9;stroke-linecap:round}
.t-trades .art-svg .handle{fill:none;stroke:var(--accent-hi);stroke-width:10;stroke-linecap:round}
.t-trades .float{position:absolute;z-index:2;display:flex;align-items:center;gap:12px;background:#fff;color:var(--ink);border-radius:16px;padding:12px 18px 12px 12px;box-shadow:0 26px 50px -20px rgb(0 0 0/.6);font-size:13.5px;line-height:1.3;max-width:min(270px,80%)}
.t-trades .float strong{display:block;font-size:16px;font-weight:700;letter-spacing:-.01em}
.t-trades .float span{color:var(--ink-soft)}
.t-trades .float .fi{flex:none;width:42px;height:42px;border-radius:12px;display:grid;place-items:center;background:rgb(var(--brand-rgb)/.1);color:var(--brand-text)}
.t-trades .float .fi .ico{width:21px;height:21px}
.t-trades .float .stars{--s:14px;margin-bottom:3px}
.t-trades .float-a{top:-22px;left:-30px}
.t-trades .float-b{bottom:-24px;right:-22px}
.t-trades .facts{position:relative;z-index:3;margin-top:-72px}
.t-trades .facts-list{display:grid;grid-template-columns:repeat(var(--facts,4),1fr);background:#fff;border-radius:22px;box-shadow:0 40px 70px -40px rgb(15 23 42/.45),0 0 0 1px var(--line)}
.t-trades .facts-list li{display:flex;align-items:center;gap:16px;padding:26px 28px;min-width:0}
.t-trades .facts-list li+li{border-left:1px solid var(--line)}
.t-trades .facts-list .fi{flex:none;width:48px;height:48px;border-radius:14px;display:grid;place-items:center;background:rgb(var(--brand-rgb)/.09);color:var(--brand-text)}
.t-trades .facts-list strong{display:block;font-family:var(--font-display);font-size:28px;font-weight:800;letter-spacing:-.03em;line-height:1.05}
.t-trades .facts-list span{display:block;color:var(--ink-soft);font-size:14.5px;line-height:1.35}
.t-trades .services{padding-top:clamp(80px,9vw,124px)}
.t-trades .svc{display:flex;flex-direction:column;gap:10px;padding:28px;border:1px solid var(--line);border-radius:20px;background:#fff;transition:transform .2s ease,box-shadow .25s ease,border-color .2s ease}
.t-trades .svc:hover{transform:translateY(-3px);border-color:rgb(var(--brand-rgb)/.35);box-shadow:0 26px 44px -26px rgb(var(--brand-rgb)/.45)}
.t-trades .svc-ico{display:grid;place-items:center;width:56px;height:56px;border-radius:16px;background:rgb(var(--brand-rgb)/.09);color:var(--brand-text);margin-bottom:10px;transition:background-color .2s,color .2s}
.t-trades .svc:hover .svc-ico{background:var(--brand);color:var(--on-brand)}
.t-trades .svc-ico .ico{width:27px;height:27px}
.t-trades .svc h3{font-size:21px;font-weight:700;letter-spacing:-.02em;line-height:1.2}
.t-trades .svc p{color:var(--ink-soft);font-size:15.5px;line-height:1.55}
.t-trades .svc-link{margin-top:auto;padding-top:10px;color:var(--brand-text)}
.t-trades .svc-num{position:absolute;top:26px;right:26px;font-size:13px;font-weight:700;letter-spacing:.06em;color:var(--ink-soft);opacity:.45}
.t-trades .compact{gap:14px}
.t-trades .compact .svc{flex-direction:row;align-items:center;gap:18px;padding:18px 20px 18px 18px;border-radius:18px}
.t-trades .compact .svc-ico{margin:0;width:56px;height:56px;border-radius:15px}
.t-trades .compact .svc h3{flex:1;font-size:18.5px;line-height:1.25}
.t-trades .compact .svc-num{display:none}
.t-trades .compact .svc-link{flex:none;margin:0;padding:0;width:40px;height:40px;border-radius:50%;justify-content:center;gap:0;font-size:0;background:var(--bg-alt);transition:background-color .2s,color .2s}
.t-trades .compact .svc:hover .svc-link{background:var(--accent);color:var(--on-accent)}
.t-trades .compact .svc-link .ico{width:17px;height:17px}
.t-trades .svc-banner{padding:28px 32px;border-radius:22px;color:#fff;background:radial-gradient(700px 260px at 100% 0%,rgb(var(--brand-rgb)/.6),transparent 70%),var(--deep)}
.t-trades .svc-banner h3{color:#fff;font-size:26px}
.t-trades .svc-banner p{color:rgb(255 255 255/.74)}
.t-trades .points .point:last-child:nth-child(odd){grid-column:1/-1}
.t-trades .about{background:var(--bg-alt)}
.t-trades .about h2{font-size:clamp(34px,4.4vw,54px)}
.t-trades .about .btn{margin-top:30px}
.t-trades .point{background:#fff;border-radius:18px;padding:24px;border:1px solid var(--line)}
.t-trades .point-ico{background:var(--brand);color:var(--on-brand)}
.t-trades .rating-card{color:#fff;border-radius:28px;padding:clamp(36px,6vw,72px);overflow:hidden;background:radial-gradient(700px 380px at 100% 0%,rgb(var(--brand-rgb)/.55),transparent 65%),var(--deep)}
.t-trades .rating-card::before{content:"";position:absolute;inset:0;background-image:linear-gradient(rgb(255 255 255/.05) 1px,transparent 1px),linear-gradient(90deg,rgb(255 255 255/.05) 1px,transparent 1px);background-size:40px 40px;-webkit-mask-image:linear-gradient(90deg,#000,transparent 70%);mask-image:linear-gradient(90deg,#000,transparent 70%)}
.t-trades .rating-card>*{position:relative}
.t-trades .rating-num .big{color:#fff}
.t-trades .rating-meta .kicker{color:var(--accent-hi)}
.t-trades .rating-meta p{color:rgb(255 255 255/.72)}
.t-trades .rating-meta .btn{background:#fff;color:var(--ink)}
.t-trades .card{background:#fff;border:1px solid var(--line)}
.t-trades .visit{background:var(--bg-alt)}
.t-trades .chips li{background:var(--bg-alt);border:1px solid var(--line)}
.t-trades .map-body .btn{background:var(--brand);color:var(--on-brand)}
.t-trades .contact{color:#fff;background:radial-gradient(900px 500px at 0% 0%,rgb(var(--brand-rgb)/.45),transparent 60%),var(--deep)}
.t-trades .contact .kicker{color:var(--accent-hi)}
.t-trades .contact-copy>p{color:rgb(255 255 255/.75)}
.t-trades .contact-list li+li{border-top:1px solid rgb(255 255 255/.12)}
.t-trades .ci{background:rgb(255 255 255/.08);color:var(--accent-hi);border:1px solid rgb(255 255 255/.12)}
.t-trades .quote-form,.t-trades .call-card{background:#fff;color:var(--ink);border-radius:26px;box-shadow:0 50px 80px -40px rgb(0 0 0/.7)}
.t-trades .site-footer{background:var(--deeper);color:rgb(255 255 255/.86)}
.t-trades .foot-brand .mark{box-shadow:none}
@media (max-width:1020px){.t-trades .facts-list{grid-template-columns:1fr 1fr}.t-trades .facts-list li:nth-child(3){border-left:0}.t-trades .facts-list li:nth-child(n+3){border-top:1px solid var(--line)}}
@media (max-width:900px){.t-trades .hero-grid{grid-template-columns:1fr}.t-trades .hero-art{max-width:560px;margin:24px 12px 12px}}
@media (max-width:560px){
 .t-trades .float{padding:10px 14px 10px 10px;font-size:12.5px}
 .t-trades .float strong{font-size:14.5px}
 .t-trades .float .fi{width:36px;height:36px}
 .t-trades .float-a{top:-18px;left:-10px}
 .t-trades .float-b{bottom:-20px;right:-10px}
 .t-trades .facts-list li{padding:18px 16px;gap:12px;flex-direction:column;align-items:flex-start}
 .t-trades .facts-list .fi{width:40px;height:40px}
 .t-trades .facts-list strong{font-size:24px}
 .t-trades .facts-list span{font-size:13.5px}
 .t-trades .facts{margin-top:-56px}
 .t-trades.has-facts .hero{padding-bottom:96px}
 .t-trades .hero-art{margin:20px 4px 12px}
}
"""

THEME_CSS["food"] = r"""
.t-food{--btn-radius:999px;--display-weight:500;--display-tracking:-.02em;--card-radius:24px;background-image:var(--noise)}
.t-food .mark{width:46px;height:46px;border-radius:50%;background:var(--brand);color:var(--on-brand);font-family:var(--font-display);font-style:italic;font-weight:600;font-size:18px;letter-spacing:-.02em}
.t-food .brand-name{font-family:var(--font-display);font-weight:600;font-size:22px;letter-spacing:-.015em}
.t-food .hero{padding:clamp(40px,6vw,92px) 0 clamp(64px,8vw,110px);overflow:hidden}
.t-food .hero-deco{position:absolute;width:min(60vw,760px);aspect-ratio:1;right:-14%;top:-22%;border-radius:50%;background:radial-gradient(circle,rgb(var(--brand-rgb)/.12),transparent 65%)}
.t-food .hero-grid{position:relative;display:grid;grid-template-columns:1.12fr .88fr;gap:clamp(40px,7vw,110px);align-items:center}
.t-food .eyebrow{display:flex;align-items:center;gap:14px;font-size:13px;font-weight:600;letter-spacing:.18em;text-transform:uppercase;color:var(--accent-text);margin-bottom:28px}
.t-food .eyebrow::before{content:"";flex:none;width:38px;height:1.5px;background:currentColor}
.t-food .eyebrow .dot{display:none}
.t-food h1{font-size:clamp(48px,6.8vw,100px);line-height:.98;font-weight:420;letter-spacing:-.035em;font-variation-settings:"opsz" 144}
.t-food h1 em{font-style:italic;font-weight:380;color:var(--brand-text)}
.t-food .lede{margin-top:28px;font-size:clamp(17px,1.45vw,19.5px);color:var(--ink-soft);max-width:31em}
.t-food .cta-row{margin-top:36px}
.t-food .btn-cta{box-shadow:0 14px 28px -14px rgb(var(--brand-rgb)/.8)}
.t-food .btn-cta:hover{background:var(--ink);color:var(--bg)}
.t-food .btn-ghost{color:var(--ink);border-color:rgb(var(--ink-rgb)/.35)}
.t-food .btn-ghost:hover{border-color:var(--ink);background:rgb(var(--ink-rgb)/.04)}
.t-food .hero-proof{margin-top:36px;color:var(--ink-soft)}
.t-food .hero-proof .ico{color:var(--brand-text)}
.t-food .hero-proof strong{color:var(--ink)}
.t-food .hero-art{position:relative;margin:0 0 0 auto;width:100%;max-width:480px}
.t-food .arch{position:relative;aspect-ratio:4/5;border-radius:999px 999px 30px 30px;overflow:hidden;background:radial-gradient(130% 75% at 50% 8%,var(--arch-hi),var(--arch-lo));box-shadow:0 40px 70px -40px rgb(var(--ink-rgb)/.55)}
.t-food .arch::after{content:"";position:absolute;inset:14px;border-radius:999px 999px 20px 20px;border:1.5px solid rgb(255 255 255/.55);pointer-events:none}
.t-food .arch .art-svg{position:absolute;left:4%;right:4%;bottom:0;width:92%;height:auto}
.t-food .art-svg .f-surf{fill:var(--surface)}.t-food .art-svg .f-surf2{fill:var(--bg)}
.t-food .art-svg .s-ink{stroke:var(--ink);stroke-width:3;stroke-linejoin:round;fill-opacity:1}
.t-food .art-svg .s-ink:not([class*=f-]){fill:none}
.t-food .art-svg .s-ink-soft{fill:none;stroke:rgb(var(--ink-rgb)/.22);stroke-width:2}
.t-food .art-svg .f-surf2.s-ink-soft{fill:var(--bg)}
.t-food .art-svg .s-ink-thick{fill:none;stroke:var(--ink);stroke-width:17;stroke-linecap:round}
.t-food .art-svg .s-surf-thick{fill:none;stroke:var(--surface);stroke-width:10;stroke-linecap:round}
.t-food .art-svg .s-ink-thick-round path{fill:none;stroke:var(--ink);stroke-width:7;stroke-linecap:round}
.t-food .art-svg .s-ink-soft-thick path,.t-food .art-svg path.s-ink-soft-thick{fill:none;stroke:rgb(var(--ink-rgb)/.55);stroke-width:4;stroke-linecap:round}
.t-food .art-svg .f-coffee{fill:var(--coffee)}
.t-food .art-svg .f-crema{fill:var(--crema)}
.t-food .art-svg .f-bean ellipse{fill:var(--coffee)}
.t-food .art-svg .s-crema-line path{fill:none;stroke:var(--crema);stroke-width:2.5;stroke-linecap:round}
.t-food .art-svg .f-shade{fill:rgb(var(--ink-rgb)/.08)}
.t-food .art-svg .f-gold{fill:var(--gold)}
.t-food .art-svg .f-flour circle{fill:#fff;opacity:.85}
.t-food .art-svg .f-brand{fill:var(--brand)}
.t-food .art-svg .f-leaf path{fill:var(--accent)}
.t-food .art-svg .f-ink,.t-food .art-svg .f-ink circle{fill:var(--ink)}
.t-food .art-svg .steam path{fill:none;stroke:rgb(var(--ink-rgb)/.4);stroke-width:4;stroke-linecap:round;animation:steam 4.5s ease-in-out infinite}
.t-food .art-svg .steam path:nth-child(2){animation-delay:-1.5s}.t-food .art-svg .steam path:nth-child(3){animation-delay:-3s}
@keyframes steam{0%,100%{transform:translateY(0);opacity:.85}50%{transform:translateY(-8px);opacity:.35}}
.t-food .badge{position:absolute;z-index:2;left:-44px;top:16%;width:128px;height:128px;filter:drop-shadow(0 16px 24px rgb(var(--ink-rgb)/.25))}
.t-food .badge-bg{fill:var(--ink)}
.t-food .badge-t{fill:var(--bg);font:600 11.5px var(--font-body);letter-spacing:.1em}
.t-food .badge-ico{fill:none;stroke:var(--gold);stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.t-food .ticket{position:absolute;z-index:2;right:-18px;bottom:34px;display:flex;align-items:center;gap:12px;max-width:min(270px,82%);background:var(--surface);border-radius:16px;padding:14px 18px 14px 14px;box-shadow:0 24px 40px -20px rgb(var(--ink-rgb)/.45);font-size:13.5px;line-height:1.35;color:var(--ink-soft)}
.t-food .ticket strong{display:block;color:var(--ink);font-size:15.5px}
.t-food .ticket .fi{flex:none;display:grid;place-items:center;width:40px;height:40px;border-radius:50%;background:var(--bg-alt);color:var(--brand-text)}
.t-food .marquee{background:var(--brand);color:var(--on-brand);padding:20px 0;font-family:var(--font-display);font-style:italic;font-weight:400;font-size:clamp(22px,2.6vw,32px);line-height:1.2}
.t-food .marquee .ico{width:18px;height:18px;opacity:.75;fill:currentColor;stroke:none}
.t-food .services .sec-head,.t-food .reviews .sec-head{text-align:center;margin-inline:auto}
.t-food .menu{position:relative;background:var(--surface);border-radius:30px;padding:clamp(36px,6vw,80px) clamp(22px,6vw,80px);box-shadow:0 40px 80px -50px rgb(var(--ink-rgb)/.5),0 0 0 1px var(--line)}
.t-food .menu::before{content:"";position:absolute;inset:12px;border:1px solid var(--line);border-radius:22px;pointer-events:none}
.t-food .orn{display:flex;align-items:center;justify-content:center;gap:14px;color:var(--brand-text);margin-bottom:14px}
.t-food .orn::before,.t-food .orn::after{content:"";width:46px;height:1px;background:currentColor;opacity:.6}
.t-food .orn .ico{width:18px;height:18px}
.t-food .sec-head h2{font-weight:450;letter-spacing:-.03em}
.t-food .sec-head h2 em{font-style:italic;color:var(--brand-text)}
.t-food .svc-grid{grid-template-columns:1fr 1fr;gap:0 64px}
.t-food .svc{display:grid;grid-template-columns:56px 1fr;align-items:center;gap:4px 20px;padding:24px 0;border-bottom:1px dashed var(--line)}
.t-food .svc-ico{grid-row:span 2;display:grid;place-items:center;width:56px;height:56px;border-radius:50%;background:var(--bg);color:var(--brand-text);border:1px solid var(--line)}
.t-food .svc-ico .ico{width:25px;height:25px;stroke-width:1.6}
.t-food .svc h3{font-size:clamp(22px,2.2vw,27px);font-weight:500;letter-spacing:-.015em;line-height:1.2}
.t-food .svc p{grid-column:2;color:var(--ink-soft);font-size:15.5px;line-height:1.5}
.t-food .svc-num{display:none}
.t-food .about{background:var(--bg-alt)}
.t-food .about h2{font-size:clamp(34px,4.6vw,58px);font-weight:450}
.t-food .about h2 em{font-style:italic;color:var(--brand-text)}
.t-food .about-text{font-size:19px}
.t-food .point{background:var(--surface);border-radius:20px;padding:24px;box-shadow:0 0 0 1px var(--line)}
.t-food .point-ico{border-radius:50%;background:var(--brand);color:var(--on-brand)}
.t-food .points .point:last-child:nth-child(odd){grid-column:1/-1}
.t-food .point h3{font-weight:550;font-size:21px}
.t-food .reviews{text-align:center}
.t-food .rating-card{grid-template-columns:1fr;justify-items:center;max-width:760px;margin:0 auto}
.t-food .rating-num .big{font-weight:400;font-style:italic;color:var(--brand-text)}
.t-food .rating-meta h2{font-weight:450}
.t-food .rating-meta p{color:var(--ink-soft)}
.t-food .rating-meta .btn{border:1.5px solid rgb(var(--ink-rgb)/.35);color:var(--ink)}
.t-food .visit .sec-head{max-width:none}
.t-food .card{background:var(--surface);box-shadow:0 0 0 1px var(--line)}
.t-food .card h3{font-weight:550}
.t-food .hours-card{background:var(--deep);color:var(--bg);box-shadow:none}
.t-food .hours-card h3,.t-food .hours-card h3 .ico{color:var(--bg)}
.t-food .hours-card .hours tr{display:flex;align-items:baseline}
.t-food .hours-card .hours tr::after{content:"";order:1;flex:1;margin:0 12px;border-bottom:2px dotted rgb(var(--bg-rgb)/.3);transform:translateY(-4px)}
.t-food .hours-card .hours th{order:0;padding:9px 0;font-family:var(--font-display);font-size:19px;font-weight:500}
.t-food .hours-card .hours td{order:2;padding:9px 0;color:rgb(var(--bg-rgb)/.8)}
.t-food .hours-card .hours tr+tr th,.t-food .hours-card .hours tr+tr td{border-top:0}
.t-food .hours-card .hours tr.is-today th,.t-food .hours-card .hours tr.is-today td{color:var(--gold)}
.t-food .hours-card .hours-note{color:rgb(var(--bg-rgb)/.7)}
.t-food .chips li{background:var(--bg);border:1px solid var(--line)}
.t-food .map-body .btn{background:var(--brand);color:var(--on-brand)}
.t-food .contact{background:var(--bg-alt)}
.t-food .contact-copy h2{font-weight:450}
.t-food .contact-copy>p{color:var(--ink-soft)}
.t-food .contact-list li+li{border-top:1px solid var(--line)}
.t-food .ci{border-radius:50%;background:var(--surface);color:var(--brand-text);box-shadow:0 0 0 1px var(--line)}
.t-food .quote-form,.t-food .call-card{background:var(--surface);border-radius:28px;box-shadow:0 40px 70px -45px rgb(var(--ink-rgb)/.5),0 0 0 1px var(--line)}
.t-food .site-footer{background:var(--deep);color:rgb(var(--bg-rgb)/.88)}
.t-food .site-footer .brand-name{font-size:26px}
@media (max-width:900px){.t-food .hero-grid{grid-template-columns:1fr}.t-food .hero-art{margin:12px auto 0;max-width:420px}.t-food .svc-grid{grid-template-columns:1fr}}
@media (max-width:560px){
 .t-food .badge{width:96px;height:96px;left:-14px;top:10%}
 .t-food .ticket{right:-8px;bottom:20px;padding:11px 14px 11px 11px}
 .t-food .hero-art{max-width:330px;margin-left:auto;margin-right:12px}
 .t-food .menu{border-radius:22px}
 .t-food .brand-name{font-size:19px}
 .t-food .menu::before{inset:8px;border-radius:16px}
 .t-food .svc{grid-template-columns:46px 1fr;gap:2px 16px;padding:20px 0}
 .t-food .svc-ico{width:46px;height:46px}
}
"""

THEME_CSS["beauty"] = r"""
.t-beauty{--btn-radius:999px;--display-weight:500;--display-tracking:-.01em;--card-radius:4px}
.t-beauty .mark{width:44px;height:44px;border-radius:50%;border:1px solid currentColor;font-family:var(--font-display);font-style:italic;font-size:19px;line-height:1}
.t-beauty .brand-name{font-family:var(--font-body);font-weight:500;text-transform:uppercase;letter-spacing:.24em;font-size:14.5px}
.t-beauty .nav a{text-transform:uppercase;letter-spacing:.14em;font-size:12.5px}
.t-beauty .btn{font-weight:500;letter-spacing:.06em;text-transform:uppercase;font-size:14px}
.t-beauty .btn-call{font-size:13px}
.t-beauty .hero{padding:clamp(36px,5vw,72px) 0 clamp(72px,9vw,120px);overflow:hidden}
.t-beauty .hero-deco{position:absolute;inset:auto auto -30% -10%;width:60vw;aspect-ratio:1;border-radius:50%;background:radial-gradient(circle,rgb(var(--brand-rgb)/.09),transparent 65%)}
.t-beauty .hero-grid{position:relative;display:grid;grid-template-columns:1.15fr .85fr;gap:clamp(40px,7vw,120px);align-items:center}
.t-beauty .eyebrow{display:flex;align-items:center;gap:16px;font-size:12.5px;font-weight:500;letter-spacing:.26em;text-transform:uppercase;color:var(--ink-soft);margin-bottom:24px}
.t-beauty .eyebrow .dot{flex:none;width:30px;height:1px;background:var(--brand-text)}
.t-beauty h1{font-size:clamp(50px,6.9vw,100px);line-height:.95;font-weight:500;letter-spacing:-.025em}
.t-beauty h1 em{font-style:italic;color:var(--brand-text)}
.t-beauty .lede{margin-top:26px;font-size:clamp(17px,1.4vw,19px);color:var(--ink-soft);max-width:30em}
.t-beauty .cta-row{margin-top:34px;align-items:center;gap:14px 26px}
.t-beauty .hero .btn-cta{padding:0 30px}
.t-beauty .btn-cta:hover{background:var(--brand);color:var(--on-brand)}
.t-beauty .hero .btn-ghost{border:0;padding:0 2px;min-height:44px;border-bottom:1px solid currentColor;border-radius:0;color:var(--ink)}
.t-beauty .hero-proof{margin-top:36px;padding-top:24px;border-top:1px solid var(--line);color:var(--ink-soft);font-size:14.5px}
.t-beauty .hero-proof .ico{color:var(--brand-text)}
.t-beauty .hero-proof strong{color:var(--ink)}
.t-beauty .hero-art{position:relative;width:100%;max-width:440px;margin:0 0 0 auto}
.t-beauty .arch{position:relative;aspect-ratio:3/4;border-radius:999px 999px 0 0;overflow:hidden;background:linear-gradient(172deg,var(--arch-hi),var(--arch-lo))}
.t-beauty .arch-line{position:absolute;inset:-16px 16px 16px -16px;border:1px solid var(--brand-text);border-radius:999px 999px 0 0;opacity:.5}
.t-beauty .arch .art-svg{position:absolute;inset:0;width:100%;height:100%}
.t-beauty .art-svg .f-sun{fill:rgb(255 255 255/.28)}
.t-beauty .art-svg .wave-l{fill:none;stroke:rgb(255 255 255/.75);stroke-width:1.4}
.t-beauty .art-svg .s-white,.t-beauty .art-svg .s-white *{fill:none;stroke:#fff;stroke-width:2;stroke-linecap:round}
.t-beauty .art-svg .f-leaf{fill:rgb(255 255 255/.85)}
.t-beauty .art-svg .f-brand{fill:var(--brand)}
.t-beauty .art-svg .f-glass{fill:var(--pole-glass)}
.t-beauty .art-svg .pole-r{fill:var(--accent)}.t-beauty .art-svg .pole-w{fill:#f3ece0}.t-beauty .art-svg .pole-b{fill:#2c4a7a}
.t-beauty .art-svg .f-hi{fill:rgb(255 255 255/.28)}.t-beauty .art-svg .f-shadow{fill:rgb(0 0 0/.22)}
.t-beauty .art-svg .s-brand,.t-beauty .art-svg .s-brand *{fill:none;stroke:var(--brand);stroke-width:2.4;stroke-linecap:round}
.t-beauty .badge{position:absolute;z-index:2;left:-56px;bottom:12%;width:128px;height:128px}
.t-beauty .badge-bg{fill:var(--surface);stroke:var(--line)}
.t-beauty .badge-t{fill:var(--ink);font:500 11px var(--font-body);letter-spacing:.16em}
.t-beauty .badge-ico{fill:none;stroke:var(--brand-text);stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round}
.t-beauty .services .sec-head{display:grid;grid-template-columns:1fr 1fr;gap:16px 64px;max-width:none;align-items:end}
.t-beauty .services .sec-head .sec-sub{margin:0}
.t-beauty .kicker{color:var(--brand-text);font-weight:500;letter-spacing:.26em;font-size:12px}
.t-beauty .sec-head h2{font-size:clamp(42px,5.6vw,72px);font-weight:500;letter-spacing:-.02em}
.t-beauty .sec-head h2 em{font-style:italic;color:var(--brand-text)}
.t-beauty .svc-grid{grid-template-columns:1fr 1fr;gap:0 72px;border-top:1px solid var(--line)}
.t-beauty .svc{display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:6px 24px;padding:28px 6px;border-bottom:1px solid var(--line);transition:background-color .2s}
.t-beauty .svc:hover{background:rgb(var(--brand-rgb)/.05)}
.t-beauty .svc-num{grid-row:span 2;align-self:start;padding-top:10px;font-size:12px;letter-spacing:.2em;color:var(--brand-text)}
.t-beauty .svc h3{grid-column:2;font-size:clamp(26px,2.6vw,32px);font-weight:500;line-height:1.15;transition:color .2s}
.t-beauty .svc:hover h3{font-style:italic;color:var(--brand-text)}
.t-beauty .svc p{grid-column:2;color:var(--ink-soft);font-size:15.5px;line-height:1.5}
.t-beauty .svc-ico{grid-column:3;grid-row:1/span 2;display:grid;place-items:center;width:48px;height:48px;border-radius:50%;border:1px solid var(--line);color:var(--brand-text);transition:background-color .2s,color .2s,border-color .2s}
.t-beauty .svc:hover .svc-ico{background:var(--brand);border-color:var(--brand);color:var(--on-brand)}
.t-beauty .svc-ico .ico{width:21px;height:21px;stroke-width:1.5}
.t-beauty .svc-link{grid-column:2;font-size:12.5px;letter-spacing:.14em;text-transform:uppercase;font-weight:500;color:var(--ink-soft)}
.t-beauty .about{background:var(--bg-alt);text-align:center}
.t-beauty .about-grid{grid-template-columns:1fr;max-width:900px;margin-inline:auto;justify-items:center}
.t-beauty .about h2{font-size:clamp(40px,5vw,64px);font-weight:500}
.t-beauty .about h2 em{font-style:italic;color:var(--brand-text)}
.t-beauty .about-text{max-width:42em;margin-inline:auto}
.t-beauty .about-text.statement{font-family:var(--font-display);font-size:clamp(24px,2.8vw,34px);line-height:1.35;color:var(--ink);font-style:italic}
.t-beauty .points{width:100%;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.t-beauty .point{padding:28px 20px;display:flex;flex-direction:column;align-items:center}
.t-beauty .point+.point{border-left:1px solid var(--line)}
.t-beauty .point-ico{border-radius:50%;border:1px solid var(--line);color:var(--brand-text)}
.t-beauty .point h3{font-size:24px;font-weight:500}
.t-beauty .about .btn{margin-top:8px}
.t-beauty .reviews .rating-card{border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:clamp(36px,5vw,64px) 0}
.t-beauty .rating-num .big{font-weight:500;font-style:italic;color:var(--brand-text)}
.t-beauty .rating-meta h2{font-weight:500}
.t-beauty .rating-meta p{color:var(--ink-soft)}
.t-beauty .rating-meta .btn{border:1px solid currentColor;color:var(--ink)}
.t-beauty .visit{background:var(--bg-alt)}
.t-beauty .card{background:var(--surface);border:1px solid var(--line)}
.t-beauty .card h3{font-size:28px;font-weight:500}
.t-beauty .chips li{border:1px solid var(--line);background:var(--bg)}
.t-beauty .map-body .btn{background:var(--ink);color:var(--bg)}
.t-beauty .contact-copy h2{font-weight:500}
.t-beauty .contact-copy>p{color:var(--ink-soft)}
.t-beauty .contact-list li+li{border-top:1px solid var(--line)}
.t-beauty .ci{border-radius:50%;border:1px solid var(--line);color:var(--brand-text)}
.t-beauty .quote-form,.t-beauty .call-card{background:var(--surface);border:1px solid var(--line)}
.t-beauty .field label{font-weight:500;letter-spacing:.04em}
.t-beauty .site-footer{background:var(--deep);color:rgb(var(--on-deep-rgb)/.86)}
.t-beauty.v-barber .hero-deco{background:radial-gradient(circle,rgb(var(--brand-rgb)/.12),transparent 65%)}
.t-beauty.v-barber h1{font-weight:400;line-height:1;letter-spacing:-.015em;font-size:clamp(50px,7vw,104px)}
.t-beauty.v-barber .sec-head h2,.t-beauty.v-barber .about h2,.t-beauty.v-barber .svc h3,.t-beauty.v-barber .card h3,.t-beauty.v-barber .point h3,.t-beauty.v-barber .rating-meta h2,.t-beauty.v-barber .contact-copy h2{font-weight:400}
.t-beauty.v-barber .arch{background:radial-gradient(120% 80% at 50% 10%,#2a2622,#151311)}
.t-beauty.v-barber .badge-bg{fill:var(--brand);stroke:none}
.t-beauty.v-barber .badge-t{fill:#1a1714}
.t-beauty.v-barber .badge-ico{stroke:#1a1714}
.t-beauty.v-barber .map-body .btn{background:var(--brand);color:var(--on-brand)}
.t-beauty.v-barber .site-footer{border-top:1px solid var(--line)}
@media (max-width:900px){.t-beauty .hero-grid{grid-template-columns:1fr}.t-beauty .hero-art{margin:18px auto 0;max-width:340px}.t-beauty .svc-grid{grid-template-columns:1fr}.t-beauty .services .sec-head{grid-template-columns:1fr}}
@media (max-width:560px){
 .t-beauty .brand-name{letter-spacing:.12em;font-size:12.5px;line-height:1.45}
 .t-beauty .hero-art{max-width:280px;margin-right:16px}
 .t-beauty .badge{width:100px;height:100px;left:-34px}
 .t-beauty .svc{gap:4px 16px;padding:22px 2px}
 .t-beauty .point+.point{border-left:0;border-top:1px solid var(--line)}
}
"""

THEME_CSS["torque"] = r"""
.t-torque{--btn-radius:6px;--display-weight:800;--display-tracking:-.005em;--card-radius:10px}
.t-torque h1,.t-torque h2,.t-torque h3{text-transform:uppercase}
.t-torque .mark{width:46px;height:38px;background:var(--brand);color:var(--on-brand);clip-path:polygon(18% 0,100% 0,82% 100%,0 100%);font-family:var(--font-display);font-weight:800;font-size:19px;letter-spacing:.02em}
.t-torque .brand-name{font-weight:800;text-transform:uppercase;font-size:22px;letter-spacing:.02em}
.t-torque .nav a{text-transform:uppercase;letter-spacing:.1em;font-size:13.5px;font-weight:600}
.t-torque .btn{font-family:var(--font-display);text-transform:uppercase;letter-spacing:.06em;font-size:18px;font-weight:700}
.t-torque .btn-call{font-size:16px}
.t-torque .hero{overflow:hidden;padding:clamp(48px,7vw,100px) 0 clamp(72px,9vw,120px);background:radial-gradient(800px 520px at 78% 30%,rgb(var(--brand-rgb)/.16),transparent 65%),var(--bg)}
.t-torque .hero-deco{position:absolute;inset:0;background:repeating-linear-gradient(115deg,rgb(255 255 255/.03) 0 2px,transparent 2px 22px);-webkit-mask-image:linear-gradient(100deg,transparent 30%,#000 75%);mask-image:linear-gradient(100deg,transparent 30%,#000 75%)}
.t-torque .hero::after{content:"";position:absolute;left:0;right:0;bottom:0;height:4px;background:linear-gradient(90deg,var(--brand) 0 22%,transparent 22%)}
.t-torque .hero-grid{position:relative;display:grid;grid-template-columns:1.2fr .8fr;gap:clamp(36px,5vw,72px);align-items:center}
.t-torque .eyebrow{display:flex;align-items:center;gap:14px;font-size:14px;font-weight:600;letter-spacing:.22em;text-transform:uppercase;color:var(--brand-text);margin-bottom:22px}
.t-torque .eyebrow .dot{flex:none;width:30px;height:3px;background:var(--brand)}
.t-torque h1{font-size:clamp(54px,7.2vw,104px);line-height:.9;letter-spacing:-.005em}
.t-torque h1 em{font-style:normal;color:var(--brand-text)}
.t-torque .lede{margin-top:28px;font-size:clamp(17px,1.45vw,19.5px);color:var(--ink-soft);max-width:33em}
.t-torque .cta-row{margin-top:36px}
.t-torque .btn-cta{box-shadow:0 0 0 0 rgb(var(--brand-rgb)/.5),0 18px 40px -16px rgb(var(--brand-rgb)/.8)}
.t-torque .btn-ghost{border-color:rgb(255 255 255/.25);color:var(--ink)}
.t-torque .btn-ghost:hover{border-color:var(--brand);color:var(--brand-text)}
.t-torque .hero-proof{margin-top:36px;color:var(--ink-soft)}
.t-torque .hero-proof .ico{color:var(--brand-text)}
.t-torque .hero-proof strong{color:var(--ink)}
.t-torque .hero-art{position:relative}
.t-torque .panel{position:relative;padding:clamp(18px,3vw,34px);background:radial-gradient(circle at 50% 45%,rgb(var(--brand-rgb)/.12),transparent 62%),linear-gradient(180deg,var(--surface),var(--bg-alt));border:1px solid var(--line);border-radius:10px}
.t-torque .panel::before{content:"";position:absolute;inset:-1px;pointer-events:none;background:linear-gradient(var(--brand),var(--brand)) top left/26px 2px,linear-gradient(var(--brand),var(--brand)) top left/2px 26px,linear-gradient(var(--brand),var(--brand)) top right/26px 2px,linear-gradient(var(--brand),var(--brand)) top right/2px 26px,linear-gradient(var(--brand),var(--brand)) bottom left/26px 2px,linear-gradient(var(--brand),var(--brand)) bottom left/2px 26px,linear-gradient(var(--brand),var(--brand)) bottom right/26px 2px,linear-gradient(var(--brand),var(--brand)) bottom right/2px 26px;background-repeat:no-repeat}
.t-torque .panel-cap{display:flex;justify-content:space-between;gap:10px;font-family:var(--font-display);font-size:14px;font-weight:600;letter-spacing:.18em;text-transform:uppercase;color:var(--ink-soft);margin-bottom:8px}
.t-torque .panel-cap b{color:var(--brand-text);font-weight:700}
.t-torque .art-svg{width:100%;height:auto}
.t-torque .art-svg .dial-ring{fill:none;stroke:var(--line);stroke-width:2}
.t-torque .art-svg .dial-face{fill:var(--bg)}
.t-torque .art-svg .tick{stroke:rgb(255 255 255/.28);stroke-width:1.5}
.t-torque .art-svg .tick-major{stroke:var(--ink);stroke-width:3.5}
.t-torque .art-svg .tick-red{stroke:var(--brand);stroke-width:3}
.t-torque .art-svg .redzone{fill:none;stroke:rgb(var(--brand-rgb)/.5);stroke-width:8}
.t-torque .art-svg .sweep{fill:none;stroke:url(#gsweep);stroke-width:10;stroke-linecap:round;opacity:.9}
.t-torque .art-svg .stop-a{stop-color:rgb(var(--brand-rgb)/.05)}.t-torque .art-svg .stop-b{stop-color:var(--brand)}
.t-torque .art-svg .gauge-num{fill:var(--ink-soft);font:700 24px var(--font-display);text-anchor:middle}
.t-torque .art-svg .gauge-unit{fill:var(--ink-soft);font:600 13px var(--font-body);letter-spacing:.2em;text-anchor:middle}
.t-torque .art-svg .readout{fill:var(--surface);stroke:var(--line)}
.t-torque .art-svg .readout-t{fill:var(--brand-text);font:700 19px var(--font-display);letter-spacing:.14em;text-anchor:middle}
.t-torque .art-svg .needle{fill:var(--brand)}
.t-torque .art-svg .hub{fill:var(--surface);stroke:var(--brand);stroke-width:3}
.t-torque .art-svg .hub-dot{fill:var(--brand)}
.t-torque .art-svg .ring-bg{fill:none;stroke:rgb(255 255 255/.06);stroke-width:28}
.t-torque .art-svg .ring-a,.t-torque .art-svg .ring-b,.t-torque .art-svg .ring-c{fill:none;stroke-width:28;stroke-linecap:round}
.t-torque .art-svg .ring-a{stroke:var(--brand)}.t-torque .art-svg .ring-b{stroke:var(--accent)}.t-torque .art-svg .ring-c{stroke:var(--ink)}
.t-torque .art-svg .s-brand-thick path{fill:none;stroke:var(--brand);stroke-width:12;stroke-linecap:round}
.t-torque .art-svg .pulse-line{fill:none;stroke:var(--brand);stroke-width:4;stroke-linejoin:round;stroke-linecap:round}
.t-torque .facts{background:var(--bg-alt);border-bottom:1px solid var(--line)}
.t-torque .facts-list{display:grid;grid-template-columns:repeat(var(--facts,4),1fr)}
.t-torque .facts-list li{padding:34px 28px;display:flex;flex-direction:column;gap:6px}
.t-torque .facts-list li+li{border-left:1px solid var(--line)}
.t-torque .facts-list .fi{display:none}
.t-torque .facts-list strong{display:block;font-family:var(--font-display);font-size:clamp(44px,5vw,64px);font-weight:800;line-height:.9;color:var(--brand-text)}
.t-torque .facts-list span{display:block;margin-top:8px;font-size:13.5px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:var(--ink-soft)}
.t-torque .kicker{letter-spacing:.22em}
.t-torque .kicker::before{content:"";width:26px;height:3px;background:var(--brand)}
.t-torque .sec-head h2{font-size:clamp(42px,5.6vw,72px);line-height:.95}
.t-torque .svc-grid{gap:14px}
.t-torque .svc{display:flex;flex-direction:column;gap:10px;padding:30px 28px 26px;background:var(--surface);border:1px solid var(--line);border-radius:10px;overflow:hidden;transition:border-color .2s,transform .2s,background-color .2s}
.t-torque .svc::before{content:"";position:absolute;left:0;top:0;height:3px;width:100%;background:var(--brand);transform:scaleX(0);transform-origin:left;transition:transform .3s ease}
.t-torque .svc:hover{border-color:rgb(var(--brand-rgb)/.5);transform:translateY(-3px);background:var(--surface-2)}
.t-torque .svc:hover::before{transform:scaleX(1)}
.t-torque .svc-ico{display:grid;place-items:center;width:54px;height:54px;border-radius:8px;background:rgb(var(--brand-rgb)/.12);color:var(--brand-text);margin-bottom:12px}
.t-torque .svc-ico .ico{width:27px;height:27px}
.t-torque .svc-num{position:absolute;top:14px;right:20px;font-family:var(--font-display);font-size:58px;font-weight:800;line-height:1;color:transparent;-webkit-text-stroke:1px rgb(255 255 255/.14)}
.t-torque .svc h3{font-size:26px;font-weight:700;letter-spacing:.01em;line-height:1.05}
.t-torque .svc p{color:var(--ink-soft);font-size:15.5px;line-height:1.55}
.t-torque .svc-link{margin-top:auto;padding-top:12px;color:var(--brand-text);font-family:var(--font-display);text-transform:uppercase;letter-spacing:.1em;font-size:15px}
.t-torque .svc-banner{padding:28px 32px;border-radius:10px;background:var(--brand);color:var(--on-brand)}
.t-torque .svc-banner h3{font-size:34px;line-height:1}
.t-torque .svc-banner p{opacity:.85}
.t-torque .svc-banner .btn{background:var(--on-brand);color:var(--brand);box-shadow:none}
.t-torque .points .point:last-child:nth-child(odd){grid-column:1/-1}
.t-torque .about{background:var(--bg-alt);border-block:1px solid var(--line)}
.t-torque .about h2{font-size:clamp(40px,5.2vw,66px);line-height:.95}
.t-torque .about .btn{margin-top:30px}
.t-torque .point{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:24px}
.t-torque .point-ico{background:var(--brand);color:var(--on-brand);border-radius:8px}
.t-torque .point h3{font-size:22px;letter-spacing:.01em}
.t-torque .rating-card{padding:clamp(32px,5vw,64px);border:1px solid var(--line);border-radius:10px;background:radial-gradient(600px 300px at 0% 50%,rgb(var(--brand-rgb)/.14),transparent 70%),var(--surface);overflow:hidden}
.t-torque .rating-num .big{color:var(--brand-text);font-weight:800}
.t-torque .rating-meta h2{line-height:1}
.t-torque .rating-meta p{color:var(--ink-soft)}
.t-torque .rating-meta .btn{border-color:rgb(255 255 255/.25);color:var(--ink)}
.t-torque .card{background:var(--surface);border:1px solid var(--line)}
.t-torque .card h3{font-size:26px}
.t-torque .chips li{background:var(--bg);border:1px solid var(--line);font-weight:600}
.t-torque .map-body .btn{background:var(--brand);color:var(--on-brand)}
.t-torque .contact{background:var(--bg-alt);border-top:1px solid var(--line)}
.t-torque .contact-copy h2{line-height:.95}
.t-torque .contact-copy>p{color:var(--ink-soft)}
.t-torque .contact-list li+li{border-top:1px solid var(--line)}
.t-torque .ci{background:rgb(var(--brand-rgb)/.12);color:var(--brand-text);border-radius:8px}
.t-torque .quote-form,.t-torque .call-card{background:var(--surface);border:1px solid var(--line);border-radius:10px}
.t-torque .form-title{font-size:30px}
.t-torque .site-footer{background:var(--deep);border-top:1px solid var(--line);color:rgb(var(--ink-rgb)/.86)}
@media (max-width:1020px){.t-torque .facts-list{grid-template-columns:1fr 1fr}.t-torque .facts-list li:nth-child(3){border-left:0}.t-torque .facts-list li:nth-child(n+3){border-top:1px solid var(--line)}}
@media (max-width:900px){.t-torque .hero-grid{grid-template-columns:1fr}.t-torque .hero-art{max-width:460px}}
@media (max-width:560px){.t-torque .facts-list li{padding:22px 18px}.t-torque .svc-num{font-size:48px}.t-torque .brand-name{font-size:19px}}
"""


def noise_uri(rgb_tuple, alpha=0.07):
    r, g, b = (c / 255 for c in rgb_tuple)
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'>"
           "<feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/>"
           f"<feColorMatrix values='0 0 0 0 {r:.3f} 0 0 0 0 {g:.3f} 0 0 0 0 {b:.3f} 0 0 0 {alpha} 0'/></filter>"
           "<rect width='100%' height='100%' filter='url(#n)'/></svg>")
    return 'url("data:image/svg+xml,' + urllib.parse.quote(svg, safe="/:=' ,.") + '")'


def svg_uri(svg):
    return 'url("data:image/svg+xml,' + urllib.parse.quote(svg, safe="/:=' ,.") + '")'


def star_uri(color):
    return svg_uri(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><path fill='{color}' "
                   "d='M12 2.5l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.4l-5.9 3.1 1.2-6.5L2.5 9.4l6.6-.9z'/></svg>")


def chev_uri(color):
    return svg_uri(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='{color}' "
                   "stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M6 9l6 6 6-6'/></svg>")


def swoosh_uri(color):
    return svg_uri(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 200 20' preserveAspectRatio='none'>"
                   f"<path d='M3 14C50 6 120 4 197 9' fill='none' stroke='{color}' stroke-width='5' "
                   "stroke-linecap='round' opacity='.55'/></svg>")


def build_vars(theme, variant, niche, custom_colors):
    """Compute the color tokens for a page."""
    if theme == "trades":
        brand, accent, deep = TRADES_PAL.get(niche, TRADES_PAL["other"])
        p = dict(PALETTES["trades"], brand=brand, accent=accent, deep=deep)
    else:
        p = dict(PALETTES[f"{theme}:{variant}"])
    if custom_colors and p["dark"]:
        vivid = sorted(custom_colors, key=lambda c: contrast(c, p["bg"]), reverse=True)
        p["brand"] = vivid[0]
        rest = [c for c in custom_colors if c != p["brand"]]
        if rest and contrast(rest[0], p["bg"]) >= 2.2:
            p["accent"] = rest[0]
        darkest = min(custom_colors, key=lum)
        if darkest != p["brand"] and lum(darkest) < 0.06:
            base = mix(darkest, "#05070a", 0.72)
            p.update(bg=base, bg_alt=mix(base, "#ffffff", .025), surface=mix(base, "#ffffff", .05),
                     line=mix(base, "#ffffff", .13), deep=mix(base, "#000000", .4))
    elif custom_colors:
        p["brand"] = custom_colors[0]
        if len(custom_colors) > 1:
            p["accent"] = custom_colors[1]
        if theme == "trades":
            p["deep"] = mix(p["brand"], "#05070c", 0.84)
    if theme == "trades":
        p["bg_alt"] = mix("#f4f6f9", p["brand"], 0.035)
    dark = p["dark"]
    bg = p["bg"]
    if dark:  # brand must stand out on a dark page
        p["brand"] = ensure_contrast(p["brand"], bg, 3.2)
        p["accent"] = ensure_contrast(p["accent"], bg, 3.0)
    v = {
        "--bg": bg, "--bg-alt": p["bg_alt"], "--surface": p["surface"], "--surface-2": mix(p["surface"], "#ffffff", .04),
        "--ink": p["ink"], "--ink-soft": p["ink_soft"], "--line": p["line"],
        "--brand": p["brand"], "--accent": p["accent"], "--deep": p["deep"],
        "--brand-rgb": rgb_str(p["brand"]), "--accent-rgb": rgb_str(p["accent"]), "--ink-rgb": rgb_str(p["ink"]),
        "--bg-rgb": rgb_str(bg),
        "--brand-text": ensure_contrast(ensure_contrast(p["brand"], bg, 4.6), p["bg_alt"], 4.6),
        "--accent-text": ensure_contrast(ensure_contrast(p["accent"], bg, 4.6), p["bg_alt"], 4.6),
        "--on-brand": best_text(p["brand"]), "--on-accent": best_text(p["accent"]),
        "--focus": ensure_contrast(p["brand"], bg, 3.2),
        "--star-full": star_uri("#f5b301"), "--star-empty": star_uri("#c9ced6" if not dark else "#3a404a"),
        "--chev": chev_uri(p["ink_soft"]),
        "--field-bg": "#ffffff" if not dark else p["bg"], "--field-ink": p["ink"], "--field-line": p["line"],
        "--field-ph": mix(p["ink_soft"], p["surface"], .25), "--field-note": p["ink_soft"],
        "--header-bg": f"rgb({rgb_str(bg)} / .86)", "--header-line": p["line"],
        "--header-ink": p["ink"], "--header-ink-soft": p["ink_soft"],
        "--foot-line": "rgb(255 255 255 / .12)",
        "--map-bg": mix(bg, p["ink"], .05) if not dark else mix(p["surface"], "#ffffff", .03),
        "--map-block": mix(bg, p["ink"], .1) if not dark else mix(p["surface"], "#ffffff", .07),
        "--map-road": "#ffffff" if not dark else mix(p["surface"], "#ffffff", .16),
        "--map-water": mix(mix(bg, "#3b82c4", .28), p["ink"], .04) if not dark else mix(p["surface"], "#3b82c4", .25),
        "--map-park": mix(bg, "#4f9d5d", .25) if not dark else mix(p["surface"], "#4f9d5d", .22),
        "--map-pin": p["brand"],
        "--on-deep-rgb": rgb_str(best_text(p["deep"], "#101318", p["bg"] if not dark else "#ffffff")),
    }
    v["--cta"], v["--on-cta"] = p["brand"], v["--on-brand"]
    if theme == "trades":
        v["--accent-hi"] = ensure_contrast(p["accent"], p["deep"], 4.6)
        v["--brand-hi"] = ensure_contrast(p["brand"], p["deep"], 3.0)
        v["--cta"], v["--on-cta"] = p["accent"], best_text(p["accent"])
        v["--deeper"] = mix(p["deep"], "#000000", .35)
        v["--art-body"] = mix(p["deep"], "#ffffff", .07)
        v["--art-deep"] = mix(p["deep"], "#ffffff", .03)
        v["--swoosh"] = swoosh_uri(v["--accent-hi"])
        v["--theme-color"] = p["deep"]
        v["--header-bg"] = "rgb(255 255 255 / .88)"
    elif theme == "food":
        v["--arch-hi"] = mix(p["brand"], bg, .78)
        v["--arch-lo"] = mix(p["brand"], bg, .42)
        v["--coffee"] = mix(p["brand"], "#2a160b", .62)
        v["--crema"] = mix(p["brand"], "#f6e6cf", .72)
        v["--gold"] = mix("#d79a3c", p["brand"], .15)
        v["--noise"] = noise_uri(rgb(p["ink"]), .055)
        v["--theme-color"] = bg
    elif theme == "beauty":
        if not dark:
            v["--arch-hi"] = mix(p["brand"], bg, .8)
            v["--arch-lo"] = mix(p["brand"], p["accent"], .35)
            v["--cta"], v["--on-cta"] = p["ink"], bg
        else:
            v["--arch-hi"] = mix(p["surface"], "#ffffff", .05)
            v["--arch-lo"] = p["bg"]
            v["--cta"], v["--on-cta"] = p["brand"], best_text(p["brand"])
            v["--pole-glass"] = "#f3ece0"
        v["--theme-color"] = bg
    else:
        v["--brand-on-dark"] = p["bg"]
        v["--theme-color"] = bg
    if dark:
        v["--header-bg"] = f"rgb({rgb_str(bg)} / .82)"
        v["--foot-line"] = "rgb(255 255 255 / .1)"
    elif theme in ("food", "beauty"):
        v["--foot-line"] = f"rgb({rgb_str(p['bg'])} / .16)"
    return v


# --------------------------------------------------------------------------------------------
# Data normalization
# --------------------------------------------------------------------------------------------

US_STATES = set("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND "
                "OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split())


def normalize(raw):
    warnings = []
    b = {}
    b["name"] = clean(raw.get("name")) or "Your Business"
    if not clean(raw.get("name")):
        warnings.append("missing name")
    b["id"] = slugify(clean(raw.get("id")) or b["name"])
    niche = (clean(raw.get("niche")) or "other").lower().strip()
    niche = {"hvac/heating": "hvac", "heating": "hvac", "coffee": "cafe", "café": "cafe", "gym": "fitness",
             "barbershop": "barber", "hair": "salon", "beauty": "salon", "mechanic": "auto", "auto repair": "auto",
             "pest control": "pest", "lawn": "landscaping", "painter": "painting", "roofer": "roofing",
             "plumber": "plumbing", "cleaner": "cleaning", "food": "restaurant"}.get(niche, niche)
    if niche not in NICHES:
        warnings.append(f"unknown niche {niche!r}, using 'other'")
        niche = "other"
    b["niche"] = niche
    b["city"] = clean(raw.get("city"))
    st = clean(raw.get("state"))
    b["state"] = st.upper() if st and len(st) == 2 else st
    b["address"] = clean(raw.get("address"))
    b["phone"] = phone_info(raw.get("phone"))
    if not b["phone"]:
        warnings.append("no usable phone: call buttons fall back to the contact section")
    b["email"] = valid_email(raw.get("email"))
    if not b["email"]:
        warnings.append("no usable email: quote form replaced by a call card")
    b["current_site"] = safe_url(raw.get("current_site"))

    profiles = []
    for p in as_list(raw.get("other_profiles")):
        url, label = None, None
        if isinstance(p, dict):
            url = safe_url(p.get("url") or p.get("link") or p.get("href"))
            label = clean(p.get("name") or p.get("platform") or p.get("type") or p.get("label"))
        else:
            url = safe_url(p)
        if not url:
            continue
        host = urllib.parse.urlsplit(url).netloc.lower() + urllib.parse.urlsplit(url).path.lower()
        net = next((n for k, n in NETWORKS if k in host), None)
        profiles.append({"url": url, "label": net or label or urllib.parse.urlsplit(url).netloc.replace("www.", "")})
    seen = set()
    b["profiles"] = [p for p in profiles if not (p["url"] in seen or seen.add(p["url"]))]

    services = []
    for s in as_list(raw.get("services")):
        if isinstance(s, dict):
            n = clean(s.get("name") or s.get("title") or s.get("service"))
            d = clean(s.get("description") or s.get("desc") or s.get("details"))
            if n:
                services.append({"name": n[:80], "desc": d})
        elif isinstance(s, str):
            services.append({"name": s[:80], "desc": None})
    b["services_from_data"] = bool(services)
    if not services:
        services = [{"name": n, "desc": None} for n in NICHES[niche]["defaults"]]
        if services:
            warnings.append("no services in data: used generic niche defaults (review before sending)")
    b["services"] = services[:12]

    b["hours"] = hours_rows(raw.get("hours"))
    b["service_area"] = [a for a in as_list(raw.get("service_area")) if isinstance(a, str)][:24]
    y = raw.get("years_in_business")
    yn = num(y)
    b["years"] = None
    if yn and 1800 < yn <= TODAY.year:
        b["years"] = {"since": int(yn)}
    elif yn and 0 < yn < 200:
        b["years"] = {"count": int(yn)}
    b["about"] = raw.get("about") if isinstance(raw.get("about"), str) and clean(raw.get("about")) else None
    r = num(raw.get("rating"))
    b["rating"] = round(r, 1) if r and 0 < r <= 5 else None
    rc = num(raw.get("review_count"))
    b["review_count"] = int(rc) if rc and rc >= 1 else None
    b["rating_source"] = clean(raw.get("rating_source"))
    b["owner"] = clean(raw.get("owner_name"))
    b["custom_colors"] = parse_brand_colors(raw.get("brand_colors"))
    return b, warnings


NETWORKS = [("facebook.com", "Facebook"), ("fb.com", "Facebook"), ("instagram.com", "Instagram"), ("yelp.", "Yelp"),
            ("g.page", "Google"), ("maps.app.goo.gl", "Google"), ("goo.gl/maps", "Google"), ("google.", "Google"),
            ("business.site", "Google"), ("nextdoor.com", "Nextdoor"), ("tiktok.com", "TikTok"),
            ("twitter.com", "X"), ("x.com", "X"), ("linkedin.com", "LinkedIn"), ("youtube.com", "YouTube"),
            ("bbb.org", "BBB"), ("angi.com", "Angi"), ("angieslist.com", "Angi"), ("houzz.com", "Houzz"),
            ("thumbtack.com", "Thumbtack"), ("homeadvisor.com", "HomeAdvisor"), ("tripadvisor.", "Tripadvisor"),
            ("doordash.com", "DoorDash"), ("ubereats.com", "Uber Eats"), ("grubhub.com", "Grubhub"),
            ("opentable.com", "OpenTable"), ("booksy.com", "Booksy"), ("vagaro.com", "Vagaro"),
            ("styleseat.com", "StyleSeat"), ("square.site", "Square"), ("squareup.com", "Square"),
            ("toasttab.com", "Toast"), ("mindbodyonline.com", "Mindbody"), ("classpass.com", "ClassPass"),
            ("glossgenius.com", "GlossGenius"), ("fresha.com", "Fresha"), ("schedulicity.com", "Schedulicity")]
BOOKING = {"Booksy", "Vagaro", "StyleSeat", "Square", "Mindbody", "GlossGenius", "Fresha", "Schedulicity", "OpenTable"}
ORDERING = {"DoorDash", "Uber Eats", "Grubhub", "Toast"}


# --------------------------------------------------------------------------------------------
# Page builder
# --------------------------------------------------------------------------------------------

def initials(name):
    stop = {"the", "and", "&", "of", "co", "co.", "llc", "inc", "inc.", "ltd", "company", "a"}
    words = [w for w in re.split(r"[\s\-/]+", name) if w and w.lower() not in stop and re.search(r"[A-Za-z0-9]", w)]
    letters = "".join(re.sub(r"[^A-Za-z0-9]", "", w)[:1] for w in words[:2]).upper()
    return letters or name[:1].upper()


def accent_html(template, **kw):
    """Escape a template, turning [bracketed] text into <em>."""
    out = []
    for i, part in enumerate(re.split(r"[\[\]]", template)):
        txt = esc(part.format(**kw))
        out.append(f"<em>{txt}</em>" if i % 2 == 1 else txt)
    return "".join(out)


def stars_html(rating, cls="stars"):
    pct = max(0, min(100, rating / 5 * 100))
    return (f'<span class="{cls}" role="img" aria-label="Rated {rating:.1f} out of 5">'
            f'<span class="stars-fill" style="width:{pct:.0f}%"></span></span>')


def maps_url(b):
    q = None
    if b["address"]:
        q = b["address"]
        if b["city"] and b["city"].lower() not in q.lower():
            q += f", {b['city']}" + (f", {b['state']}" if b["state"] else "")
        q = f"{b['name']}, {q}"
    elif b["city"]:
        q = f"{b['name']}, {b['city']}" + (f", {b['state']}" if b["state"] else "")
    if not q:
        return None
    return "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote_plus(q)


def place(b):
    if b["city"] and b["state"]:
        return f"{b['city']}, {b['state']}"
    return b["city"] or b["state"] or ""


def area_phrase(b):
    a = [x for x in b["service_area"]]
    if b["city"] and b["city"] not in a and len(a) > 0:
        a = [b["city"]] + a
    if not a:
        return f"in {b['city']} and nearby towns" if b["city"] else ""
    if len(a) == 1:
        return f"in {a[0]}"
    if len(a) == 2:
        return f"in {a[0]} and {a[1]}"
    return f"across {a[0]}, {a[1]}, and nearby towns"


def svc_phrase(b, n=3):
    names = [soft_lower(s["name"]) for s in b["services"][:n]]
    if not names:
        return ""
    more = len(b["services"]) > n
    return join_words(names) if not more else ", ".join(names) + ", and more"


def build_lede(b, theme, variant):
    name = b["name"]
    sp = svc_phrase(b) if b["services_from_data"] else ""  # never name generic default services as facts
    city = b["city"]
    has_phone, has_email = bool(b["phone"]), bool(b["email"])
    if theme == "food":
        noun = NICHES[b["niche"]]["noun"]
        first = f"{name} is a {noun} in {city}." if city else f"{name} is a neighborhood {noun}."
        second = f" Come in for {sp}." if sp and b["services_from_data"] else " Stop by and say hello."
        return first + second
    if theme == "beauty":
        noun = NICHES[b["niche"]]["noun"]
        first = f"{name} is a {noun}" + (f" in {city}" if city else "") + (f" offering {sp}." if sp else ".")
        tail = (" Call to book, or send an appointment request online." if has_phone and has_email else
                " Call to book an appointment." if has_phone else " Send an appointment request online." if has_email else "")
        return first + tail
    if b["niche"] == "fitness":
        first = (f"{name} offers {sp}" + (f" in {city}." if city else ".")) if sp else \
            (f"{name} is a fitness business in {city}." if city else f"{name} is a local fitness business.")
        tail = " Call or send a message to get started." if has_phone or has_email else ""
        return first + tail
    if b["niche"] == "auto":
        first = f"{name} handles {sp or NICHES['auto']['work']} for drivers {area_phrase(b)}".rstrip() + "."
        tail = (" Call to set up a visit, or request service online." if has_phone and has_email else
                " Call to set up a visit." if has_phone else " Request service online." if has_email else "")
        return first + tail
    work = sp if sp else NICHES[b["niche"]].get("work")
    if work:
        first = f"{name} handles {work} {area_phrase(b)}".rstrip() + "."
    else:
        first = f"{name} is a local business" + (f" based in {city}." if city else ".")
    tail = (" Call to talk it through, or send a quick quote request." if has_phone and has_email else
            " Call to talk it through." if has_phone else " Send a quick quote request online." if has_email else "")
    return first + tail


def build_facts(b, sprite):
    f = []
    if b["rating"]:
        src = b["rating_source"] or "customer"
        f.append(("star", f"{b['rating']:.1f}", f"{src} rating"))
    if b["review_count"]:
        f.append(("message", f"{b['review_count']:,}", "reviews" + (f" on {b['rating_source']}" if b["rating_source"] else "")))
    if b["years"]:
        if "since" in b["years"]:
            f.append(("calendar", str(b["years"]["since"]), "in business since"))
        else:
            f.append(("calendar", str(b["years"]["count"]), "years in business"))
    area = len(b["service_area"])
    if area >= 2:
        f.append(("pin", str(area), "towns served"))
    if len(f) < 4 and b["services_from_data"] and len(b["services"]) >= 4:
        f.append(("check", str(len(b["services"])), "services offered"))
    if len(f) < 2:
        return ""
    f = f[:4]
    items = "".join(f'<li><span class="fi">{sprite.use(ic)}</span><div><strong>{esc(v)}</strong><span>{esc(l)}</span></div></li>'
                    for ic, v, l in f)
    return (f'<section class="facts" aria-label="At a glance"><div class="wrap"><ul class="facts-list" '
            f'style="--facts:{len(f)}">{items}</ul></div></section>')


def about_points(b, sprite, theme):
    pts = []
    pl = place(b)
    if b["city"]:
        if b["service_area"]:
            area = join_words(b["service_area"][:3] + (["nearby towns"] if len(b["service_area"]) > 3 else []))
            pts.append(("pin", f"Based in {b['city']}", f"Serving {area}."))
        elif theme in ("food", "beauty") or b["niche"] == "fitness":
            pts.append(("pin", f"Right here in {b['city']}", f"Find us at {b['address']}." if b["address"] else f"Located in {pl}."))
        else:
            pts.append(("pin", f"Based in {b['city']}", f"Serving {b['city']} and nearby towns."))
    if b["rating"] and b["review_count"]:
        src = f" on {b['rating_source']}" if b["rating_source"] else ""
        pts.append(("star", f"{b['rating']:.1f} out of 5{src}", f"Average rating across {b['review_count']:,} reviews."))
    if b["years"]:
        if "since" in b["years"]:
            pts.append(("calendar", f"Since {b['years']['since']}", f"In business since {b['years']['since']}."))
        else:
            n = b["years"]["count"]
            pts.append(("calendar", f"{n} year{'s' if n != 1 else ''} in business", "A business with roots in the area." if b["city"] else "An established local business."))
    if b["owner"]:
        pts.append(("user", f"Owned by {b['owner']}", "A locally owned business." if b["city"] else "An owner-run business."))
    if b["phone"] or b["email"]:
        if b["phone"] and b["email"]:
            pts.append(("phone", "Easy to reach", f"Call {b['phone']['display']} or send a request online, whichever suits you."))
        elif b["phone"]:
            pts.append(("phone", "Easy to reach", f"Call {b['phone']['display']} to talk to us directly."))
        else:
            pts.append(("mail", "Easy to reach", "Send a request online and we'll reply by email."))
    if b["services_from_data"] and len(b["services"]) >= 3:
        pts.append(("check", f"{len(b['services'])} services", f"From {soft_lower(b['services'][0]['name'])} to {soft_lower(b['services'][-1]['name'])}."))
    return pts[:4]


def hours_table(rows, cls="hours"):
    trs = []
    for r in rows:
        dd = f' data-days="{",".join(map(str, r["days"]))}"' if r["days"] else ""
        if r["label"]:
            trs.append(f'<tr{dd}><th scope="row">{esc(r["label"])}</th><td>{esc(r["value"])}</td></tr>')
        else:
            trs.append(f'<tr><td colspan="2" style="text-align:left">{esc(r["value"])}</td></tr>')
    return f'<table class="{cls}"><tbody>{"".join(trs)}</tbody></table>'


def render(raw, preview=False, base_url=None):
    b, warnings = normalize(raw)
    nd = NICHES[b["niche"]]
    theme = nd["theme"]
    variant = nd.get("variant", "")
    copy = dict(COPY[theme])
    if b["niche"] == "fitness":
        copy.update(FITNESS_COPY)
    sprite = Sprite()
    v = build_vars(theme, variant, b["niche"], b["custom_colors"])
    name = b["name"]
    pl = place(b)
    phone, email = b["phone"], b["email"]
    label = nd["label"]
    maps = maps_url(b)

    # ---- head ----
    title_core = f"{label} in {pl}" if pl else label
    if b["niche"] == "other":
        title_core = pl or "Local business"
    title = f"{name} | {title_core}"
    if preview:
        title = f"Preview: {title}"
    lede = build_lede(b, theme, variant)
    desc = lede
    if len(desc) > 158:
        first = re.split(r"(?<=[.!?])\s+(?=[A-Z])", lede)[0]
        desc = first if 70 <= len(first) <= 158 else lede[:155].rsplit(" ", 1)[0] + "..."
    font_q, font_display, font_body = FONTS.get(f"{theme}:{variant}") or FONTS[theme]
    v["--font-display"], v["--font-body"] = font_display, font_body
    css_vars = ":root{" + ";".join(f"{k}:{val}" for k, val in v.items() if not k.startswith("--theme")) + "}"
    css = re.sub(r"\n\s*", "\n", BASE_CSS + THEME_CSS[theme] + css_vars).strip()
    if not preview:
        css = "\n".join(line for line in css.split("\n") if not line.startswith(".preview-bar"))
    mono = initials(name)
    fav_bg = v["--brand"]
    fav = ("data:image/svg+xml," + urllib.parse.quote(
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' rx='16' fill='{fav_bg}'/>"
        f"<text x='32' y='42' font-family='Arial,Helvetica,sans-serif' font-size='{28 if len(mono) > 1 else 34}' font-weight='700' "
        f"text-anchor='middle' fill='{v['--on-brand']}'>{esc(mono)}</text></svg>", safe=""))

    # ---- JSON-LD ----
    ld = {"@context": "https://schema.org", "@type": nd["schema"], "name": name}
    if b["niche"] == "salon" and any(re.search(r"hair|cut|color|blow", s["name"], re.I) for s in b["services"]):
        ld["@type"] = "HairSalon"
    if b["niche"] == "salon" and any(re.search(r"nail|mani|pedi", s["name"], re.I) for s in b["services"]) \
            and not any(re.search(r"hair|cut|color|blow", s["name"], re.I) for s in b["services"]):
        ld["@type"] = "NailSalon"
    ld["description"] = lede
    if base_url:
        ld["url"] = base_url.rstrip("/") + "/" + b["id"] + "/"
    if phone:
        ld["telephone"] = phone["schema"]
    if email:
        ld["email"] = email
    if b["address"] or b["city"]:
        addr = {"@type": "PostalAddress"}
        if b["address"]:
            street = b["address"]
            if b["city"] and b["city"].lower() in street.lower():
                street = street[: street.lower().index(b["city"].lower())].rstrip(" ,")
            elif "," in street:
                street = street.split(",")[0]
            if street:
                addr["streetAddress"] = street
            pc = re.search(r"\b(\d{5}(?:-\d{4})?)\b\s*$", b["address"])
            if pc:
                addr["postalCode"] = pc.group(1)
        if b["city"]:
            addr["addressLocality"] = b["city"]
        if b["state"]:
            addr["addressRegion"] = b["state"]
        if b["state"] and b["state"] in US_STATES:
            addr["addressCountry"] = "US"
        ld["address"] = addr
    if b["service_area"]:
        ld["areaServed"] = [{"@type": "City", "name": a} for a in b["service_area"]]
    elif b["city"]:
        ld["areaServed"] = {"@type": "City", "name": b["city"]}
    oh = schema_hours(b["hours"])
    if oh:
        ld["openingHours"] = oh
    same = [p["url"] for p in b["profiles"]]
    if same:
        ld["sameAs"] = same
    if b["services_from_data"]:
        ld["hasOfferCatalog"] = {"@type": "OfferCatalog", "name": "Services", "itemListElement": [
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": s["name"]}} for s in b["services"]]}
    if b["years"] and "since" in b["years"]:
        ld["foundingDate"] = str(b["years"]["since"])
    # Note: no aggregateRating. Google's guidelines don't allow marking up ratings collected on other sites.
    ld_json = (json.dumps(ld, ensure_ascii=False, indent=1)
               .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))

    head = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">',
        f"<title>{esc(title)}</title>",
        f'<meta name="description" content="{esc(desc)}">',
    ]
    if preview:
        head.append('<meta name="robots" content="noindex">')
    if base_url and not preview:
        head.append(f'<link rel="canonical" href="{esc(base_url.rstrip("/") + "/" + b["id"] + "/")}">')
    head += [
        f'<meta name="theme-color" content="{v["--theme-color"]}">',
        '<meta property="og:type" content="website">',
        '<meta property="og:locale" content="en_US">',
        f'<meta property="og:site_name" content="{esc(name)}">',
        f'<meta property="og:title" content="{esc(title)}">',
        f'<meta property="og:description" content="{esc(desc)}">',
    ]
    if base_url:
        u = base_url.rstrip("/") + "/" + b["id"] + "/"
        head += [f'<meta property="og:url" content="{esc(u)}">',
                 f'<meta property="og:image" content="{esc(u + "desktop.png")}">',
                 '<meta property="og:image:width" content="1440"><meta property="og:image:height" content="900">',
                 '<meta name="twitter:card" content="summary_large_image">']
    else:
        head.append('<meta name="twitter:card" content="summary">')
    head += [
        f'<meta name="twitter:title" content="{esc(title)}">',
        f'<meta name="twitter:description" content="{esc(desc)}">',
        f'<link rel="icon" href="{fav}">',
        '<link rel="preconnect" href="https://fonts.googleapis.com">',
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
        f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{font_q}&display=swap">',
        f'<script type="application/ld+json">{ld_json}</script>',
        f"<style>{css}</style>",
        "</head>",
    ]

    # ---- shared bits ----
    def call_btn(cls="btn btn-cta", full=True, text=None):
        if not phone:
            return ""
        t = text or (f"Call {phone['display']}" if full else "Call")
        return f'<a class="{cls}" href="tel:{esc(phone["tel"])}">{sprite.use("phone")}<span>{esc(t)}</span></a>'

    has_form = bool(email)
    if has_form:  # secondary hero CTA: the quote/request form, else directions
        second_href, second_label = "#contact", copy["second_cta"]
    elif maps:
        second_href, second_label = maps, "Get directions"
    else:
        second_href, second_label = "", ""

    # ---- header ----
    sections = []  # (id, nav label)
    mark_inner = sprite.use(nd["mark"]) if theme == "trades" else esc(mono)
    brand_html = (f'<a class="brand" href="#top" aria-label="{esc(name)}, back to top"><span class="mark" aria-hidden="true">{mark_inner}</span>'
                  f'<span class="brand-name">{esc(name)}</span></a>')

    # ---- hero ----
    h1 = accent_html(nd["h1"][0], city=b["city"]) if b["city"] else accent_html(nd["h1"][1])
    eyebrow = esc(name) + (f" &middot; {esc(pl)}" if pl else "")
    if theme in ("food", "beauty", "torque"):
        eyebrow = esc(label) + (f" &middot; {esc(pl)}" if pl else "")
        if b["niche"] == "fitness":
            eyebrow = esc(f"{name}") + (f" &middot; {esc(pl)}" if pl else "")
    ctas = call_btn()
    if second_label:
        ctas += f'<a class="btn btn-ghost" href="{esc(second_href)}">{esc(second_label)}{sprite.use("arrow")}</a>'
    if not ctas and maps:
        ctas = f'<a class="btn btn-cta" href="{esc(maps)}">{sprite.use("nav")}Get directions</a>'
    proof = []
    if b["rating"]:
        cnt = f" &middot; {b['review_count']:,} reviews" if b["review_count"] else ""
        src = f" on {esc(b['rating_source'])}" if b["rating_source"] else ""
        proof.append(f'<li>{stars_html(b["rating"])}<span><strong>{b["rating"]:.1f}</strong>{cnt}{src}</span></li>')
    if theme == "trades" or b["niche"] == "auto":
        if b["service_area"]:
            others = [a for a in b["service_area"] if a != b["city"]]
            txt = f"Serving {b['city']} + {len(others)} nearby town{'s' if len(others) != 1 else ''}" if b["city"] and others else f"Serving {join_words(b['service_area'][:2])}"
            proof.append(f'<li>{sprite.use("pin")}<span>{esc(txt)}</span></li>')
        elif b["city"]:
            proof.append(f'<li>{sprite.use("pin")}<span>Serving {esc(b["city"])} and nearby towns</span></li>')
    elif b["address"]:
        proof.append(f'<li>{sprite.use("pin")}<span>{esc(b["address"])}</span></li>')
    elif pl:
        proof.append(f'<li>{sprite.use("pin")}<span>{esc(pl)}</span></li>')
    if any(r["days"] for r in b["hours"]):
        proof.append(f'<li class="today" hidden>{sprite.use("clock")}<span data-today></span></li>')
    proof_html = f'<ul class="hero-proof">{"".join(proof)}</ul>' if proof else ""

    # hero art per theme
    if theme == "trades":
        cap_l = esc(label)
        cap_r = esc(pl) if pl else ""
        floats = ""
        if b["rating"]:
            src = esc(b["rating_source"]) if b["rating_source"] else "customer"
            cnt = f"{b['review_count']:,} {src} reviews" if b["review_count"] else f"{src} rating"
            floats += (f'<div class="float float-a" aria-hidden="true"><span class="fi">{sprite.use("star")}</span><div>'
                       f'{stars_html(b["rating"])}<strong>{b["rating"]:.1f} out of 5</strong><span>{cnt}</span></div></div>')
        elif phone:
            floats += (f'<div class="float float-a" aria-hidden="true"><span class="fi">{sprite.use("phone")}</span><div>'
                       f'<strong>{esc(phone["display"])}</strong><span>Call to talk it through</span></div></div>')
        if b["city"]:
            n_area = len([a for a in b["service_area"] if a != b["city"]])
            sub = f"+ {n_area} nearby town{'s' if n_area != 1 else ''}" if n_area else "and nearby towns"
            floats += (f'<div class="float float-b" aria-hidden="true"><span class="fi">{sprite.use("pin")}</span><div>'
                       f'<strong>Serving {esc(b["city"])}</strong><span>{sub}</span></div></div>')
        cap = cap_l + (f" &middot; {cap_r}" if cap_r else "")
        art = (f'<div class="art-card"><div class="art-cap" aria-hidden="true"><span>{cap}</span></div>'
               f'{art_trades(nd["art"])}</div>{floats}')
    elif theme == "food":
        badge = badge_svg(label, b["city"] or "", nd["mark"], sprite)
        ticket = ""
        if any(r["days"] for r in b["hours"]):
            ticket = (f'<div class="ticket" aria-hidden="true"><span class="fi">{sprite.use("clock")}</span><div>'
                      f'<strong data-today-ticket>See our hours</strong><span data-today-sub>Open hours below</span></div></div>')
        elif b["address"]:
            ticket = (f'<div class="ticket" aria-hidden="true"><span class="fi">{sprite.use("pin")}</span><div>'
                      f'<strong>Find us</strong><span>{esc(b["address"])}</span></div></div>')
        art = f'<div class="arch">{art_food(nd["art"])}</div>{badge}{ticket}'
    elif theme == "beauty":
        badge = badge_svg(label, b["city"] or "", nd["mark"], sprite)
        art = f'<div class="arch-line" aria-hidden="true"></div><div class="arch">{art_beauty(nd["art"])}</div>{badge}'
    else:
        cap = "Fitness" if b["niche"] == "fitness" else "Service"
        readout = (b["city"] or label).upper()[:14]
        art = (f'<div class="panel"><div class="panel-cap" aria-hidden="true"><span>{esc(cap)} <b>&#9679;</b></span><span>{esc(pl.upper() if pl else "")}</span></div>'
               f'{art_torque(nd["art"], readout)}</div>')

    hero = f'''<section class="hero" id="top" aria-labelledby="hero-h">
<div class="hero-deco" aria-hidden="true"></div>
<div class="wrap hero-grid">
<div class="hero-copy">
<p class="eyebrow"><span class="dot" aria-hidden="true"></span><span>{eyebrow}</span></p>
<h1 id="hero-h">{h1}</h1>
<p class="lede">{esc(lede)}</p>
<div class="cta-row">{ctas}</div>
{proof_html}
</div>
<div class="hero-art">{art}</div>
</div>
</section>'''

    facts = build_facts(b, sprite) if theme in ("trades", "torque") else ""

    marquee = ""
    if theme == "food" and b["services_from_data"]:
        names = [s["name"] for s in b["services"]]
        while len(names) < 8:
            names += names
        star = sprite.use("sparkle")
        seq = "".join(f"<span>{esc(n)}{star}</span>" for n in names)
        marquee = (f'<div class="marquee" aria-hidden="true"><div class="marquee-track">{seq}{seq}</div></div>')

    # ---- services ----
    services_html = ""
    if b["services"]:
        items = []
        for i, s in enumerate(b["services"]):
            ic = icon_for(s["name"], b["niche"], i)
            desc_html = f"<p>{esc(s['desc'])}</p>" if s["desc"] else ""
            link = ""
            if copy["svc_link"] and (has_form or phone):
                href = "#contact"
                link = (f'<a class="svc-link" href="{href}" data-service="{esc(s["name"])}" '
                        f'aria-label="{esc(copy["svc_link"])}: {esc(s["name"])}">{esc(copy["svc_link"])}{sprite.use("arrow")}</a>')
            items.append(f'<li class="svc"><span class="svc-ico">{sprite.use(ic)}</span><span class="svc-num" aria-hidden="true">{i+1:02d}</span>'
                         f'<h3>{esc(s["name"])}</h3>{desc_html}{link}</li>')
        banner = ""
        if theme in ("trades", "torque") and phone:
            more_h = "Not seeing what you need?" if b["niche"] != "fitness" else "Have a question?"
            more_p = "Call and ask. If it's something we can help with, we'll tell you." if b["niche"] != "fitness" else "Call and ask about anything on this list."
            banner = (f'<div class="svc-banner"><div><h3>{more_h}</h3><p>{more_p}</p></div>'
                      f'{call_btn("btn btn-cta")}</div>')
        compact = theme == "trades" and not any(s["desc"] for s in b["services"])
        n = len(b["services"])
        cols = n if n <= 3 else (2 if n == 4 and compact else max((3, 4), key=lambda c: (n % c == 0, n % c, -c)))
        grid_attr = f'class="svc-grid{" compact" if compact else ""}" style="--cols:{cols}"'
        head_p = f'<p class="sec-sub">{esc(copy["svc_p"])}</p>' if copy["svc_p"] and copy["svc_link"] and (has_form or phone) else ""
        if theme == "food":
            h2 = esc(copy["svc_h2"])
            services_html = f'''<section class="section services" id="services" aria-labelledby="svc-h"><div class="wrap"><div class="menu">
<header class="sec-head"><p class="orn" aria-hidden="true">{sprite.use(nd["mark"])}</p><h2 id="svc-h">{h2}</h2></header>
<ul {grid_attr}>{"".join(items)}</ul></div></div></section>'''
        else:
            services_html = f'''<section class="section services" id="services" aria-labelledby="svc-h"><div class="wrap">
<header class="sec-head"><div><p class="kicker">{esc(copy["svc_kicker"])}</p><h2 id="svc-h">{esc(copy["svc_h2"])}</h2></div>{head_p}</header>
<ul {grid_attr}>{"".join(items)}</ul>{banner}</div></section>'''
        sections.append(("services", copy["nav_svc"]))

    # ---- about ----
    if theme == "food":
        about_h2 = accent_html(f"A neighborhood {nd['noun']} in [{{city}}]", city=b["city"]) if b["city"] else accent_html(f"Your neighborhood [{nd['noun']}]")
    elif theme == "beauty":
        about_h2 = accent_html(f"Welcome to [{{name}}]", name=name)
    elif b["niche"] == "other":
        about_h2 = accent_html("About [{name}]", name=name)
    else:
        lw = label.lower() if b["niche"] != "hvac" else "heating & cooling"
        about_h2 = esc(f"Local {lw} help in {b['city']}") if b["city"] else esc(f"Local {lw} help, close to home")
        if b["niche"] == "fitness":
            about_h2 = esc(f"About {name}")
    if b["about"]:
        paras = [p.strip() for p in re.split(r"\n\s*\n|\n", b["about"]) if p.strip()]
        about_body = "".join(f"<p>{esc(p)}</p>" for p in paras[:4])
        statement = theme == "beauty" and len(b["about"]) < 260
    else:
        noun = nd.get("noun") or (label.lower() + " business" if b["niche"] != "other" else "local business")
        if b["niche"] == "fitness":
            noun = "fitness business"
        if b["niche"] == "auto":
            noun = "auto repair shop"
        if theme == "trades" and b["niche"] != "other":
            noun = f"{label.lower()} business" if b["niche"] != "hvac" else "heating and cooling business"
        art_ = "an" if noun[:1].lower() in "aeiou" else "a"
        s1 = f"{name} is {art_} {noun}" + (f" based in {pl}." if pl else ".")
        s2 = ""
        if b["services_from_data"] and b["services"]:
            s2 = f" We offer {svc_phrase(b, 4)}."
        if theme in ("trades",) or b["niche"] == "auto":
            if b["service_area"]:
                s2 += f" We work {area_phrase(b)}."
        about_body = f"<p>{esc(s1 + s2)}</p>"
        statement = theme == "beauty"
    pts = about_points(b, sprite, theme)
    if theme == "beauty":
        pts = [p for p in pts if p[0] != "phone"][:3]
    points_html = "".join(f'<li class="point"><span class="point-ico">{sprite.use(ic)}</span><h3>{esc(t)}</h3><p>{esc(d)}</p></li>'
                          for ic, t, d in pts)
    about_cta = ""
    if theme in ("trades", "torque") and phone:
        about_cta = call_btn("btn btn-cta")
    if len(pts) < 2 and theme != "beauty":
        points_html = ""
    solo = " solo" if not points_html else ""
    about_html = f'''<section class="section about" id="about" aria-labelledby="about-h"><div class="wrap about-grid{solo}">
<div class="about-copy"><p class="kicker">{esc(copy["about_kicker"])}</p><h2 id="about-h">{about_h2}</h2>
<div class="about-text{' statement' if statement else ''}">{about_body}</div>{about_cta}</div>
{f'<ul class="points">{points_html}</ul>' if points_html else ''}
</div></section>'''
    sections.append(("about", "About"))

    # ---- reviews ----
    reviews_html = ""
    if b["rating"]:
        src = b["rating_source"]
        who = copy["reviews_word"]
        h2 = f"{who} rate us {b['rating']:.1f} out of 5" if who else f"Rated {b['rating']:.1f} out of 5"
        if src and not who:
            h2 += f" on {src}"
        when = TODAY.strftime("%B %Y")
        basis = (f"Average of {b['review_count']:,} reviews on {src}" if b["review_count"] and src else
                 f"Average of {b['review_count']:,} reviews" if b["review_count"] else
                 f"Average rating on {src}" if src else "Average customer rating")
        link = ""
        if src:
            prof = next((p for p in b["profiles"] if p["label"].lower() == src.lower()), None)
            if prof:
                link = f'<a class="btn btn-ghost" href="{esc(prof["url"])}" rel="noopener" target="_blank">Read the reviews on {esc(src)}{sprite.use("ext")}</a>'
        reviews_html = f'''<section class="section reviews" id="reviews" aria-labelledby="rev-h"><div class="wrap">
<div class="rating-card"><div class="rating-num" aria-hidden="true"><span class="big">{b["rating"]:.1f}</span><span class="of">/ 5</span></div>
<div class="rating-meta">{stars_html(b["rating"], "stars stars-lg")}<h2 id="rev-h">{esc(h2)}</h2>
<p>{esc(basis)}, as of {esc(when)}.</p>{link}</div></div></div></section>'''
        sections.append(("reviews", "Reviews"))

    # ---- visit ----
    cards = []
    if maps or b["address"] or pl:
        addr_html = esc(b["address"]) if b["address"] else esc(pl)
        if b["address"] and b["city"] and b["city"].lower() not in b["address"].lower():
            addr_html += f"<br>{esc(pl)}"
        dir_btn = f'<a class="btn" href="{esc(maps)}" target="_blank" rel="noopener">{sprite.use("nav")}Get directions</a>' if maps else ""
        h = "Find us" if b["address"] else "Where we are"
        cards.append(f'<div class="card map-card"><div class="map-art">{MAP_SVG}</div><div class="map-body"><h3>{sprite.use("pin")}{h}</h3>'
                     f'<address>{addr_html}</address>{dir_btn}</div></div>')
    if b["hours"]:
        note = '<p class="hours-note">Hours can change on holidays. Call ahead if you\'re unsure.</p>' if phone else ""
        cards.append(f'<div class="card hours-card"><h3>{sprite.use("clock")}Hours</h3>{hours_table(b["hours"])}{note}</div>')
    if b["service_area"] or (theme == "trades" and b["city"]):
        area = b["service_area"] or [b["city"]]
        intro = "We serve these areas:" if b["service_area"] else f"Serving {b['city']} and nearby towns."
        chips = "".join(f"<li>{esc(a)}</li>" for a in area)
        cards.append(f'<div class="card area-card"><h3>{sprite.use("home")}Service area</h3><p>{esc(intro)}</p><ul class="chips">{chips}</ul></div>')
    visit_html = ""
    if cards:
        vh2 = copy["visit_h2"]
        visit_html = f'''<section class="section visit" id="visit" aria-labelledby="visit-h"><div class="wrap">
<header class="sec-head"><p class="kicker">{esc(copy["visit_kicker"])}</p><h2 id="visit-h">{esc(vh2)}</h2></header>
<div class="visit-grid">{"".join(cards)}</div></div></section>'''
        sections.append(("visit", copy["nav_visit"] if b["hours"] or b["service_area"] else "Location"))

    # ---- contact ----
    contact_items = []
    if phone:
        contact_items.append(f'<li><a href="tel:{esc(phone["tel"])}"><span class="ci">{sprite.use("phone")}</span><span><small>Call</small>{esc(phone["display"])}</span></a></li>')
    if email:
        contact_items.append(f'<li><a href="mailto:{esc(email)}"><span class="ci">{sprite.use("mail")}</span><span><small>Email</small>{esc(email)}</span></a></li>')
    if b["address"]:
        inner = f'<span class="ci">{sprite.use("pin")}</span><span><small>Address</small>{esc(b["address"])}</span>'
        contact_items.append(f'<li><a href="{esc(maps)}" target="_blank" rel="noopener">{inner}</a></li>' if maps else f"<li><div>{inner}</div></li>")
    booking = next((p for p in b["profiles"] if p["label"] in BOOKING | ORDERING), None)
    if booking:
        verb = "Order on" if booking["label"] in ORDERING else "Book on"
        contact_items.append(f'<li><a href="{esc(booking["url"])}" target="_blank" rel="noopener"><span class="ci">{sprite.use("ext")}</span><span><small>Online</small>{verb} {esc(booking["label"])}</span></a></li>')
    contact_p = ""
    if has_form:
        contact_p = "Fill this in and your email app opens with the message ready to send."
        if phone:
            contact_p += f" Prefer to talk? Call {phone['display']}."
    elif phone:
        contact_p = f"The quickest way to reach us is a phone call: {phone['display']}."
    if has_form:
        opts = "".join(f'<option>{esc(s["name"])}</option>' for s in b["services"])
        svc_label = "Service" if theme != "food" else "Topic"
        svc_field = ""
        if theme != "food" and b["services"]:
            svc_field = (f'<div class="field span-2"><label for="f-service">{svc_label} <span class="opt">(optional)</span></label>'
                         f'<select id="f-service" name="Service"><option value="">Choose one</option>{opts}<option>Something else</option></select></div>')
        when_field = ""
        if theme == "beauty" or b["niche"] in ("auto",):
            when_field = ('<div class="field span-2"><label for="f-when">Preferred day and time <span class="opt">(optional)</span></label>'
                          '<input id="f-when" name="Preferred time" placeholder="e.g. Tuesday afternoon"></div>')
        addr_field = ""
        if theme == "trades":
            addr_field = ('<div class="field span-2"><label for="f-where">Address or neighborhood <span class="opt">(optional)</span></label>'
                          '<input id="f-where" name="Location" autocomplete="street-address"></div>')
        form = f'''<form class="quote-form" id="quote-form" action="mailto:{esc(email)}" method="post" enctype="text/plain" data-to="{esc(email)}" data-subject="{esc(copy["form_subject"])}" data-biz="{esc(name)}">
<h3 class="form-title">{esc(copy["contact_h2"]) if theme == "torque" else esc(copy["form_cta"].replace("Send ", "").capitalize())}</h3>
<div class="field"><label for="f-name">Your name</label><input id="f-name" name="Name" autocomplete="name" required></div>
<div class="field"><label for="f-phone">Phone <span class="opt">(optional)</span></label><input id="f-phone" name="Phone" type="tel" autocomplete="tel" inputmode="tel"></div>
<div class="field span-2"><label for="f-email">Email <span class="opt">(optional)</span></label><input id="f-email" name="Email" type="email" autocomplete="email"></div>
{svc_field}{when_field}{addr_field}
<div class="field span-2"><label for="f-msg">{esc(copy["msg_label"])}</label><textarea id="f-msg" name="Message" rows="4" placeholder="{esc(copy["msg_ph"])}" required></textarea></div>
<button class="btn btn-cta btn-block" type="submit">{esc(copy["form_cta"])}{sprite.use("arrow")}</button>
<p class="form-note">Opens your email app with this message addressed to {esc(email)}. Nothing is sent until you hit send.</p>
</form>'''
    elif phone:
        form = (f'<div class="call-card"><h3 class="form-title">Call us</h3><p>The fastest way to get help is to call and talk it through.</p>'
                f'{call_btn("btn btn-cta btn-block")}</div>')
    else:
        form = ""
    contact_html = ""
    if contact_items or form:
        ch2 = copy["contact_h2"] if has_form else ("Get in touch" if phone else "Find us")
        contact_html = f'''<section class="section contact" id="contact" aria-labelledby="contact-h"><div class="wrap contact-grid">
<div class="contact-copy"><p class="kicker">{esc(copy["contact_kicker"] if has_form else "Contact")}</p><h2 id="contact-h">{esc(ch2)}</h2>
{f"<p>{esc(contact_p)}</p>" if contact_p else ""}<ul class="contact-list">{"".join(contact_items)}</ul></div>
{form}</div></section>'''
        sections.append(("contact", "Contact"))

    # ---- footer ----
    foot_cols = []
    blurb = f"{label} in {pl}." if pl and b["niche"] != "other" else (f"Serving {pl}." if pl else "")
    foot_cols.append(f'<div class="foot-brand">{brand_html}<p>{esc(blurb)}</p></div>')
    cl = []
    if phone:
        cl.append(f'<li><a href="tel:{esc(phone["tel"])}">{esc(phone["display"])}</a></li>')
    if email:
        cl.append(f'<li><a href="mailto:{esc(email)}">{esc(email)}</a></li>')
    if b["address"]:
        cl.append(f"<li>{esc(b['address'])}</li>")
    elif pl:
        cl.append(f"<li>{esc(pl)}</li>")
    if cl:
        foot_cols.append(f'<div><h2 class="foot-h">Contact</h2><ul>{"".join(cl)}</ul></div>')
    if b["hours"]:
        rows = "".join(f"<span>{esc(r['label'])}</span><span>{esc(r['value'])}</span>" if r["label"] else f'<span style="grid-column:1/-1">{esc(r["value"])}</span>'
                       for r in b["hours"][:8])
        foot_cols.append(f'<div><h2 class="foot-h">Hours</h2><div class="foot-hours">{rows}</div></div>')
    if b["profiles"]:
        pls = "".join(f'<li><a href="{esc(p["url"])}" target="_blank" rel="noopener">{esc(p["label"])}</a></li>' for p in b["profiles"][:6])
        foot_cols.append(f'<div><h2 class="foot-h">Find us online</h2><ul>{pls}</ul></div>')
    note = (f"<p>Preview concept for {esc(name)}. Not the official website.</p>" if preview else "")
    footer = f'''<footer class="site-footer"><div class="wrap"><div class="foot-grid">{"".join(foot_cols)}</div>
<div class="foot-bottom"><p>&copy; {TODAY.year} {esc(name)}</p>{note}</div></div></footer>'''

    # ---- header (now that sections are known) ----
    nav = "".join(f'<li><a href="#{sid}">{esc(lbl)}</a></li>' for sid, lbl in sections if sid != "contact")
    hdr_cta = ""
    if phone:
        hdr_cta = (f'<a class="btn btn-call" href="tel:{esc(phone["tel"])}" aria-label="Call {esc(name)} at {esc(phone["display"])}">'
                   f'{sprite.use("phone")}<span class="call-full">{esc(phone["display"])}</span><span class="call-short">Call</span></a>')
    elif has_form:
        hdr_cta = f'<a class="btn btn-call" href="#contact">{sprite.use("mail")}<span>Contact</span></a>'
    pv = ""
    if preview:
        pv = (f'<aside class="preview-bar" aria-label="Preview notice"><span class="pv-tag">Preview</span>'
              f'Preview concept for <b>{esc(name)}</b>, not the official website</aside>')
    header = f'''<div class="masthead">{pv}<header class="site-header"><div class="wrap hdr">{brand_html}
<nav class="nav" aria-label="Main"><ul>{nav}</ul></nav>{hdr_cta}</div></header></div>'''

    js = r"""<script>
(function(){
var f=document.getElementById('quote-form');
if(f){f.addEventListener('submit',function(e){e.preventDefault();if(f.reportValidity&&!f.reportValidity())return;
var d=new FormData(f),lines=[],nm='';d.forEach(function(v,k){v=String(v).trim();if(!v)return;if(k==='Name')nm=v;if(k==='Message'){lines.push('','Message:',v)}else{lines.push(k+': '+v)}});
var sub=f.dataset.subject+(nm?' from '+nm:'');
location.href='mailto:'+f.dataset.to+'?subject='+encodeURIComponent(sub)+'&body='+encodeURIComponent('Hi '+f.dataset.biz+',\n\n'+lines.join('\n')+'\n');});}
var sel=document.getElementById('f-service');
document.querySelectorAll('[data-service]').forEach(function(a){a.addEventListener('click',function(){if(sel){sel.value=a.getAttribute('data-service');}var m=document.getElementById('f-msg');if(m){setTimeout(function(){m.focus({preventScroll:true})},400)}});});
var idx=(new Date().getDay()+6)%7,row=null;
document.querySelectorAll('.hours tr[data-days]').forEach(function(r){if(!row&&r.getAttribute('data-days').split(',').indexOf(String(idx))>-1){row=r;}});
if(row){row.classList.add('is-today');var t=row.querySelector('td').textContent.trim(),closed=/closed/i.test(t);
document.querySelectorAll('[data-today]').forEach(function(el){el.textContent=closed?'Closed today':'Open today: '+t;el.parentNode.hidden=false;});
var tk=document.querySelector('[data-today-ticket]');if(tk){tk.textContent=closed?'Closed today':'Open today';var s=document.querySelector('[data-today-sub]');if(s)s.textContent=closed?'See the week\'s hours below':t;}}
})();
</script>"""

    body_cls = f"t-{theme}" + (f" v-{variant}" if variant else "") + (" has-facts" if facts else "")
    order = {
        "trades": [hero, facts, services_html, about_html, reviews_html, visit_html, contact_html],
        "torque": [hero, facts, services_html, about_html, reviews_html, visit_html, contact_html],
        "food": [hero, marquee, services_html, about_html, reviews_html, visit_html, contact_html],
        "beauty": [hero, services_html, about_html, reviews_html, visit_html, contact_html],
    }[theme]
    page = "\n".join(head) + f'\n<body class="{body_cls}">\n<a class="skip-link" href="#main">Skip to content</a>\n{sprite.render()}\n{header}\n<main id="main">\n' \
        + "\n".join(x for x in order if x) + f"\n</main>\n{footer}\n{js}\n</body></html>\n"
    meta = {"id": b["id"], "name": name, "niche": b["niche"], "theme": theme + (f":{variant}" if variant else ""),
            "warnings": warnings}
    return b["id"], page, meta


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate single-file websites for local businesses.")
    ap.add_argument("input", help="JSON file: one business object or an array of them")
    ap.add_argument("--out", default=str(HERE / "out"), help="output directory (default: sites/out)")
    ap.add_argument("--preview", action="store_true", help='add a "Preview concept" banner and noindex')
    ap.add_argument("--only", nargs="*", help="only build these ids")
    ap.add_argument("--base-url", help="public base URL, e.g. https://example.com/sites (adds canonical/og:url/og:image)")
    args = ap.parse_args(argv)

    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    if isinstance(data, dict) and isinstance(data.get("businesses"), list):
        data = data["businesses"]
    items = data if isinstance(data, list) else [data]
    out = Path(args.out)
    built = 0
    for raw in items:
        if not isinstance(raw, dict):
            print("skip: entry is not an object", file=sys.stderr)
            continue
        try:
            bid, page, meta = render(raw, preview=args.preview, base_url=args.base_url)
        except Exception as e:  # keep the batch going
            print(f"FAILED {raw.get('id') or raw.get('name')}: {e!r}", file=sys.stderr)
            continue
        if args.only and bid not in args.only:
            continue
        d = out / bid
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(page, encoding="utf-8")
        built += 1
        kb = len(page.encode()) / 1024
        print(f"built {d / 'index.html'}  [{meta['theme']}, {kb:.0f} KB]")
        for w in meta["warnings"]:
            print(f"  note: {w}")
    print(f"{built} site(s) written to {out}")
    return 0 if built else 1


if __name__ == "__main__":
    sys.exit(main())
