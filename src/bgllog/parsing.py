"""Structural parser for BGL log lines.

Grammar (verified in E1):
    label epoch date node timestamp [node_repeat] type component level message

node_repeat is missing on some lines and garbled on a few, which shifts the
type/component/level triple by one. The parser locates the triple instead of
indexing blindly. Lines with no usable triple (broken message continuations)
return None and are counted by the caller.
"""

from __future__ import annotations

from dataclasses import dataclass

KNOWN_TYPES = frozenset({"RAS", "NULL"})
KNOWN_COMPONENTS = frozenset({
    "KERNEL", "APP", "DISCOVERY", "HARDWARE", "MMCS", "SERV_NET",
    "MONITOR", "CMCS", "LINKCARD", "BGLMASTER",
})
KNOWN_LEVELS = frozenset({"INFO", "WARNING", "ERROR", "SEVERE", "FATAL", "FAILURE", "DEBUG"})
EMPTY_MESSAGE = "<EMPTY>"


@dataclass(frozen=True)
class ParsedLine:
    label: str
    epoch: int
    ts_us: int
    node: str
    type: str
    component: str
    level: str
    message: str
    has_repeat: bool

    @property
    def is_alert(self) -> bool:
        return self.label != "-"


def parse_line(line: str) -> ParsedLine | None:
    text = line.rstrip("\n")
    parts = text.split()
    if len(parts) < 9:
        return None

    label, epoch_s, _date, node, stamp = parts[:5]
    type_index = -1
    for index in range(5, min(10, len(parts) - 2)):
        if parts[index] in KNOWN_TYPES and parts[index + 1] in KNOWN_COMPONENTS \
                and parts[index + 2] in KNOWN_LEVELS:
            type_index = index
            break
    if type_index == -1:
        return None

    has_repeat = parts[5] == node and type_index == 6
    if not has_repeat and type_index not in (5, 6):
        return None

    message = " ".join(parts[type_index + 3:])
    micro = int(stamp[20:26]) if len(stamp) >= 26 else 0
    epoch = int(epoch_s)
    return ParsedLine(
        label=label,
        epoch=epoch,
        ts_us=epoch * 1_000_000 + micro,
        node=node,
        type=parts[type_index],
        component=parts[type_index + 1],
        level=parts[type_index + 2],
        message=message,
        has_repeat=has_repeat,
    )
