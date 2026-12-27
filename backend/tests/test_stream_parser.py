import asyncio

from src.services.stream_parser import parse_streaming_response


def _run(chunks: list[str]) -> list[tuple[str, dict]]:
    async def source():
        for chunk in chunks:
            yield chunk

    async def collect():
        return [(c.type, c.data) async for c in parse_streaming_response(source())]

    return asyncio.run(collect())


def _text(parsed) -> str:
    return "".join(data["text"] for kind, data in parsed if kind == "text")


def test_plain_text_passes_through():
    assert _text(_run(["Rule 14 ", "applies."])) == "Rule 14 applies."


def test_marker_becomes_visual():
    parsed = _run(["Lights: [[VISUAL:vessel-lights:sailing]] done"])
    assert [kind for kind, _ in parsed] == ["text", "visual", "text"]
    assert parsed[1][1]["data"] == {"config": "sailing"}


def test_marker_split_across_chunks():
    parsed = _run(["See [[VIS", "UAL:day-shapes:", "anchored]] here"])
    assert [kind for kind, _ in parsed] == ["text", "visual", "text"]
    assert _text(parsed) == "See  here"


def test_unknown_marker_stays_as_text():
    parsed = _run(["[[VISUAL:vessel-lights:submarine]]"])
    assert parsed == [("text", {"text": "[[VISUAL:vessel-lights:submarine]]"})]


def test_unfinished_marker_is_not_lost():
    assert _text(_run(["tail [[VISUAL:vessel"])) == "tail [[VISUAL:vessel"
