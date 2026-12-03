"""Merkmal-Werkstatt (Laptop-Lernspiel mit three.js) erzeugen und prüfen.

Quelle:  inhalt/merkmal_werkstatt.json  (Tiere, Körperteile, Angaben, Sätze)
         inhalt/interviews.json          (Interviewtexte)
         ausgabe/interviews/zeilen.json, ausgabe/training/zeilen_training.json (Zeilenangaben)
Ziel:    apps/merkmal-werkstatt/index.html  (eine Datei, offline: Schrift und three.js eingebettet)

Aufruf:  python tools/build_merkmal_werkstatt.py            (erzeugen und im Browser prüfen)
         python tools/build_merkmal_werkstatt.py --ohne-test
"""
import base64
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VORLAGE = ROOT / "tools" / "vorlagen" / "merkmal_werkstatt.html"
OUT = ROOT / "apps" / "merkmal-werkstatt" / "index.html"
THREE = ROOT / "assets" / "vendor" / "three-0.158.0.min.js"
MARK = re.compile(r"\[\[([^|\]]+)\|([^\]]+)\]\]")
VERBOTEN = {"waschbaer", "biber", "breitmaulnashorn"}  # Prüfungstiere


def j(pfad: Path):
    return json.loads(pfad.read_text(encoding="utf-8"))


def font_css() -> str:
    out = []
    for weight in (400, 700):
        f = ROOT / "assets" / "fonts" / f"andika-latin-{weight}-normal.woff2"
        out.append("@font-face{font-family:'Andika';font-weight:%d;font-style:normal;font-display:block;"
                   "src:url(data:font/woff2;base64,%s) format('woff2');}"
                   % (weight, base64.b64encode(f.read_bytes()).decode("ascii")))
    return "\n".join(out)


def zeilen_fuer(tier_id: str) -> dict:
    """Segmentnummer (1-basiert) -> 'Z. x–y'."""
    # Trainingstiere: Zeilen wie auf dem Trainingsblatt Ü1/Ü2, sonst wie im Interview-Satz
    z2 = j(ROOT / "ausgabe" / "training" / "zeilen_training.json")
    if tier_id in z2:
        return dict(z2[tier_id])
    z1 = j(ROOT / "ausgabe" / "interviews" / "zeilen.json")
    if tier_id in z1:
        return {str(i + 1): e[1] for i, e in enumerate(z1[tier_id])}
    raise SystemExit(f"Keine Zeilenangaben für {tier_id}")


def interview(tier_id: str, ivs: dict) -> dict:
    t = next(x for x in ivs["tiere"] if x["id"] == tier_id)
    paare, n, segtext = [], 0, {}
    for frage, antwort in t["paare"]:
        teile, pos = [], 0
        for m in MARK.finditer(antwort):
            if m.start() > pos:
                teile.append({"text": antwort[pos:m.start()]})
            n += 1
            teile.append({"text": m.group(1), "seg": n, "k": m.group(2)})
            segtext[n] = (m.group(1), m.group(2))
            pos = m.end()
        if pos < len(antwort):
            teile.append({"text": antwort[pos:]})
        paare.append({"frage": frage, "teile": teile})
    return {
        "titel": t["titel"].strip("„“\""), "einleitung": t.get("einleitung", ""),
        "fiktiv": ivs.get("hinweis_fiktiv", "Das Interview ist ausgedacht. Die Angaben über das Tier stimmen."),
        "paare": paare, "woerter": t.get("woerter", []), "zeilen": zeilen_fuer(tier_id), "_seg": segtext,
    }


def pruefe_inhalt(d: dict) -> list:
    fehler = []
    for t in d["tiere"]:
        if t["interview"] in VERBOTEN or t["id"] in VERBOTEN:
            fehler.append(f"{t['id']}: Prüfungstier darf nicht ins Spiel")
        segs = t["iv"]["_seg"]
        merkmale = [x for x in t["teile"] if not x.get("leer")]
        if len(merkmale) < d["ziel"]:
            fehler.append(f"{t['id']}: weniger als {d['ziel']} Merkmale")
        for x in t["teile"]:
            oks = [a for a in x["angaben"] if a.get("ok")]
            if x.get("leer") and oks:
                fehler.append(f"{t['id']}/{x['id']}: leeres Teil mit richtiger Angabe")
            if not x.get("leer"):
                if len(oks) != 1:
                    fehler.append(f"{t['id']}/{x['id']}: genau eine richtige Angabe nötig")
                for s in x.get("seg", []):
                    if str(s) not in t["iv"]["zeilen"]:
                        fehler.append(f"{t['id']}/{x['id']}: keine Zeile für Stelle {s}")
                    elif segs[s][1] != "A":
                        fehler.append(f"{t['id']}/{x['id']}: Stelle {s} ist keine Aussehen-Angabe ({segs[s][1]}: {segs[s][0]})")
                if not x.get("satz") or not x["satz"].endswith("."):
                    fehler.append(f"{t['id']}/{x['id']}: Satz fehlt oder ohne Punkt")
    return fehler


