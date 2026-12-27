from scripts.ingest_rules import create_chunks, parse_subsections
from src.data.rules import COLREG_RULES


def test_splits_top_level_paragraphs_and_keeps_sub_items():
    content = "(a) First.\n(i) sub one;\n(ii) sub two.\n\n(b) Second."
    sections = parse_subsections(content)
    assert [sid for sid, _ in sections] == ["(a)", "(b)"]
    assert "(ii) sub two." in sections[0][1]


def test_content_without_paragraphs_is_one_chunk():
    assert parse_subsections("Just one sentence.") == [("", "Just one sentence.")]


def test_every_rule_produces_chunks_within_the_embedding_limit():
    for rule_id, rule in COLREG_RULES.items():
        chunks = create_chunks(rule_id, rule)
        assert chunks, rule_id
        for chunk in chunks:
            assert chunk["rule_id"] == rule_id
            # text-embedding-3-large accepts 8191 tokens; stay far below at ~4 chars per token.
            assert len(chunk["content"]) < 24000, (rule_id, chunk["subsection"])
