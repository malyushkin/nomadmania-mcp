"""The region collection for a public page: every region with the date of its first real visit, numbered."""
import datetime as dt
import json
import re
import sys

from wanderfill.api.client import MARKS_REGION_FROM

from . import trips as trips_mod
from .client import friendly, get_client
from .regions import COUNTRY_SEP

FIRST_YEAR = 2011

# NomadMania country name -> ISO 3166-1 alpha-2 for the flag. None: a place with no code of its own.
COUNTRIES: dict[str, str | None] = {
    "Afghanistan": "af", "Albania": "al", "Algeria": "dz", "Andorra": "ad", "Angola": "ao", "Antarctica": "aq",
    "Antigua and Barbuda": "ag", "Argentina": "ar", "Armenia": "am", "Australia": "au", "Austria": "at",
    "Azerbaijan": "az", "Bahamas": "bs", "Bahrain": "bh", "Bangladesh": "bd", "Barbados": "bb", "Belarus": "by",
    "Belgium": "be", "Belize": "bz", "Benin": "bj", "Bhutan": "bt", "Bolivia": "bo", "Bosnia and Herzegovina": "ba",
    "Botswana": "bw", "Brazil": "br", "Brunei": "bn", "Bulgaria": "bg", "Burkina Faso": "bf", "Burundi": "bi",
    "Cabo Verde": "cv", "Cambodia": "kh", "Cameroon": "cm", "Canada": "ca", "Central African Republic": "cf",
    "Chad": "td", "Chile": "cl", "China": "cn", "Colombia": "co", "Comoros": "km", "Congo, Democratic Republic": "cd",
    "Congo, Republic": "cg", "Cook Islands": "ck", "Costa Rica": "cr", "Croatia": "hr", "Cuba": "cu", "Cyprus": "cy",
    "Czechia": "cz", "Côte d'Ivoire": "ci", "Denmark": "dk", "Djibouti": "dj", "Dominica": "dm",
    "Dominican Republic": "do", "Ecuador": "ec", "Egypt": "eg", "El Salvador": "sv", "Equatorial Guinea": "gq",
    "Eritrea": "er", "Estonia": "ee", "Eswatini": "sz", "Ethiopia": "et", "Fiji": "fj", "Finland": "fi",
    "France": "fr", "French Guiana": "gf", "French Polynesia": "pf", "French Southern and Antarctic": "tf",
    "Gabon": "ga", "Gambia": "gm", "Georgia": "ge", "Germany": "de", "Ghana": "gh", "Greece": "gr", "Greenland": "gl",
    "Grenada": "gd", "Guatemala": "gt", "Guinea": "gn", "Guinea-Bissau": "gw", "Guyana": "gy", "Haiti": "ht",
    "Honduras": "hn", "Hungary": "hu", "Iceland": "is", "India": "in", "Indonesia": "id", "Iran": "ir", "Iraq": "iq",
    "Ireland": "ie", "Israel": "il", "Italy": "it", "Jamaica": "jm", "Japan": "jp", "Jordan": "jo",
    "Kazakhstan": "kz", "Kenya": "ke", "Kiribati": "ki", "Korea, North": "kp", "Korea, South": "kr", "Kosovo": "xk",
    "Kuwait": "kw", "Kyrgyzstan": "kg", "Laos": "la", "Latvia": "lv", "Lebanon": "lb", "Lesotho": "ls",
    "Liberia": "lr", "Libya": "ly", "Liechtenstein": "li", "Lithuania": "lt", "Luxembourg": "lu", "Madagascar": "mg",
    "Malawi": "mw", "Malaysia": "my", "Maldives": "mv", "Mali": "ml", "Malta": "mt", "Marshall Islands": "mh",
    "Mauritania": "mr", "Mauritius": "mu", "Mexico": "mx", "Micronesia": "fm", "Moldova": "md", "Monaco": "mc",
    "Mongolia": "mn", "Montenegro": "me", "Morocco": "ma", "Mozambique": "mz", "Myanmar (Burma)": "mm",
    "Namibia": "na", "Naoero": "nr", "Nepal": "np", "Netherlands": "nl", "New Zealand": "nz", "Nicaragua": "ni",
    "Niger": "ne", "Nigeria": "ng", "Niue": "nu", "North Macedonia": "mk", "Norway": "no", "Oman": "om",
    "Pakistan": "pk", "Palau": "pw", "Palestine": "ps", "Panama": "pa", "Papua New Guinea": "pg", "Paraguay": "py",
    "Peru": "pe", "Philippines": "ph", "Poland": "pl", "Portugal": "pt", "Qatar": "qa", "Romania": "ro",
    "Russia": "ru", "Rwanda": "rw", "Saint Kitts and Nevis": "kn", "Saint Lucia": "lc",
    "Saint Vincent and the Grenadines": "vc", "Samoa": "ws", "San Marino": "sm", "Saudi Arabia": "sa",
    "Senegal": "sn", "Serbia": "rs", "Seychelles": "sc", "Sierra Leone": "sl", "Singapore": "sg", "Slovakia": "sk",
    "Slovenia": "si", "Solomon Islands": "sb", "Somalia": "so", "South Africa": "za", "South Sudan": "ss",
    "Spain": "es", "Sri Lanka": "lk", "Sudan": "sd", "Suriname": "sr", "Sweden": "se", "Switzerland": "ch",
    "Syria": "sy", "São Tomé and Príncipe": "st", "Taiwan": "tw", "Tajikistan": "tj", "Tanzania": "tz",
    "Thailand": "th", "Timor Leste": "tl", "Togo": "tg", "Tonga": "to", "Trinidad and Tobago": "tt", "Tunisia": "tn",
    "Turkmenistan": "tm", "Tuvalu": "tv", "Türkiye": "tr", "Uganda": "ug", "Ukraine": "ua",
    "United Arab Emirates": "ae", "United Kingdom": "gb", "United States": "us", "Uruguay": "uy", "Uzbekistan": "uz",
    "Vanuatu": "vu", "Vatican": "va", "Venezuela": "ve", "Vietnam": "vn", "Western Sahara": "eh", "Yemen": "ye",
    "Zambia": "zm", "Zimbabwe": "zw",
    "Abkhazia": None, "Disputed (Israel/Syria)": None, "North Pole": None, "Somaliland": None, "South Ossetia": None,
    "Transnistria": None, "Ukraine (occupied)": None,
}
# Region names with no "Country – Region" separator that are only a part of a country.
PARTS = {
    "Antarctic Peninsula and isles": "Antarctica", "Antarctica East": "Antarctica", "Antarctica West": "Antarctica",
    "South Pole": "Antarctica", "South Shetland and South Orkney Is.": "Antarctica",
    "Lesotho East": "Lesotho", "Lesotho West": "Lesotho",
    "Somaliland Coastal West": "Somaliland", "Somaliland East": "Somaliland",
}

