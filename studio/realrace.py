"""What the races with everyday objects share (phonebook, boarding, ...): the finish on the biggest lift of the song in the window, and a render in
parts that a machine which restarts can go on with: three seconds a part, renamed when it is whole, joined at the end without encoding again.
Every frame of these renderers is drawn from its number alone, so a part can start anywhere."""
import glob, hashlib
from onewait import *

PALS = {'arcade': [(60, 240, 176), (255, 88, 210), (255, 170, 60), (90, 168, 255)], 'candy': [(255, 122, 194), (83, 214, 255), (255, 214, 90), (169, 139, 255)], 'neon': [(47, 168, 255), (255, 77, 109), (55, 224, 141), (255, 194, 61)]}
PART = 90


class Race(Base):
    NAMED = '@close__quarters'; BG = (16, 18, 26); SOURCES = ()

    def finish(self):
        """The bar line with the biggest lift, of those the race can end on."""
        ends = [f for f in self.bars if self.SECS[0] * FPS <= f + self.AFTER * FPS and f <= self.land]; self.land = max(ends, key=self.lift); self.n = min(self.a['n'], self.land + int(self.AFTER * FPS) + TAIL); self.t1 = self.t0 + self.n / FPS

    def lift(self, f):
        """How much louder the song is after this bar line than before it."""
        if not hasattr(self, '_e'):
            import soundfile as sf
            with sf.SoundFile(os.path.join(self.song_dir, 'master.ogg')) as h: h.seek(int(self.t0 * h.samplerate)); y = h.read(int(26 * h.samplerate)).mean(1); k = h.samplerate // 20
            self._e = np.sqrt((y[:len(y) // k * k].reshape(-1, k) ** 2).mean(1)) + 1e-4
        i = int(round(f / FPS * 20)); return float(np.log(self._e[i:i + 50].mean() / self._e[max(0, i - 40):i].mean()))

    def render(self, out):
        if '--frames' in sys.argv: return super().render(out)
        h = hashlib.sha1(json.dumps([self.slug, self.seed, self.t0, self.n, K.record()['knobs']], sort_keys=True, default=str).encode())
        for m in ('realrace', *self.SOURCES): h.update(open(os.path.join(HERE, m + '.py'), 'rb').read())
        stem = '%s.%s.' % (out[:-4], h.hexdigest()[:8]); parts = []; self.frame(0)
        for a in range(0, self.n, PART):
            p = '%spart%03d.mp4' % (stem, a // PART); parts.append(p)
            if os.path.exists(p): continue
            e = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                                  '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-f', 'mp4', p + '.tmp'], stdin=subprocess.PIPE)
            for i in range(a, min(a + PART, self.n)): e.stdin.write(np.ascontiguousarray(self.frame(i)).tobytes())
            e.stdin.close()
            if e.wait(): sys.exit('encoding failed')
            os.replace(p + '.tmp', p); print(a, '/', self.n, flush=True)
        lst, aud = stem + 'txt', stem + 'm4a'
        with open(lst, 'w') as fh: fh.writelines("file '%s'\n" % os.path.abspath(p) for p in parts)
        audio.audio_clip(self.slug, self.t0, self.t1, aud)
        if subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-t', '%.3f' % (self.n / FPS), '-movflags', '+faststart', out]).returncode: sys.exit('mux failed')
        for p in (*parts, lst, aud): os.remove(p)
        with open(out[:-4] + '.json', 'w') as fh: json.dump(self.record(), fh, ensure_ascii=False)
        print('done', out, K.record()['knobs'])
