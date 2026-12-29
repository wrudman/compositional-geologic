"""Score v35 questions whose answer is a set of labels."""
import re
import unicodedata

UNORDERED_LABEL_TYPES = {
    "C-003", "C-006", "C-009", "C-012", "C-031", "C-036", "C-039",
    "C-057", "C-059", "C-066", "C-080", "C-099", "C-101", "C-120", "C-122",
}


def labels(value):
    text = unicodedata.normalize("NFKC", str(value)).strip().casefold()
    text = text.removesuffix(".").rstrip()
    if text.startswith("{") and text.endswith("}"):
        text = text[1:-1].strip()
    text = re.sub(r"\b([ve])_(?=\d)", r"\1", text)
    return re.split(r"\s*,\s*|\s+", text)


def matches_unordered_labels(submitted, expected):
    actual = labels(submitted)
    return sorted(actual) == sorted(labels(expected))
