#!/usr/bin/env python3
"""Szenario 2: Einfädeln hinter einem verspäteten ICE.

Der Desiro HC steht am Halt zeigenden Signal S0 (x = 0) auf dem Abzweig. Die Weiche W liegt
bei x = X_W. Ein verspäteter ICE (160 km/h, 346 m) fährt auf der Hauptstrecke durch; t = 0,
wenn seine Spitze die Weiche erreicht. Danach muss der Desiro hinter ihm in Richtung x > 0.

Gemeinsam für alle Varianten: Die Weiche kann erst umgestellt werden, wenn der ICE sie
geräumt hat (Zugschluss bei X_W + Freimeldung), Umstellzeit T_WEICHE.

PZB (H/V- bzw. Ks-Signale, Blocklänge B_PZB): S0 geht auf Fahrt, wenn der ICE den Block bis S1
(x = B_PZB) samt Durchrutschweg D_PZB geräumt hat. S0 zeigt „Halt erwarten“ (ICE noch im
nächsten Block): 1000-Hz-Beeinflussung bei der Abfahrt; Zugart O: Überwachung 85 km/h bis
1250 m (Prüfkurve 165→85 in 23 s spielt bei der Anfahrt keine Rolle). Bis der Tf S1 sieht
(Sicht SIGHT), muss er vor S1 halten können. Sieht er S1 auf Fahrt, befreit er sich (ab 700 m).

ETCS L2 (Blocklänge B_ETCS): Die Fahrterlaubnis reicht bis zur letzten Blockgrenze k·B, die
der ICE-Zugschluss samt D_ETCS geräumt hat, und erreicht das Fahrzeug nach T_SYS. Der Zug
fährt nach der Bremskurve auf das jeweilige Ende der Fahrterlaubnis (Verzögerung B_ETCS_BRAKE).
"""
import math
import sys

import sim

KMH = 1 / 3.6
V_ICE = 160 * KMH
L_ICE = 346.0
X_W = 80.0          # Weiche hinter S0
T_WEICHE = 6.0      # Weichenumstellung inkl. Fahrstraßenbildung [s]
B_PZB = 2000.0
D_PZB = 200.0
D_ETCS = 50.0
B_ETCS_BRAKE = 0.5  # vereinfachte ETCS-Bremskurve (Permitted) [m/s²]
SIGHT = 300.0
T_REACT_SIG = 4.0
T_REACT_DMI = 2.0
T_FREI = 2.0
X_REF = 8000.0
DT = 0.05


def ice_rear(t):
    return X_W + V_ICE * t - L_ICE


def t_rear_at(x):
    return (x - X_W + L_ICE) / V_ICE


def run(mode, b_etcs=500.0, t_sys=4.0, record=False):
    veh = sim.VEHICLES["Desiro HC (RE)"]
    v_line = veh["v_line"] * KMH
    t_weiche = t_rear_at(X_W + 20) + T_WEICHE
    x, v, t = 0.0, 0.0, 0.0
    trace, t_ref = [], None
    if mode == "PZB":
        t_go = max(t_weiche, t_rear_at(B_PZB + D_PZB)) + T_REACT_SIG
        seen = None
        freed = False
    else:
        t_go = None
    while t < 600:
        limit = v_line
        if mode == "PZB":
            go = t >= t_go
            # S1 klärt, wenn der ICE den Block bis S2 + D geräumt hat
            s1_frei_ab = t_rear_at(2 * B_PZB + D_PZB)
            if seen is None and B_PZB - x <= SIGHT and t >= s1_frei_ab:
                seen = t
            if not freed:
                if seen is not None and x >= 700 and t >= seen + T_FREI:
                    freed = True
                else:
                    # PZB überwacht 85 km/h bis 1250 m; der Tf hält bei „Halt erwarten“
                    # diese Geschwindigkeit, bis er S1 auf Fahrt sieht.
                    limit = min(limit, 85 * KMH)
                    if seen is None:
                        d = max(B_PZB - x - 5, 0)
                        limit = min(limit, math.sqrt(2 * veh["b"] * d))
        else:
            # Ende der Fahrterlaubnis zum Zeitpunkt t (Nachricht ist T_SYS alt)
            rear = ice_rear(t - t_sys)
            if t - t_sys < t_weiche:  # Weiche noch nicht umgestellt
                eoa = 0.0
            else:
                k = math.floor((rear - D_ETCS) / b_etcs)
                eoa = max(0.0, k * b_etcs)
            d = max(eoa - x - 5, 0)
            limit = min(limit, math.sqrt(2 * B_ETCS_BRAKE * d))
            if t_go is None and eoa > x + 50:
                t_go = t + T_REACT_DMI
            go = t_go is not None and t >= t_go
        if go:
            if v > limit + 0.3:
                v = max(0.0, v - veh["b"] * DT)
            else:
                v = max(0.0, min(v + sim.accel(veh, v) * DT, limit))
        x += v * DT
        t += DT
        if record and (not trace or t - trace[-1][0] >= 0.2):
            trace.append((round(t, 2), round(x, 1), round(v / KMH, 2), round(limit / KMH, 1)))
        if t_ref is None and x >= X_REF:
            t_ref = t
            if not record:
                break
        if record and x > 4500:
            break
    return t_ref, t_go, trace


if __name__ == "__main__":
    for ts in (4.0, 10.0):
        tp, gp, _ = run("PZB")
        t5, g5, _ = run("L2", 500.0, ts)
        t2, g2, _ = run("L2", 2000.0, ts)
        print(f"Tsys {ts:>4.0f} s | Abfahrt PZB {gp:5.1f} s, L2oS 500 m {g5:5.1f} s, L2 2 km {g2:5.1f} s | "
              f"8 km: PZB {tp:6.1f}, L2oS {t5:6.1f} (Δ {tp - t5:+.1f}), L2 2 km {t2:6.1f} (Δ {tp - t2:+.1f})")
