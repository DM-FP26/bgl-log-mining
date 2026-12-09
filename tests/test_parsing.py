import pytest

from bgllog.parsing import EMPTY_MESSAGE, parse_line


def test_normal_line():
    line = ("- 1117838570 2005.06.03 R02-M1-N0-C:J12-U11 2005-06-03-15.42.50.363779 "
            "R02-M1-N0-C:J12-U11 RAS KERNEL INFO instruction cache parity error corrected\n")
    parsed = parse_line(line)
    assert parsed is not None
    assert parsed.ts_us == 1117838570_363779
    assert parsed.node == "R02-M1-N0-C:J12-U11"
    assert (parsed.type, parsed.component, parsed.level) == ("RAS", "KERNEL", "INFO")
    assert parsed.message == "instruction cache parity error corrected"
    assert parsed.has_repeat and not parsed.is_alert


def test_missing_node_repeat_shifts_fields():
    line = ("- 1119415930 2005.06.21 - 2005-06-21-21.52.10.214285 "
            "RAS KERNEL FATAL Kill job 20251 timed out. Block freed.\n")
    parsed = parse_line(line)
    assert parsed is not None
    assert not parsed.has_repeat
    assert parsed.node == "-"
    assert (parsed.type, parsed.component, parsed.level) == ("RAS", "KERNEL", "FATAL")
    assert parsed.message.startswith("Kill job 20251")


def test_garbled_repeat_keeps_structure():
    line = ("- 1131064210 2005.11.03 - 2005-11-03-16.30.10.649636 "
            ".²Ð1}ÐDÝC`)ÙpDÝCpDÝC@DÝC@ RAS KERNEL INFO 2354412 floating point alignment exceptions\n")
    parsed = parse_line(line)
    assert parsed is not None
    assert parsed.node == "-"
    assert (parsed.type, parsed.component, parsed.level) == ("RAS", "KERNEL", "INFO")
    assert "floating point" in parsed.message


def test_empty_message_is_kept():
    line = ("- 1120866514 2005.07.08 R02-M1-N8-C:J13-U01 2005-07-08-16.48.34.004234 "
            "R02-M1-N8-C:J13-U01 RAS KERNEL FATAL\n")
    parsed = parse_line(line)
    assert parsed is not None
    assert parsed.message == ""
    assert EMPTY_MESSAGE == "<EMPTY>"


def test_broken_continuation_is_rejected():
    line = ("- 1133447861 2005.12.01 - 2005-12-01-06.37.41.417709 time for a single instance "
            "of a correctable ddr. RAS KERNEL INFO 0 microseconds spent in the rbs signal handler\n")
    assert parse_line(line) is None


def test_alert_label():
    line = ("KERNSOCK 1136390405 2006.01.04 R30-M0-NC-I:J18-U11 2006-01-04-08.00.05.186013 "
            "R30-M0-NC-I:J18-U11 RAS KERNEL FATAL idoproxy communication failure: socket closed\n")
    parsed = parse_line(line)
    assert parsed is not None
    assert parsed.is_alert and parsed.label == "KERNSOCK"


def test_short_line_is_rejected():
    assert parse_line("- 1 2 3\n") is None
