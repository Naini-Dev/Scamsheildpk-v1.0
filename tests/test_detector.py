import json
from pathlib import Path

from detector.preprocessing import normalize_text
from detector.risk_engine import calculate_risk
from detector.rules import analyze_message


TEST_MESSAGES_FILE = Path(__file__).resolve().parent.parent / "data" / "test_messages.json"


def test_otp_detection():
    result = analyze_message("Send your OTP immediately")
    assert result["score"] >= 35
    assert result["risk"] == "Medium"


def test_roman_urdu_detection():
    result = analyze_message("Apka inaam jeet gaya hai OTP bhejein")
    assert result["score"] >= 60
    assert result["risk"] == "High"


def test_urdu_detection():
    result = analyze_message("آپ کا اکاؤنٹ بلاک ہو جائے گا")
    assert result["score"] >= 25
    assert result["risk"] == "Medium"


def test_normal_message():
    result = analyze_message("Your order has been delivered successfully")
    assert result["score"] == 0
    assert result["risk"] == "Low"


def test_empty_findings():
    result = analyze_message("I will meet you tomorrow")
    assert result["findings"] == []


def test_word_boundary_no_false_positive_kabhi():
    result = analyze_message("Kabhi kabhi class cancel ho jati hai")
    assert result["score"] == 0
    assert result["risk"] == "Low"


def test_score_limit():
    result = analyze_message(
        "Send OTP immediately. Claim your prize. "
        "Your account is blocked. "
        "Visit http://192.0.2.1 now!!!"
    )
    assert 0 <= result["score"] <= 100
    assert result["risk"] == "High"


def test_roman_urdu_and_urdu_normalization():
    assert normalize_text("Aapka") == normalize_text("Apka")
    assert normalize_text("فوراً") == normalize_text("فورا")


def test_risk_engine_thresholds():
    assert calculate_risk([])["risk"] == "Low"
    assert calculate_risk([{"category": "x", "weight": 25}])["risk"] == "Medium"
    assert calculate_risk([{"category": "x", "weight": 120}])["score"] == 100
    assert calculate_risk([{"category": "x", "weight": 60}])["risk"] == "High"


def test_all_dataset_cases():
    with open(TEST_MESSAGES_FILE, "r", encoding="utf-8") as file:
        samples = json.load(file)

    for sample in samples:
        result = analyze_message(sample["message"])
        assert result["risk"].lower() == sample["expected_class"], (
            f"Mismatch for '{sample['message']}': "
            f"got {result['risk']} ({result['score']}), expected {sample['expected_class']}"
        )