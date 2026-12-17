// Pinterest: Verarbeitung des Videos. Höchstens 40 Abfragen (rund 7 Minuten), dann Fehler.
const s = $input.first().json;
const st = String(s.status || '');
if (st === 'failed') throw new Error(`Pinterest hat das Video nicht angenommen (Status failed)`);
const fertig = st === 'succeeded';
if (!fertig && $runIndex >= 40) throw new Error(`Pinterest verarbeitet das Video zu lange (Status ${st})`);
return [{ json: { fertig, status: st, versuch: $runIndex + 1 } }];
