// Führt den Code eines n8n-Code-Knotens mit nachgebauten $input/$(...) aus (für tests/test_n8n.py).
// Eingabe (stdin): {"datei": "...", "eingang": [items], "knoten": {"Name": [items]}}
const fs = require('fs');
const a = JSON.parse(fs.readFileSync(0, 'utf8'));
const code = fs.readFileSync(a.datei, 'utf8');
const items = a.eingang || [];
const $json = a.json || (items[0] || {}).json || {};
const $runIndex = a.runIndex || 0;
const $input = { all: () => items, first: () => items[0], item: items[0] };
const $ = (name) => {
  const k = (a.knoten || {})[name];
  if (!k) throw new Error(`Knoten ${name} nicht vorhanden`);
  return { all: () => k, first: () => k[0], item: k[0] };
};
(async () => {
  try {
    const r = await new Function('$', '$input', '$json', '$runIndex', 'Buffer', `return (async () => { ${code}\n })();`)($, $input, $json, $runIndex, Buffer);
    process.stdout.write(JSON.stringify({ ok: r }));
  } catch (e) {
    process.stdout.write(JSON.stringify({ fehler: e.message }));
  }
})();
