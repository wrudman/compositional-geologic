"""Rankings for C-034, shared by survey fields and plain-text submissions."""
import re

_DIGITS = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")


def edge_rows(text):
    rows = {}
    for line in re.split(r"[;\n]+", text.strip().lower().translate(_DIGITS)):
        if not line.strip():
            continue
        match = re.fullmatch(r"\s*e_?(\d+)\s*:\s*(.+?)\s*", line)
        if not match or int(match[1]) in rows:
            return {}
        rows[int(match[1])] = match[2]
    return rows


def ranking(text):
    text = text.strip().removesuffix(".").rstrip().lower().translate(_DIGITS)
    tokens = re.split(r"\s*(?:,|→|->)\s*|\s+", text)
    if not all(re.fullmatch(r"v_?[1-9]\d*", token) for token in tokens):
        return None
    return [token.replace("_", "") for token in tokens]


def is_correct(submitted, expected):
    expected_rows = edge_rows(expected) or {1: expected}
    actual = edge_rows(submitted)
    if not actual and len(expected_rows) == 1:
        actual = {1: submitted}
    return actual.keys() == expected_rows.keys() and all(
        ranking(value) is not None and ranking(value) == ranking(expected_rows[edge])
        for edge, value in actual.items()
    )
