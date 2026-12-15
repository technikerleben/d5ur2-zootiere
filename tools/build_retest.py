#!/usr/bin/env python3
"""Baut apps/re-test/index.html aus inhalt/retest.json, inhalt/retest_pins.json
und tools/retest_template.html (eine Datei, offline, Andika eingebettet).

Aufruf: python3 tools/build_retest.py
"""
import base64, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
content = json.loads((ROOT / "inhalt/retest.json").read_text(encoding="utf-8"))
pins = json.loads((ROOT / "inhalt/retest_pins.json").read_text(encoding="utf-8"))
tpl = (ROOT / "tools/retest_template.html").read_text(encoding="utf-8")

# Prüfungen: Prüfungstiere nicht in Übungen, Antworten eindeutig, Bereiche vollständig
verboten = ["Waschbär", "Biber", "Nashorn", "Zebra"]
fehler = []
for kid, b in content["bereiche"].items():
    for art in ("uebung", "retest"):
        for q in b[art]:
            if len(set(q["antworten"])) != len(q["antworten"]):
                fehler.append(f"{kid} {art}: doppelte Antwort in „{q['frage']}“")
            if art == "uebung":
                text = q["frage"] + " ".join(q["antworten"]) + q.get("warum", "")
                for w in verboten:
                    if w in text:
                        fehler.append(f"{kid} Übung nennt {w}: „{q['frage']}“")
for pin, k in pins["kinder"].items():
    if len(pin) != 3 or not pin.isdigit():
        fehler.append(f"PIN {pin} ist nicht dreistellig")
    for a in k["bereiche"]:
        if a not in content["bereiche"]:
            fehler.append(f"PIN {pin}: unbekannter Bereich {a}")
if fehler:
    sys.exit("Fehler:\n" + "\n".join(fehler))

fonts = ""
for weight, f in ((400, "andika-latin-400-normal.woff2"), (700, "andika-latin-700-normal.woff2")):
    data = base64.b64encode((ROOT / "assets/fonts" / f).read_bytes()).decode()
    fonts += ("@font-face{font-family:'Andika';font-weight:%d;font-style:normal;font-display:swap;"
              "src:url(data:font/woff2;base64,%s) format('woff2')}\n") % (weight, data)

out = (tpl.replace("/*FONTS*/", fonts)
          .replace("/*CONTENT*/", json.dumps(content, ensure_ascii=False))
          .replace("/*PINS*/", json.dumps({k: pins[k] for k in ("start", "lehrkraft", "kinder")}, ensure_ascii=False)))
dest = ROOT / "apps/re-test/index.html"
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_text(out, encoding="utf-8")
print(f"geschrieben: {dest.relative_to(ROOT)} ({len(out)//1024} KB)")
