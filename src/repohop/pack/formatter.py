from pathlib import Path
import math
import re
from collections import Counter


REDACTED_SECRET = "[REDACTED_SECRET]"
_SECRET_PATTERNS = (
    (re.compile(
        r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"
        r"[\s\S]*?-----END (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"
    ), "whole"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "whole"),
    (re.compile(r"\b(?:sk-[A-Za-z0-9_-]{12,}|ghp_[A-Za-z0-9]{20,}|"
                 r"gho_[A-Za-z0-9]{20,}|ghu_[A-Za-z0-9]{20,}|"
                 r"ghs_[A-Za-z0-9]{20,}|ghr_[A-Za-z0-9]{20,}|"
                 r"github_pat_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{10,})\b",
                 re.IGNORECASE), "whole"),
    (re.compile(r"\bBearer\s+([A-Za-z0-9._~+/-]+=*)", re.IGNORECASE), "bearer"),
    (re.compile(
        r"\b(?:password|secret|api_key|token|auth_token)\b"
        r"[ \t]*[=:][ \t]*(?P<quote>['\"])(?P<secret>[^'\"\r\n]{16,})(?P=quote)",
        re.IGNORECASE
    ), "assignment"),
)


def _entropy(value: str) -> float:
    if not value:
        return 0.0
    frequencies = Counter(value)
    return -sum((count / len(value)) * math.log2(count / len(value))
                for count in frequencies.values())


def redact_secrets(text: str) -> str:
    for pattern, kind in _SECRET_PATTERNS:
        def replace(match: re.Match[str]) -> str:
            if kind == "whole":
                secret = match.group(0)
                return REDACTED_SECRET + "\n" * secret.count("\n")
            if kind == "bearer":
                return f"Bearer {REDACTED_SECRET}"
            secret = match.group("secret")
            if len(secret) < 16 or _entropy(secret) < 3.0:
                return match.group(0)
            quote = match.group("quote")
            prefix = match.group(0)[:match.start("quote") - match.start()]
            return f"{prefix}{quote}{REDACTED_SECRET}{quote}"

        text = pattern.sub(replace, text)
    return text


def redact_output(value):
    if isinstance(value, str):
        return redact_secrets(value)
    if isinstance(value, list):
        return [redact_output(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact_output(item) for item in value)
    if isinstance(value, dict):
        return {key: redact_output(item) for key, item in value.items()}
    return value


def tier_a(node_row, source: str) -> str:
    start, end = node_row["start_line"], node_row["end_line"]
    lines = source.splitlines()
    body = "\n".join(lines[max(0, start-1):min(len(lines), end)])
    header = (node_row["scope_header"] or "").strip()
    prefix = f"{header}\n" if header else ""
    return redact_secrets(
        f"{node_row['qualname']} [{node_row['file_path']}:{start}-{end}]\n{prefix}{body}"
    )


def tier_b(node_row) -> str:
    doc = (node_row["docstring"] or "").replace("\n", " ")[:240]
    return redact_secrets(
        f"{node_row['qualname']} {node_row['signature'] or ''}".strip()
        + (f" — {doc}" if doc else "")
    )


def tier_c(node_row, edge_type: str, provenance: str) -> str:
    return redact_secrets(f"{node_row['file_path']}:{node_row['name']} [{edge_type}, {provenance}]")
