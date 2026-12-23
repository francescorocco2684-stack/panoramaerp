import { h, set, fill, keyed } from '../dom.js';
import { timerBar, chip, box, label, finger } from './kit.js';

const COLORS = ['#e6394a', '#1d8fe1', '#f5b700', '#2fb344'];
const MARKS = ['▲', '◆', '●', '■'];

export default {
  demo(c, t) {
    const k = t % 4;
    label(c, 'Quanto fa 2 + 2?', 450, 60, 44);
    ['3', '4', '5', '22'].forEach((v, i) => {
      const x = 130 + (i % 2) * 340, y = 120 + Math.floor(i / 2) * 130;
      c.globalAlpha = k > 2.2 && i !== 1 ? .3 : 1;
      box(c, x, y, 300, 100, COLORS[i]); label(c, v, x + 150, y + 52, 46, '#fff');
      c.globalAlpha = 1;
    });
    finger(c, 620, 200, k > 1.3 && k < 1.8);
  },
  tv(root) {
    const head = h('h2'), question = h('div', { class: 'panel question' }), answers = h('div', { class: 'answers' }), chips = h('div', { class: 'chips' });
    root.append(head, question, answers, chips);
    return {
      update(d, { players }) {
        set(head, `Domanda ${d.q + 1} di ${d.total}`);
        set(question, d.text);
        const reveal = d.stage === 'reveal';
        fill(answers, d.options.map((text, i) => h('div', { class: 'panel answer' + (reveal ? (i === d.right ? ' right' : ' wrong') : '') },
          h('span', null, h('span', { style: `color:${COLORS[i]}` }, MARKS[i] + ' '), text),
          h('span', null, reveal ? String(Object.values(d.picks).filter(v => v === i).length || '') : ''))));
        fill(chips, d.pids.map(id => {
          const p = players.get(id);
          if (!p) return null;
          const answered = d.answered.includes(id);
          return chip(p, reveal ? `${d.points[id]}` : p.name + (answered ? ' ✔' : ''), (reveal ? d.picks[id] === d.right : answered) ? 'done' : '', 46);
        }));
      },
      destroy() {},
    };
  },
  phone(root, api) {
    const bar = timerBar(api), question = h('p', { class: 'card', style: 'font-size:21px;font-weight:bold' }), body = h('div', { class: 'grow' });
    root.append(bar.el, question, body);
    const changed = keyed();
    return {
      update(d) {
        if (d.deadline) bar.set(d.deadline);
        bar.el.style.visibility = d.deadline ? 'visible' : 'hidden';
        set(question, d.text);
        changed([d.q, d.stage, d.mine], () => {
          const reveal = d.stage === 'reveal';
          fill(body, h('div', { class: 'opts' }, d.options.map((text, i) => {
            const dim = reveal ? i !== d.right : d.mine !== null && d.mine !== i;
            return h('button', {
              style: `background:${COLORS[i]};color:#fff;opacity:${dim ? .35 : 1};${d.mine === i ? 'outline:6px solid #2b2233' : ''}`,
              disabled: reveal || d.mine !== null, onclick: () => api.send({ a: 'answer', q: d.q, c: i }),
            }, `${MARKS[i]} ${text}`);
          })), h('h2', null, reveal ? (d.mine === d.right ? '✅ Giusto!' : d.mine === null ? '⏱ Tempo!' : '❌ Sbagliato') : `${d.points} punti`));
        });
      },
      destroy: () => bar.stop(),
    };
  },
};
