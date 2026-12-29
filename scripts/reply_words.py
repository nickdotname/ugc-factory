"""What our replies would say to a list of comments. Posts nothing: `python scripts/reply_words.py FILE` (FILE: a line `account | about | caption | comment` each)."""
import os, sys
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [REPO, os.path.join(REPO, 'studio')]
import replies as R

key = os.environ['OPENAI_API_KEY']; said = {}
for n, line in enumerate(open(sys.argv[1], encoding='utf-8')):
    if line.count('|') < 3: continue
    account, about, caption, comment = [x.strip() for x in line.split('|', 3)]
    old = said.setdefault((account, caption), []); easy = R.plain_reply(comment, n, old)
    if easy in R.YES and not R.fine_to_promise(comment, key): easy = 'SKIP (not a promise we make)'
    text = easy or R.ai_reply(account, caption, comment, 'Talk', str(n), key, about=about, said=old, song=False)
    if text: old.append(text)
    print('%-52r -> %r' % (comment, text), flush=True)
