"""What a viewer typed, made safe to draw (the two shows where the top comment is the next episode: studio/typein_video.py on
@ascii.terminal.dreams and studio/reply_date_video.py on @situationship.notes).

    python studio/typed_in.py "the comment, pasted by hand"        # prints what would be drawn, or says why not

Nothing here reads Instagram. A person picks the comment, reads it, and pastes the words in; never the username. clean()
keeps plain lower-case words and simple punctuation, one line, at most `most` characters, and refuses links, handles, hashtags
and phone numbers outright. It does NOT judge meaning: slurs, real names and cruelty are for the person pasting it to turn down.
"""
import re, sys, unicodedata

KEEP = re.compile(r"[^a-z0-9 .,!?'\-]")
SWAP = {'\u2018': "'", '\u2019': "'", '\u201c': '', '\u201d': '', '"': '', '\u2013': '-', '\u2014': '-', '\u2026': '...', '&': ' and '}


class Refused(ValueError):
    pass


def clean(text, most=36):
    """The words as they are drawn, or Refused. Never cuts a sentence short: a comment that is too long is refused, not changed."""
    t = str(text)
    if len(t) > 400: raise Refused('far too long')
    if re.search(r'https?:|www\.|\b[\w-]+\.(com|net|org|io|co|me|ly|gg|xyz|app|link)\b', t, re.I): raise Refused('a link')
    if re.search(r'[@\uff20#]\s*\w', t): raise Refused('a handle or a hashtag')
    if len(re.findall(r'\d', re.sub(r'[\s().+-]', '', t))) >= 7: raise Refused('looks like a phone number')
    for a, b in SWAP.items(): t = t.replace(a, b)
    t = unicodedata.normalize('NFKD', t); t = ''.join(c for c in t if not unicodedata.combining(c)).lower()
    t = KEEP.sub(' ', t); t = re.sub(r'([.,!?\-\'])\1{3,}', r'\1\1\1', t); t = ' '.join(t.split())
    if not re.search(r'[a-z0-9]', t): raise Refused('nothing left to draw')
    if len(t) > most: raise Refused('%d characters, at most %d: pick another or ask the person pasting to shorten it' % (len(t), most))
    if max(map(len, t.split())) > 18: raise Refused('one very long word')
    return t


if __name__ == '__main__':
    try: print(clean(' '.join(sys.argv[1:])))
    except Refused as e: sys.exit('refused: %s' % e)
