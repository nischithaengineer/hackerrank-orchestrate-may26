import re


def clean_text(issue: str, subject: str) -> str:
    """
    Combine + clean issue and subject.
    Handles noise, empty fields, and formatting.
    """
    issue = issue or ""
    subject = subject or ""

    text = f"{subject} {issue}".strip().lower()

    # Remove extra spaces
    text = re.sub(r"\s+", " ", text)

    return text


def detect_company(text: str) -> str:
    """
    Infer company if missing (important for classification accuracy)
    """
    text = text.lower()

    if any(k in text for k in ["hackerrank", "coding test", "assessment"]):
        return "HackerRank"

    if any(k in text for k in ["claude", "api key", "anthropic"]):
        return "Claude"

    if any(k in text for k in ["visa", "card", "payment", "transaction"]):
        return "Visa"

    return "Unknown"


def is_multi_intent(text: str) -> bool:
    """
    Detect multiple requests in one ticket
    """
    return len(re.split(r"\band\b|\balso\b|\bplus\b", text)) > 1


def sanitize_output(text: str) -> str:
    """
    Prevent hallucinated or unsafe responses
    """
    if not text:
        return "I do not have enough information to assist with this request."

    # Remove overly confident hallucination phrases
    banned_phrases = [
        "according to policy",
        "we guarantee",
        "you must",
    ]

    for phrase in banned_phrases:
        text = text.replace(phrase, "")

    return text.strip()