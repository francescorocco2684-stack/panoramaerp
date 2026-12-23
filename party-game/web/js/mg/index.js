// I moduli dei minigiochi si caricano per nome: mg/<id>.js
const cache = new Map();
export function minigame(id) {
  if (!cache.has(id)) cache.set(id, import(`./${id}.js`).then(m => m.default));
  return cache.get(id);
}
