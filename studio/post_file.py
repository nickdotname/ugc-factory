#!/usr/bin/env python3
"""Hold one finished video (made elsewhere: a Mac render, a hand-picked sample) as a post that is due now, for a
campaign's account. The publisher sends it within minutes. Used by .github/workflows/post_file.yml.

    python studio/post_file.py --campaign toon_edits --video sphere.mp4 --song talk --caption "why ...\n🎧 {name} – @close__quarters #math"
"""
import argparse, datetime, json, os, subprocess, sys, uuid
import yaml

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
ap = argparse.ArgumentParser(); ap.add_argument('--campaign', required=True); ap.add_argument('--video', required=True)
ap.add_argument('--song', required=True); ap.add_argument('--caption', required=True); a = ap.parse_args()
cfg = yaml.safe_load(open(os.path.join(REPO, 'campaigns', a.campaign, 'config.yaml')))
name = ((cfg.get('accounts') or {}).get('names') or [None])[0]
if not name: sys.exit('campaign has no account')
acct = {x['name']: x for x in yaml.safe_load(open(os.path.join(REPO, 'accounts.yaml')))['accounts']}[name]
song = json.load(open(os.path.join(HERE, 'songs', a.song, 'song.json'))); title = song.get('title') or a.song
now = datetime.datetime.now(datetime.timezone.utc); tag = 'render-tries-' + now.strftime('%Y-%m-%d'); nm = '%s.mp4' % uuid.uuid4()
dst = os.path.join(os.path.dirname(os.path.abspath(a.video)), nm); os.rename(a.video, dst)
if subprocess.run(['gh', 'release', 'view', tag], capture_output=True, cwd=REPO).returncode != 0:
    subprocess.run(['gh', 'release', 'create', tag, '--title', tag, '--notes', 'Videos made to try a new style, served to Instagram by the site.'], check=True, cwd=REPO)
subprocess.run(['gh', 'release', 'upload', tag, dst], check=True, cwd=REPO)
base = yaml.safe_load(open(os.path.join(REPO, 'site.yaml')))['media_base_url'].rstrip('/')
pid = 'igo-' + str(uuid.uuid4())
item = dict(id=pid, channel_id=str(acct['channel_id']), status='queued', video_url='%s/%s/%s' % (base, tag, nm),
            caption=a.caption.replace('\\n', '\n').replace('{name}', title), first_comment=None, share_to_feed=True,
            trial=bool(acct.get('trial_reels')), trial_graduation=acct.get('trial_graduation') if acct.get('trial_reels') else None,
            audio_id=None, audio_volume=None, video_volume=None, audio_name='%s – Close Quarters' % title,
            scheduled_for=now.isoformat(), created_at=now.isoformat(), attempts=0)
json.dump(item, open(os.path.join(REPO, 'outbox', pid + '.json'), 'w'), indent=2, sort_keys=True)
print('held', pid, 'for', name)
