"""hiccup_video.py - "Kenapa bayi bisa cegukan?" (Indonesian, kit v1.1, local Kokoro voice).
A stylised baby with a see-through torso: lungs, dome-shaped diaphragm, windpipe with vocal cords, oesophagus and stomach;
later the brain and a nerve. One set, one continuous camera that moves between the organs. Organ motion is baked per frame
from a few functions of time (breathing, hiccup pulses, stomach fill), so every jolt lands on its word.

  python3 hiccup_video.py still 270 480 4 st 1.0 3.2       python3 hiccup_video.py none 270 480 4 x   (numbers only)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from kitjob import FPS, OFFSET, WORDS, DUR
exec(open(os.path.join(HERE, 'explainer_kit.py'), encoding='utf8').read())
exec(open(os.path.join(HERE, 'scene_extras.py'), encoding='utf8').read())

def st(n): return T(f'S{n:02d}')
def en(n): return T(f'S{n:02d}', end=True)
def W(n, w, k=1): return T(f'S{n:02d}', w, k)

# ---------------------------------------------------------------- cues
T_CEG1 = W(1, 'cegukan'); T_KALI = W(1, 'berkali-kali'); T_SENTAK1 = W(1, 'tersentak')
T_PARU = W(2, 'paru-paru'); T_DIA = W(2, 'diafragma')
T_TURUN = W(3, 'turun'); T_UDARA3 = W(3, 'udara')
T_SENTAK4 = W(4, 'tersentak')
T_UDARA5 = W(5, 'Udara'); T_SEDOT = W(5, 'tersedot')
T_PITA = W(6, 'pita'); T_TUTUP = W(6, 'menutup')
T_HENTI = W(7, 'terhenti'); T_HIK = W(7, 'hik')
T_KENAPA = W(8, 'kenapa')
T_SUSU0 = W(9, 'menyusu'); T_LAMB = W(9, 'lambungnya'); T_PENUH = W(9, 'penuh'); T_UDARA9 = W(9, 'udara'); T_TELAN = W(9, 'tertelan')
T_GEMBUNG = W(10, 'menggembung'); T_TEKAN = W(10, 'menekan'); T_SENTAK10 = W(10, 'sentakan')
T_CEG11 = W(11, 'Cegukan'); T_RAHIM = W(11, 'rahim'); T_SEMBILAN = W(11, 'sembilan')
T_CEG12 = W(12, 'cegukan'); T_OTAK = W(12, 'otak'); T_OTOT = W(12, 'otot')
T_CEG13 = W(13, 'cegukan'); T_SENDAWA = W(13, 'sendawakan'); T_JEDA = W(13, 'jeda'); T_TUNGGU = W(13, 'tunggu')
T_BENANG = W(14, 'benang'); T_MITOS = W(14, 'mitos')
T_BERHENTI = W(15, 'berhenti'); T_MUNTAH = W(15, 'muntah'); T_DOKTER = W(15, 'dokter')
T_HIK16 = W(16, 'hik'); T_KAGET = W(16, 'kaget')

# ---------------------------------------------------------------- studio: world, backdrop, lights (replaces the kit's outdoor sky)
wn = sc.world.node_tree; [wn.nodes.remove(n) for n in list(wn.nodes)]
_bg = wn.nodes.new('ShaderNodeBackground'); _bg.inputs['Color'].default_value = (0.55, 0.62, 0.72, 1); _bg.inputs['Strength'].default_value = 0.35
wn.links.new(_bg.outputs[0], wn.nodes.new('ShaderNodeOutputWorld').inputs[0])
M_back = new_mat('backdrop', (0.07, 0.17, 0.28), 0.9, emit=0.45)
box('ENV_backdrop', -30, 30, 3.0, 3.05, -20, 30, M_back)
M_pad = new_mat('cushion', (0.80, 0.88, 0.96), 0.8)
cyl('ENV_cushion', (0, 0.3, -0.62), 1.15, 0.22, M_pad, seg=48, smooth=True)
sun_d.energy = 2.4
fill_d = bpy.data.lights.new('LGT_fill', 'AREA'); fill_d.energy = 110; fill_d.size = 4.0
fill = bpy.data.objects.new('LGT_fill', fill_d); col.objects.link(fill); fill.location = (-2.2, -4.5, 2.6)
fill.rotation_euler = (Vector((0, 0, 0.8)) - fill.location).to_track_quat('-Z', 'Y').to_euler()

# ---------------------------------------------------------------- materials
M_skinB = new_mat('baby_skin', (0.96, 0.74, 0.62), 0.6)
M_head = new_mat('baby_head', (0.96, 0.74, 0.62), 0.6); bsdf_of(M_head).inputs['Alpha'].default_value = 1.0
M_shell = new_mat('baby_shell', (0.95, 0.66, 0.55), 0.4, alpha=0.17)
M_eye = new_mat('eye', (0.06, 0.05, 0.07), 0.3, spec=0.6); M_cheek = new_mat('cheek', (0.98, 0.52, 0.52), 0.7)
M_mouth = new_mat('mouth', (0.70, 0.25, 0.28), 0.6); M_diaper = new_mat('diaper', (0.93, 0.95, 0.99), 0.8)
M_lung = new_mat('lung', (0.98, 0.56, 0.62), 0.55); M_dia = new_mat('diaphragm', (0.86, 0.16, 0.20), 0.45, spec=0.4)
bsdf_of(M_dia).inputs['Emission Color'].default_value = (1.0, 0.35, 0.25, 1)
M_air_t = new_mat('airway', (0.95, 0.86, 0.84), 0.5); M_cord = new_mat('cords', (1.0, 0.78, 0.20), 0.4, emit=0.35)
M_lar = new_mat('larynx', (0.95, 0.70, 0.70), 0.5, alpha=0.25)
M_eso = new_mat('oesophagus', (0.92, 0.62, 0.50), 0.6); M_stom = new_mat('stomach', (1.0, 0.62, 0.38), 0.5)
M_air = new_mat('air_dot', (0.55, 0.88, 1.0), 0.3, emit=1.6); M_milk = new_mat('milk_dot', (1.0, 0.99, 0.94), 0.4, emit=0.9)
M_bubble = new_mat('bubble', (0.70, 0.92, 1.0), 0.1, emit=0.8, alpha=0.75)
M_brain = new_mat('brain', (0.85, 0.35, 0.62), 0.5); bsdf_of(M_brain).inputs['Emission Color'].default_value = (1.0, 0.85, 0.35, 1)
M_nerve = new_mat('nerve', (1.0, 0.85, 0.25), 0.4, emit=1.2); M_spark = new_mat('nerve_dot', (1.0, 0.95, 0.55), 0.3, emit=2.2)
M_womb = new_mat('womb', (0.98, 0.55, 0.62), 0.3, alpha=0.20)
M_bottle = new_mat('bottle', (0.92, 0.96, 1.0), 0.15, alpha=0.45); M_teat = new_mat('teat', (0.95, 0.75, 0.45), 0.5)
M_thread = new_mat('thread', (0.85, 0.10, 0.12), 0.6); M_xred = new_mat('x_red', (0.95, 0.10, 0.12), 0.5, emit=0.6)
M_red = new_mat('red_plate', (0.70, 0.06, 0.08), 0.6); M_green = new_mat('green_plate', (0.05, 0.36, 0.22), 0.6)

# ---------------------------------------------------------------- baby (everything parented to BABY, which jolts on each hiccup)
BABY = empty('BABY')
def P(o): o.parent = BABY; return o
HEAD_C = (0.0, 0.12, 1.72); HEAD_R = 0.43
P(sphere('BABY_torso', (0, 0.12, 0.62), 0.5, M_shell, sx=0.95, sy=0.70, sz=1.20, seg=48))
P(cyl('BABY_neck', (0, 0.12, 1.10), 0.15, 0.26, M_shell, seg=32, smooth=True))
P(sphere('BABY_head', HEAD_C, HEAD_R, M_head, seg=48))
ARMP, LEGP, BROW, EYES, CHEEKS = {}, {}, {}, {}, {}
M_brow = new_mat('brow', (0.36, 0.22, 0.17), 0.7)
for sx in (-1, 1):
    EYES[sx] = P(sphere(f'BABY_eye{sx}', (0.15 * sx, -0.255, 1.77), 0.048, M_eye, seg=16, sy=0.6))
    CHEEKS[sx] = P(sphere(f'BABY_cheek{sx}', (0.245 * sx, -0.20, 1.62), 0.075, M_cheek, sy=0.35, sz=0.75, seg=16))
    # v2: arms and legs hang from pivots (shoulder, hip) so they can flail, kick and wave
    sh = (0.40 * sx, 0.12, 1.00); ap = P(empty(f'BABY_armpivot{sx}', sh)); ARMP[sx] = ap
    a = tube(f'BABY_arm{sx}', [(0.40 * sx, 0.12, 1.00), (0.58 * sx, 0.04, 0.78), (0.60 * sx, 0.0, 0.62)], 0.10, M_skinB, res=6, origin=sh); a.parent = ap; a.location = (0, 0, 0)
    h = sphere(f'BABY_hand{sx}', (0, 0, 0), 0.11, M_skinB, seg=20); h.parent = ap; h.location = (0.21 * sx, -0.13, -0.43)
    hp_ = (0.20 * sx, 0.12, 0.10); lp_ = P(empty(f'BABY_legpivot{sx}', hp_)); LEGP[sx] = lp_
    l = tube(f'BABY_leg{sx}', [(0.20 * sx, 0.12, 0.10), (0.25 * sx, 0.04, -0.12), (0.27 * sx, 0.0, -0.24)], 0.13, M_skinB, res=6, origin=hp_); l.parent = lp_; l.location = (0, 0, 0)
    ft = sphere(f'BABY_foot{sx}', (0, 0, 0), 0.13, M_skinB, sy=1.35, sz=0.8, seg=20); ft.parent = lp_; ft.location = (0.08 * sx, -0.19, -0.40)
    # v2: eyebrows (raise on each hiccup, worry in S15)
    BROW[sx] = P(tube(f'BABY_brow{sx}', [(x_, 0.12 - math.sqrt(HEAD_R ** 2 - x_ ** 2 - (z_ - HEAD_C[2]) ** 2) - 0.010, z_)
                                         for x_, z_ in ((sx * (0.085 + 0.13 * u / 8), 1.872 + 0.022 * math.sin(math.pi * u / 8)) for u in range(9))],
                      0.011, M_brow, res=4, origin=(0.15 * sx, -0.255, 1.885)))
MOUTH = P(sphere('BABY_mouth', (0.0, -0.29, 1.57), 0.045, M_mouth, sx=1.3, sy=0.5, sz=0.6, seg=16))
P(sphere('BABY_nose', (0.0, -0.31, 1.68), 0.035, M_skinB, seg=16))
P(sphere('BABY_diaper', (0, 0.12, 0.05), 0.42, M_diaper, sx=1.08, sy=0.82, sz=0.46, seg=32))

# organs
LUNG = [P(sphere(f'LUNG_{s}', (0.20 * sx, 0.10, 0.86), 0.20, M_lung, sx=0.85, sy=0.7, sz=1.25, seg=32)) for s, sx in (('R', -1), ('L', 1))]
def dome(name, a, b, h, m, nr=10, na=40):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    top = bm.verts.new((0, 0, h))
    for i in range(1, nr + 1):
        r = i / nr; rings.append([bm.verts.new((a * r * math.cos(2 * math.pi * k / na), b * r * math.sin(2 * math.pi * k / na), h * (1 - r * r))) for k in range(na)])
    for k in range(na): bm.faces.new((top, rings[0][k], rings[0][(k + 1) % na]))
    for i in range(nr - 1):
        for k in range(na): bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % na], rings[i][(k + 1) % na]))
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new(name, me), m)
    sol = o.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = 0.035; sol.offset = -1.0
    return o
DIA_Z = 0.48
DIA = P(dome('DIA_dome', 0.43, 0.29, 0.16, M_dia)); DIA.location = (0, 0.12, DIA_Z)
AIRWAY = [(0, 0.06, 1.34), (0, 0.06, 1.00)]
P(tube('AIR_trachea', AIRWAY, 0.035, M_air_t, res=6))
for sx in (-1, 1): P(tube(f'AIR_bronchus{sx}', [(0, 0.06, 1.0), (0.12 * sx, 0.07, 0.92)], 0.026, M_air_t, res=6))
CORD_Z = 1.24
P(cyl('AIR_larynx', (0, 0.06, CORD_Z - 0.04), 0.085, 0.08, M_lar, seg=32, smooth=True))
CORDS = [P(box(f'AIR_cord{sx}', -0.022, 0.022, -0.012, -0.004, CORD_Z - 0.035, CORD_Z + 0.035, M_cord, origin='center')) for sx in (-1, 1)]
ESO = [(0.06, 0.13, 1.40), (0.075, 0.12, 1.02), (0.10, 0.11, 0.66), (0.15, 0.09, 0.52)]
P(tube('GUT_oesophagus', smooth_path(ESO, 6), 0.024, M_eso, res=6))
STOM = P(sphere('GUT_stomach', (0.17, 0.06, 0.40), 0.16, M_stom, sx=1.15, sy=0.85, sz=0.85, seg=32))
STOM_S = tuple(STOM.scale)

# ---------------------------------------------------------------- motion as functions of time, baked one key per frame
def smoothstep(a, b, t): x = min(1.0, max(0.0, (t - a) / (b - a))); return x * x * (3 - 2 * x)
HIC = sorted([T_CEG1 + 0.05, T_KALI + 0.1, T_SENTAK1 + 0.05, T_SENTAK4 + 0.05, T_SENTAK10 + 0.05, T_CEG11 + 0.05, T_SEMBILAN,
              T_CEG12 + 0.05, T_OTOT, T_CEG13 + 0.05, T_HIK16, T_KAGET])
assert all(b - a > 0.45 for a, b in zip(HIC, HIC[1:])), HIC
SLOW0, SLOW1 = T_SEDOT, T_HIK + 0.12                       # the slow-motion hiccup of S05-S07: down at "tersedot", release after "hik"
def hpulse(x): return 0.0 if x < 0 else (x / 0.06 if x < 0.06 else math.exp(-(x - 0.06) / 0.13))
def contraction(t):
    c = max([hpulse(t - h) for h in HIC] + [0.0])
    if SLOW0 <= t: c = max(c, smoothstep(SLOW0, SLOW0 + 0.15, t) * (1 - smoothstep(SLOW1, SLOW1 + 0.5, t)))
    return c
def amp(t): return 0.03 + 0.035 * smoothstep(st(3) - 0.4, st(3) + 0.3, t) * (1 - smoothstep(en(3), en(3) + 0.6, t))
def breath(t): return 0.5 - 0.5 * math.cos(2 * math.pi * t / 2.0)
def stom_fill(t): return smoothstep(T_PENUH - 0.2, T_TELAN, t) * (1 - 0.7 * smoothstep(T_SENDAWA, T_SENDAWA + 1.2, t))
def jolt(t):
    j = max([hpulse(t - h) for h in HIC] + [0.0])
    return max(j, hpulse(t - T_HIK))
def cords_closed(t):
    c = 0.0
    for h in HIC + [T_HIK - 0.03]:
        x = t - (h + 0.04)
        if 0 <= x < 0.16: c = 1.0
        elif 0.16 <= x < 0.32: c = max(c, 1 - (x - 0.16) / 0.16)
    if T_TUTUP <= t: c = max(c, 1 - smoothstep(T_HIK + 0.35, T_HIK + 0.55, t))
    return c

def bake(o, path, idx, fn):
    for f in range(1, LAST + 1):
        getattr(o, path)[idx] = fn((f - 1) / FPS); o.keyframe_insert(data_path=path, index=idx, frame=f)
    for c in fcurves_of(o):
        if c.data_path == path and c.array_index == idx:
            for kp in c.keyframe_points: kp.interpolation = 'LINEAR'
def dia_z(t): return DIA_Z - amp(t) * breath(t) - 0.10 * contraction(t) + 0.035 * stom_fill(t)
bake(DIA, 'location', 2, dia_z)
bake(DIA, 'scale', 2, lambda t: 1.0 - 0.45 * contraction(t) - 0.15 * (DIA_Z - dia_z(t)) / 0.1)
for L_ in LUNG:
    bake(L_, 'scale', 2, lambda t: 1.25 * (1 + 0.9 * amp(t) * breath(t) + 0.10 * contraction(t)))
    bake(L_, 'scale', 0, lambda t: 0.85 * (1 + 0.4 * amp(t) * breath(t) + 0.04 * contraction(t)))
for sx, cd in zip((-1, 1), CORDS): bake(cd, 'location', 0, lambda t, sx=sx: sx * (0.022 + 0.030 * (1 - cords_closed(t))))
for i in range(3): bake(STOM, 'scale', i, lambda t, i=i: STOM_S[i] * (1 + 0.32 * stom_fill(t)))
db = bsdf_of(M_dia).inputs['Emission Strength']                                  # the diaphragm flashes on each hiccup
for h in HIC + [SLOW0]:
    key_input(db, h - 0.03, 0.0); key_input(db, h + 0.06, 1.4); key_input(db, h + 0.45, 0.0)

# ---------------------------------------------------------------- flows: air in, milk down, a burp up, nerve signal up
def flow_ip(dots):                                         # flow() leaves the scale keys CONSTANT: fine, they only switch on and off
    return dots
AIR_L = [(0, -0.005, 1.36), (0, -0.005, 1.0), (-0.12, 0.0, 0.92), (-0.2, 0.0, 0.84)]
AIR_R = [(0, -0.005, 1.36), (0, -0.005, 1.0), (0.12, 0.0, 0.92), (0.2, 0.0, 0.84)]
for nm, path in (('FLOW_airL3', AIR_L), ('FLOW_airR3', AIR_R)): flow(nm, path, T_UDARA3, en(3), speed=0.35, gap=0.14, r=0.017, m=M_air)
for nm, path in (('FLOW_airL5', AIR_L), ('FLOW_airR5', AIR_R)): flow(nm, path, T_UDARA5 - 0.1, T_TUTUP + 0.05, speed=1.5, gap=0.09, r=0.018, m=M_air)
MILK = [(0.06, 0.07, 1.42), (0.075, 0.07, 1.02), (0.10, 0.06, 0.66), (0.16, 0.0, 0.48)]
flow('FLOW_milk', MILK, T_SUSU0 + 0.2, T_TELAN + 0.4, speed=0.8, gap=0.11, r=0.019, m=M_milk)
BURP = list(reversed(MILK))
flow('FLOW_burp', BURP, T_SENDAWA, T_SENDAWA + 1.3, speed=0.9, gap=0.16, r=0.024, m=M_bubble)
random.seed(4)
for i in range(7):                                         # swallowed air: bubbles that appear inside the stomach
    b = sphere(f'GUT_bubble{i}', (0.10 + 0.13 * random.random(), -0.02, 0.36 + 0.10 * random.random()), 0.022 + 0.012 * random.random(), M_bubble, seg=12)
    b.parent = BABY; pop(b, T_UDARA9 + 0.08 * i); vanish(b, T_SENDAWA + 0.1 * i)

# ---------------------------------------------------------------- props: bottle, womb, brain + nerve, thread
BOT = empty('BOTTLE', (0.02, -0.31, 1.56)); BOT.rotation_euler = Vector((0.85, -0.30, -0.42)).to_track_quat('Z', 'Y').to_euler()
cyl('BOTTLE_teat', (0, 0, 0), 0.012, 0.07, M_teat, r2=0.012, seg=16, parent=BOT)
cyl('BOTTLE_teatbase', (0, 0, 0.04), 0.03, 0.05, M_teat, r2=0.014, seg=20, parent=BOT)
cyl('BOTTLE_collar', (0, 0, 0.085), 0.062, 0.035, new_mat('collar', (0.35, 0.62, 0.95), 0.4), seg=24, parent=BOT)
cyl('BOTTLE_body', (0, 0, 0.12), 0.07, 0.26, M_bottle, seg=24, smooth=True, parent=BOT)
cyl('BOTTLE_milk', (0, 0, 0.20), 0.06, 0.17, new_mat('milk', (1.0, 0.99, 0.95), 0.5), seg=24, smooth=True, parent=BOT)
pop(BOT, T_SUSU0 - 0.1); vanish(BOT, en(9))
WOMB = empty('WOMB', (0, 0.15, 0.85)); WOMB_S = sphere('WOMB_wall', (0, 0, 0), 1.55, M_womb, seg=48); WOMB_S.parent = WOMB; pop(WOMB, T_RAHIM - 0.15, dur=0.5, over=1.03); vanish(WOMB, en(11) + 0.1, dur=0.4)
BRAIN = sphere('BRAIN', (0, 0.14, 1.86), 0.30, M_brain, sx=1.0, sy=0.85, sz=0.80, seg=32); BRAIN.parent = BABY
pop(BRAIN, st(12) + 0.2); vanish(BRAIN, en(12) + 0.1, dur=0.3)
tint(M_head, [(st(12) - 0.1, (0.96, 0.74, 0.62), 1.0), (st(12) + 0.4, (0.96, 0.74, 0.62), 0.30), (en(12), (0.96, 0.74, 0.62), 0.30), (en(12) + 0.5, (0.96, 0.74, 0.62), 1.0)])
NERVE = [(0.26, 0.05, 0.60), (0.12, 0.08, 0.95), (0.07, 0.10, 1.30), (0.05, 0.12, 1.66)]
nv = tube('NERVE', smooth_path(NERVE, 6), 0.012, M_nerve, res=4, origin=(0.12, 0.09, 1.13)); nv.parent = BABY; extend(nv, T_OTAK - 0.3, T_OTAK + 0.4); vanish(nv, en(12) + 0.1)
flow('FLOW_nerve', [(x, y - 0.02, z) for x, y, z in smooth_path(NERVE, 3)], T_OTAK + 0.4, en(12), speed=1.2, gap=0.25, r=0.02, m=M_spark)
bb = bsdf_of(M_brain).inputs['Emission Strength']
for h in (T_CEG12 + 0.2, T_OTOT + 0.2, en(12) - 1.0):
    key_input(bb, h - 0.05, 0.0); key_input(bb, h + 0.10, 1.2); key_input(bb, h + 0.6, 0.0)
TH = [(-0.14 + 0.28 * i / 14, -0.315 + 0.02 * math.sin(i * 1.3), 1.96 + 0.018 * math.sin(i * 2.1)) for i in range(15)]
thread = tube('THREAD', TH, 0.010, M_thread, res=4, origin=(0.0, -0.315, 1.96)); thread.parent = BABY; pop(thread, T_BENANG)
# v2: a red X lands on the thread at "mitos", then thread and X fall off the forehead and leave the frame before the shot changes
XMARK = empty('THREAD_x', (0, -0.03, 0.0), parent=thread)
for k, ang in enumerate((0.785, -0.785)):
    b = box(f'THREAD_x{k}', -0.13, 0.13, -0.018, 0.018, -0.012, 0.012, M_xred, origin='center', parent=XMARK); b.rotation_euler = (math.radians(90), ang, 0)
pop(XMARK, T_MITOS - 0.05, dur=0.22, over=1.25)
T_FALL0 = T_MITOS + 0.12; T_FALL1 = min(T_FALL0 + 0.45, st(15) + 0.05)
key(thread, 'location', T_FALL0, (0.0, -0.315, 1.96), ip='SINE', ease='EASE_IN')
key(thread, 'location', T_FALL1, (0.10, -0.40, 0.55), ip='LINEAR')
key(thread, 'rotation_euler', T_FALL0, (0, 0, 0), ip='SINE', ease='EASE_IN'); key(thread, 'rotation_euler', T_FALL1, (0.3, 1.1, 0.2), ip='LINEAR')
vanish(thread, T_FALL1, dur=0.06)

# ================================================================ v2: life. Everything below is baked one key per frame from functions of time.
def hp2(x, rise=0.07, fall=0.30): return 0.0 if x < 0 else (x / rise if x < rise else math.exp(-(x - rise) / fall))
HITS = HIC + [T_HIK]
def startle(t): return max([hp2(t - h) for h in HITS] + [0.0])                    # arms/brows/eyes react a little longer than the jolt
def slowwide(t): return smoothstep(SLOW0, SLOW0 + 0.2, t) * (1 - smoothstep(SLOW1, SLOW1 + 0.5, t))
def surprise(t): return min(1.0, max(startle(t), slowwide(t)))
def win(a, b, t, e=0.25): return smoothstep(a - e, a, t) * (1 - smoothstep(b, b + e, t))
def suck(t): return win(T_SUSU0, T_TELAN + 0.3, t) * (0.5 + 0.5 * math.sin(2 * math.pi * 2.2 * t))
def puff(t): return smoothstep(T_SENDAWA - 0.35, T_SENDAWA - 0.05, t) * (1 - smoothstep(T_SENDAWA + 0.05, T_SENDAWA + 0.25, t))
def burp_open(t): return smoothstep(T_SENDAWA, T_SENDAWA + 0.08, t) * (1 - smoothstep(T_SENDAWA + 0.35, T_SENDAWA + 0.6, t))
T_SMILE = T_KAGET + 0.55
def smile(t): return smoothstep(T_SMILE, T_SMILE + 0.25, t)
def worry(t): return win(st(15) + 0.1, en(15), t, 0.35)
def womb(t): return win(T_RAHIM, en(11) + 0.1, t, 0.4)
random.seed(11); BLINKS = []; tb = 1.1
while tb < DUR - 0.5:
    if all(abs(tb - h) > 0.45 for h in HITS) and not (SLOW0 - 0.3 < tb < SLOW1 + 0.6): BLINKS.append(tb)
    tb += random.uniform(2.4, 4.0)
def blink(t):
    v = 1.0
    for b in BLINKS:
        x = abs(t - b)
        if x < 0.075: v = min(v, 0.08 + 0.92 * (x / 0.075) ** 2)
    return v

for sx, e in EYES.items():
    bake(e, 'scale', 2, lambda t: blink(t) * (1 + 0.38 * surprise(t)) * (1 - 0.35 * smile(t)))
    bake(e, 'scale', 0, lambda t: 1 + 0.22 * surprise(t))
for sx, b in BROW.items():
    bake(b, 'location', 2, lambda t: 1.885 + 0.035 * surprise(t) + 0.012 * smile(t))
    bake(b, 'rotation_euler', 1, lambda t, sx=sx: sx * 0.32 * worry(t) - sx * 0.12 * surprise(t))
MOUTH_S = tuple(MOUTH.scale)
def mopen(t): return min(1.0, surprise(t) + burp_open(t))
bake(MOUTH, 'scale', 0, lambda t: MOUTH_S[0] * (1 - 0.30 * mopen(t)) * (1 - smile(t) * 0.999))
bake(MOUTH, 'scale', 2, lambda t: MOUTH_S[2] * (1 + 1.4 * mopen(t) + 0.45 * suck(t)) * (1 - smile(t) * 0.999))
for sx, c in CHEEKS.items():
    cs = tuple(c.scale)
    for i in range(3): bake(c, 'scale', i, lambda t, i=i, cs=cs: cs[i] * (1 + 0.10 * suck(t) + 0.38 * puff(t) + 0.15 * smile(t)))
SMILE = P(tube('BABY_smile', [(0.075 * math.cos(a_), -0.292 - 0.01 * math.sin(math.pi * k / 10), 1.585 - 0.045 * math.sin(math.pi * k / 10))
                               for k, a_ in enumerate(math.pi * (1 - k / 10) for k in range(11))], 0.013, M_mouth, res=4, origin=(0.0, -0.30, 1.56)))
pop(SMILE, T_SMILE, dur=0.25, over=1.15)

# arms: idle sway, startle flail on every hiccup, a wave at the end; legs: small kicks
WAVE0 = T_SMILE + 0.15
def arm_angle(t, sx):
    a = 0.07 * math.sin(2 * math.pi * t / 2.7 + (0.0 if sx > 0 else 1.7)) + 0.75 * startle(t) + 0.35 * puff(t)
    if sx > 0: a += smoothstep(WAVE0, WAVE0 + 0.35, t) * (2.0 + 0.28 * math.sin(2 * math.pi * 2.6 * (t - WAVE0)))
    return a
for sx, ap in ARMP.items(): bake(ap, 'rotation_euler', 1, lambda t, sx=sx: -sx * arm_angle(t, sx))
for sx, lp_ in LEGP.items():
    bake(lp_, 'rotation_euler', 1, lambda t, sx=sx: -sx * (0.06 * math.sin(2 * math.pi * t / 1.9 + (0.6 if sx > 0 else 2.4)) + 0.32 * startle(t)))
    bake(lp_, 'rotation_euler', 0, lambda t, sx=sx: -0.10 * max(0.0, math.sin(2 * math.pi * t / 2.3 + (0.0 if sx > 0 else 1.6))) - 0.18 * startle(t))

# whole body: squash and stretch on the jolt, a slow sway, floating inside the womb
bake(BABY, 'location', 2, lambda t: 0.028 * jolt(t) + 0.07 * womb(t) * math.sin(2 * math.pi * t / 2.6))
bake(BABY, 'rotation_euler', 1, lambda t: 0.022 * math.sin(2 * math.pi * t / 3.4) + 0.05 * womb(t) * math.sin(2 * math.pi * t / 3.1))
bake(BABY, 'scale', 2, lambda t: 1 + 0.05 * jolt(t) + 0.03 * puff(t))
for i in (0, 1): bake(BABY, 'scale', i, lambda t: 1 - 0.025 * jolt(t) + 0.02 * puff(t))

# shockwave ring in front of the diaphragm on each hiccup; a small one at the vocal cords on the big "hik"
def ring(name, c, r, m):
    pts = [(c[0] + r * math.cos(2 * math.pi * k / 48), c[1], c[2] + r * math.sin(2 * math.pi * k / 48)) for k in range(49)]
    o = P(tube(name, pts, 0.010, m, res=3, origin=c)); o.scale = (0, 0, 0); return o
def ring_hits(o, m, times, s0=0.35, s1=1.7, life=0.38):
    a = bsdf_of(m).inputs['Alpha']; key(o, 'scale', 0.0, (0, 0, 0), ip='CONSTANT')
    for h in times:
        key(o, 'scale', h - 0.02, (0, 0, 0), ip='CONSTANT'); key(o, 'scale', h, (s0, s0, s0), ip='LINEAR')
        key(o, 'scale', h + life, (s1, s1, s1), ip='CONSTANT'); key(o, 'scale', h + life + 0.02, (0, 0, 0), ip='CONSTANT')
        key_input(a, h, 0.9); key_input(a, h + life, 0.0)
M_ring = new_mat('ring', (0.70, 0.95, 1.0), 0.3, emit=2.0, alpha=0.0)
RING = ring('FX_ring', (0, -0.36, DIA_Z + 0.08), 0.30, M_ring); ring_hits(RING, M_ring, HIC + [SLOW0])
M_ring2 = new_mat('ring2', (1.0, 0.92, 0.45), 0.3, emit=2.0, alpha=0.0)
RING2 = ring('FX_ring_cords', (0, -0.09, CORD_Z), 0.07, M_ring2); ring_hits(RING2, M_ring2, [T_HIK, T_TUTUP + 0.05], 0.4, 2.2, 0.32)

# womb: heartbeat pulse (128 bpm, lub-dub) on a child of the popping womb
def heart(t):
    b = 60 / 128; x = (t - T_RAHIM) % b
    return math.exp(-((x - 0.0) / 0.05) ** 2) + 0.7 * math.exp(-((x - 0.16) / 0.05) ** 2)
for i in range(3): bake(WOMB_S, 'scale', i, lambda t: 1 + 0.028 * heart(t) * womb(t))

# ---------------------------------------------------------------- camera: one continuous move between the organs
def view(cz, d, el=4, x=0.0):                              # subject centre cz sits at about 37% from the top of the frame
    return orbit(90, el, d, (x, 0.0, cz - 0.13 * d))
P_WIDE = view(0.95, 5.4); P_CHEST = view(0.80, 2.3); P_DIA = view(0.66, 1.75); P_TRACH = view(1.08, 1.9); P_THROAT = view(1.30, 1.15)
P_MID = view(1.0, 3.6); P_GUT = view(1.0, 3.0); P_WOMB = view(1.0, 7.2); P_HEAD = view(1.30, 3.4); P_TIPS = orbit(90, 4, 5.4, (0.0, 0.0, 0.58)); P_FACE = view(1.86, 1.7)
# ---------------------------------------------------------------- tags and arrows (each leaves when its sentence ends)
# tag(name, [(text, size as a fraction of the shot distance, material)], pose, screen x, screen y, t0, t1): placed on screen for that shot
def tag(name, lines, pz, sx, sy, t0, t1, plate=None, y=-0.62):
    d = (Vector(pz[1]) - Vector(pz[0])).length
    o = label(name, [(tx, f * d, m) for tx, f, m in lines], pos=screen_to_world(pz, sx, sy, plane_y=y), billboard=True, plate=plate)
    pop(o, t0); vanish(o, max(t1, t0 + 1.2) - 0.22); return o          # v3: every tag stays at least about 1 s
def nx(n): return st(n + 1) + 0.15 if n < 16 else DUR + 0.5
WH, YE = M_white, M_yellow
tag('TAG_ceg', [('CEGUKAN', 0.024, YE)], P_WIDE, 0.5, 0.08, T_CEG1, nx(1))
tag('TAG_paru', [('PARU-PARU', 0.022, WH)], P_CHEST, 0.25, 0.13, T_PARU, nx(2))
tag('TAG_dia', [('DIAFRAGMA', 0.028, YE)], P_CHEST, 0.5, 0.60, T_DIA, nx(3))
ar3 = arrow('ARROW_down', (0.0, -0.36, 0.80), (0.0, -0.36, 0.62), r=0.018); pop(ar3, T_TURUN); vanish(ar3, en(3) - 0.2)
tag('TAG_sentak', [('TERSENTAK!', 0.024, YE)], P_DIA, 0.5, 0.13, T_SENTAK4, nx(4))
tag('TAG_udara', [('UDARA', 0.020, WH)], P_TRACH, 0.27, 0.16, T_UDARA5, nx(5))
tag('TAG_pita', [('PITA SUARA', 0.020, YE)], P_THROAT, 0.5, 0.20, T_PITA, nx(6))
tag('TAG_hik', [('HIK!', 0.040, YE)], P_THROAT, 0.68, 0.13, T_HIK, nx(7))
tag('TAG_why', [('?', 0.07, YE)], P_MID, 0.5, 0.08, T_KENAPA, nx(8))
tag('TAG_lamb', [('LAMBUNG', 0.024, YE)], P_GUT, 0.80, 0.45, T_LAMB, nx(9))
tag('TAG_susu', [('SUSU + UDARA', 0.022, WH)], P_GUT, 0.28, 0.58, T_UDARA9, nx(9))
ar10 = arrow('ARROW_push', (0.17, -0.34, 0.40), (0.17, -0.34, 0.62), r=0.02); pop(ar10, T_TEKAN); pulse(ar10, T_TEKAN + 0.35, en(10) - 0.3, ip='BEZIER'); vanish(ar10, en(10) - 0.2)
tag('TAG_rahim', [('DI DALAM RAHIM', 0.022, WH)], P_WOMB, 0.5, 0.06, T_RAHIM, nx(11), y=-1.8)
tag('TAG_minggu', [('± 9 MINGGU', 0.026, YE)], P_WOMB, 0.5, 0.125, T_SEMBILAN, nx(11), y=-1.8)
tag('TAG_otak', [('OTAK BELAJAR', 0.026, YE)], P_HEAD, 0.5, 0.06, T_OTAK, nx(12))
tag('TAG_tip1', [('SENDAWAKAN', 0.020, WH)], P_TIPS, 0.5, 0.05, T_SENDAWA, nx(13), plate=M_green)
tag('TAG_tip2', [('JEDA MENYUSU', 0.020, WH)], P_TIPS, 0.5, 0.105, T_JEDA, nx(13), plate=M_green)
tag('TAG_tip3', [('TUNGGU', 0.020, WH)], P_TIPS, 0.5, 0.16, T_TUNGGU, nx(13), plate=M_green)
tag('TAG_mitos', [('MITOS', 0.05, WH)], P_FACE, 0.5, 0.09, T_MITOS, nx(14), plate=M_red)
tag('TAG_doc1', [('TAK BERHENTI', 0.020, WH)], P_TIPS, 0.5, 0.05, T_BERHENTI, nx(15), plate=M_red)    # v3.1: gone before the S16 camera move pushes it off the top
tag('TAG_doc2', [('MUNTAH & REWEL', 0.020, WH)], P_TIPS, 0.5, 0.105, T_MUNTAH, nx(15), plate=M_red)
tag('TAG_doc3', [('→ KE DOKTER', 0.022, YE)], P_TIPS, 0.5, 0.16, T_DOKTER, T_HIK16 + 0.1)
tag('TAG_hik16', [('hik', 0.022, YE)], P_WIDE, 0.66, 0.15, T_HIK16, DUR + 0.5)

# ---------------------------------------------------------------- camera moves
shot(0.0, st(2), P_WIDE, end=push(P_WIDE, 0.06), cut=True)
shot(st(2), st(4), P_CHEST, mv=1.4)
shot(st(4), st(5), P_DIA, mv=0.8)
shot(st(5), st(6), P_TRACH, mv=0.7)
shot(st(6), en(7) + 0.2, P_THROAT, mv=0.8)
shot(en(7) + 0.2, st(9), P_MID, mv=0.9)
shot(st(9), st(11), P_GUT, mv=1.0)
shot(st(11), st(12), P_WOMB, mv=1.3)
shot(st(12), st(13), P_HEAD, mv=1.2)
shot(st(13), st(14), P_TIPS, mv=1.0)
shot(st(14), st(15), P_FACE, mv=0.9)
shot(st(15), st(16), P_TIPS, mv=1.0)
shot(st(16), DUR, P_WIDE, end=push(P_WIDE, 0.08), mv=1.6)
# ================================================================ v2 overlays: comic "hik!" bursts, icons, bokeh, mood colours, camera shake
SHOTS = [(0.0, P_WIDE), (st(2), P_CHEST), (st(4), P_DIA), (st(5), P_TRACH), (st(6), P_THROAT), (en(7) + 0.2, P_MID), (st(9), P_GUT), (st(11), P_WOMB),
         (st(12), P_HEAD), (st(13), P_TIPS), (st(14), P_FACE), (st(15), P_TIPS), (st(16), P_WIDE)]
def pose_at(t): return [p for t0, p in SHOTS if t0 <= t][-1]
def dist(pz): return (Vector(pz[1]) - Vector(pz[0])).length
def billboard(name, pos):
    r = empty(name, pos); c = r.constraints.new('COPY_ROTATION'); c.target = cam; return r
BURSTS = []
for k, h in enumerate(sorted(set(HIC) - {T_HIK16})):
    pz = pose_at(h); sx_, sy_ = project(pz, (0.30, -0.30, 2.02))
    if not (0.08 < sx_ < 0.85 and 0.04 < sy_ < 0.55): continue
    d = dist(pz); o = label(f'FX_hik{k}', [('hik!', 0.030 * d, M_ink)], plate=M_yellow, billboard=True,
                            pos=screen_to_world(pz, min(0.80, sx_ + 0.12), max(0.07, sy_ - 0.03), plane_y=-0.62))
    pop(o, h, dur=0.15, over=1.35); vanish(o, h + 0.50, dur=0.12); BURSTS.append(round(h, 2))
print('hik bursts at', BURSTS)

def icon_cross(name, pz, sx_, sy_, t0, t1):
    d = dist(pz) * 0.9; r = billboard(name, screen_to_world(pz, sx_, sy_, plane_y=-0.62)); u = 0.030 * d
    box(name + '_plate', -u, u, -u, u, -0.02, 0.0, M_white, origin='center', parent=r)
    box(name + '_h', -0.68 * u, 0.68 * u, -0.22 * u, 0.22 * u, 0.0, 0.01, M_xred, origin='center', parent=r)
    box(name + '_v', -0.22 * u, 0.22 * u, -0.68 * u, 0.68 * u, 0.0, 0.01, M_xred, origin='center', parent=r)
    for o in r.children: o.visible_shadow = False
    pop(r, t0, dur=0.22, over=1.25); pulse(r, t0 + 0.35, max(t1, t0 + 0.6) - 0.3, period=0.55, amp=0.10, ip='BEZIER'); vanish(r, max(t1, t0 + 0.6) - 0.22)
    return r
icon_cross('FX_medcross', P_TIPS, 0.79, 0.16, T_DOKTER + 0.08, T_HIK16 + 0.1)
T_MASALAH = W(16, 'masalah')
def icon_check(name, pz, sx_, sy_, t0):
    d = dist(pz) * 0.9; r = billboard(name, screen_to_world(pz, sx_, sy_, plane_y=-0.62)); u = 0.026 * d
    box(name + '_plate', -u, u, -u, u, -0.02, 0.0, M_green, origin='center', parent=r)
    a = box(name + '_a', -0.30 * u, 0.30 * u, -0.10 * u, 0.10 * u, 0.0, 0.01, M_white, origin='center', parent=r); a.location = (-0.30 * u, -0.08 * u, 0); a.rotation_euler = (0, 0, math.radians(-45))
    b = box(name + '_b', -0.58 * u, 0.58 * u, -0.10 * u, 0.10 * u, 0.0, 0.01, M_white, origin='center', parent=r); b.location = (0.17 * u, 0.12 * u, 0); b.rotation_euler = (0, 0, math.radians(50))
    for o in r.children: o.visible_shadow = False
    pop(r, t0, dur=0.22, over=1.25); return r
icon_check('FX_check', P_WIDE, 0.34, 0.15, T_MASALAH)

# floating bokeh dots behind the baby (keys every 8 frames, smooth)
M_bokeh = new_mat('bokeh', (0.55, 0.78, 1.0), 0.4, emit=0.45, alpha=0.13)
random.seed(21)
for k in range(22):
    x0, y0, z0 = random.uniform(-2.4, 2.4), random.uniform(1.0, 2.8), random.uniform(-0.35, 3.4)
    ph, sp, rr = random.uniform(0, 6.28), random.uniform(0.012, 0.03), random.uniform(0.05, 0.12)
    o = sphere(f'ENV_bokeh{k}', (x0, y0, z0), rr, M_bokeh, seg=12); o.visible_shadow = False
    for f in list(range(1, LAST + 1, 8)) + [LAST]:
        t = (f - 1) / FPS; o.location = (x0 + 0.10 * math.sin(0.5 * t + ph), y0, z0 + sp * t + 0.06 * math.sin(0.8 * t + 2 * ph))
        o.keyframe_insert('location', frame=f)

# backdrop mood colour per section (dark enough for white captions)
BASE = (0.07, 0.17, 0.28)
MOOD = [(st(11), (0.19, 0.07, 0.15)), (st(12), (0.13, 0.07, 0.25)), (st(13), (0.04, 0.18, 0.16)), (st(14), BASE), (st(15), (0.11, 0.10, 0.22)), (st(16), BASE)]
bk = bsdf_of(M_back); prev = BASE
for t0, c in MOOD:
    for sock in (bk.inputs['Base Color'], bk.inputs['Emission Color']):
        key_input(sock, t0 - 0.35, (*prev, 1)); key_input(sock, t0 + 0.35, (*c, 1))
    prev = c

# camera shake on every hiccup + a quick push-in on the big "hik" (a parent rig, so the shot keys stay untouched)
SHAKE = empty('CAM_shake'); cam.parent = SHAKE
cfc = {c.array_index: c for c in fcurves_of(cam) if c.data_path == 'location'}; tfc = {c.array_index: c for c in fcurves_of(tgt) if c.data_path == 'location'}
def cam_dist(f): return (Vector([cfc[i].evaluate(f) for i in range(3)]) - Vector([tfc[i].evaluate(f) for i in range(3)])).length
def shake_env(t): return max([hp2(t - h, 0.02, 0.12) for h in HIC] + [hp2(t - T_HIK, 0.02, 0.18) * 1.4, 0.0])
for i, (f1, f2, ph) in enumerate(((23.0, 31.0, 0.3), (19.0, 27.0, 1.9), (17.0, 29.0, 4.1))):
    for f in range(1, LAST + 1):
        t = (f - 1) / FPS; a = 0.006 * cam_dist(f) * shake_env(t) * (0.6 * math.sin(2 * math.pi * f1 * t + ph) + 0.4 * math.sin(2 * math.pi * f2 * t + 2 * ph))
        if i == 1: a += 0.06 * cam_dist(f) * hp2(t - T_HIK, 0.06, 0.22)
        SHAKE.location[i] = a; SHAKE.keyframe_insert('location', index=i, frame=f)
for c in fcurves_of(SHAKE):
    for kp in c.keyframe_points: kp.interpolation = 'LINEAR'
if MODE == 'none':
    for nm, pz, pts in (('wide', P_WIDE, [(0, 0, 2.15), (0, 0, -0.35), (0, -0.6, 2.42)]), ('chest', P_CHEST, [(0, 0, 1.22), (0, 0, 0.3), (0, -0.55, 0.30), (-0.36, -0.55, 1.18)]),
                        ('throat', P_THROAT, [(0, 0, CORD_Z), (0, -0.45, 1.33), (0.24, -0.6, 1.40)]), ('gut', P_GUT, [(0.42, -0.55, 0.22), (0.3, -0.55, 0.08), (0.7, -0.3, 1.2)]),
                        ('womb', P_WOMB, [(0, 0.15, 2.4), (0, 0.15, -0.7), (0, -1.8, 2.72)]), ('head', P_HEAD, [(0, 0, 2.15), (0.26, 0, 0.6), (0, -0.6, 2.36)]),
                        ('tips', P_TIPS, [(0, -0.8, 2.75), (0, -0.8, 2.29), (0, 0, -0.35)]), ('face', P_FACE, [(0, 0, 2.15), (0, -0.6, 2.34), (0, 0, 1.5)])):
        print(nm, [project(pz, p) for p in pts])
render_main()
