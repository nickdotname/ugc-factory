// ############################################################################################
// #  SHOW (the.loose.change, 2026-12-21): laid over the skit engine (skit.html). A day counter, the page's real      #
// #  follower meter, one phrase at a time in the speaker's colour, stamps, mouths on the voice, the A/B cards.         #
// ############################################################################################
const SH = SPEC.show, showCss = document.createElement('style'); showCss.textContent = `
.day{position:absolute;left:44px;top:222px;padding:10px 26px 12px;background:#111;color:#fff;border-radius:20px;font:600 54px/1 Poppins;transform:rotate(-2.5deg)}
.left{position:absolute;left:50px;top:306px;font:600 34px/1 Poppins;color:#111;background:#ffe14a;padding:8px 16px 9px;border-radius:12px;transform:rotate(-2.5deg)}
.meter{position:absolute;right:44px;top:226px;width:430px;height:62px;border:7px solid #111;border-radius:34px;background:#fff;overflow:hidden}
.meter i{position:absolute;left:0;top:0;bottom:0;background:#ff3b30}.meter b{position:absolute;inset:0;text-align:center;font:600 38px/49px Poppins;color:#111}
.mlab{position:absolute;right:52px;top:300px;font:600 30px/1 Poppins;color:#fff;-webkit-text-stroke:8px #111;paint-order:stroke fill}
.say{position:absolute;left:50px;right:50px;top:1392px;text-align:center;font:600 98px/1.05 Poppins;letter-spacing:-.03em;color:#fff;-webkit-text-stroke:20px #111;paint-order:stroke fill}
.stamp{position:absolute;left:0;right:0;top:430px;text-align:center;font:600 170px/1 Poppins;letter-spacing:-.045em;-webkit-text-stroke:28px #111;paint-order:stroke fill}
.vote{position:absolute;left:56px;right:56px;height:196px;border:9px solid #111;border-radius:40px;background:#fff;box-shadow:12px 14px 0 #111;display:flex;align-items:center;gap:30px;padding:0 34px;font:600 62px/1.04 Poppins;letter-spacing:-.03em;color:#111}
.vote em{font-style:normal;flex:none;width:128px;height:128px;border-radius:50%;color:#fff;display:flex;align-items:center;justify-content:center;font:600 92px/1 Poppins}
.how{position:absolute;left:0;right:0;top:896px;text-align:center;font:600 46px/1 Poppins;color:#fff;-webkit-text-stroke:12px #111;paint-order:stroke fill}`; document.head.appendChild(showCss);
const shEl = (c, h = '') => { const e = document.createElement('div'); e.className = c; e.innerHTML = h; document.getElementById('ui').append(e); return e; };
const dayE = shEl('day', 'DAY ' + SH.day), leftE = shEl('left', SH.left + ' days left'), mE = shEl('meter', `<i style="width:${(100 * SH.n / SH.goal).toFixed(1)}%"></i><b>${SH.n.toLocaleString('en-US')} / ${SH.goal.toLocaleString('en-US')}</b>`), mL = shEl('mlab', '@close__quarters, real count'), sayE = shEl('say'), stampE = shEl('stamp');
const vA = shEl('vote'), vB = shEl('vote'), howE = shEl('how', 'vote in the poll or the comments'); if (SH.vote) { vA.innerHTML = `<em style="background:#ff3b30">A</em><span>${SH.vote[0]}</span>`; vB.innerHTML = `<em style="background:#2f8dff">B</em><span>${SH.vote[1]}</span>`; }
vA.style.top = '430px'; vB.style.top = '660px'; credit.style.top = '236px';
const shCol = { red: '#ff5a4d', blue: '#5fb0ff', white: '#ffffff', yellow: '#ffe14a', green: '#5be07a' };
const shOpen = (l, t) => { const k = Math.floor((t - l.t0) * 30); return l.env[k] || 0; };
const shPop = (a) => a < 0 ? 0 : 1 + .3 * Math.exp(-13 * a) * Math.cos(a * 24);
function mouthOf(j, t) { for (const l of SH.lines) if (l.who === (j ? 'blue' : 'red') && t >= l.t0 - .05 && t < l.t1 + .05) return shOpen(l, t) > .3 ? 'sing' : null; return null; }
const skitAt = renderAt;
renderAt = function (t) {
  skitAt(t); const b = BEATS[beatAt(t)], singing = b.cam === 'sing';
  let phrase = null, who = null; for (const l of SH.lines) for (const p of l.phrases) if (t >= p.t0 - .02 && t < p.t1) { phrase = p; who = l.who; }
  sayE.style.visibility = phrase && !singing ? 'visible' : 'hidden'; if (phrase) { sayE.style.color = shCol[who]; sayE.textContent = phrase.text; const s = 1 + .1 * Math.exp(-18 * Math.max(0, t - phrase.t0)); sayE.style.transform = `scale(${s.toFixed(4)})`; }
  let st = null; for (const s of SH.stamps) if (t >= s.t0 && t < s.t1) st = s; stampE.style.visibility = st ? 'visible' : 'hidden';
  if (st) { stampE.textContent = st.text; stampE.style.color = shCol[st.color]; stampE.style.fontSize = Math.min(230, 1500 / Math.max(4, st.text.length)) + 'px'; stampE.style.transform = `rotate(-4deg) scale(${shPop(t - st.t0).toFixed(4)})`; }
  const v = SH.voteT; for (const [e, at] of [[vA, v ? v[0] : 1e9], [vB, v ? v[1] : 1e9], [howE, v ? v[2] : 1e9]]) { e.style.visibility = t >= at ? 'visible' : 'hidden'; e.style.transform = `translateX(${(1100 * Math.exp(-15 * Math.max(0, t - at))).toFixed(1)}px)`; }
  for (const e of [dayE, leftE, mE, mL]) e.style.visibility = singing ? 'hidden' : 'visible'; credit.style.visibility = singing ? 'visible' : 'hidden';
  dayE.style.transform = `rotate(-2.5deg) scale(${(1 + .12 * Math.exp(-7 * t)).toFixed(4)})`; dayE.style.transformOrigin = '0 0';
};
