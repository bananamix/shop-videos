// Pinterest posten: Verarbeitung des Videos prüfen. Fertig -> weiter, gescheitert oder zu lang -> Fehler (kein stilles Wiederholen).
const s = String($json.status || '').toLowerCase();
const versuche = $runIndex + 1;
if (['failed', 'error'].includes(s)) throw new Error(`Pinterest hat das Video nicht verarbeitet (${$('Pin wählen').first().json.slug}): ${JSON.stringify($json).slice(0, 300)}`);
if (['succeeded', 'success', 'ready', 'completed'].includes(s)) return [{ json: { fertig: true, media_id: $('Medium anmelden').first().json.media_id } }];
if (versuche >= 20) throw new Error(`Pinterest verarbeitet das Video noch nach ${versuche} Prüfungen (${$('Pin wählen').first().json.slug}), Status ${s}`);
return [{ json: { fertig: false, status: s, versuche } }];
