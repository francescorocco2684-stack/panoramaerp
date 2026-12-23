import { h, set, fill, keyed } from '../dom.js';
import { timerBar, chip, label, box, finger, DEMO, drawAnimal } from './kit.js';

const euro = v => v.toLocaleString('it-IT', { minimumFractionDigits: v % 1 ? 2 : 0, maximumFractionDigits: 2 }) + ' €';

export default {
  demo(c, t) {
    label(c, '🚲', 450, 110, 150);
    const k = t % 4;
    box(c, 300, 220, 300, 80, '#fff'); label(c, k < 1 ? '…' : k < 2 ? '2…' : '250 €', 450, 262, 44);
    if (k > 2.6) label(c, 'Prezzo: 300 €', 450, 360, 44, '#27a844');
    finger(c, 620, 280, k > 1 && k < 2.2);
  },
  tv(root) {
    const head = h('h2'), icon = h('div', { style: 'font-size:220px;line-height:1.1' }), name = h('div', { class: 'panel question' }), price = h('h1', { class: 'title' }), chips = h('div', { class: 'chips' });
    root.append(head, icon, name, price, chips);
    return {
      update(d, { players }) {
        const reveal = d.stage === 'reveal';
        set(head, `Oggetto ${d.q + 1} di ${d.total}: quanto costa?`);
        set(icon, d.icon); set(name, d.name);
        set(price, reveal ? euro(d.price) : ' ');
        const ids = reveal ? [...d.pids].sort((a, b) => Math.abs((d.guesses[a] ?? 1e12) - d.price) - Math.abs((d.guesses[b] ?? 1e12) - d.price)) : d.pids;
        fill(chips, ids.map((id, i) => {
          const p = players.get(id);
          if (!p) return null;
          const text = reveal ? `${p.name}: ${d.guesses[id] === undefined ? '—' : euro(d.guesses[id])}` : p.name + (d.answered.includes(id) ? ' ✔' : '');
          return chip(p, text, (reveal ? i === 0 && d.guesses[id] !== undefined : d.answered.includes(id)) ? 'done' : '', 46);
        }));
      },
      destroy() {},
    };
  },
  phone(root, api) {
    const bar = timerBar(api), name = h('h2'), body = h('div', { class: 'grow' });
    root.append(bar.el, name, body);
    const changed = keyed();
    let typed = '';
    return {
      update(d) {
        if (d.deadline) bar.set(d.deadline);
        bar.el.style.visibility = d.deadline ? 'visible' : 'hidden';
        set(name, `${d.icon} ${d.name}`);
        changed([d.q, d.stage, d.mine], () => {
          if (d.stage === 'reveal') return fill(body, h('p', null, 'Costa'), h('div', { class: 'huge' }, euro(d.price)), h('p', null, d.mine === null ? 'Non hai risposto.' : `Tu: ${euro(d.mine)}`));
          if (d.mine !== null) return fill(body, h('p', null, 'La tua stima'), h('div', { class: 'huge' }, euro(d.mine)));
          typed = '';
          const screen = h('div', { class: 'card huge' }, '— €');
          const ok = h('button', { class: 'good big', disabled: true, onclick: () => api.send({ a: 'price', q: d.q, v: parseFloat(typed.replace(',', '.')) }) }, 'Conferma');
          const press = key => {
            if (key === '⌫') typed = typed.slice(0, -1);
            else if (key === ',') { if (typed && !typed.includes(',')) typed += ','; }
            else if (typed.replace(',', '').length < 7 && !/,\d\d$/.test(typed)) typed = typed === '0' ? key : typed + key;
            set(screen, (typed || '—') + ' €');
            ok.disabled = !typed;
          };
          fill(body, screen, h('div', { class: 'keys' }, ['1', '2', '3', '4', '5', '6', '7', '8', '9', ',', '0', '⌫'].map(k => h('button', { onclick: () => press(k), 'data-key': k }, k))), ok);
        });
      },
      destroy: () => bar.stop(),
    };
  },
};
