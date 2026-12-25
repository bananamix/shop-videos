// Antwort auf „start“ prüfen. Das Token geht nur an rupload.facebook.com, nie an eine andere Adresse.
const a = $json;
if (!a.video_id || !String(a.upload_url || '').startsWith('https://rupload.facebook.com/')) {
  throw new Error('Facebook: keine video_id oder unerwartete upload_url: ' + JSON.stringify(a).slice(0, 300));
}
return [{ json: { video_id: String(a.video_id), upload_url: a.upload_url } }];
