"""Bio-click and save asks never reach a caption or a first comment (2026-12-20)."""
from src.captions import cap_hashtags, cap_post, strip_asks


def test_old_link_in_bio_lines_are_dropped():
    c = "the code is underneath\n🎧 Talk – @close__quarters #asciiart\n\nlink in bio to stream Talk"
    assert cap_hashtags(c) == "the code is underneath\n🎧 Talk – @close__quarters #asciiart"
    assert "bio" not in cap_hashtags("Talk is out now. link in bio to stream it\nok")


def test_save_asks_leave_the_comment_out():
    assert cap_post("hook\n🎧 x", "this is x from EDUCATION. save it so it finds you again") == ("hook\n🎧 x", None)
    assert cap_post("hook", "🎧 x – @close__quarters")[1] == "🎧 x – @close__quarters"


def test_plain_text_is_untouched():
    for t in ("a day in the life", "the bio of a cell", "we saved the best for last", ""):
        assert strip_asks(t) == t
