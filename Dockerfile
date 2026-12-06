# Renderer-Dienst für den Server (Phase 4). Kein Netz, keine Zugangsdaten: arbeitet nur in /jobs.
# Ubuntu 24.04 wie die Entwicklungsumgebung: gleiches ffmpeg (6.1) und gleiche Inter-Schrift.
# Bauen auf dem Server aus dem Merge-Commit, siehe docs/server.md.
FROM ubuntu:24.04

RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-pil python3-yaml ffmpeg fonts-inter \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY renderer/ renderer/
COPY vorlagen/ vorlagen/
COPY stil/ stil/
COPY auftraege/ auftraege/

# Gleiche UID wie der Benutzer "node" im n8n-Container, damit beide in jobs/ schreiben dürfen
USER 1000:1000
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
CMD ["python3", "-m", "renderer.dienst", "/jobs"]
