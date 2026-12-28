# Deutsch 5 · Reihe 2 · Zootiere

Material für das Kollegium plus Lern-App und Kiosk, statische Seite auf Vercel. Verbindliche Produktionsregeln:

@skill.md

Gesamtüberblick bei Bedarf in `WISSENSBASIS.md` (erzeugt, lang). Bei Widersprüchen gilt `planung/SRL_Standard.md` vor älteren PDFs und Texten.

## Quelle und Erzeugtes

`ausgabe/`, `lernapp/`, `WISSENSBASIS.*`, `anleitung.html`, `leitfaden.html` und die meisten Apps werden gebaut. Nie dort ändern, sondern in `inhalt/*.json`, `planung/` oder `tools/`.

| Was | Befehl |
|---|---|
| Etappe N (1–3) | `python3 tools/build_material.py N` |
| Interviews | `python3 tools/build_interviews.py` |
| Training, danach Kiosk | `python3 tools/build_training.py`, dann `python3 tools/build_kiosk.py` |
| Lern-App | `python3 tools/build_lernapp.py` |
| Druckpakete | `python3 tools/build_pakete.py` |
| Re-Test | `python3 tools/build_retest.py` |
| Wissensbasis, zum Schluss | `python3 tools/build_wissensbasis.py` |

Voraussetzungen: Python 3, `playwright` mit Chromium, `pymupdf`.

`index.html` ist nur noch die Verweisseite auf die TaskCards-Pinnwand und wird von Hand gepflegt; `tools/build_srl_cockpit.py` ist stillgelegt, auch wenn das README es noch nennt.

**Nicht verwenden:** `tools/generate_*.py` und `materialien/etappe*/` sind die ältere Fassung vor Oktober 2026. Neues Material kommt aus `build_*`.

## Prüfen

Prüfausgabe des Generators lesen, geänderte Seiten als Bild ansehen, Apps im Browser durchspielen (Lern-App bei 390 × 844).

## Vorsicht

- **Öffentliches Repo:** keine Namen, Noten, Förder- oder Diagnoseangaben zu einzelnen Kindern, auch nicht hinter PINs
- Lern-App: keine Kiosk-Lösungen, keine Inhalte aus Probearbeit, Klassenarbeit oder Gelingensnachweisen
- Auswertungs-App: Export lesbar halten, `d5-jahresplanung/apps/statistik` liest ihn
- Keine Vercel-Einstellungen ändern
