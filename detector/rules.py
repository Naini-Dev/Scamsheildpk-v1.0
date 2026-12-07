import json
import re
from pathlib import Path

from detector.preprocessing import (
    analyze_style_intensity,
    extract_ip_urls,
    extract_phone_numbers,
    extract_urls,
    normalize_text,
)
from detector.risk_engine import calculate_risk


BASE_DIRECTORY = Path(__file__).resolve().parent.parent
RULES_FILE = BASE_DIRECTORY / "data" / "scam_patterns.json"

URL_WEIGHT = 15
IP_URL_WEIGHT = 20
PHONE_NUMBER_WEIGHT = 5
PUNCTUATION_WEIGHT = 5
CAPS_WEIGHT = 5
MAXIMUM_HIGHLIGHT_MARK_COUNT = 5


def load_rules() -> dict:
    with open(RULES_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def _pattern_matches(normalized_pattern: str, normalized_text: str) -> bool:
    if not normalized_pattern:
        return False

    regex = rf"(?<!\w){re.escape(normalized_pattern)}(?!\w)"
    return re.search(regex, normalized_text) is not None


def find_category_matches(rules: dict, normalized_text: str) -> list[dict]:
    findings = []

    for category, details in rules.items():
        matched_patterns = []

        for pattern in details["patterns"]:
            normalized_pattern = normalize_text(pattern)
            if _pattern_matches(normalized_pattern, normalized_text):
                matched_patterns.append(pattern)

        if matched_patterns:
            findings.append(
                {
                    "category": category,
                    "description": details["description"],
                    "matched_patterns": matched_patterns,
                    "weight": details["weight"],
                }
            )

    return findings


def find_indicator_findings(
    message: str,
    urls: list[str],
    phone_numbers: list[str],
) -> list[dict]:
    findings = []

    if urls:
        findings.append(
            {
                "category": "url",
                "description": "Contains a link that should be independently verified",
                "matched_patterns": urls,
                "weight": URL_WEIGHT,
            }
        )

    ip_urls = extract_ip_urls(message)
    if ip_urls:
        findings.append(
            {
                "category": "ip_url",
                "description": "Link uses a raw IP address instead of a verified domain",
                "matched_patterns": ip_urls,
                "weight": IP_URL_WEIGHT,
            }
        )

    if phone_numbers:
        findings.append(
            {
                "category": "phone_number",
                "description": "Contains a phone number — verify sender identity before calling back",
                "matched_patterns": phone_numbers,
                "weight": PHONE_NUMBER_WEIGHT,
            }
        )

    style = analyze_style_intensity(message)
    if style["excessive_exclamations"]:
        findings.append(
            {
                "category": "punctuation_intensity",
                "description": f"Uses excessive exclamation marks ({style['exclamation_count']})",
                "matched_patterns": ["!" * min(style["exclamation_count"], MAXIMUM_HIGHLIGHT_MARK_COUNT)],
                "weight": PUNCTUATION_WEIGHT,
            }
        )

    if style["high_caps_ratio"]:
        findings.append(
            {
                "category": "caps_intensity",
                "description": "Heavy use of ALL-CAPS text to create alarm",
                "matched_patterns": ["ALL CAPS"],
                "weight": CAPS_WEIGHT,
            }
        )

    return findings


def analyze_message(message: str) -> dict:
    normalized = normalize_text(message)
    rules = load_rules()
    urls = extract_urls(message)
    phone_numbers = extract_phone_numbers(message)

    findings = find_category_matches(rules, normalized)
    findings.extend(find_indicator_findings(message, urls, phone_numbers))

    risk_summary = calculate_risk(findings)

    return {
        "score": risk_summary["score"],
        "risk": risk_summary["risk"],
        "category_breakdown": risk_summary["category_breakdown"],
        "findings": findings,
        "urls": urls,
        "phone_numbers": phone_numbers,
        "normalized_text": normalized,
    }