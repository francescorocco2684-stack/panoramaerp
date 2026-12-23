// Prova dei bersagli (lato telefono), separata dal minigioco che la usa:
// disegna la prova dentro `body` e manda i colpi con `send`.
import { h, fill } from '../dom.js';

export const title = 'Colpisci i 3 bersagli!';

export function render(body, view, send) {
  const area = h('div', { style: 'position:relative;width:100%;height:100%;min-height:300px;touch-action:none' });
  let hits = view.hits;
  const target = i => {
    const [x, y] = view.spots[i];
    area.append(h('button', {
      class: 'primary target', style: `position:absolute;left:calc(${x}% - 42px);top:calc(${y}% - 42px);width:84px;height:84px;border-radius:50%;font-size:32px;padding:0`,
      onpointerdown: e => {
        e.preventDefault();
        e.currentTarget.remove();
        send({ a: 'hit', i });
        hits = i + 1;
        // il prossimo compare dopo un attimo, in un altro punto
        if (hits < view.spots.length) setTimeout(() => { if (area.isConnected) target(hits); }, 450);
      },
    }, i + 1));
  };
  if (hits < view.spots.length) target(hits);
  fill(body, area);
}
