"""Bio-click and save asks never reach Instagram (2026-12-20): the publisher strips them."""
import inspect

from src.captions import strip_asks
from src.publishers import instagram


def test_old_link_in_bio_lines_are_dropped():
    c = "the code is underneath\n🎧 Talk – @close__quarters #asciiart\n\nlink in bio to stream Talk"
    assert strip_asks(c) == "the code is underneath\n🎧 Talk – @close__quarters #asciiart"
    assert "bio" not in strip_asks("Talk is out now. link in bio to stream it\nok")


def test_save_asks_are_dropped():
    assert strip_asks("this is x from EDUCATION. save it so it finds you again") == ""


def test_plain_text_is_untouched():
    for t in ("a day in the life", "the bio of a cell", "we saved the best for last", ""):
        assert strip_asks(t) == t


def test_the_publisher_strips_every_caption_and_comment():
    src = inspect.getsource(instagram)
    assert src.count("strip_asks(") >= 5
