// Abgleich: produkt.json je Auftrag (unverändert aus der Store API) als Datei.
return $('Aufträge prüfen').all().map(item => ({
  json: { slug: item.json.slug, pfad: `${item.json.ordner}/produkt.json` },
  binary: { data: {
    data: Buffer.from(JSON.stringify(item.json.produkt)).toString('base64'),
    mimeType: 'application/json', fileName: 'produkt.json',
  } },
}));
