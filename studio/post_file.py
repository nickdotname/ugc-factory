#!/usr/bin/env python3
"""Hold one finished video (made elsewhere: a Mac render, a hand-picked sample) as a post that is due now, for a
campaign's account. The publisher sends it within minutes. Used by .github/workflows/post_file.yml.

    python studio/post_file.py --campaign toon_edits --video sphere.mp4 --song talk --caption "why ...\n🎧 {name} – @close__quarters #math"
"""
import argparse, datetime, json, os, subprocess, sys, uuid
import yaml

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
ap = argparse.ArgumentParser(); ap.add_argument('--campaign', required=True); ap.add_argument('--video', required=True)
ap.add_argument('--song', required=True); ap.add_argument('--caption', required=True); ap.add_argument('--about', default='', help='what the video shows, a sentence or two, for the comment replies'); ap.add_argument('--ai-voice', default='', help="yes = an AI voice speaks in it: Instagram's AI label goes on"); ap.add_argument('--at', default='', help='ISO time with zone, blank = now'); ap.add_argument('--log', default='', help='a json list this post is added to'); ap.add_argument('--trial', default='', help='yes = a trial reel, on an account that has them (trial_lane)'); ap.add_argument('--made', default='', help="the file's name where it was made (band/bandtake_talk.mp4): its style goes on the post, for the comment replies"); ap.add_argument('--replace', default='', help='a post Buffer still holds that this one takes the place of'); a = ap.parse_args()
cfg = yaml.safe_load(open(os.path.join(REPO, 'campaigns', a.campaign, 'config.yaml')))
name = ((cfg.get('accounts') or {}).get('names') or [None])[0]
if not name: sys.exit('campaign has no account')
acct = {x['name']: x for x in yaml.safe_load(open(os.path.join(REPO, 'accounts.yaml')))['accounts']}[name]
song = json.load(open(os.path.join(HERE, 'songs', a.song, 'song.json'))); title = song.get('title') or a.song
now = datetime.datetime.now(datetime.timezone.utc); at = datetime.datetime.fromisoformat(a.at.replace('Z', '+00:00')).astimezone(datetime.timezone.utc) if a.at.strip() else now; tag = 'render-tries-' + now.strftime('%Y-%m-%d'); nm = '%s.mp4' % uuid.uuid4()
dst = os.path.join(os.path.dirname(os.path.abspath(a.video)), nm); os.rename(a.video, dst)
if subprocess.run(['gh', 'release', 'view', tag], capture_output=True, cwd=REPO).returncode != 0:
    subprocess.run(['gh', 'release', 'create', tag, '--title', tag, '--notes', 'Videos made to try a new style, served to Instagram by the site.'], check=True, cwd=REPO)
subprocess.run(['gh', 'release', 'upload', tag, dst], check=True, cwd=REPO)
trial = bool(acct.get('trial_reels')) or (a.trial.strip().lower() in ('yes', 'true', '1') and bool(acct.get('trial_lane')))
if a.trial.strip() and not trial: sys.exit('%s has no trial reels: not posted' % name)
base = yaml.safe_load(open(os.path.join(REPO, 'site.yaml')))['media_base_url'].rstrip('/')
text = a.caption.replace('\\n', '\n').replace('{name}', title)


def logged(pid):
    if not a.log: return
    p = os.path.join(REPO, a.log); L = [x for x in (json.load(open(p)) if os.path.exists(p) else []) if x['id'] != a.replace.strip()]
    L.append(dict(id=pid, account=name, campaign=a.campaign, song=title, due=at.isoformat(), video='%s/%s/%s' % (base, tag, nm), caption=text))
    json.dump(L, open(p, 'w'), indent=1, ensure_ascii=False)


if acct.get('provider') not in ('instagram', 'youtube'):          # this account posts through Buffer (the.loose.change): Buffer holds it until its time
    sys.path.insert(0, REPO)
    from src.logging import get_logger
    from src.publishers.base import PublishRequest
    from src.publishers.buffer import BufferPublisher
    key = os.environ.get(acct['api_key_secret']) or sys.exit('%s is not set' % acct['api_key_secret'])
    B = BufferPublisher(key, get_logger(command='post_file'), organization_id=acct.get('organization_id'))
    if a.replace.strip(): B.delete_post(a.replace.strip()); print('took back', a.replace)          # first the old one: two copies would be worse than none
    r = B.create_post(PublishRequest(
        channel_id=str(acct['channel_id']), text=text, video_url='%s/%s/%s' % (base, tag, nm), scheduled_for=max(at, now + datetime.timedelta(minutes=3)), share_to_feed=True,
        trial=trial, trial_graduation=acct.get('trial_graduation') if trial else None))   # the show is a regular reel; --trial yes for anything beside it
    logged(r.post_id); print('Buffer holds', r.post_id, 'for', name, 'at', r.scheduled_for); sys.exit()
pid = 'igo-' + str(uuid.uuid4())
item = dict(id=pid, channel_id=str(acct['channel_id']), status='queued', video_url='%s/%s/%s' % (base, tag, nm),
            caption=text, ai_voice=a.ai_voice.strip().lower() in ('yes', 'true', '1'), first_comment=None, share_to_feed=True,
            trial=trial, trial_graduation=acct.get('trial_graduation') if trial else None,
            trial_optional=trial and not acct.get('trial_reels'),          # a page Instagram gives no trial reels: the reel goes out the ordinary way, as the nightly's do
            audio_id=None, audio_volume=None, video_volume=None, audio_name='%s – Close Quarters' % title,
            scheduled_for=at.isoformat(), created_at=now.isoformat(), attempts=0)
sys.path.insert(0, HERE); import reply_facts
style = reply_facts.style_of(a.made, reply_facts.read(os.path.join(HERE, 'reply_context.json'), {}))
if style: item['style'] = style
if a.about.strip(): item['about'] = ' '.join(a.about.split())[:500]
elif not style: print('::warning::no --about and no known style: comment replies under this video only know its caption')
json.dump(item, open(os.path.join(REPO, 'outbox', pid + '.json'), 'w'), indent=2, sort_keys=True)
logged(pid); print('held', pid, 'for', name)
