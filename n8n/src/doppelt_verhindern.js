// Pinterest: Ist neben dem Video schon eine gepostet.json, wird nicht noch einmal gepostet.
const e = $('Einstellungen').first().json;
const x = $input.first();
if (x && x.binary && x.binary.data) {
  throw new Error(`Pin ${e.slug} wurde schon gepostet (gepostet.json im Ordner). Zum Wiederholen die Datei löschen.`);
}
return [{ json: {} }];
