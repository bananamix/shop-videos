// Pinterest: gepostet.json neben das Video legen (Nachweis; „Doppelt verhindern“ liest sie beim nächsten Lauf).
const p = $('Pin vorbereiten').first().json;
const r = $input.first().json;
const daten = { pin_id: r.id, board_id: $('Board festlegen').first().json.board_id, zeit: new Date().toISOString(), api: $('Einstellungen').first().json.api };
return [{
  json: { slug: p.slug, pfad: `${p.ordner}/gepostet.json`, ...daten },
  binary: { data: { data: Buffer.from(JSON.stringify(daten)).toString('base64'), mimeType: 'application/json', fileName: 'gepostet.json' } },
}];
