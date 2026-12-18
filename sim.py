#!/usr/bin/env python3
"""Wiederanfahren nach außerplanmäßigem Halt: ETCS Level 2 gegen PZB 90.

Vereinfachtes Fahrdynamikmodell (Massenpunkt, ebene Strecke):
  a(v) = min(a0, P/(m_eff*v)) - Laufwiderstand(v)/m_eff, gedeckelt auf v_line.

Geometrie (Positionen = Zugspitze in m, Hauptsignal bei x = 0):
  Vorsignal / 1000-Hz-Magnet bei x = -D_VS, 500-Hz-Magnet bei x = -250.
  Der Zug ist bei x_stop < 0 zum Stehen gekommen, weil das Hauptsignal Halt zeigte.
  Zur Zeit t = 0 wird der Fahrweg frei (Signal auf Fahrt bzw. RBC kann die MA verlängern).

ETCS L2 (ohne Signale): MA-Verlängerung erreicht das Fahrzeug nach T_SYS;
  nach Reaktionszeit T_REACT beschleunigt der Zug ohne weitere Beschränkung.

PZB 90: Siehe pzb_limit(); Parameter in PZB weiter unten.
  - Tf sieht das Hauptsignal erst ab Sichtweite SIGHT; bis dahin muss er vor dem
    Signal anhalten können (Bremsverzögerung B_DRIVER).
  - Restriktive 1000-Hz-Überwachung (Halt im 1000-Hz-Bereich): 45 km/h, endet
    nach Ablauf des 1000-Hz-Überwachungswegs (1250 m ab Magnet), sofern kein 500-Hz-Fall.
    Die Taste „Frei“ ist erst nach 700 m ab Magnet zulässig und nur, wenn der Tf
    das Fahrt zeigende Hauptsignal sieht.
  - Restriktive 500-Hz-Überwachung (Halt nach dem aktiven 500-Hz-Magneten):
    25 km/h bis 250 m nach dem Magneten.
  - In restriktiver Überwachung ohne Sicht auf das Hauptsignal überfährt der Tf den
    500-Hz-Magneten in Zugart M/U mit höchstens 25 km/h (kurze restriktive
    500-Hz-Überwachung). In Zugart O fällt die Grenze erst ab dem Magneten von 45
    auf 25 km/h (153 m), dort ist keine Vorab-Bremsung nötig.
Kennzahl: Zeitverlust PZB − L2 an einem Messpunkt X_REF weit hinter dem Signal,
an dem beide Züge längst wieder Streckengeschwindigkeit fahren.
"""
import json
import math
import sys

KMH = 1 / 3.6

VEHICLES = {
    # m [t], m_rot-Zuschlag, P [kW] am Rad, a0 [m/s²] Anfahrbeschleunigung,
    # v_line [km/h] Streckengeschwindigkeit im Szenario, L [m] Zuglänge,
    # Davis: R = A + B*v + C*v² [kN], v in km/h
    "ICE 4 (BR 412, 12-tlg.)": dict(m=820, rot=1.06, P=9900, a0=0.45, v_line=160, L=346,
                                    A=9.0, B=0.06, C=0.0060, b=0.5, zugart="O"),
    "Desiro HC (RE)": dict(m=300, rot=1.08, P=4000, a0=0.90, v_line=160, L=105,
                           A=3.5, B=0.03, C=0.0030, b=0.6, zugart="O"),
    "S-Bahn ET 430": dict(m=125, rot=1.10, P=2350, a0=1.00, v_line=120, L=68,
                          A=1.6, B=0.015, C=0.0020, b=0.6, zugart="O"),
    "Güterzug 1600 t (BR 187)": dict(m=1690, rot=1.06, P=5600, a0=None, F0=300,
                                     v_line=100, L=600, A=25.0, B=0.10, C=0.0120,
                                     b=0.25, zugart="U"),
}

PZB = dict(
    D_VS=1000.0,          # Vorsignalabstand [m]
    L_1000_FREI=700.0,    # ab hier Befreiung zulässig [m nach 1000-Hz-Magnet]
    L_1000_END=1250.0,    # Ende 1000-Hz-Überwachung [m nach Magnet]
    V_R1000=45.0,         # restriktiv 1000 Hz [km/h]
    D_500=260.0,          # 500-Hz-Magnet vor Hauptsignal [m] (seit 2018)
    L_500=250.0,          # 500-Hz-Überwachungsweg [m]
    V_R500=25.0,          # restriktiv 500 Hz [km/h]
)
SIGHT = 400.0     # Sichtweite auf das Hauptsignal [m]
B_DRIVER = 0.5    # Bremsverzögerung, mit der der Tf vor dem Signal anhalten will [m/s²]
T_REACT = 2.0     # Reaktionszeit Tf auf DMI-Anzeige mit Ton (ETCS) [s]
T_REACT_SIG = 2.0 # Reaktionszeit Tf auf Signalwechsel am Lichtsignal (PZB) [s]
T_FREI = 2.0      # Zeit für Taste „Frei“ [s]
X_REF = 8000.0    # Messpunkt hinter dem Hauptsignal [m]
DT = 0.05