_PARENS = re.compile(r"\s*\([^)]*\)")


class UnknownCountry(ValueError):
    pass


def region_label(name: str) -> str:
    return _PARENS.sub("", COUNTRY_SEP.split(name, maxsplit=1)[-1]).strip()


def _visits(trips: list[dict], today: str) -> list[tuple]:
    """Every real visit as (sort key, leg, trip), oldest first."""
    out = []
    for t in trips:
        for leg in t["legs"]:
            d = leg["date_from"]
            # Quality 1 is transit, which NomadMania itself does not count; 2 ("minimal visit") and up do.
            if leg["quality"] < MARKS_REGION_FROM or not d or d > today:
                continue
            # Not the order of the legs: NomadMania shuffles the ones that start on the same day.
            out.append(((d, t["date_from"] or "", t["trip_id"], leg["date_to"] or d, leg["region_id"]), leg, t))
    return sorted(out, key=lambda v: v[0])


def _first_visits(trips: list[dict], today: str) -> dict[int, tuple]:
    """Region id -> its first visit, in the order the regions were collected."""
    first: dict[int, tuple] = {}
    for v in _visits(trips, today):
        first.setdefault(v[1]["region_id"], v)
    return first


def build(trips: list[dict], today: str) -> list[dict]:
    out, seen = [], set()
    for (d, *_), leg, t in _first_visits(trips, today).values():
        # A one-region country has no "Country – Region" separator, so its name carries the parentheses too.
        country = leg["country"] if COUNTRY_SEP.search(leg["name"]) else region_label(leg["name"])
        country = PARTS.get(country, country)
        if country not in COUNTRIES:
            raise UnknownCountry(f"Unknown country: {country}; add it to collection.COUNTRIES")
        new = country not in seen
        seen.add(country)
        out.append({"n": len(out) + 1, "date": d, "region": region_label(leg["name"]), "country": country,
                    "iso": COUNTRIES[country], "trip": t["title"], "new_country": new, "cn": len(seen)})
    return out


def _trip_numbers(trips: list[dict], today: str) -> dict[str, dict[int, list[int]]]:
    """Year -> region number (`n` in `build`) -> which trips to that region they were, e.g. [3, 4]."""
    number = {rid: n for n, rid in enumerate(_first_visits(trips, today), 1)}
    nth: dict[int, dict] = {}
    years: dict[int, dict[int, list[int]]] = {}
    for _, leg, t in _visits(trips, today):
        seen = nth.setdefault(leg["region_id"], {})
        i = seen.setdefault(t["trip_id"], len(seen) + 1)
        last = min(leg["date_to"] or leg["date_from"], today)
        for y in range(int(leg["date_from"][:4]), int(last[:4]) + 1):
            years.setdefault(y, {}).setdefault(number[leg["region_id"]], []).append(i)
    return {str(y): years[y] for y in sorted(years)}


def by_year(trips: list[dict], today: str) -> dict[str, list[int]]:
    """Year -> numbers (`n` in `build`) of the regions visited that year, repeat visits included."""
    return {y: list(regions) for y, regions in _trip_numbers(trips, today).items()}


def visits(trips: list[dict], today: str) -> dict[str, list[list[int]]]:
    """Year -> [first, last] trip number for each region of `by_year`, in the same order."""
    return {y: [[min(i), max(i)] for i in regions.values()] for y, regions in _trip_numbers(trips, today).items()}


def undated(trips: list[dict], visited: set[int], today: str) -> set[int]:
    return visited - set(_first_visits(trips, today))


def main() -> None:
    """`nm-collection-export`: print the collection JSON; read-only. Exit 1 with nothing on stdout on any error."""
    try:
        now = dt.datetime.now(dt.UTC)
        today = now.date().isoformat()
        nm = get_client()
        trips = [t for y in range(FIRST_YEAR, now.year + 1) for t in trips_mod.for_year(nm, y)]
        regions = build(trips, today)
        missing = undated(trips, {int(i) for i in nm.visited_region_ids(strict=True)}, today)
    except Exception as exc:
        print(friendly(exc), file=sys.stderr)
        sys.exit(1)
    if missing:
        print(f"undated region ids: {sorted(missing)}", file=sys.stderr)
    print(json.dumps({"generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "regions": regions,
                      "years": by_year(trips, today), "visits": visits(trips, today)}, ensure_ascii=False))
    sys.exit(0)
