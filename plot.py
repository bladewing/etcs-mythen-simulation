# Erzeugt Abb. 2 und 3 des Beitrags. Aufruf: python3 plot.py [Ausgabeordner, Standard: abbildungen]

import sys, json
import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sim, einfaedeln as E
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'abbildungen')
os.makedirs(out, exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,
  'axes.edgecolor':'#666666','axes.labelcolor':'#191919','xtick.color':'#666666','ytick.color':'#666666','axes.grid':True,'grid.color':'#e5e5e5','grid.linewidth':0.6})
BLUE,ORANGE,AQUA,GRAY,INK='#257de0','#f47230','#00b894','#9c9c9c','#191919'
res = {}
TSYS = 2.0  # Systemlaufzeit: im DKS ab 2030 erwartete 2 s (Kümmling/Wanstrath, EIK 2024); Variante 10 s
fmt = lambda v: f'{round(round(v, 1)):d}'  # wie im Text: erst auf 0,1 s, dann auf ganze Sekunden
# Szenario 1
veh = sim.VEHICLES['Desiro HC (RE)']
tp, pzb = sim.run(veh, -800.0, 'PZB', record=True, sight=200.0, tr_sig=4.0)
tl, l2 = sim.run(veh, -800.0, 'L2', t_sys=TSYS, record=True)
tl10,_ = sim.run(veh, -800.0, 'L2', t_sys=10.0)
tp_ref = sim.run(veh, -800.0, 'PZB', sight=200.0, tr_sig=4.0)[0]
res['s1'] = dict(t_pzb=tp_ref, t_l2=tl, d_tsys=tp_ref-tl, d10=tp_ref-tl10)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(17/2.54, 15/2.54), constrained_layout=True)
for tr, col, ls, lab in ((pzb, ORANGE, '-', 'PZB 90 (Lichtsignale)'), (l2, BLUE, '-', 'ETCS Level 2 ohne Signale')):
    xs=[p[1] for p in tr if p[1]<=2500]; vs=[p[2] for p in tr if p[1]<=2500]
    a1.plot(xs, vs, color=col, lw=2, ls=ls, label=lab)
a1.axvline(0, color=GRAY, lw=1); a1.text(15, 150, 'Hauptsignal', color='#666666', fontsize=8)
a1.axvline(-1000, color=GRAY, lw=1, ls=':'); a1.text(-985, 150, 'Vorsignal / 1000-Hz-Magnet', color='#666666', fontsize=8)
a1.axvline(-300, color=GRAY, lw=1, ls=':'); a1.text(-290, 8, '700 m: Befreien\nfrühestens hier', color='#666666', fontsize=8)
a1.axhline(45, color=ORANGE, lw=0.8, ls='--', alpha=0.6); a1.text(1700, 49, 'restriktiv 45 km/h', color='#666666', fontsize=8)
a1.set_xlim(-1050, 2500); a1.set_ylim(0, 170)
a1.set_xlabel('Weg bezogen auf das Hauptsignal [m]'); a1.set_ylabel('Geschwindigkeit [km/h]')
a1.set_title('a) Geschwindigkeit über dem Weg', loc='left', fontsize=10, color=INK)
a1.legend(loc='center right', frameon=False, fontsize=9)
for tr, col, lab in ((pzb, ORANGE, 'PZB 90'), (l2, BLUE, 'ETCS L2')):
    ts=[p[0] for p in tr if p[1]<=8000]; xs=[p[1]/1000 for p in tr if p[1]<=8000]
    a2.plot(ts, xs, color=col, lw=2, label=lab)
a2.annotate('', xy=(tp_ref, 8.0), xytext=(tl, 8.0), arrowprops=dict(arrowstyle='<->', color=INK, lw=1))
a2.text((tp_ref+tl)/2, 8.15, f'{tp_ref-tl:.0f} s'.replace('.',','), ha='center', color=INK, fontsize=9)
a2.set_xlabel('Zeit ab Freiwerden des Blocks [s]'); a2.set_ylabel('Weg [km]')
a2.set_title('b) Weg-Zeit-Diagramm bis zum Messpunkt 8 km hinter dem Signal', loc='left', fontsize=10, color=INK)
a2.set_ylim(-1, 8.7); a2.legend(loc='upper left', frameon=False, fontsize=9)
fig.savefig(os.path.join(out, 'abb2_szenario1_wiederanfahren.png'), dpi=300); fig.savefig(os.path.join(out, 'abb2_szenario1_wiederanfahren.pdf'))
# Szenario 2
tpz, gp, pz = E.run('PZB', record=True)
t5, g5, e5 = E.run('L2', 500.0, TSYS, record=True)
t2, g2, e2 = E.run('L2', 2000.0, TSYS, record=True)
t510,g510,_ = E.run('L2', 500.0, 10.0)
t210,g210,_ = E.run('L2', 2000.0, 10.0)
tpref = E.run('PZB')[0]
res['s2'] = dict(go_pzb=gp, go_l2_05=g5, go_l2_2=g2, d05=tpref-E.run('L2',500.0,TSYS)[0], d2=tpref-E.run('L2',2000.0,TSYS)[0], d05_10=tpref-t510, d2_10=tpref-t210, go05_10=g510, go2_10=g210)
fig, ax = plt.subplots(figsize=(17/2.54, 10.5/2.54), constrained_layout=True)
import numpy as np
tt = np.linspace(0, 140, 300)
ax.plot(tt, [E.ice_rear(t)/1000 for t in tt], color=GRAY, lw=2, label='ICE, Zugschluss (160 km/h)')
for tr, col, ls, lab in ((pz, ORANGE, '-', f'Desiro, PZB 90, Blöcke 2 km (Abfahrt nach {fmt(gp)} s)'), (e2, AQUA, (0,(5,2)), f'Desiro, ETCS L2, Blöcke 2 km ({fmt(g2)} s)'), (e5, BLUE, '-', f'Desiro, ETCS L2oS, Blöcke 0,5 km ({fmt(g5)} s)')):
    ts=[p[0] for p in tr if p[0]<=140]; xs=[p[1]/1000 for p in tr if p[0]<=140]
    ax.plot(ts, xs, color=col, lw=2, ls=ls, label=lab)
for k in (2,4):
    ax.axhline(k, color=GRAY, lw=0.8, ls=':')
ax.text(1, 2.05, 'Blockgrenze PZB 2 km', color='#666666', fontsize=8)
ax.set_xlim(0, 140); ax.set_ylim(0, 4.5)
from matplotlib.ticker import FuncFormatter
ax.yaxis.set_major_formatter(FuncFormatter(lambda v,p: f'{v:.1f}'.replace('.',',')))
ax.set_xlabel('Zeit ab Durchfahrt der ICE-Spitze an der Weiche [s]'); ax.set_ylabel('Weg ab Startsignal [km]')
ax.legend(loc='upper left', frameon=False, fontsize=9)
fig.savefig(os.path.join(out, 'abb3_szenario2_einfaedeln.png'), dpi=300); fig.savefig(os.path.join(out, 'abb3_szenario2_einfaedeln.pdf'))
print(json.dumps(res))
