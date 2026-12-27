"""The rule data is what every answer is grounded in. These tests guard its
completeness and a few provisions that were once wrong or missing."""

import re

from src.data.rules import COLREG_RULES, GENERAL_INFO

ANNEXES = ["annex_i", "annex_ii", "annex_iii", "annex_iv"]


def test_all_rules_and_annexes_present():
    expected = [f"rule_{n}" for n in range(1, 42)] + ANNEXES
    assert list(COLREG_RULES) == expected


def test_every_entry_is_complete():
    for rule_id, rule in COLREG_RULES.items():
        assert set(rule) == {"title", "part", "section", "summary", "content", "keywords"}, rule_id
        assert rule["title"].strip() and rule["summary"].strip() and rule["content"].strip(), rule_id
        assert rule["keywords"], rule_id


def test_parts_match_rule_numbers():
    parts = {"A": range(1, 4), "B": range(4, 20), "C": range(20, 32),
             "D": range(32, 38), "E": range(38, 39), "F": range(39, 42)}
    for part, numbers in parts.items():
        for n in numbers:
            assert COLREG_RULES[f"rule_{n}"]["part"] == part, n
    for annex in ANNEXES:
        assert COLREG_RULES[annex]["part"] == "Annex"


def test_overview_names_all_six_parts():
    assert "six parts" in GENERAL_INFO["overview"]
    assert "Part F (Rules 39-41)" in GENERAL_INFO["overview"]


def test_rule_35_aground_whistle_sentence():
    assert "A vessel aground may in addition sound an appropriate whistle signal." in COLREG_RULES["rule_35"]["content"]


def test_annex_iii_fundamental_frequency_limits():
    content = COLREG_RULES["annex_iii"]["content"]
    assert "70-200 Hz, for a vessel 200 metres or more in length" in content
    assert "130-350 Hz, for a vessel 75 metres but less than 200 metres in length" in content
    assert "250-700 Hz, for a vessel less than 75 metres in length" in content


def test_annex_ii_trawler_signals():
    content = COLREG_RULES["annex_ii"]["content"]
    assert "when shooting their nets: two white lights in a vertical line" in content
    assert "when hauling their nets: one white light over one red light in a vertical line" in content
    assert "two red lights in a vertical line" in content
    # Annex II prescribes lights only; an earlier summary invented day shapes.
    assert "shape" not in content.lower()


def test_annex_i_shape_sizes():
    content = COLREG_RULES["annex_i"]["content"]
    assert "a ball shall have a diameter of not less than 0.6 metre" in content
    assert "The vertical distance between shapes shall be at least 1.5 metres." in content


def test_rule_18_does_not_rank_constrained_by_draught():
    """A vessel constrained by her draught is owed 'avoid impeding', not 'keep out of the way'."""
    rule = COLREG_RULES["rule_18"]
    assert "avoid impeding the safe passage of a vessel constrained by her draught" in rule["content"]
    # The summary is embedded in the search index and shown to the user.
    assert "avoid impeding" in rule["summary"]
    assert "not ranked against each other" in rule["summary"]
    assert ">" not in rule["summary"]
    assert "hierarchy" not in GENERAL_INFO


def test_summaries_are_not_copied_from_another_rule():
    summaries = [rule["summary"] for rule in COLREG_RULES.values()]
    assert len(summaries) == len(set(summaries))
    assert "one prolonged and two short" in COLREG_RULES["rule_35"]["summary"]
    assert "distress" not in COLREG_RULES["rule_35"]["summary"].lower()


def test_prompt_example_matches_rule_35c():
    from src.graph.nodes import VISUAL_INSTRUCTIONS
    assert "A vessel not under command sounds one prolonged blast followed by two short blasts" in VISUAL_INSTRUCTIONS
    assert "two prolonged blasts" not in VISUAL_INSTRUCTIONS


def test_rule_cross_references_resolve():
    """Any 'Rule N' mentioned in the data must exist."""
    for rule_id, rule in COLREG_RULES.items():
        for n in re.findall(r"\bRule (\d+)", rule["content"]):
            assert f"rule_{n}" in COLREG_RULES, (rule_id, n)