def erzeugen() -> Path:
    d = j(ROOT / "inhalt" / "merkmal_werkstatt.json")
    ivs = j(ROOT / "inhalt" / "interviews.json")
    for t in d["tiere"]:
        t["iv"] = interview(t["interview"], ivs)
        for x in t["teile"]:
            if x.get("seg"):
                x["zeilen"] = ", ".join(t["iv"]["zeilen"][str(s)] for s in x["seg"])
    fehler = pruefe_inhalt(d)
    if fehler:
        raise SystemExit("Inhaltsprüfung fehlgeschlagen:\n- " + "\n- ".join(fehler))
    for t in d["tiere"]:
        del t["iv"]["_seg"]
    d.pop("_hinweis", None)
    html = VORLAGE.read_text(encoding="utf-8")
    html = html.replace("__FONTS__", font_css())
    html = html.replace("__THREE__", THREE.read_text(encoding="utf-8").replace("</script", "<\\/script"))
    html = html.replace("__DATA__", json.dumps(d, ensure_ascii=False).replace("</", "<\\/"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"geschrieben: {OUT.relative_to(ROOT)} ({OUT.stat().st_size // 1024} KB)")
    return OUT


def browsertest(pfad: Path):
    """Jedes Tier einmal komplett durchspielen; Fehler in der Konsole brechen ab."""
    from playwright.sync_api import sync_playwright
    d = j(ROOT / "inhalt" / "merkmal_werkstatt.json")
    shots = ROOT / "ausgabe" / "merkmal_werkstatt"
    shots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
                              executable_path=_chrome())
        pg = b.new_page(viewport={"width": 1366, "height": 768})
        fehler = []
        pg.on("console", lambda m: m.type == "error" and fehler.append(m.text))
        pg.on("pageerror", lambda e: fehler.append(str(e)))
        pg.on("request", lambda r: not r.url.startswith(("file:", "data:", "blob:")) and fehler.append("Netzladung: " + r.url))
        pg.goto(pfad.as_uri())
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(shots / "start.png"))
        for t in d["tiere"]:
            pg.evaluate("zeigeStart()")
            pg.click(f"#tierwahl button[data-id='{t['id']}']")
            pg.wait_for_timeout(700)
            pg.screenshot(path=str(shots / f"{t['id']}_modell.png"))
            for x in t["teile"]:
                pg.evaluate(f"waehleTeil('{x['id']}')")
                pg.wait_for_timeout(100)
                if x["id"] == t["teile"][0]["id"]:
                    pg.screenshot(path=str(shots / f"{t['id']}_schritt1.png"))
                # Schritt 1: Name
                pg.click(f"#opts button:text-is('{x['name'][0].upper() + x['name'][1:]}')")
                pg.wait_for_timeout(800)
                # Schritt 2: Angabe – erst eine falsche, dann die richtige
                falsch = next(a["t"] for a in x["angaben"] if not a.get("ok"))
                pg.click(f"#opts button:text-is('{falsch}')")
                if x["id"] == t["teile"][0]["id"]:
                    pg.screenshot(path=str(shots / f"{t['id']}_rueckmeldung.png"))
                richtig = "Dazu steht nichts im Interview." if x.get("leer") else next(a["t"] for a in x["angaben"] if a.get("ok"))
                pg.click(f"#opts button:text-is('{richtig}')")
                pg.wait_for_timeout(800)
                if not x.get("leer"):
                    pg.click(f"#opts button:text-is('{x['satz']}')")
                    pg.wait_for_timeout(800)
                pg.wait_for_timeout(900)
                if pg.is_visible("#modal.zeig"):
                    pg.screenshot(path=str(shots / f"{t['id']}_modal.png"))
                    pg.click("#modal .knopf.leise" if pg.is_visible("#mZu") else "#mWeiter")
                    pg.wait_for_timeout(200)
            n = pg.evaluate("Object.keys(geloest).length")
            assert n == len(t["teile"]), f"{t['id']}: nur {n} von {len(t['teile'])} gelöst"
            pg.evaluate("oeffneInterview(T.teile.find(x=>x.seg).seg)")
            pg.wait_for_timeout(400)
            pg.screenshot(path=str(shots / f"{t['id']}_interview.png"))
        b.close()
    if fehler:
        raise SystemExit("Browsertest fehlgeschlagen:\n- " + "\n- ".join(fehler))
    print(f"Browsertest ok: {len(d['tiere'])} Tiere durchgespielt, Bildschirmfotos in {shots.relative_to(ROOT)}")


def _chrome():
    for c in ("/usr/bin/google-chrome", "/usr/bin/chromium"):
        if Path(c).exists():
            return c
    return None


if __name__ == "__main__":
    pfad = erzeugen()
    if "--ohne-test" not in sys.argv:
        browsertest(pfad)
