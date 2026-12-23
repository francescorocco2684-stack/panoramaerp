import { h, set, fill, keyed } from '../dom.js';
import { timerBar, chip, label, box, finger, drawAnimal } from './kit.js';
import { avatar } from '../animals.js';

const COLORS = ['#2b2233', '#e6394a', '#1d8fe1', '#2fb344', '#f5b700', '#9b4dca', '#8d5b3f', '#ffffff'];
const WIDTHS = [8, 20, 48];            // in millesimi di lato

// disegna i punti (0..1000) dal punto `from` in poi
function paint(c, stroke, size, from = 0) {
  const pts = stroke.pts, k = size / 1000;
  c.strokeStyle = c.fillStyle = COLORS[stroke.c]; c.lineWidth = WIDTHS[stroke.w] * k; c.lineCap = c.lineJoin = 'round';
  if (pts.length === 1) { c.beginPath(); c.arc(pts[0][0] * k, pts[0][1] * k, c.lineWidth / 2, 0, 7); c.fill(); return; }
  c.beginPath();
  const start = Math.max(0, from - 1);
  c.moveTo(pts[start][0] * k, pts[start][1] * k);
  for (let i = start + 1; i < pts.length; i++) c.lineTo(pts[i][0] * k, pts[i][1] * k);
  c.stroke();
}

