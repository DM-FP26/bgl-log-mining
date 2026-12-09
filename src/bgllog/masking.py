"""Message masking, locked in E2.

Numbers, hex blobs, MAC addresses, IPs and node ids become placeholders.
Case and words are kept; whitespace is collapsed. The same function was used
in E1, so the template count must reproduce.
"""

from __future__ import annotations

import re

_RE_MAC = re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5,}[0-9A-Fa-f]{2}\b")
_RE_IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
_RE_NODE = re.compile(r"\b[A-Z]\d\d(?:[-:][A-Z0-9]+)+\b")
_RE_HEX = re.compile(r"\b0x[0-9A-Fa-f]+\b")
_RE_LONGHEX = re.compile(r"\b[0-9A-Fa-f]{8,}\b")
_RE_NUM = re.compile(r"(?<![A-Za-z0-9])\d+(?:\.\d+)?(?![A-Za-z0-9])")
_RE_WS = re.compile(r"\s+")

_SUBSTITUTIONS = (
    (_RE_MAC, "<MAC>"),
    (_RE_IP, "<IP>"),
    (_RE_NODE, "<NODE>"),
    (_RE_HEX, "<HEX>"),
    (_RE_LONGHEX, "<HEX>"),
    (_RE_NUM, "<NUM>"),
)


def canonicalise(message: str) -> str:
    for pattern, replacement in _SUBSTITUTIONS:
        message = pattern.sub(replacement, message)
    return _RE_WS.sub(" ", message).strip()


def template_of(message: str) -> str:
    """Masked template, with an explicit id for an empty body."""
    if not message:
        return "<EMPTY>"
    return canonicalise(message)
