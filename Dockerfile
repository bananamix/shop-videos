# Renderer-Dienst für den Server (Phase 4). Kein Netz, keine Zugangsdaten: arbeitet nur in /jobs.
# Ubuntu 24.04 wie die Entwicklungsumgebung: gleiches ffmpeg (6.1) und gleiche Inter-Schrift.
# Bauen auf dem Server aus dem Merge-Commit, siehe docs/server.md.
FROM ubuntu:24.04

# numpy und pyembroidery: Sticksimulation (liest die Stickdateien aus /medien). pyembroidery gibt es nicht als Paket,
# es wird beim Bauen (mit Netz) installiert; zur Laufzeit braucht der Container kein Netz.
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-pil python3-yaml python3-numpy python3-pip ffmpeg fonts-inter \
 && pip3 install --no-cache-dir --break-system-packages pyembroidery==1.5.1 \
 && apt-get purge -y python3-pip && apt-get autoremove -y \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY renderer/ renderer/
COPY vorlagen/ vorlagen/
COPY stil/ stil/
COPY auftraege/ auftraege/
COPY pinterest/ pinterest/
COPY facebook/ facebook/

# Gleiche UID wie der Benutzer "node" im n8n-Container, damit beide in jobs/ schreiben dürfen
USER 1000:1000
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
CMD ["python3", "-m", "renderer.dienst", "/jobs"]
