import re
import unicodedata


ROMAN_URDU_VARIATIONS = [
    (r"\baapka\b", "apka"),
    (r"\baapki\b", "apki"),
    (r"\baapko\b", "apko"),
    (r"\baap\b", "ap"),
    (r"\binam\b", "inaam"),
    (r"\bfawran\b", "foran"),
    (r"\bfauran\b", "foran"),
    (r"\bfouri\b", "foran"),
    (r"\bbhejen\b", "bhejein"),
    (r"\bbhejain\b", "bhejein"),
    (r"\bkaren\b", "karein"),
    (r"\bkarain\b", "karein"),
    (r"\bjaega\b", "jayega"),
    (r"\bhojaega\b", "ho jayega"),
    (r"\bhojayega\b", "ho jayega"),
]


def normalize_text(text: str) -> str:
    if not text:
        return ""

    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", text)
    text = text.replace("ك", "ک")
    text = text.replace("ي", "ی")
    text = text.replace("ى", "ی")
    text = text.replace("ه", "ہ")
    text = text.lower()
    for pattern, replacement in ROMAN_URDU_VARIATIONS:
        text = re.sub(pattern, replacement, text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def extract_urls(text: str) -> list[str]:
    pattern = r"(?:https?://|www\.)[^\s<>\"']+"
    raw_urls = re.findall(pattern, text, flags=re.I)
    return [url.rstrip(".,;:!?)") for url in raw_urls]


def extract_ip_urls(text: str) -> list[str]:
    ip_pattern = r"https?://(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?(?:/[^\s]*)?"
    raw_urls = re.findall(ip_pattern, text, flags=re.I)
    return [url.rstrip(".,;:!?)") for url in raw_urls]


def extract_phone_numbers(text: str) -> list[str]:
    pattern = r"(?:\+92|0092|0)?3\d{2}[-\s]?\d{7}\b|\+\d{1,3}[-\s]?\d{6,12}\b"
    matches = re.findall(pattern, text)
    return list(dict.fromkeys(m.strip() for m in matches))


def analyze_style_intensity(text: str) -> dict:
    exclamation_count = text.count("!")
    alpha_chars = [ch for ch in text if ch.isascii() and ch.isalpha()]
    upper_chars = [ch for ch in alpha_chars if ch.isupper()]
    caps_ratio = (len(upper_chars) / len(alpha_chars)) if alpha_chars else 0.0

    return {
        "excessive_exclamations": exclamation_count >= 3,
        "exclamation_count": exclamation_count,
        "high_caps_ratio": len(alpha_chars) >= 10 and caps_ratio >= 0.5,
        "caps_ratio": round(caps_ratio, 2),
    }