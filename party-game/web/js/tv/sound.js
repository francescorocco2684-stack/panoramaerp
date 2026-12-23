// Suoni semplici sintetizzati: nessun file audio.
let ctx = null;
export function unlock() {
  try {
    ctx = ctx || new AudioContext();
    ctx.resume();
  } catch { /* niente audio */ }
  return ctx?.state === 'running';
}
let enabled = true;
export const setEnabled = on => { enabled = on; };
export const ready = () => enabled && ctx?.state === 'running';

function tone(freq, dur, { type = 'square', vol = .06, at = 0, to = null } = {}) {
  if (!ready()) return;
  const t = ctx.currentTime + at, osc = ctx.createOscillator(), gain = ctx.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, t);
  if (to) osc.frequency.exponentialRampToValueAtTime(to, t + dur);
  gain.gain.setValueAtTime(vol, t);
  gain.gain.exponentialRampToValueAtTime(.001, t + dur);
  osc.connect(gain).connect(ctx.destination);
  osc.start(t);
  osc.stop(t + dur);
}
const tune = (notes, len, opts) => notes.forEach((f, i) => tone(f, len * 1.3, { ...opts, at: i * len }));

export const sfx = {
  step: () => tone(520, .07, { type: 'triangle' }),
  dice: () => tune([300, 420, 360, 500, 440, 620], .08),
  turn: () => tune([523, 784], .12, { type: 'triangle', vol: .1 }),
  item: () => tone(300, .3, { type: 'sawtooth', to: 900 }),
  whoosh: () => tone(900, .5, { type: 'sine', to: 150, vol: .12 }),
  hurt: () => tone(220, .35, { type: 'sawtooth', to: 70 }),
  heal: () => tune([523, 659, 784], .09, { type: 'sine', vol: .12 }),
  coin: () => tune([988, 1319], .08),
  boom: () => { tone(160, .6, { type: 'sawtooth', to: 30, vol: .2 }); tone(90, .7, { to: 25, vol: .15 }); },
  lose: () => tune([392, 330, 262, 196], .18, { type: 'triangle', vol: .12 }),
  fanfare: () => tune([523, 659, 784, 1047, 784, 1047], .13, { vol: .08 }),
  tick: () => tone(880, .1, { type: 'sine', vol: .12 }),
  go: () => tone(1320, .35, { type: 'sine', vol: .15 }),
};
