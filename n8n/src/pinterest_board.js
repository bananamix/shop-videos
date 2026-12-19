// Pinterest posten: Board-ID zum Boardnamen des Pins suchen (Antwort von GET /v5/boards).
const pin = $('Pin wählen').first().json;
const boards = [];
for (const i of $input.all()) for (const b of (i.json.items || [])) boards.push(b);
const gesucht = String(pin.board || '').trim().toLowerCase();
const b = boards.find(x => String(x.name || '').trim().toLowerCase() === gesucht);
if (!b) throw new Error(`Pinterest-Board „${pin.board}“ gibt es im Konto nicht (Artikel ${pin.slug}). Vorhanden: ${boards.map(x => x.name).join(', ') || '–'}`);
return [{ json: { ...pin, board_id: b.id } }];