export default {
  demo(c, t) {
    box(c, 270, 30, 360, 360, '#fff');
    const n = Math.min(60, Math.floor((t % 4) * 24));
    c.strokeStyle = '#2b2233'; c.lineWidth = 8; c.lineCap = 'round'; c.beginPath();
    let x = 0, y = 0;
    for (let i = 0; i <= n; i++) {
      const a = i / 60 * Math.PI * 2;
      x = 450 + Math.cos(a) * 110; y = 210 + Math.sin(a) * 110;
      i ? c.lineTo(x, y) : c.moveTo(x, y);
    }
    c.stroke();
    finger(c, x + 10, y + 30, true);
    if (t % 4 > 2.8) label(c, '«il sole!»', 760, 200, 44, '#27a844');
  },
  tv(root) {
    const head = h('h2');
    const canvas = h('canvas', { width: 700, height: 700, class: 'panel', style: 'padding:0;background:#fff' });
    const blanks = h('div', { style: 'font-size:54px;font-weight:bold;letter-spacing:6px;text-align:center' });
    const feed = h('div', { style: 'display:flex;flex-direction:column;gap:8px;font-size:30px;height:460px;overflow:hidden;justify-content:flex-end' });
    const chips = h('div', { class: 'chips' });
    root.append(head, h('div', { style: 'display:flex;gap:40px;align-items:flex-start' }, canvas,
      h('div', { style: 'width:900px;display:flex;flex-direction:column;gap:14px' }, blanks, feed, chips)));
    const c = canvas.getContext('2d');
    let strokes = [];
    const redraw = () => { c.clearRect(0, 0, 700, 700); strokes.forEach(s => paint(c, s, 700)); };
    return {
      message(m) {
        if (m.m === 'clear') { strokes = []; redraw(); }
        else if (m.m === 'all') { strokes = m.strokes; redraw(); }
        else if (m.m === 'stroke') {
          if (m.new || !strokes.length) strokes.push({ c: m.c, w: m.w, pts: [] });
          const s = strokes[strokes.length - 1], from = s.pts.length;
          s.pts.push(...m.pts);
          paint(c, s, 700, from);
        }
      },
      update(d, { players }) {
        const drawer = players.get(d.drawer);
        const name = drawer?.name || '?';
        set(head, `Disegno ${d.turn} di ${d.turns} · ` + (d.stage === 'choose' ? `${name} sta scegliendo…` : d.stage === 'draw' ? `${name} sta disegnando` : `Era: ${d.word}`));
        set(blanks, d.stage === 'reveal' ? d.word.toUpperCase() : d.shape.map(n => '_'.repeat(n)).join('   ') + (d.shape.length ? `  (${d.shape.join(' + ')})` : ''));
        fill(feed, d.feed.map(f => h('div', { style: f.text === null ? 'color:#1c8a34;font-weight:bold' : '' }, `${players.get(f.pid)?.name}: ${f.text === null ? 'ha indovinato! ✔' : f.text}`)),
          d.stage === 'reveal' && drawer ? h('div', { style: 'font-weight:bold' }, `${name} (disegno): +${d.drawerPoints}`) : null);
        fill(chips, d.pids.map(id => {
          const p = players.get(id);
          return p && chip(p, `${d.points[id]}` + (id === d.drawer ? ' ✏️' : ''), d.guessed.includes(id) ? 'done' : '', 44);
        }));
      },
      destroy() {},
    };
  },
  phone(root, api) {
    const bar = timerBar(api), head = h('h2'), body = h('div', { class: 'screen' });
    root.append(bar.el, head, body);
    const changed = keyed();
    let color = 0, width = 1, buffer = [], fresh = true, timer = 0, guess = null;

    function board() {
      const canvas = h('canvas', { width: 600, height: 600, class: 'fit draw', style: 'width:100%;background:#fff;border:3px solid #2b2233;border-radius:14px;aspect-ratio:1;max-height:52vh;width:auto' });
      const c = canvas.getContext('2d');
      let down = false, previous = null;
      const at = e => {
        const r = canvas.getBoundingClientRect();
        return [e.clientX - r.left, e.clientY - r.top].map((v, i) => Math.max(0, Math.min(1000, Math.round(v / (i ? r.height : r.width) * 1000))));
      };
      const flush = () => {
        if (!buffer.length) return;
        api.send({ a: 'stroke', pts: buffer.splice(0, 60), new: fresh, c: color, w: width });
        fresh = false;
      };
      const add = e => {
        const p = at(e);
        if (previous && Math.hypot(p[0] - previous[0], p[1] - previous[1]) < 6) return;
        paint(c, { c: color, w: width, pts: previous ? [previous, p] : [p] }, 600);
        buffer.push(p); previous = p;
        if (buffer.length >= 60) flush();
      };
      canvas.addEventListener('pointerdown', e => { e.preventDefault(); flush(); canvas.setPointerCapture?.(e.pointerId); down = true; fresh = true; previous = null; add(e); });
      canvas.addEventListener('pointermove', e => { if (down) add(e); });
      const up = () => { if (down) flush(); down = false; };
      canvas.addEventListener('pointerup', up);
      canvas.addEventListener('pointercancel', up);
      clearInterval(timer); timer = setInterval(flush, 90);
      const palette = h('div', { style: 'display:grid;grid-template-columns:repeat(8,1fr);gap:6px;width:100%' });
      const sizes = h('div', { style: 'display:flex;gap:6px;justify-content:center' });
      const tools = () => [fill(palette,
        COLORS.map((col, i) => h('button', { class: 'swatch' + (color === i ? ' on' : ''), style: `background:${col};width:100%;height:auto;min-width:0;min-height:0;aspect-ratio:1;padding:0`, 'aria-label': i === 7 ? 'Gomma' : 'Colore ' + (i + 1), onclick: () => { flush(); color = i; if (i === 7) width = 2; tools(); } }, i === 7 ? '🧽' : ''))), fill(sizes,
        WIDTHS.map((w, i) => h('button', { class: 'small' + (width === i ? ' primary' : ''), onclick: () => { flush(); width = i; tools(); } }, ['•', '●', '⬤'][i])),
        h('button', { class: 'small danger', onclick: () => { buffer = []; c.clearRect(0, 0, 600, 600); api.send({ a: 'clear' }); } }, '🗑️'))];
      tools();
      return [h('div', { style: 'display:flex;justify-content:center' }, canvas), palette, sizes];
    }

    return {
      update(d, { players, you }) {
        const drawing = d.drawer === you;
        if (d.deadline) bar.set(d.deadline);
        bar.el.style.visibility = d.deadline ? 'visible' : 'hidden';
        changed([d.turn, d.stage, drawing, d.mine > 0], () => {
          clearInterval(timer); buffer = []; guess = null;
          const who = players.get(d.drawer)?.name || '?';
          if (d.stage === 'reveal') {
            set(head, `Era: ${d.word}`);
            return fill(body, h('div', { class: 'grow' }, h('div', { class: 'huge' }, `${d.points} punti`)));
          }
          if (drawing && d.stage === 'choose') {
            set(head, 'Cosa vuoi disegnare?');
            api.vibrate([80, 60, 80]);
            return fill(body, h('div', { class: 'grow' }, h('div', { class: 'opts', style: 'width:100%' }, d.options.map((w, i) => h('button', { class: 'primary', onclick: () => api.send({ a: 'choose', i }) }, w)))));
          }
          if (drawing) { set(head, `Disegna: ${d.word}`); color = 0; width = 1; return fill(body, board()); }
          if (d.stage === 'choose') { set(head, `Tocca a ${who}`); return fill(body, h('div', { class: 'grow' }, h('div', { class: 'huge' }, '✏️'))); }
          if (d.mine) { set(head, 'Indovinato!'); return fill(body, h('div', { class: 'grow' }, h('div', { class: 'huge' }, `✔ +${d.mine}`))); }
          set(head, `Cosa disegna ${who}?`);
          const input = h('input', { maxlength: 30, placeholder: 'Scrivi qui…', autocomplete: 'off', autocapitalize: 'off', enterkeyhint: 'send' });
          const hint = h('p', { class: 'error' });
          const submit = e => { e.preventDefault(); if (input.value.trim()) { api.send({ a: 'guess', text: input.value }); input.value = ''; } };
          guess = hint;
          fill(body, h('form', { class: 'list', onsubmit: submit }, input, h('button', { class: 'primary big', type: 'submit' }, 'Prova')), hint, h('p', { class: 'muted' }, 'Guarda il disegno sulla TV.'));
        });
        if (guess) set(guess, d.near ? `«${d.near}»: ci sei quasi!` : '');
      },
      destroy() { clearInterval(timer); bar.stop(); },
    };
  },
};
