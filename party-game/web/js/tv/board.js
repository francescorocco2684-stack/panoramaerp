// La partita in TV: tabellone animato a sinistra, pannello dei giocatori a destra.
import { h, clear, fill, keyed, set } from '../dom.js';
import { avatar, drawAnimal } from '../animals.js';
import { drawBoard, drawChest, drawTrap, fitBoard } from '../board.js';
import { sfx } from './sound.js';

const SIDE = 468;       // pannello dei giocatori, margini compresi

export default function boardScreen(root, api) {
  let state = null, data = null, view = null, raf = 0, step = null, last = 0;
  const queue = [], floats = [], disp = new Map();
  let die = null, chestShown = null;
  let W = 0, H = 0;
  const background = h('canvas');
  const canvas = h('canvas', { style: 'position:absolute;left:0;top:0' });
  const c = canvas.getContext('2d');
  const side = h('div', { class: 'side' }), banner = h('div', { class: 'banner' }), log = h('div', { class: 'log' });
  const duelBox = h('div', { class: 'layer center dim hidden' });
  root.append(h('div', { class: 'layer' }, background, canvas, side, banner, log, duelBox));
  const rows = keyed(), title = keyed(), duel = keyed();

  function prepare() {
    data = api.data();
    if (data && !view) layout();
  }

  function layout() {
    W = api.size.w - SIDE; H = api.size.h;
    for (const el of [background, canvas]) { el.width = W; el.height = H; }
    view = fitBoard(data.board, 16, 108, W - 32, H - 120, 1.7);
    const b = background.getContext('2d');
    for (let i = 0; i < 260; i++) {            // prato con fiori, sempre uguali
      const x = (i * 397) % W, y = (i * 211 + i * i * 7) % H;
      b.fillStyle = i % 9 === 0 ? '#fff3a8' : i % 7 === 0 ? '#ffb3d1' : 'rgba(60,140,50,.25)';
      b.beginPath(); b.arc(x, y, i % 7 === 0 || i % 9 === 0 ? 5 : 9, 0, 7); b.fill();
    }
    drawBoard(b, data.board, view);
    for (const d of disp.values()) if (d.square >= 0) [d.x, d.y] = at(d.square);
  }
  const resized = () => { if (view) layout(); };
  addEventListener('resize', resized);

  const player = id => state.players.find(p => p.id === id);
  const name = id => player(id)?.name || '?';
  const at = square => view.points[square];

  function say(text) {
    log.append(h('div', null, text));
    while (log.children.length > 2) log.firstChild.remove();
    const el = log.lastChild;
    setTimeout(() => el.remove(), 7000);
  }
  function float(pid, text, color) {
    const d = disp.get(pid);
    if (d) floats.push({ x: d.x, y: d.y - view.r, text, color, t: 0 });
  }
  function big(text, color = '#fff') { floats.push({ x: W / 2, y: H / 2, text, color, t: 0, big: true }); }

  // Ogni evento diventa un passo di animazione lungo quanto previsto dal server.
  function animate(e) {
    const item = e.item && data.items[e.item];
    const T = 1.2;
    switch (e.k) {
      case 'move': {
        const d = disp.get(e.pid);
        let hop = -1;
        return { dur: (e.path.length - 1) * data.stepTime + .2, run(t) {
          if (!d) return;
          const f = Math.min(e.path.length - 1, t / data.stepTime), i = Math.min(e.path.length - 2, Math.floor(f)), k = f - i;
          const a = at(e.path[i]), b = at(e.path[i + 1]);
          d.x = a[0] + (b[0] - a[0]) * k; d.y = a[1] + (b[1] - a[1]) * k - Math.sin(Math.min(1, k) * Math.PI) * view.r * .9;
          d.square = e.path[Math.round(f)];
          if (i !== hop) { hop = i; sfx.step(); }
        } };
      }
      case 'dice': die = { values: e.values, bonus: e.bonus, back: e.backward, t: 0 }; sfx.dice();
        return { dur: data.dieTime };
      case 'turn': sfx.turn(); return { dur: .2 };
      case 'item': say(`${item.icon} ${name(e.pid)} usa ${item.name}${e.target ? ' contro ' + name(e.target) : ''}`); big(item.icon); sfx.item();
        return { dur: T };
      case 'teleport': {
        const moves = Object.entries(e.moves).map(([id, sq]) => [disp.get(+id), sq]).filter(m => m[0]);
        const from = moves.map(([d]) => [d.x, d.y]);
        if (e.tornado) big('🌪️');
        sfx.whoosh();
        return { dur: T, run(t) {
          const k = Math.min(1, t / T);
          moves.forEach(([d, sq], i) => {
            const to = at(sq);
            d.x = from[i][0] + (to[0] - from[i][0]) * k; d.y = from[i][1] + (to[1] - from[i][1]) * k - Math.sin(k * Math.PI) * 180; d.square = sq;
          });
        } };
      }
      case 'damage': float(e.pid, `-${e.amount} HP`, '#ff3b50'); sfx.hurt(); return { dur: 0 };
      case 'heal': float(e.pid, `+${e.amount} HP`, '#2fbf4a'); sfx.heal(); return { dur: 0 };
      case 'coins': float(e.pid, `${e.amount >= 0 ? '+' : ''}${e.amount} 🪙`, '#f5b700'); sfx.coin(); return { dur: 0 };
      case 'trap': say(`🪤 ${name(e.pid)} finisce in una trappola!`); sfx.hurt(); return { dur: T };
      case 'trap_placed': return { dur: 0 };
      case 'blocked': say(`🛡️ Lo scudo di ${name(e.pid)} para il colpo!`); float(e.pid, '🛡️', '#fff'); sfx.item(); return { dur: T };
      case 'bomb': big('💥', '#ff7a1a'); sfx.boom(); return { dur: T };
      case 'death': say(`☠️ ${name(e.pid)} torna alla partenza e perde ${e.lost} monete`); sfx.lose();
        { const d = disp.get(e.pid); if (d) { const to = at(e.to); d.x = to[0]; d.y = to[1]; d.square = e.to; } }
        return { dur: T };
      case 'frozen': say(`🧊 ${name(e.pid)} è congelato e salta il turno`); sfx.item(); return { dur: T };
      case 'trophy': say(`🏆 ${name(e.pid)} apre il forziere e vince un trofeo!`); big(`🏆 ${name(e.pid)}!`, '#ffd23f'); sfx.fanfare(); return { dur: T };
      case 'chest': chestShown = e.square; return { dur: T };
      case 'found': say(`🎁 ${name(e.pid)} trova un oggetto`); float(e.pid, '🎁', '#fff'); sfx.item(); return { dur: T };
      case 'event': {
        const texts = { rain: '🌧️ Pioggia di monete', lightning: '⚡ Fulmine', party: '🎉 Festa: monete per tutti', hole: '🕳️ Tasche bucate', picnic: '🧺 Picnic rigenerante' };
        say(`${texts[e.type]} (${name(e.pid)})`); big(texts[e.type].split(' ')[0]); e.value > 0 ? sfx.heal() : sfx.hurt();
        return { dur: T };
      }
      case 'duel': say(`⚔️ ${name(e.pid)} sfida ${name(e.target)}!`); sfx.turn(); return { dur: 0 };
      case 'duel_won': say(`⚔️ Vince ${name(e.pid)}: ruba ${e.coins} monete`); sfx.fanfare(); return { dur: T };
      case 'duel_draw': say('⚔️ Duello pari: nessuno ruba niente'); return { dur: T };
      case 'round': say(`Round ${e.n}`); return { dur: 0 };
      default: return { dur: 0 };
    }
  }

  function sync() {
    for (const p of state.players) {
      let d = disp.get(p.id);
      if (!d) disp.set(p.id, d = { x: 0, y: 0, square: -1 });
      if (!queue.length && !step) { const [x, y] = at(p.pos); d.x = x; d.y = y; d.square = p.pos; }
    }
    if (!queue.length && !step) chestShown = state.chest;
  }

  function frame(now) {
    raf = requestAnimationFrame(frame);
    const dt = Math.min(.1, (now - (last || now)) / 1000) * api.speed();
    last = now;
    if (!view || !state) return;
    if (!step && queue.length) { step = animate(queue.shift()); step.t = 0; }
    let budget = dt;
    while (step) {
      step.t += budget; step.run?.(step.t);
      if (step.t < step.dur) break;
      budget = 0; step = null;
      if (queue.length) { step = animate(queue.shift()); step.t = 0; } else sync();
    }
    draw(now / 1000, dt);
  }

  function draw(t, dt) {
    const r = view.r;
    c.clearRect(0, 0, W, H);
    for (const sq of state.traps) drawTrap(c, at(sq)[0], at(sq)[1], r * 1.2);
    if (chestShown !== null) {
      const [x, y] = at(chestShown);
      c.fillStyle = 'rgba(255,230,80,.55)'; c.beginPath(); c.arc(x, y, r * (1.35 + .15 * Math.sin(t * 4)), 0, 7); c.fill();
      drawChest(c, x, y - r * .25, r * 1.55);
    }
    const turn = state.turn;
    if (turn && !queue.length && !step && turn.step === 'choice') {
      c.lineWidth = 10; c.strokeStyle = '#fff';
      for (const sq of turn.choices) { c.beginPath(); c.arc(at(sq)[0], at(sq)[1], r * (1.3 + .15 * Math.sin(t * 6)), 0, 7); c.stroke(); }
    }
    // pedine: chi condivide la casella si sposta di lato; quella di turno sopra
    const groups = new Map();
    for (const p of state.players) {
      const d = disp.get(p.id);
      if (!d) continue;
      if (!groups.has(d.square)) groups.set(d.square, []);
      groups.get(d.square).push(p);
    }
    const current = turn?.pid ?? null;
    const list = [...state.players].sort((a, b) => (a.id === current) - (b.id === current) || disp.get(a.id)?.y - disp.get(b.id)?.y);
    for (const p of list) {
      const d = disp.get(p.id);
      if (!d) continue;
      const group = groups.get(d.square), i = group.indexOf(p), n = group.length;
      const spread = n > 1 ? r * (n > 4 ? .85 : .7) : 0, a = i / n * Math.PI * 2 - Math.PI / 2;
      const size = r * (n > 4 ? 1.35 : n > 1 ? 1.55 : 1.9);
      const mine = p.id === current;
      const x = d.x + Math.cos(a) * spread, y = d.y + Math.sin(a) * spread - r * .35 - (mine ? Math.abs(Math.sin(t * 4)) * r * .35 : 0);
      c.globalAlpha = p.ghost ? .45 : p.connected ? 1 : .6;
      drawAnimal(c, p.animal, x, y, size * (mine ? 1.15 : 1), p.color);
      c.globalAlpha = 1;
      c.font = `${size * .5}px system-ui`; c.textAlign = 'center'; c.textBaseline = 'middle';
      const icons = (p.frozen ? '🧊' : '') + (p.curse ? '💀' : '') + (p.shield ? '🛡️' : '') + (p.ghost ? '👻' : '');
      if (icons) c.fillText(icons, x + size * .3, y + size * .4);
      if (mine) { c.fillStyle = '#fff'; c.strokeStyle = '#2b2233'; c.lineWidth = 5; c.beginPath(); c.moveTo(x - 18, y - size * .95); c.lineTo(x + 18, y - size * .95); c.lineTo(x, y - size * .65); c.closePath(); c.fill(); c.stroke(); }
    }
    if (die) drawDie(dt);
    c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round';
    for (let i = floats.length - 1; i >= 0; i--) {
      const f = floats[i];
      f.t += dt;
      const life = f.big ? 1.3 : 1.7;
      if (f.t > life) { floats.splice(i, 1); continue; }
      c.globalAlpha = Math.min(1, (life - f.t) * 2);
      const size = f.big ? (f.text.length > 4 ? 100 : 200) * Math.min(1, .5 + f.t * 2) : 44;
      c.font = `bold ${size}px "Trebuchet MS", system-ui`;
      c.lineWidth = size * .18; c.strokeStyle = '#2b2233'; c.fillStyle = f.color;
      const y = f.y - (f.big ? 0 : f.t * 70);
      c.strokeText(f.text, f.x, y); c.fillText(f.text, f.x, y);
      c.globalAlpha = 1;
    }
  }

  function drawDie(dt) {
    die.t += dt;
    if (die.t > data.dieTime + .9) { die = null; return; }
    const rolling = die.t < .6, n = die.values.length, s = 150;
    die.values.forEach((v, i) => {
      const value = rolling ? 1 + Math.floor((die.t * 18 + i * 3) % 6) : v;
      const x = W / 2 + (i - (n - 1) / 2) * (s + 30), y = H / 2 - 40;
      c.save(); c.translate(x, y); c.rotate(rolling ? die.t * 9 : 0);
      c.fillStyle = '#fff'; c.strokeStyle = '#2b2233'; c.lineWidth = 8;
      c.beginPath(); c.roundRect(-s / 2, -s / 2, s, s, 28); c.fill(); c.stroke();
      c.fillStyle = '#2b2233';
      const P = { 1: [[0, 0]], 2: [[-1, -1], [1, 1]], 3: [[-1, -1], [0, 0], [1, 1]], 4: [[-1, -1], [1, -1], [-1, 1], [1, 1]], 5: [[-1, -1], [1, -1], [0, 0], [-1, 1], [1, 1]], 6: [[-1, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [1, 1]] };
      for (const [px, py] of P[value]) { c.beginPath(); c.arc(px * s * .26, py * s * .26, s * .085, 0, 7); c.fill(); }
      c.restore();
    });
    if (!rolling && (die.bonus || die.back)) {
      c.font = 'bold 60px system-ui'; c.textAlign = 'center'; c.lineWidth = 12; c.strokeStyle = '#2b2233'; c.fillStyle = '#fff';
      const text = `${die.bonus ? '+' + die.bonus + ' 🚀 ' : ''}${die.back ? '⬅ all\'indietro!' : ''}`;
      c.strokeText(text, W / 2, H / 2 + 90); c.fillText(text, W / 2, H / 2 + 90);
    }
  }

  function panel() {
    const s = state, turn = s.turn;
    const head = s.mode === 'rounds' ? `Round ${s.round} di ${s.target}` : `Round ${s.round} · si vince a ${s.target} 🏆`;
    fill(side, h('div', { class: 'panel roundbox' }, head), ...s.players.map(p => h('div', {
      class: 'prow' + (turn?.pid === p.id ? ' turn' : '') + (p.connected ? '' : ' off'),
    }, avatar(p.animal, p.color, 58), h('div', { class: 'info' },
      h('div', { class: 'name' }, p.name + (p.connected ? '' : ' 📵')),
      h('div', { class: 'nums' }, h('span', null, `HP ${p.hp}/${data.maxHp}`), h('span', null, `🪙 ${p.coins}`), h('span', null, `🏆 ${p.trophies}`))))));
  }

  function duelView() {
    const d = state.duel;
    duelBox.classList.toggle('hidden', !d);
    banner.classList.toggle('hidden', !!d);
    if (!d) return;
    duel([d.green, d.done, d.winner, d.pids], () => {
      fill(duelBox, h('h1', { class: 'title' }, '⚔️ Duello!'),
        h('div', { class: 'chips' }, d.pids.map(id => {
          const p = player(id);
          const note = d.early.includes(id) ? ' – in anticipo!' : d.done && d.times[id] ? ` – ${d.times[id]} ms` : '';
          return p && h('div', { class: 'chip' + (d.winner === id ? ' done' : '') }, avatar(p.animal, p.color, 110), p.name + note);
        })),
        h('h2', { class: 'title' }, d.done ? (d.winner ? `Vince ${name(d.winner)}!` : 'Pari!') : 'Occhio al telefono: premi quando diventa verde'));
    });
  }

  raf = requestAnimationFrame(frame);
  return {
    update(s) {
      state = s;
      prepare();
      if (!view) return;
      sync();
      rows([s.players, s.round, s.turn?.pid], panel);
      const turn = s.turn;
      title([turn?.pid, turn?.step, s.phase], () => {
        clear(banner);
        const p = turn && turn.pid !== null && player(turn.pid);
        if (!p) return;
        const what = { action: 'tocca a te!', choice: 'scegli la strada', duel: 'scegli chi sfidare', dueling: 'duello!', discard: 'scarta un oggetto' }[turn.step];
        banner.append(h('div', null, avatar(p.animal, p.color, 54), `${p.name}: ${what}`));
      });
      duelView();
    },
    events: list => { if (view) queue.push(...list.filter(e => e.k !== 'private')); },
    destroy() { cancelAnimationFrame(raf); removeEventListener('resize', resized); },
  };
}
