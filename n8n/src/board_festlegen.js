// Pinterest: Board-ID aus dem gefundenen oder dem neu angelegten Board übernehmen.
let id = null;
try { id = $('Testboard anlegen').first().json.id; } catch (err) { /* Knoten lief nicht: Board war vorhanden */ }
if (!id) id = $('Board wählen').first().json.board_id;
if (!id) throw new Error('Kein Board: weder gefunden noch angelegt');
return [{ json: { board_id: String(id) } }];
