// Pinterest posten: Ergebnis für den Renderer (der räumt danach den Entwurf auf) und für die Tageszählung.
const a = $('Pin wählen').first().json;
const daten = { slug: a.slug, pin_id: $json.id, board_id: a.board_id, link: a.link, zeit: new Date().toISOString() };
return {
  json: { pfad: `${$('Einstellungen').first().json.jobs}/pinterest/gepostet/${a.slug}.json`, ...daten },
  binary: { data: { data: Buffer.from(JSON.stringify(daten)).toString('base64'), mimeType: 'application/json', fileName: 'pin_ergebnis.json' } },
};
