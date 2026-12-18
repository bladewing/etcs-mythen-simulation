# Mythen um ETCS: Fahrdynamik-Simulationen

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25385128.svg)](https://doi.org/10.5281/zenodo.25385128)

Begleitmaterial zum Fachbeitrag „Mythen um ETCS: Der wahre Kern liegt in der Umsetzung“ von Lukas Iffländer (HTW Dresden) in DEINE BAHN 03/2027. Die Rechnungen gehen auf den Vortrag „Mythen um ETCS“ bei den Schienen-Tagen 2026 in Meiningen zurück.

Das Repository enthält das Modell, alle Annahmen und die Skripte, mit denen die Tabellen 1 und 2 sowie die Abbildungen 2 und 3 des Beitrags entstanden sind.

## Was gerechnet wird

Beide Szenarien vergleichen ETCS Level 2 mit der PZB 90 an Lichtsignalen. Kennzahl ist der Zeitunterschied an einem Messpunkt 8 km hinter dem Hauptsignal, wo beide Züge wieder Streckengeschwindigkeit fahren.

- **Szenario 1, Wiederanfahren nach einem Halt** (`sim.py`): Ein Zug hält vor einem Halt zeigenden Hauptsignal, dann wird der Block frei. Unter PZB 90 bleibt er nach einem Halt im 1000-Hz-Bereich restriktiv auf 45 km/h überwacht und darf sich frühestens 700 m nach dem Gleismagneten befreien, wenn er das Fahrt zeigende Signal sieht. Unter ETCS Level 2 verlängert die Streckenzentrale (RBC) die Fahrterlaubnis, sobald der Block frei ist.
- **Szenario 2, Einfädeln hinter einem verspäteten ICE** (`einfaedeln.py`): Ein Desiro HC wartet am Startsignal einer Abzweigstelle, bis ein ICE mit 160 km/h vorbei ist. Verglichen werden PZB mit 2-km-Blöcken, ETCS Level 2 auf derselben Blockteilung und ETCS Level 2 ohne Signale mit 500-m-Blöcken.

## Modell und Annahmen

- Massenpunktmodell, ebene Strecke, Zeitschritt 0,05 s. Zugkraft begrenzt durch Anfahrbeschleunigung bzw. Anfahrzugkraft und Leistung, Laufwiderstand nach Davis.
- Fahrzeuge (Modellwerte, keine Herstellerangaben): ICE 4 (820 t, 9,9 MW, 160 km/h im Szenario), Desiro HC (4-teilig, 300 t, 4,0 MW, Anfahrbeschleunigung 0,9 m/s², 160 km/h), S-Bahn ET 430 (125 t, 2,35 MW, 120 km/h), Güterzug 1600 t mit BR 187 (100 km/h, Zugart U). Alle Werte stehen in `sim.py` unter `VEHICLES`.
- PZB 90 nach Ril 483.0101: Vorsignal 1.000 m vor dem Hauptsignal, 500-Hz-Magnet 260 m davor; restriktiv 45 km/h, Befreien ab 700 m nach dem 1000-Hz-Magneten nur mit Sicht auf das Fahrt zeigende Signal; ohne Sicht in Zugart M/U mit höchstens 25 km/h über den 500-Hz-Magneten; Taste „Frei“ 2 s.
- ETCS Level 2: **Systemlaufzeit 2 s** von der Freimeldung bis zur verarbeiteten Fahrterlaubnis auf dem Fahrzeug. So viel erwartet der Digitale Knoten Stuttgart ab 2030 mit neuem Funk an den S-Bahnsteigen (Kümmling/Wanstrath, Eisenbahn Ingenieur Kompendium 2024, Abschnitt 2.3). Variante 10 s, wie sie in der Praxis teils beobachtet wird. Reaktion des Triebfahrzeugführers auf die Führerraumanzeige 2 s.
- Szenario 1: Sicht auf das Hauptsignal 200 m (Variante 400 m), Reaktion auf den Signalwechsel 4 s (Variante 2 s).
- Szenario 2: ICE 346 m, PZB-Block 2 km mit 200 m Durchrutschweg, Sicht 300 m; ETCS-Blöcke 2 km bzw. 500 m mit 50 m Durchrutschweg, vereinfachte Bremskurve 0,5 m/s², Weiche 80 m hinter dem Startsignal, Umstellen einschließlich Fahrstraßenbildung 6 s nach Räumung.

## Ausführen

Python 3.10 oder neuer. Die Simulation selbst braucht nur die Standardbibliothek, für die Abbildungen kommen matplotlib und numpy dazu.

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python3 tabellen.py        # schreibt ergebnisse/tabellen.md
python3 plot.py            # schreibt abbildungen/abb2_*.pdf|png und abb3_*.pdf|png
python3 sim.py --sight 200 --tr-sig 4   # Matrix Szenario 1 mit 4 s / 10 s Systemlaufzeit wie im Vortrag
python3 einfaedeln.py      # Szenario 2 mit 4 s / 10 s Systemlaufzeit wie im Vortrag
```

`sim.py` und `einfaedeln.py` sind unverändert die Fassung aus dem Vortrag; ihre Standardwerte (4 s Systemlaufzeit) gehören dazu. Die Werte des Beitrags mit 2 s erzeugen `tabellen.py` und `plot.py`.

## Ergebnisse

Zeitgewinn von ETCS Level 2 gegenüber PZB 90 am Messpunkt 8 km hinter dem Hauptsignal bei 2 s / 10 s Systemlaufzeit; negativ: PZB früher.

**Tabelle 1:** Wiederanfahren nach einem Halt, Sicht 200 m, Reaktionszeit 4 s

| Fahrzeug | Halt 50 m vor dem Signal | Halt 400 m vor dem Signal | Halt 800 m vor dem Signal |
|---|---|---|---|
| Desiro HC | +1,5 / −6,5 s | +7,8 / −0,2 s | +30,9 / +22,9 s |
| Güterzug 1600 t | 0,0 / −8,0 s | 0,0 / −8,0 s | +29,0 / +21,0 s |

**Tabelle 2:** Einfädeln hinter einem ICE (160 km/h), Abfahrt nach Durchfahrt der ICE-Spitze und Zeitgewinn am Messpunkt

| Variante | Abfahrt nach | Zeitgewinn am Messpunkt |
|---|---|---|
| PZB 90, Blöcke 2 km | 60 s | – |
| ETCS Level 2, Blöcke 2 km | 56 / 64 s | 34 / 26 s |
| ETCS Level 2 ohne Signale, Blöcke 0,5 km | 22 / 30 s | 68 / 60 s |

Alle Varianten (vier Fahrzeuge, zwei Sichtweiten, zwei Reaktionszeiten, 2 s / 4 s / 10 s Systemlaufzeit) stehen in [`ergebnisse/tabellen.md`](ergebnisse/tabellen.md).

## Grenzen

Das Modell betrachtet einen einzelnen Zug auf ebener Strecke mit deterministischem Fahrverhalten. Neigungen, die vollständige ETCS-Bremskurvenberechnung, Streuung der Systemlaufzeiten und netzweite Effekte wie Pufferzeiten und Folgeverspätungen sind nicht abgebildet. Die Ergebnisse zeigen Größenordnungen und Wirkzusammenhänge, keine Fahrplanwerte für eine bestimmte Strecke.

## Zitieren

Bitte den Fachbeitrag und dieses Repository zitieren. Die Metadaten stehen in `CITATION.cff`.

- Version 1.0.0 (Stand des Beitrags): https://doi.org/10.5281/zenodo.25385129
- Alle Versionen: https://doi.org/10.5281/zenodo.25385128

## Lizenz

MIT, siehe `LICENSE`.
