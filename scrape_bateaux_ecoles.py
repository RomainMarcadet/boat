#!/usr/bin/env python3
import argparse
import csv
import re
import sys
import time
from collections import Counter
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.bateauxecoles.com"
SITEMAP_URL = f"{BASE_URL}/apropos/plan-site"
DEFAULT_OUTPUT = "bateaux_ecoles_france.csv"

# Extra fallback labels for codes that are not named in the sitemap anchors.
FALLBACK_DEPARTMENT_NAMES = {
    "2A": "Corse-du-Sud",
    "2B": "Haute-Corse",
}


def normalize_department_code(code: str) -> str:
    code = code.strip().upper()
    if code in {"2A", "2B"}:
        return code
    if code.isdigit() and len(code) == 2 and code.startswith("0"):
        return str(int(code))
    return code


def department_sort_key(code: str):
    if code.isdigit():
        return 0, int(code)
    return 1, code


def clean_text(value: str) -> str:
    return " ".join(value.split())


def unique_keep_order(values):
    seen = set()
    result = []
    for value in values:
        if value and value not in seen:
            seen.add(value)
            result.append(value)
    return result


def extract_department_codes_and_names(session: requests.Session):
    response = session.get(SITEMAP_URL, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    names_by_code = {}
    occurrence_counter = Counter()

    for link in soup.select('a[href*="/recherche/departement/"]'):
        href = link.get("href", "")
        match = re.search(r"/recherche/departement/([0-9A-Za-z]+)", href)
        if not match:
            continue

        code = normalize_department_code(match.group(1))
        text = clean_text(link.get_text(" ", strip=True))
        if not text:
            continue

        names_by_code.setdefault(code, []).append(text)
        occurrence_counter[code] += 1

    codes = sorted(names_by_code.keys(), key=department_sort_key)
    final_names = {}

    for code in codes:
        candidates = []
        for raw_name in names_by_code[code]:
            name = raw_name.strip()
            # Ignore numeric anchors (e.g. "10", "01") and code-like labels.
            upper_name = name.upper()
            if re.fullmatch(r"[0-9]+", name):
                continue
            if re.fullmatch(r"[0-9]+[A-Z]?", upper_name):
                continue
            if upper_name == code:
                continue
            candidates.append(name)

        if candidates:
            candidates = sorted(candidates, key=lambda n: (-len(n), n))
            final_names[code] = candidates[0]
        elif code in FALLBACK_DEPARTMENT_NAMES:
            final_names[code] = FALLBACK_DEPARTMENT_NAMES[code]
        else:
            final_names[code] = code

    return codes, final_names


def parse_department_name_from_page(soup: BeautifulSoup):
    for h1 in soup.select("h1"):
        text = clean_text(h1.get_text(" ", strip=True))
        match_departement = re.search(
            r"^\d+\s+écoles?\s+dans le département\s+(.+)$",
            text,
            flags=re.IGNORECASE,
        )
        if match_departement:
            name = match_departement.group(1).strip()
            name = re.sub(
                r"^(de\s+l[’']|de\s+la|de\s+le|de\s+les|du|des|de|d[’'])\s*",
                "",
                name,
                flags=re.IGNORECASE,
            )
            return name.strip(" .")

        match_city_style = re.search(
            r"^\d+\s+écoles?\s+à\s+(.+)$",
            text,
            flags=re.IGNORECASE,
        )
        if match_city_style:
            return match_city_style.group(1).strip(" .")
    return None


def parse_contact_fields(panel: BeautifulSoup):
    phones = []
    emails = []
    websites = []

    for anchor in panel.select("section.contacts ul li a[href]"):
        href = anchor.get("href", "").strip()
        text = clean_text(anchor.get_text(" ", strip=True))
        href_lower = href.lower()

        if href_lower.startswith("tel:"):
            phone = text or href.split(":", 1)[1]
            phones.append(phone)
        elif href_lower.startswith("mailto:"):
            email = text or href.split(":", 1)[1]
            emails.append(email)
        elif href_lower.startswith("http://") or href_lower.startswith("https://"):
            websites.append(href)
        elif "@" in text:
            emails.append(text)

    return (
        " | ".join(unique_keep_order(phones)),
        " | ".join(unique_keep_order(emails)),
        " | ".join(unique_keep_order(websites)),
    )


def parse_school_panels(soup: BeautifulSoup):
    rows = []
    for panel in soup.select("section.panel.base"):
        name_node = panel.select_one("header h1")
        address_node = panel.select_one("ul.adresse li")

        name = clean_text(name_node.get_text(" ", strip=True)) if name_node else ""
        address = clean_text(address_node.get_text(" ", strip=True)) if address_node else ""
        phones, emails, websites = parse_contact_fields(panel)

        rows.append(
            {
                "nom_bateau_ecole": name,
                "telephone": phones,
                "email": emails,
                "site_web": websites,
                "adresse": address,
            }
        )
    return rows


def scrape_all_departments(output_path: str, delay: float, timeout: int):
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            )
        }
    )

    codes, dep_names = extract_department_codes_and_names(session)
    all_rows = []

    for idx, code in enumerate(codes, start=1):
        url = f"{BASE_URL}/recherche/departement/{code}"
        try:
            response = session.get(url, timeout=timeout)
            response.raise_for_status()
        except requests.RequestException as exc:
            print(f"[WARN] Echec département {code}: {exc}", file=sys.stderr)
            continue

        soup = BeautifulSoup(response.text, "html.parser")
        page_department_name = parse_department_name_from_page(soup)
        department_name = page_department_name or dep_names.get(code, code)

        for row in parse_school_panels(soup):
            row["code_departement"] = code
            row["departement"] = department_name
            row["source_url"] = url
            all_rows.append(row)

        print(f"[{idx}/{len(codes)}] {code}: {len(soup.select('section.panel.base'))} fiches")
        if delay > 0:
            time.sleep(delay)

    deduped = []
    seen = set()
    for row in all_rows:
        key = (
            row["code_departement"],
            row["nom_bateau_ecole"],
            row["adresse"],
            row["telephone"],
            row["email"],
            row["site_web"],
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(row)

    deduped.sort(
        key=lambda row: (
            department_sort_key(row["code_departement"]),
            row["nom_bateau_ecole"].lower(),
        )
    )

    fieldnames = [
        "code_departement",
        "departement",
        "nom_bateau_ecole",
        "telephone",
        "email",
        "site_web",
        "adresse",
        "source_url",
    ]
    with open(output_path, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(deduped)

    return len(codes), len(all_rows), len(deduped)


def main():
    parser = argparse.ArgumentParser(
        description="Scrape les bateaux-ecoles de France depuis bateauxecoles.com"
    )
    parser.add_argument(
        "-o",
        "--output",
        default=DEFAULT_OUTPUT,
        help=f"Fichier CSV de sortie (defaut: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.2,
        help="Delai (secondes) entre les requetes departement (defaut: 0.2)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Timeout HTTP en secondes (defaut: 30)",
    )
    args = parser.parse_args()

    dep_count, raw_count, unique_count = scrape_all_departments(
        output_path=args.output,
        delay=args.delay,
        timeout=args.timeout,
    )

    print()
    print(f"Departements scannes : {dep_count}")
    print(f"Lignes extraites (brut) : {raw_count}")
    print(f"Lignes extraites (uniques) : {unique_count}")
    print(f"CSV genere : {args.output}")


if __name__ == "__main__":
    main()
