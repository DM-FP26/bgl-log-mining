from bgllog.masking import canonicalise, template_of


def test_numbers_are_masked():
    assert canonicalise("Kill job 20251 timed out.") == "Kill job <NUM> timed out."


def test_case_and_words_are_kept():
    assert canonicalise("Kernel detected 5438714 integer alignment exceptions") == \
        "Kernel detected <NUM> integer alignment exceptions"


def test_hex_mac_ip_and_node_are_masked():
    masked = canonicalise("node R30-M0-N9-C:J16-U01 at 10.3.0.80 mac 00:11:22:33:44:55 "
                          "pc 0x00544eb8")
    assert masked == "node <NODE> at <IP> mac <MAC> pc <HEX>"


def test_whitespace_is_collapsed():
    assert canonicalise("a   b\t c") == "a b c"


def test_masking_is_idempotent():
    once = canonicalise("data TLB error interrupt at 1.2.3.4")
    assert canonicalise(once) == once


def test_empty_message_has_explicit_template():
    assert template_of("") == "<EMPTY>"


def test_template_of_uses_masking():
    assert template_of("3 floating point alignment exceptions") == \
        "<NUM> floating point alignment exceptions"
