// Pinterest posten: Antwort auf „Medium anmelden“ prüfen. Die Upload-Felder (S3-Formular) stehen fest im Knoten „Video hochladen“.
const erwartet = ['x-amz-date', 'x-amz-signature', 'x-amz-security-token', 'x-amz-algorithm', 'key', 'policy', 'x-amz-credential', 'Content-Type'];
const r = $input.first().json;
const felder = r.upload_parameters || {};
const fehlt = erwartet.filter((k) => !(k in felder));
const neu = Object.keys(felder).filter((k) => !erwartet.includes(k));
if (!r.media_id || !r.upload_url || fehlt.length || neu.length) {
  throw new Error(`Pinterest-Upload hat sich geändert (fehlt: ${fehlt.join(', ') || '-'}; neu: ${neu.join(', ') || '-'})`);
}
return [{ json: { media_id: String(r.media_id) } }];