def accel(veh, v):
    m_eff = veh["m"] * veh["rot"] * 1000.0
    vk = v / KMH
    if veh.get("a0") is not None:
        a_trac = veh["a0"]
        F_trac = a_trac * m_eff
    else:
        F_trac = veh["F0"] * 1000.0
    if v > 0.1:
        F_trac = min(F_trac, veh["P"] * 1000.0 / v)
    R = (veh["A"] + veh["B"] * vk + veh["C"] * vk * vk) * 1000.0
    return (F_trac - R) / m_eff


def run(veh, x_stop, mode, t_sys=4.0, record=False, sight=None, tr_sig=None):
    tr_sig = T_REACT_SIG if tr_sig is None else tr_sig
    sight = SIGHT if sight is None else sight
    """mode: 'L2' oder 'PZB'. Liefert Ankunftszeit am X_REF und optional Spur."""
    v_line = veh["v_line"] * KMH
    x, v, t = x_stop, 0.0, 0.0
    trace = []
    p = PZB
    x_1000 = -p["D_VS"]
    x_500 = -p["D_500"]
    in_1000 = x_stop - x_1000 < p["L_1000_END"]
    restr_1000 = x_stop >= x_1000 and in_1000
    restr_500 = x_stop >= x_500 and x_stop < x_500 + p["L_500"]
    freed_at = None   # Zeitpunkt, ab dem Taste „Frei“ gedrückt ist
    seen_at = None    # Zeitpunkt, ab dem Tf das grüne Signal sieht
    start = (T_REACT + t_sys) if mode == "L2" else tr_sig
    t_ref = None
    while t < 900:
        limit = v_line
        if mode == "PZB":
            if seen_at is None and (-x) <= sight:
                seen_at = t
            if seen_at is None:
                # Tf muss vor dem (noch nicht gesehenen) Signal anhalten können
                d = max(-x - 5.0, 0.0)
                limit = min(limit, math.sqrt(2 * veh["b"] * d))
            if restr_1000 and seen_at is None and x < x_500 and veh["zugart"] in ("M", "U"):
                # Restriktiv, Signal noch nicht in Sicht: Der Tf weiß nicht, ob der
                # 500-Hz-Magnet aktiv ist. Kurze restriktive 500-Hz-Überwachung
                # (Ril 483.0101 Abschn. 8 (4)): Zugart M/U sofort 25 km/h, Zugart O
                # 45 → 25 km/h fallend über 153 m, also für O keine Vorab-Bremsung.
                v25 = p["V_R500"] * KMH
                limit = min(limit, math.sqrt(v25 * v25 + 2 * veh["b"] * (x_500 - x)))
            if restr_1000:
                dist = x - x_1000
                if dist >= p["L_1000_END"]:
                    restr_1000 = False
                elif dist >= p["L_1000_FREI"] and seen_at is not None:
                    if freed_at is None:
                        freed_at = max(t, seen_at) + T_FREI
                    if t >= freed_at:
                        restr_1000 = False
                if restr_1000:
                    limit = min(limit, p["V_R1000"] * KMH)
            if restr_500:
                if x - x_500 >= p["L_500"]:
                    restr_500 = False
                else:
                    limit = min(limit, p["V_R500"] * KMH)
        if t >= start:
            if v > limit + 0.3:
                v = max(0.0, v - veh["b"] * DT)
            else:
                v = max(0.0, min(v + accel(veh, v) * DT, limit))
        x += v * DT
        t += DT
        if record and (len(trace) == 0 or t - trace[-1][0] >= 0.2):
            trace.append((round(t, 2), round(x, 1), round(v / KMH, 2), round(limit / KMH, 1)))
        if t_ref is None and x >= X_REF:
            t_ref = t
            if not record:
                break
            if x > X_REF + 200:
                break
    return t_ref, trace


def matrix(stops=(-50, -400, -800), t_sys=(4.0, 10.0), sight=None, tr_sig=None):
    rows = []
    for name, veh in VEHICLES.items():
        for xs in stops:
            tp, _ = run(veh, xs, "PZB", sight=sight, tr_sig=tr_sig)
            for ts in t_sys:
                tl, _ = run(veh, xs, "L2", t_sys=ts)
                rows.append(dict(fahrzeug=name, halt_vor_signal=-xs, t_sys=ts,
                                 t_pzb=round(tp, 1), t_l2=round(tl, 1),
                                 delta=round(tp - tl, 1)))
    return rows


if __name__ == "__main__":
    sight = float(sys.argv[sys.argv.index("--sight") + 1]) if "--sight" in sys.argv else None
    tr = float(sys.argv[sys.argv.index("--tr-sig") + 1]) if "--tr-sig" in sys.argv else None
    rows = matrix(sight=sight, tr_sig=tr)
    if "--json" in sys.argv:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    else:
        cur = None
        for r in rows:
            if r["fahrzeug"] != cur:
                cur = r["fahrzeug"]
                print(f"\n{cur}")
            print(f"  Halt {r['halt_vor_signal']:>4} m vor Hs, Tsys {r['t_sys']:>4.0f} s: "
                  f"PZB {r['t_pzb']:6.1f} s  L2 {r['t_l2']:6.1f} s  Δ {r['delta']:+6.1f} s")
