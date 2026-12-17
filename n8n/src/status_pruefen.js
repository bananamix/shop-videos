// Pinterest: Verarbeitung des Videos. Höchstens 60 Abfragen (rund 10 Minuten; im Test dauerte es 20 Abfragen), dann Fehler.
const s = $input.first().json;
const st = String(s.status || '');
if (st === 'failed') throw new Error(`Pinterest hat das Video nicht angenommen (Status failed)`);
const fertig = st === 'succeeded';
if (!fertig && $runIndex >= 60) throw new Error(`Pinterest verarbeitet das Video zu lange (Status ${st})`);
return [{ json: { fertig, status: st, versuch: $runIndex + 1 } }];
