// Il telefono durante i turni: le proprie statistiche, l'inventario segreto e le azioni.
import { h, clear, fill, keyed } from '../dom.js';
import { avatar } from '../animals.js';
import { drawBoard, drawChest, drawTrap, fitBoard } from '../board.js';
import { timerBar, pad } from '../mg/kit.js';

export function header(state, data) {
  const me = state.players.find(p => p.id === state.you);
  if (!me) return null;
  const status = (me.frozen ? '🧊' : '') + (me.curse ? '💀' : '') + (me.shield ? '🛡️' : '') + (me.ghost ? '👻' : '');
  return h('div', { class: 'card me' }, avatar(me.animal, me.color, 56), h('div', { class: 'who' }, h('div', { class: 'name' }, me.name + ' ' + status),
    h('div', { class: 'stats' }, h('span', { class: 'stat' }, `HP ${me.hp}/${data.maxHp}`), h('span', { class: 'stat' }, `🪙 ${me.coins}`), h('span', { class: 'stat' }, `🏆 ${me.trophies}`))));
}

export function playerButtons(state, data, ids, onPick, disabledIf = () => false) {
  return h('div', { class: 'list' }, state.players.filter(p => ids.includes(p.id)).map(p => h('button', {
    class: 'person', disabled: disabledIf(p), onclick: () => onPick(p.id),
  }, avatar(p.animal, p.color, 36), h('span', { class: 'name' }, p.name + (p.ghost ? ' 👻' : '')),
    h('span', { class: 'stats' }, `HP ${p.hp}/${data.maxHp} · 🪙 ${p.coins}`))));
}

export function itemGrid(data, inventory, onPick) {
  return h('div', { class: 'items' }, [0, 1, 2].map(i => {
    const id = inventory[i];
    if (!id) return h('div', { class: 'item empty' });
    const info = data.items[id];
    return h('button', { class: 'item', onclick: () => onPick(id, i) }, h('span', { class: 'ico' }, info.icon), info.name);
  }));
}

export function discardPanel(data, inventory, send) {
  return [h('h2', null, 'Inventario pieno'), h('p', null, 'Tocca l\'oggetto da buttare via.'),
    h('div', { class: 'list' }, inventory.map((id, i) => h('button', { class: 'person', onclick: () => send({ t: 'act', a: 'discard', index: i }) },
      h('span', { style: 'font-size:30px' }, data.items[id].icon), h('span', { class: 'name' }, data.items[id].name + (i === inventory.length - 1 ? ' (nuovo)' : '')), h('span', null, '🗑️'))))];
}

