import re


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    words = len(re.findall(r"\b[\w_./:-]+\b|[^\w\s]", text))
    return max(1, int(words * 1.15))


def slice_lines(text: str, start: int, end: int) -> str:
    lines = text.splitlines()
    return "\n".join(lines[max(0, start-1):min(len(lines), end)])
