#!/usr/bin/env python3
"""Erzeugt die Tabellen des Beitrags und eine vollständige Ergebnismatrix.

Aufruf: python3 tabellen.py  (schreibt ergebnisse/tabellen.md und gibt sie aus)
Zeitgewinn = Ankunft PZB 90 minus Ankunft ETCS L2 am Messpunkt 8 km hinter dem Hauptsignal;
negativ: PZB früher.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sim  # noqa: E402
import einfaedeln as E  # noqa: E402

TSYS = (2.0, 10.0)  # 2 s: im DKS ab 2030 erwartet; 10 s: teils beobachtet
STOPS = (-50, -400, -800)


def de(v, sign=True):
    s = f"{v:+.1f}" if sign else f"{v:.1f}"
    s = s.replace("-", "\u2212").replace(".", ",")
    return "0,0" if s in ("+0,0", "\u22120,0") else s


def s1(names, sight, tr, tsys=TSYS):
    head = "| Fahrzeug | " + " | ".join(f"Halt {-x} m vor dem Signal" for x in STOPS) + " |"
    lines = [head, "|" + "---|" * (len(STOPS) + 1)]
    for name in names:
        veh = sim.VEHICLES[name]
        cells = []
        for xs in STOPS:
            tp, _ = sim.run(veh, xs, "PZB", sight=sight, tr_sig=tr)
            vals = [tp - sim.run(veh, xs, "L2", t_sys=ts)[0] for ts in tsys]
            cells.append(" / ".join(de(round(v, 1)) for v in vals) + " s")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def s2(tsys=TSYS):
    tp, gp, _ = E.run("PZB")
    rows = ["| Variante | Abfahrt nach | Zeitgewinn am Messpunkt |", "|---|---|---|",
            f"| PZB 90, Blöcke 2 km | {round(round(gp, 1)):d} s | – |"]
    for label, b in (("ETCS Level 2, Blöcke 2 km", 2000.0), ("ETCS Level 2 ohne Signale, Blöcke 0,5 km", 500.0)):
        res = [E.run("L2", b, ts) for ts in tsys]
        go = " / ".join(f"{round(round(g, 1)):d}" for _, g, _ in res)
        gain = " / ".join(f"{round(round(tp - t, 1)):d}" for t, _, _ in res)
        rows.append(f"| {label} | {go} s | {gain} s |")
    return "\n".join(rows)


def main():
    art = ["Desiro HC (RE)", "Güterzug 1600 t (BR 187)"]
    out = ["# Ergebnisse", "",
           "Zeitgewinn von ETCS Level 2 gegenüber PZB 90 am Messpunkt 8 km hinter dem Hauptsignal, jeweils bei 2 s / 10 s Systemlaufzeit; negativ: PZB früher.", "",
           "## Tabelle 1: Wiederanfahren nach einem Halt (Sicht 200 m, Reaktionszeit am Lichtsignal 4 s)", "", s1(art, 200.0, 4.0), "",
           "## Variante zu Tabelle 1: Sicht 400 m, Reaktionszeit am Lichtsignal 2 s", "", s1(art, 400.0, 2.0), "",
           "## Tabelle 2: Einfädeln hinter einem verspäteten ICE (160 km/h)", "",
           "Abfahrt des Desiro HC nach Durchfahrt der ICE-Spitze an der Weiche und Zeitgewinn gegenüber PZB, Systemlaufzeit 2 s / 10 s.", "", s2(), "",
           "## Vollständige Matrix Szenario 1 (alle Fahrzeuge, Systemlaufzeit 2 s / 4 s / 10 s)", ""]
    for sight, tr in ((400.0, 2.0), (400.0, 4.0), (200.0, 2.0), (200.0, 4.0)):
        out += [f"### Sicht {sight:.0f} m, Reaktionszeit am Lichtsignal {tr:.0f} s", "",
                s1(list(sim.VEHICLES), sight, tr, tsys=(2.0, 4.0, 10.0)), ""]
    text = "\n".join(out)
    os.makedirs(os.path.join(HERE, "ergebnisse"), exist_ok=True)
    with open(os.path.join(HERE, "ergebnisse", "tabellen.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
