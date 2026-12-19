// Pinterest posten: Board zum Boardnamen des Pins suchen (Antwort von GET /boards).
// Im Live-Konto ist ein fehlendes Board ein Fehler; nur in der Sandbox (Trial) darf ein Testboard angelegt werden.
const e = $('Einstellungen').first().json;
const pin = $('Pin wählen').first().json;
const boards = [];
for (const i of $input.all()) for (const b of (i.json.items || [])) boards.push(b);
const gesucht = String(pin.board || '').trim().toLowerCase();
const b = boards.find(x => String(x.name || '').trim().toLowerCase() === gesucht);
if (!b && !String(e.api).includes('sandbox')) {
  throw new Error(`Pinterest-Board „${pin.board}“ gibt es im Konto nicht (Artikel ${pin.slug}). Vorhanden: ${boards.map(x => x.name).join(', ') || '–'}`);
}
return [{ json: { ...pin, hat_board: Boolean(b), board_id: b ? b.id : null, board_name: b ? b.name : (pin.board || 'Test Shop-Videos') } }];
