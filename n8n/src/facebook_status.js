// Verarbeitung bei Facebook abwarten (höchstens 40 Mal alle 15 s). Fehler gehen an den Error-Workflow.
const s = $json.status || {};
const phasen = ['uploading_phase', 'processing_phase', 'publishing_phase'];
const kaputt = phasen.filter(p => (s[p] || {}).status === 'error');
if (kaputt.length || ['error', 'expired', 'upload_failed'].includes(s.video_status)) {
  throw new Error('Facebook: Reel fehlgeschlagen (Nachweis in jobs/facebook/gepostet/ ggf. löschen): ' + JSON.stringify(s).slice(0, 400));
}
const fertig = s.video_status === 'ready' || ['complete', 'completed'].includes((s.publishing_phase || {}).status);
if (!fertig && $runIndex >= 40) throw new Error('Facebook: nach 10 Minuten noch nicht fertig: ' + JSON.stringify(s).slice(0, 400));
return [{ json: { fertig } }];
