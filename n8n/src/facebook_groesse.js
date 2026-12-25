// Dateigröße in Bytes für den Upload (Kopfzeile file_size).
const puffer = await this.helpers.getBinaryDataBuffer(0, 'data');
return [{ json: { bytes: puffer.length }, binary: $input.first().binary }];
