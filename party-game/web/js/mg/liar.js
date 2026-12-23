import { h, set, fill, keyed } from '../dom.js';
import { timerBar, chip, label, box, finger } from './kit.js';

export default {
  demo(c, t) {
    label(c, 'Quanti cuori ha un polpo?', 450, 50, 40);
    const k = t % 6;
    ['uno solo', 'tre', 'sette', 'due'].forEach((text, i) => {
      const y = 100 + i * 75;
      box(c, 250, y, 400, 62, k > 4 && i === 1 ? '#9ce88f' : '#fff');
      if (k > 1 + i * .25) label(c, text, 450, y + 33, 34);
    });
    finger(c, 640, 215, k > 3 && k < 3.6);
  },
  tv(root) {
    const head = h('h2'), question = h('div', { class: 'panel question' }), answers = h('div', { class: 'answers' }), chips = h('div', { class: 'chips' });
    root.append(head, question, answers, chips);
    return {
      update(d, { players }) {
        const names = ids => ids.map(id => players.get(id)?.name).filter(Boolean).join(', ');
        const titles = { write: 'Inventate una bugia!', vote: 'Qual è quella vera?', reveal: 'Ecco la verità' };
        set(head, `Domanda ${d.q + 1} di ${d.total} · ${titles[d.stage]}`);
        set(question, d.text);
        fill(answers, (d.options || []).map(o => h('div', { class: 'panel answer' + (d.stage === 'reveal' ? (o.true ? ' right' : '') : ''), style: 'flex-direction:column;justify-content:center;min-height:100px;padding:14px' },
          h('span', null, o.text),
          d.stage === 'reveal' ? h('span', { style: 'font-size:24px;font-weight:normal' }, [o.true ? 'VERA' : 'bugia di ' + names(o.by), o.voters.length ? ' · votata da ' + names(o.voters) : ''].join('')) : null)));
        fill(chips, d.pids.map(id => {
          const p = players.get(id);
          if (!p) return null;
          const ok = d.stage !== 'reveal' && d.answered.includes(id);
          return chip(p, d.stage === 'reveal' ? `${p.name} ${d.points[id]}` : p.name + (ok ? ' ✔' : ''), ok ? 'done' : '', 44);
        }));
      },
      destroy() {},
    };
  },
  phone(root, api) {
    const bar = timerBar(api), question = h('p', { class: 'card', style: 'font-size:19px;font-weight:bold' }), body = h('div', { class: 'screen scroll' });
    root.append(bar.el, question, body);
    const changed = keyed();
    let warned = 0, form = null;
    return {
      update(d) {
        if (d.deadline) bar.set(d.deadline);
        bar.el.style.visibility = d.deadline ? 'visible' : 'hidden';
        set(question, d.text);
        if (d.rejected > warned && form) form.error.textContent = 'Quella è la risposta vera! Inventane un\'altra.';
        warned = d.rejected;
        changed([d.q, d.stage, d.mine, d.vote], () => {
          form = null;
          if (d.stage === 'write') {
            if (d.mine) return fill(body, h('h2', null, 'La tua bugia:'), h('div', { class: 'huge' }, d.mine), h('p', null, 'Aspetta gli altri…'));
            const input = h('input', { maxlength: 40, placeholder: 'Una risposta falsa…', autocomplete: 'off', enterkeyhint: 'send' });
            const error = h('div', { class: 'error' });
            const submit = e => { e.preventDefault(); if (input.value.trim()) { error.textContent = ''; api.send({ a: 'lie', text: input.value }); } };
            form = { error };
            return fill(body, h('form', { class: 'list', onsubmit: submit }, input, error, h('button', { class: 'primary big', type: 'submit' }, 'Invia la bugia')));
          }
          const reveal = d.stage === 'reveal';
          fill(body, h('h2', null, reveal ? `${d.points} punti` : d.vote === null ? 'Vota la risposta vera' : 'Voto registrato'),
            h('div', { class: 'opts' }, d.options.map((o, i) => h('button', {
              class: reveal && o.true ? 'good' : d.vote === i ? 'secondary' : '', disabled: o.own || reveal || d.vote !== null,
              onclick: () => api.send({ a: 'vote', i }),
            }, o.text + (o.own ? ' (la tua)' : '')))));
        });
      },
      destroy: () => bar.stop(),
    };
  },
};
