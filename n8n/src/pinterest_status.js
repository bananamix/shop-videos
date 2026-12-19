// Pinterest posten: Verarbeitung des Videos. Fertig -> weiter; failed oder nach 40 Abfragen (rund 7 Minuten) -> Fehler, kein stilles Wiederholen.
const s = $input.first().json;
const st = String(s.status || '');
const slug = $('Pin wählen').first().json.slug;
if (st === 'failed') throw new Error(`Pinterest hat das Video nicht angenommen (${slug}, Status failed)`);
const fertig = st === 'succeeded';
if (!fertig && $runIndex >= 40) throw new Error(`Pinterest verarbeitet das Video zu lange (${slug}, Status ${st})`);
return [{ json: { fertig, status: st, versuch: $runIndex + 1 } }];
