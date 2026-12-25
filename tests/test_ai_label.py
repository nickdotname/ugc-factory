"""The narration line never shows; only a realistic film with an AI voice gets Instagram's label (2026-12-25)."""
from src.publishers import instagram as I


def _params(**item):
    p = I.InstagramPublisher.__new__(I.InstagramPublisher)
    return p._container_params({"video_url": "u", "caption": "a story\n#tag", **item})


def test_the_line_is_dropped_and_a_cartoon_is_not_labelled():
    p = _params(caption="a story\n#tag\n\nvoice: ai narration")
    assert "is_ai_generated" not in p and "narration" not in p["caption"] and p["caption"].startswith("a story")


def test_a_realistic_film_is_labelled_and_a_silent_one_is_not():
    assert _params(ai_voice=True)["is_ai_generated"] == "true"
    assert "is_ai_generated" not in _params() and _params()["caption"] == "a story\n#tag"


def test_a_refused_label_goes_back_into_the_caption():
    p = _params(ai_voice=True, ai_label_refused=True)
    assert "is_ai_generated" not in p and p["caption"].endswith(I.AI_VOICE_LABEL)