export default function game(root, api) {
  let state, overlay = null, turnKey = null, duelUi = null;
  const changed = keyed();
  const bar = timerBar(api);
  const top = h('div'), body = h('div', { class: 'screen scroll' });
  const screen = h('div', { class: 'screen' }, top, bar.el, body);
  root.append(screen);

  const close = () => { overlay?.remove(); overlay = null; };
  function sheet(...content) {
    close();
    overlay = h('div', { class: 'overlay', onclick: e => { if (e.target === overlay) close(); } },
      h('div', { class: 'sheet scroll' }, content, h('button', { class: 'small', onclick: close }, 'Chiudi')));
    document.body.append(overlay);
  }
  const act = msg => { close(); api.send({ t: 'act', ...msg }); };

  function itemSheet(id, usable) {
    const data = api.data(), info = data.items[id];
    const me = state.players.find(p => p.id === state.you);
    const head = [h('h1', null, `${info.icon} ${info.name}`), h('p', null, info.desc)];
    if (!usable) return sheet(head);
    const use = extra => act({ a: 'use', item: id, ...extra });
    if (info.target === 'player') {
      sheet(head, h('h2', null, 'Contro chi?'), playerButtons(state, data, state.players.map(p => p.id).filter(i => i !== me.id), target => use({ target }), p => p.ghost));
    } else if (info.target === 'value') {
      sheet(head, h('div', { class: 'values' }, [1, 2, 3, 4, 5, 6].map(value => h('button', { class: 'big primary', onclick: () => use({ value }) }, value))));
    } else if (info.target === 'square') {
      sheet(head, squarePicker(square => use({ square })));
    } else sheet(head, h('button', { class: 'good big', onclick: () => use({}) }, 'Usa'));
  }

  // mini-mappa per scegliere dove mettere la trappola
  function squarePicker(onPick) {
    const data = api.data(), board = data.board;
    const W = 720, H = 540;
    const canvas = h('canvas', { width: W, height: H, class: 'fit', style: 'width:100%' });
    const c = canvas.getContext('2d'), view = fitBoard(board, 4, 4, W - 8, H - 8);
    let picked = null;
    const free = s => s !== 0 && s !== state.chest && !state.traps.includes(s);
    const ok = h('button', { class: 'good big', disabled: true, onclick: () => onPick(picked) }, 'Tocca una casella');
    function draw() {
      c.clearRect(0, 0, W, H); drawBoard(c, board, view);
      for (const s of state.traps) drawTrap(c, ...view.points[s], view.r * 1.3);
      drawChest(c, ...view.points[state.chest], view.r * 1.8);
      for (const p of state.players) {
        const [x, y] = view.points[p.pos];
        c.fillStyle = p.color; c.strokeStyle = '#fff'; c.lineWidth = 3; c.beginPath(); c.arc(x + (p.id % 3 - 1) * 6, y - 4, view.r * .6, 0, 7); c.fill(); c.stroke();
      }
      if (picked !== null) { c.strokeStyle = '#e03a4e'; c.lineWidth = 8; c.beginPath(); c.arc(...view.points[picked], view.r * 1.5, 0, 7); c.stroke(); }
    }
    canvas.addEventListener('pointerdown', e => {
      const box = canvas.getBoundingClientRect();
      const x = (e.clientX - box.left) * W / box.width, y = (e.clientY - box.top) * H / box.height;
      let best = null, dist = view.r * 2.5;
      view.points.forEach(([px, py], i) => { const d = Math.hypot(px - x, py - y); if (d < dist && free(i)) { dist = d; best = i; } });
      if (best === null) return;
      picked = best; ok.disabled = false; ok.textContent = 'Piazza qui'; draw();
    });
    draw();
    return h('div', { class: 'list' }, canvas, ok);
  }

  function arrow(from, to) {
    const b = api.data().board;
    const angle = Math.atan2(b[to].y - b[from].y, b[to].x - b[from].x);
    return h('span', { style: `display:inline-block;transform:rotate(${angle}rad)` }, '➜');
  }

  function render() {
    const data = api.data(), { turn, me } = state;
    fill(top, header(state, data) || '');
    clear(body);
    if (!me) return body.append(h('div', { class: 'grow' }, h('h2', null, 'Partita in corso'), h('p', null, 'Potrai giocare alla prossima.')));
    const mine = turn.pid === state.you;
    const current = state.players.find(p => p.id === turn.pid);
    const inventory = (usable) => [h('h2', null, 'I tuoi oggetti'), itemGrid(data, me.inventory, id => itemSheet(id, usable))];
    if (me.mustDiscard) return body.append(...discardPanel(data, me.inventory, api.send));
    if (mine && turn.busy) body.append(h('div', { class: 'grow' }, h('h2', null, 'Guarda la TV…')), ...inventory(false));
    else if (mine && turn.step === 'action') {
      const usable = !turn.itemUsed;
      body.append(h('h1', null, 'Tocca a te!'), h('div', { class: 'grow' },
        h('button', { class: 'secondary big', disabled: !usable || !me.inventory.length, onclick: () => sheet(h('h2', null, 'Quale oggetto?'), itemGrid(data, me.inventory, id => itemSheet(id, true))) }, turn.itemUsed ? 'Oggetto usato' : 'Usa oggetto'),
        h('button', { class: 'primary big', style: 'min-height:130px;font-size:32px', onclick: () => act({ a: 'roll' }) }, '🎲 Lancia il dado')),
        ...inventory(usable));
    } else if (mine && turn.step === 'choice') {
      const from = current.pos;
      body.append(h('h1', null, 'Da che parte?'), h('div', { class: 'grow' }, h('div', { class: 'arrows' },
        turn.choices.map(square => h('button', { class: 'primary', 'data-square': square, onclick: () => act({ a: 'choose', square }) }, arrow(from, square)))),
        h('p', { class: 'muted' }, 'Sulla TV le due strade lampeggiano.')));
    } else if (mine && turn.step === 'duel') {
      body.append(h('h1', null, '⚔️ Chi sfidi?'), h('p', null, 'Il vincitore ruba 5 monete allo sconfitto.'), playerButtons(state, data, turn.choices, target => act({ a: 'duel', target })));
    } else {
      body.append(h('div', { class: 'grow' }, current && avatar(current.animal, current.color, 90),
        h('h2', null, current ? (mine ? 'Il tuo turno' : `Turno di ${current.name}`) : 'Un attimo…')), ...inventory(false));
    }
    if (state.host && !mine && current) body.append(h('div', { class: 'host row' },
      h('button', { class: 'small', onclick: () => api.send({ t: 'host', a: 'skip' }) }, '⏭ Salta il turno'),
      h('button', { class: 'small', onclick: () => sheet(h('h2', null, `Togliere ${current.name}?`), h('button', { class: 'danger big', onclick: () => { close(); api.send({ t: 'host', a: 'remove', pid: current.id }); } }, 'Togli dalla partita')) }, '✖ Togli')));
  }

  function duel() {
    const d = state.duel;
    const me = d && d.pids.includes(state.you);
    if (!me) { duelUi?.destroy(); duelUi = null; screen.classList.remove('hidden'); return false; }
    if (!duelUi) { close(); duelUi = duelController(root, api); screen.classList.add('hidden'); }
    duelUi.update(d, state.you);
    return true;
  }

  return {
    update(s) {
      state = s;
      bar.set(s.turn.deadline);
      bar.el.style.visibility = s.turn.pid === s.you && !s.turn.busy && !s.duel ? 'visible' : 'hidden';
      const key = `${s.turn.n}/${s.turn.step}`;
      if (key !== turnKey) {
        turnKey = key; close();
        if (s.turn.pid === s.you) api.vibrate([80, 60, 80]);
      }
      if (duel()) return;
      changed([s.players, s.turn.pid, s.turn.step, s.turn.busy, s.turn.itemUsed, s.turn.choices, s.me, s.host, s.chest, s.traps], render);
    },
    destroy() { close(); bar.stop(); duelUi?.destroy(); },
  };
}

function duelController(root, api) {
  const info = h('p', null, 'Premi appena diventa verde. Se anticipi, perdi!');
  let greenAt = 0, pressed = false, green = false;
  const button = pad('Aspetta…', () => {
    if (pressed) return;
    pressed = true;
    api.send({ t: 'mg', d: greenAt ? { a: 'press', ms: Math.round((performance.now() - greenAt) * api.speed()) } : { a: 'press', early: true } });
    button.textContent = greenAt ? 'Fatto!' : 'Troppo presto!';
  }, 'danger');
  const el = h('div', { class: 'screen' }, h('h1', null, '⚔️ Duello!'), info, button);
  root.append(el);
  return {
    update(d, you) {
      if (d.green && !green && !pressed) {
        green = true;
        requestAnimationFrame(() => { greenAt = performance.now(); });
        button.className = 'pad good'; button.textContent = 'ORA!'; api.vibrate(60);
      }
      if (d.done) button.textContent = d.winner === null ? 'Pari!' : d.winner === you ? '🏆 Hai vinto!' : 'Hai perso';
    },
    destroy() { el.remove(); },
  };
}
