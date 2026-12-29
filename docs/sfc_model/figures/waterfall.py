import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

W, H = 1203, 1357
fig = plt.figure(figsize=(W/150, H/150), dpi=300)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis('off')
F = 'DejaVu Sans'

def box(x, y, w, h, fc, ec, lw=1.6, r=8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}', fc=fc, ec=ec, lw=lw))

# top box
box(55, 40, 1093, 112, '#EDEDED', '#555555', 2)
ax.text(601, 80, 'Disaster outlays to be financed (DIS)', ha='center', va='center', fontsize=15.5, weight='bold', family=F)
ax.text(601, 122, 'relief  +  public reconstruction  +  El Niño response  +  GOCC support   (G13, G14, G16)',
        ha='center', va='center', fontsize=10.2, color='#444444', family=F)

# netting step
box(125, 172, 1023, 104, '#DCEFE7', '#1AAE78', 1.8)
ax.add_patch(Rectangle((125, 172), 16, 104, fc='#1AAE78', ec='none'))
ax.text(165, 202, 'First: payouts triggered by the event are netted', fontsize=13, weight='bold', va='center', family=F)
ax.text(165, 234, 'GSIS indemnity on insured public assets (NIIP),', fontsize=10.8, color='#444444', va='center', family=F)
ax.text(165, 258, 'parametric insurance, catastrophe bond payouts', fontsize=10.8, color='#444444', va='center', family=F)
ax.text(1130, 234, r'Claims CL$_g$ (SI3)', fontsize=11.2, ha='right', va='center', family=F)
ax.text(1130, 258, 'Capital transfer KT (W7)', fontsize=11.2, ha='right', va='center', family=F)

ax.text(125, 302, 'Each layer then pays up to its capacity; what is left falls to the next layer',
        fontsize=11, style='italic', color='#444444', va='center', family=F)

layers = [
 ('1. Local quick response funds (LGU QRF)', '30% of each local disaster fund', r'Deposits drawn, U$^{RET}$', '#E3ECF8', '#5B95E0', '#2B78D8'),
 ('2. Rest of local disaster funds (LDRRMF)', '70% of a fund of at least 5% of local revenue (RA 10121)', r'Deposits drawn, U$^{RET}$', '#E3ECF8', '#5B95E0', '#2B78D8'),
 ('3. Agency quick response funds', 'DSWD, DepEd, DPWH, DA and others', r'Deposits drawn, U$^{RET}$', '#E3ECF8', '#5B95E0', '#2B78D8'),
 ('4. National disaster fund (NDRRMF)', '₱20.5 billion in the 2024 budget', r'Deposits drawn, U$^{RET}$', '#E3ECF8', '#5B95E0', '#2B78D8'),
 ('5. Budget reallocation', 'Savings and unused appropriations', r'Lower purchases $\bar{g}$', '#F0F0EF', '#B5B5B3', '#999996'),
 ('6. Contingent credit', 'World Bank Cat DDO, ADB contingent financing', r'Foreign loan, U$^{CC}$', '#FBE9E2', '#E98A66', '#E8683A'),
 ('7. New borrowing', 'Domestic government securities', r'Closes budget, ΔB$_g$', '#E7E7E6', '#777775', '#4E4E4C'),
]
y = 322; h = 124; gap = 12
for t, s, r, fc, ec, bar in layers:
    box(125, y, 1023, h, fc, ec, 1.8)
    ax.add_patch(Rectangle((125, y), 16, h, fc=bar, ec='none'))
    ax.text(165, y + 40, t, fontsize=13, weight='bold', va='center', family=F)
    ax.text(165, y + 86, s, fontsize=11, color='#555555', va='center', family=F)
    ax.text(1130, y + 86, r, fontsize=11.8, ha='right', va='center', family=F)
    y += h + gap
ax.annotate('', xy=(80, y - gap - 10), xytext=(80, 330), arrowprops=dict(arrowstyle='-|>', lw=2.5, color='#555555', mutation_scale=22))
ax.text(52, 330 + (y - 330) / 2, 'remaining need', rotation=90, fontsize=11.5, color='#444444', ha='center', va='center', family=F)

# legend, measured so items do not overlap
lx = 125; ly = y + 18
fig.canvas.draw(); rend = fig.canvas.get_renderer()
inv = ax.transData.inverted()
for lab, c in [('Event-triggered payouts', '#1AAE78'), ('Retention', '#2B78D8'), ('Reallocation', '#999996'),
               ('Contingent credit', '#E8683A'), ('Borrowing', '#4E4E4C')]:
    ax.add_patch(Rectangle((lx, ly - 12), 26, 26, fc=c, ec='none'))
    t = ax.text(lx + 34, ly + 1, lab, fontsize=9.8, va='center', family=F)
    bb = t.get_window_extent(renderer=rend)
    x1 = inv.transform((bb.x1, bb.y1))[0]
    lx = x1 + 20
print('legend end', lx)
fig.savefig('waterfall.png', dpi=300)
print(y, ly)
