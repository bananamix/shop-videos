"""Welchen Abschnitt eines Originalvideos zeigt der Renderer? Den mit der Maschine, nicht Intro und Abspann.

Die Originalvideos sind geschnittene Werbevideos: Intro (Wasserzeichen, Logo), Aufnahme der Maschine beim Sticken,
Abspann mit Sonnenuntergang und deutscher Schrift („…nur bei der Elfenidee“, „www.elfenidee.com“). Eine Texterkennung
findet diese dünne Schreibschrift nicht zuverlässig (auf echten Videobildern getestet, 12.12.2026). Messbar ist
dagegen die Bewegung: Die Aufnahme der Maschine ist durchgehend bewegt (Nadel, Rahmen), Intro und Abspann sind
fast Standbilder mit Einblendungen.

Beispiel `doodle-motorhome` (25,7 s), mittlere Änderung von Bild zu Bild je halber Sekunde:
  0 bis 1,5 s   1       Intro („Made with Videoleap“)
  1,5 bis 10 s  17–44   Maschine
  10,5 bis 19,5 s  1–3  Sonnenuntergang mit Schrift
  21,5 bis 25,7 s  7–13 anderes Wohnmobil mit „komm doch mal vorbei“
Der längste zusammenhängende bewegte Abschnitt ist die Maschine.
"""
from __future__ import annotations

import subprocess

import numpy as np

FPS = 10
FENSTER = 5                 # Bilder je Messwert = 0,5 s
BREITE, HOEHE = 80, 80      # Messbild: klein und grau genügt
SCHWELLE = 0.6              # Anteil der Bewegung, die ein Abschnitt (vom 75. Perzentil) mindestens braucht
MINDESTLAENGE = 6           # Messwerte = 3 s
SPITZE = 1.3                # Schnitte und Überblendungen an den Rändern: Messwert über 1,3 × Median des Abschnitts


def bewegung(quelle) -> list[float]:
    """Mittlere Änderung von Bild zu Bild (0 bis 255) je halber Sekunde."""
    prozess = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", str(quelle), "-an", "-vf", f"fps={FPS},scale={BREITE}:{HOEHE},format=gray",
         "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    groesse = BREITE * HOEHE
    vorher, summe, n, werte = None, 0.0, 0, []
    while True:
        roh = prozess.stdout.read(groesse)
        if len(roh) < groesse:
            break
        bild = np.frombuffer(roh, np.uint8).astype(np.float32)
        if vorher is not None:
            summe += float(np.abs(bild - vorher).mean())
            n += 1
            if n == FENSTER:
                werte.append(summe / n)
                summe, n = 0.0, 0
        vorher = bild
    prozess.stdout.close()
    prozess.wait()
    return werte


def abschnitt(werte: list[float], max_sek: float) -> tuple[float, float] | None:
    """(Start, Dauer) in Sekunden des längsten bewegten Abschnitts, ohne Schnitt- und Überblendungsspitzen an den
    Rändern; None, wenn es keinen gibt (Video ohne Bewegung oder nur kurze Bewegung)."""
    if len(werte) < MINDESTLAENGE:
        return None
    w = np.asarray(werte, np.float32)
    bezug = float(np.percentile(w, 75))
    if bezug < 3.0:
        return None
    aktiv = w >= SCHWELLE * bezug
    for i in range(1, len(aktiv) - 1):               # eine kurze Lücke (eine halbe Sekunde) hält den Abschnitt zusammen
        if not aktiv[i] and aktiv[i - 1] and aktiv[i + 1]:
            aktiv[i] = True
    beste, i = None, 0
    while i < len(aktiv):
        if aktiv[i]:
            j = i
            while j + 1 < len(aktiv) and aktiv[j + 1]:
                j += 1
            if beste is None or j - i > beste[1] - beste[0]:
                beste = (i, j)
            i = j + 1
        else:
            i += 1
    if beste is None:
        return None
    a, b = beste
    median = float(np.median(w[a:b + 1]))
    while b - a + 1 > MINDESTLAENGE and w[b] > SPITZE * median:
        b -= 1
    while b - a + 1 > MINDESTLAENGE and w[a] > SPITZE * median:
        a += 1
    if b - a + 1 < MINDESTLAENGE:
        return None
    start = 0.0 if a == 0 else a * FENSTER / FPS + 0.2          # knapp hinter dem Schnitt
    if b == len(w) - 1:                                          # reicht bis zum Ende des Videos
        return start, float(max_sek)
    return start, min((b + 1) * FENSTER / FPS - 0.1 - start, float(max_sek))


def aktionsabschnitt(quelle, max_sek: float) -> tuple[float, float] | None:
    return abschnitt(bewegung(quelle), max_sek)
