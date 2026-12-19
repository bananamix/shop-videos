// Pinterest: Board nach Namen suchen (ohne Namen: das erste). Nur in der Sandbox (Trial) darf ein Testboard angelegt werden.
const e = $('Einstellungen').first().json;
const boards = $input.first().json.items || [];
const wunsch = String(e.board || '').trim().toLowerCase();
const b = wunsch ? boards.find((x) => String(x.name || '').toLowerCase() === wunsch) : boards[0];
const sandbox = String(e.api).includes('sandbox');
if (!b && !sandbox) {
  throw new Error(`Board „${e.board}“ nicht gefunden. Vorhanden: ${boards.map((x) => x.name).join(', ') || 'keine'}`);
}
return [{ json: {
  hat_board: Boolean(b), board_id: b ? b.id : null, board_name: b ? b.name : (e.board || 'Test Shop-Videos'),
} }];
