import html
import re


def generate_explanation(result: dict) -> list[str]:
    if not result["findings"]:
        return [
            "No suspicious patterns were detected.",
            "This does not guarantee that the message is safe.",
        ]

    sorted_findings = sorted(
        result["findings"], key=lambda item: item["weight"], reverse=True
    )

    explanations = []
    for finding in sorted_findings:
        explanation = (
            f"{finding['description']} (+{finding['weight']} pts) "
            f"— Matched: {', '.join(finding['matched_patterns'])}"
        )
        explanations.append(explanation)

    return explanations


def get_recommendations(result: dict) -> list[str]:
    recommendations = []
    categories = {item["category"] for item in result["findings"]}

    if "sensitive_information" in categories:
        recommendations.append(
            "Never share your OTP, PIN, or password with anyone—even if they claim to be from your bank."
        )

    if "financial_prize" in categories:
        recommendations.append(
            "Verify unexpected prize, lottery, or Benazir/Ehsaas-style reward claims through official channels only."
        )

    if "account_threat" in categories:
        recommendations.append(
            "Check account suspension alerts directly inside your official banking or service app."
        )

    if "urgency" in categories:
        recommendations.append(
            "Pause and avoid rushed decisions—scammers create artificial urgency to prevent verification."
        )

    if "url" in categories or "ip_url" in categories:
        recommendations.append(
            "Avoid clicking unverified links or IP-based URLs; type the official website address manually."
        )

    if "phone_number" in categories:
        recommendations.append(
            "Do not call back unknown mobile numbers for banking issues; use the helpline on your bank card."
        )

    if not recommendations:
        recommendations.append(
            "Remain cautious and verify the sender independently before taking action."
        )

    return recommendations


def _build_highlight_regex(pattern: str) -> str:
    if not pattern.isascii():
        chars = [re.escape(ch) + r"[\u064B-\u065F\u0670\u0640]*" for ch in pattern]
        return "".join(chars)
    escaped = re.escape(pattern)
    escaped = escaped.replace("apka", "aa?pka")
    escaped = escaped.replace("apki", "aa?pki")
    escaped = escaped.replace("apko", "aa?pko")
    escaped = escaped.replace("apna", "aa?pna")
    escaped = escaped.replace("inaam", "ina+m")
    escaped = escaped.replace("foran", "f(?:o|aw|au)ran")
    escaped = escaped.replace("bhejein", "bhej(?:ei|e|ai)n")
    escaped = escaped.replace("karein", "kar(?:ei|e|ai)n")
    return rf"(?<!\w){escaped}(?!\w)"


def highlight_message_html(message: str, result: dict) -> str:
    spans = []

    for url in result.get("urls", []):
        for match in re.finditer(re.escape(url), message, flags=re.I):
            spans.append((match.start(), match.end()))

    for phone in result.get("phone_numbers", []):
        for match in re.finditer(re.escape(phone), message):
            spans.append((match.start(), match.end()))

    for finding in result.get("findings", []):
        if finding["category"] in {
            "url",
            "ip_url",
            "phone_number",
            "punctuation_intensity",
            "caps_intensity",
        }:
            continue
        for pattern in finding["matched_patterns"]:
            regex = _build_highlight_regex(pattern)
            for match in re.finditer(regex, message, flags=re.I):
                spans.append((match.start(), match.end()))

    if not spans:
        return html.escape(message).replace("\n", "<br>")

    spans.sort()
    merged = [spans[0]]
    for start, end in spans[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))

    parts = []
    cursor = 0
    for start, end in merged:
        if cursor < start:
            parts.append(html.escape(message[cursor:start]))
        flagged = html.escape(message[start:end])
        parts.append(
            f"<mark style='background-color:#ffe082;color:#111;padding:1px 4px;border-radius:4px;font-weight:600;'>{flagged}</mark>"
        )
        cursor = end

    if cursor < len(message):
        parts.append(html.escape(message[cursor:]))

    return "".join(parts).replace("\n", "<br>")


def build_text_report(message: str, language: str, msg_format: str, result: dict) -> str:
    lines = [
        "=== ScamShield PK — Analysis Report ===",
        f"Format: {msg_format}",
        f"Selected Language: {language}",
        f"Risk Classification: {result['risk']}",
        f"Risk Score: {result['score']}/100",
        "",
        "Analyzed Message:",
        message,
        "",
        "Detected Warning Signs:",
    ]
    for exp in generate_explanation(result):
        lines.append(f"- {exp}")

    lines.append("")
    lines.append("Recommended Safety Actions:")
    for rec in get_recommendations(result):
        lines.append(f"- {rec}")

    lines.append("")
    lines.append("Disclaimer: Heuristic rule-based indicator, not definitive fraud verification.")
    return "\n".join(lines)