# -*- coding: utf-8 -*-
"""
3D 조음 모형의 겉(머리카락·옷·깃·귀·꾸미기 소품)을 만든다: 진행 캐릭터 그림(assets/host/)과 닮은 머리 모양과 옷.
  · 머리: 옆가르마 단발. 가르마 점(왼쪽 이마 위)에서 머리카락이 부채꼴로 흘러 앞머리는 이마를 비스듬히 덮고, 옆·뒤는 매끈하게 내려와 끝이 안으로 말린다.
          가닥 사이 골은 얕고 넓게(그림처럼 매끈한 덩어리). 앞머리는 큰 갈래 다섯으로 쓸어 넘기고, 옆머리는 귀 바로 앞으로 내려오며 얼굴 쪽으로 휘어 볼 바깥쪽을 감싼다(귀는 그 뒤로 드러난다).
  · 옷: 흰 티(재질 tee_fixed: 꾸미기 색을 따르지 않는다) 위에 앞이 열린 재킷과 셔츠 깃(꾸미기의 옷 색을 따른다).
사용: blender --background --factory-startup --python tools/blender_host_look.py -- <입력.glb> <출력.glb>      (입력: tools/src/head_base6.glb · 환경 변수 DRACO=14,10,10 을 주면 좌표를 압축해 내보낸다)
단위: GLB 1 m = 모형 1000단위. hair · bust · collar 로 시작하는 것만 내보낸다.
"""
import bpy, bmesh, sys, math, random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index("--") + 1:]
src, dst = args[0], args[1]
random.seed(5)
N, C, M = 18, 14, 48
EXTN = 30                      # 끝선 너머로 이어 두는 점의 수(0.006씩)
NB = 5                         # 앞머리 갈래 수(가르마 오른쪽 셋, 왼쪽 둘)
BOB_EXT = 0.090                # 옆·뒤 머리를 지금 끝선보다 이만큼 더 길게(턱 아래까지)
GAP, MIN_OUT, T, D1, D2 = 0.0015, 0.010, 0.028, 0.062, 0.088
SINK, CURL = 0.001, 0.022
FILL = True
FACE_OUT, HUG0 = 0.0035, 0.10   # 앞머리는 길이의 HUG0부터 이마 쪽으로 내려앉아 끝에서는 살갗에서 FACE_OUT만 떨어진다(이마 위로 차양처럼 뜨지 않게)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
obj = lambda p: next(o for o in bpy.data.objects if o.type == "MESH" and o.name.lower().startswith(p))
hair, skin, bust, collar = obj("hair"), obj("ref_skin"), obj("bust"), obj("collar")
ear_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.lower().startswith("ref_ear")]

def outward(bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    if sum(f.normal.dot(f.calc_center_median() - c) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.normal_update()

bs = bmesh.new(); bs.from_mesh(skin.data); bs.transform(skin.matrix_world); outward(bs)
bvh_s = BVHTree.FromBMesh(bs)
def signed(co):
    loc, nor, _i, _d = bvh_s.find_nearest(co)
    return (co - loc).dot(nor), loc, nor
def keep_out(co, gap):
    d, loc, nor = signed(co)
    return loc + nor * gap if d < gap else co

env = bmesh.new(); env.from_mesh(hair.data); env.transform(hair.matrix_world)
bmesh.ops.remove_doubles(env, verts=env.verts[:], dist=0.0012)
bmesh.ops.dissolve_degenerate(env, edges=env.edges[:], dist=0.0005)
outward(env)
bvh_h = BVHTree.FromBMesh(env)
xs, ys, zs = [v.co.x for v in env.verts], [v.co.y for v in env.verts], [v.co.z for v in env.verts]
O = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs) + 0.62 * (max(zs) - min(zs))))
eyes = [o for o in bpy.data.objects if o.type == "MESH" and o.name.lower().startswith("ref_face") and max(o.dimensions) < 0.08]
ex = sum((o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8)).x for o in eyes) / len(eyes)
F = Vector((1.0 if ex > O.x else -1.0, 0, 0)); UP = Vector((0, 0, 1))
LEFT = UP.cross(F)      # 캐릭터의 왼쪽(마주 보는 사람에게는 오른쪽)

# ══ 머리카락 ══
PART_SIDE, PART_FWD = math.radians(34), math.radians(30)      # 가르마 점: 정수리에서 왼쪽으로, 앞으로 기울인 자리
side = (LEFT * math.cos(PART_FWD) + F * math.sin(PART_FWD)).normalized()
A = (UP * math.cos(PART_SIDE) + side * math.sin(PART_SIDE)).normalized()
fh = (F * 0.9 + UP * 0.35 - LEFT * 0.15).normalized()
P0, PF = bvh_h.ray_cast(O, A)[0], bvh_h.ray_cast(O, fh)[0]      # 가르마 점과 이마 한가운데(머리 겉면 위)
OZ = O.z; O = Vector((O.x, O.y, min(zs) + 0.22 * (max(zs) - min(zs))))      # 흐름의 기준점을 턱 높이로 내린다: 가닥이 뒤통수 아래 한 점으로 몰리지 않고 끝선까지 나란히 내려온다
A = (P0 - O).normalized(); E1 = (F - A * F.dot(A)).normalized(); E2 = A.cross(E1)
UB = math.atan2((PF - O).dot(E2), (PF - O).dot(E1))      # 앞머리 방향
wb = lambda u: max(0.0, math.cos(u - UB)) ** 1.3

# ══ 귀: 귀 자리와 얼굴 쪽에는 머리카락을 두지 않는다. 다만 귀 바로 앞은 옆머리가 귓불 높이까지 내려오고, 나머지는 귀 뒤로 넘어간다 ══
EARS = []
for o in ear_objs:
    Pw = [o.matrix_world @ v.co for v in o.data.vertices]; c = sum(Pw, Vector()) / len(Pw)
    EARS.append((1.0 if (c - O).dot(LEFT) > 0 else -1.0, c.dot(F), c.z))
def sstep(a, b, v):
    t = min(1.0, max(0.0, (v - a) / (b - a))); return t * t * (3 - 2 * t)
EAR_A, EAR_UP, EAR_LOBE = 0.019, 0.050, 0.043      # 귀 뒤 테두리까지, 귀 위 끝까지, 귓불까지(귀 중심에서)
BOB_FL, BOB_CURL, BOB_HUG = 0.030, 0.030, 0.016      # BOB_HUG: 단발 앞쪽 변이 턱 살갗에서 떨어지는 거리(정면에서 턱과 머리 사이로 머리 안쪽이 들여다보이지 않게 붙인다)      # 옆 볼륨: 귀 높이에서 아래로 갈수록 옆으로 퍼지고(BOB_FL), 끝에서 안으로 말린다(BOB_CURL)
BOB_SB, BOB_D, BOB_P, BOB_IN = 0.150, 0.205, 1.15, 0.10      # 귀 뒤 단발: 귓불 아래로 BOB_D만큼 내려가는 동안 앞으로 BOB_SB만큼 사선으로 나와 귀 밑을 덮고 턱 밑에서 끝난다. 그만큼 턱 쪽으로 조금 붙는다
BOB_VT, BOB_VP, BOB_VB = 0.144, 0.030, -0.220      # 옆 볼륨의 세로 윤곽: 관자놀이 위(VT)에서 0으로 시작해 볼 높이(VP)에서 가장 넓고 끝선(VB)으로 가며 조금 줄어든다
def gprof(v):      # 위아래 모두 기울기 0으로 이어져 윗머리와 단발 사이에 어깨(층)가 생기지 않는다
    if v >= BOB_VT: return 0.0
    if v >= BOB_VP: return sstep(0.0, 1.0, (BOB_VT - v) / (BOB_VT - BOB_VP))
    return 1 - 0.20 * sstep(0.0, 1.0, ((BOB_VP - v) / (BOB_VP - BOB_VB)) ** 1.3)
def flim(v):      # 귀 아래에서 단발의 앞쪽 끝선(휘어진 맨 앞 가닥의 자취)
    if v >= -EAR_LOBE: return -EAR_A
    return -EAR_A + 0.018 * sstep(0.0, 0.02, -EAR_LOBE - v) + BOB_SB * min(1.3, (-EAR_LOBE - v) / BOB_D) ** BOB_P
def bob_bend(pts):      # 귀 뒤로 내려오는 가닥을 귓불 아래부터 얼굴 쪽으로 휜다(뒤통수로 갈수록 덜 휜다)
    side, wc, wf = None, 0.0, 0.0
    for a, b in zip(pts, pts[1:]):
        l = (b - O).dot(LEFT)
        for sgn, ef, ez in EARS:
            if l * sgn > 0 and a.z > b.z and (a.z - ez + EAR_LOBE) * (b.z - ez + EAR_LOBE) <= 0:
                f = b.dot(F) - ef; side = (sgn, ef, ez)
                wc = sstep(0.06, 0.11, abs(l)) * sstep(0.0, EAR_A, -f) * (1 - sstep(EAR_A, 0.19, -f))
                wf = sstep(0.07, 0.13, abs(l)) * sstep(0.0, EAR_A, -f) * (0.25 + 0.75 * sstep(EAR_A + 0.005, EAR_A + 0.055, -f)) * (1 - 0.6 * sstep(0.10, 0.20, -f))      # 옆 볼륨은 뒤통수 쪽 옆면까지 준다(뒤 한가운데는 그대로). 맨 앞 변은 덜 부풀려 턱 쪽으로 감기게 둔다
        if side: break
    if not side or max(wc, wf) < 1e-3: return pts, None, 0.0
    sgn, ef, ez = side; out = []; we = 1 - sstep(EAR_A + 0.012, EAR_A + 0.082, -f)      # 앞쪽 변에 가까운 줄일수록 턱에 붙인다
    for q in pts:
        v = q.z - ez
        k = min(1.3, max(0.0, (-EAR_LOBE - v) / BOB_D)) ** BOB_P * wc
        g = gprof(v) * wf      # 달걀꼴: 윗머리에서 끊김 없이 넓어져 볼 높이에서 가장 넓고 끝선으로 가며 다시 모인다
        if k < 1e-5 and g < 1e-5: out.append(q); continue
        r = q + F * (BOB_SB * k); r = r - LEFT * ((r - O).dot(LEFT) * BOB_IN * k) + LEFT * (sgn * BOB_FL * g)
        wj = we * sstep(0.0, 0.05, -EAR_LOBE - v)
        if wj > 0:
            loc = signed(r)[1]; over = abs((r - O).dot(LEFT)) - abs((loc - O).dot(LEFT)) - BOB_HUG
            if over > 0: r = r - LEFT * (sgn * over * wj)
        out.append(r)
    return out, -f, wf
LOCK_F0, LOCK_FT, LOCK_F3, LOCK_VT = 0.022, 0.120, 0.185, -0.070      # 옆머리: 귀 앞 테두리(F0)에서 내려오며 앞으로 휘어 볼 위(FT, VT)에서 끝난다. 앞쪽 끝선은 눈꼬리 위(F3)로 올라간다
LOCK_V0 = EAR_UP + 0.10 * LOCK_F0; LOCK_P = 3.0      # 휘는 정도: 처음에는 곧게 내려오다 끝에서 앞으로 감긴다
def vtop(f):      # 얼굴 쪽 머리 끝선(귀 중심에서 잰 높이). 귀 쪽 변은 휘어진 가닥 하나의 자취와 같다
    base = EAR_UP + 0.10 * max(0.0, f)
    if f <= LOCK_F0 or f >= LOCK_F3: return base
    tip = 0.014 * math.exp(-((f - LOCK_FT) / 0.014) ** 2)      # 끝을 뾰족한 날이 아니라 둥글게
    if f <= LOCK_FT: return LOCK_V0 - (LOCK_V0 - LOCK_VT) * ((f - LOCK_F0) / (LOCK_FT - LOCK_F0)) ** (1 / LOCK_P) + tip
    return LOCK_VT + (EAR_UP + 0.10 * LOCK_F3 - LOCK_VT) * ((f - LOCK_FT) / (LOCK_F3 - LOCK_FT)) ** 0.5 + tip
def lock_bend(pts):      # 귀 앞으로 내려오는 가닥을 아래로 갈수록 얼굴 쪽으로 휜다(두피에서 떨어진 거리는 그대로)
    side, wc = None, 0.0
    for a, b in zip(pts, pts[1:]):
        l = (b - O).dot(LEFT)
        for sgn, ef, ez in EARS:
            if l * sgn > 0 and a.z > b.z and (a.z - ez - LOCK_V0) * (b.z - ez - LOCK_V0) <= 0:
                f = b.dot(F) - ef; side = (ef, ez)
                wc = sstep(0.06, 0.11, abs(l)) * sstep(0.0, LOCK_F0, f) * (1 - sstep(0.0, 0.26, f))
        if side: break
    if not side or wc < 1e-3: return pts
    ef, ez = side; out = []
    for q in pts:
        t = min(1.25, max(0.0, (LOCK_V0 - (q.z - ez)) / (LOCK_V0 - LOCK_VT))); df = (LOCK_FT - LOCK_F0) * t ** LOCK_P * wc
        if df < 1e-5: out.append(q); continue
        ds0 = signed(q)[0]; _d, loc, nor = signed(q + F * df); out.append(loc + nor * max(ds0, 0.008))
    return out
BP = np.array([(0.30 - 0.0005 * k, vtop(0.30 - 0.0005 * k)) for k in range(600)] + [(f, vtop(f)) for f in [LOCK_F0 + (LOCK_FT - LOCK_F0) * (k / 150) ** LOCK_P for k in range(151)] + [LOCK_FT + (LOCK_F3 - LOCK_FT) * (k / 150) ** 2 for k in range(151)]] + [(-EAR_A * math.sin(t), EAR_UP * math.cos(t)) for t in np.linspace(0, math.pi / 2, 30)] + [(flim(v), v) for v in np.arange(0, -0.45, -0.002)])
def ear_delta(p):      # 구역 경계까지의 거리(옆에서 본 평면, 구역 안은 음수), 옆머리 가중치, 귀 중심에서 잰 높이와 앞쪽 거리
    l = (p - O).dot(LEFT); best = 9.0; vv = 0.0; ff = 0.0
    for sgn, ef, ez in EARS:
        if l * sgn <= 0: continue
        f, v = p.dot(F) - ef, p.z - ez
        d = float(np.min(np.hypot(BP[:, 0] - f, BP[:, 1] - v)))
        if f >= 0: ins = v < vtop(f) and (v >= 0 or f > flim(v))
        else: ins = (f / EAR_A) ** 2 + (v / EAR_UP) ** 2 < 1 if v >= 0 else f > flim(v)
        best = -d if ins else d; vv = v; ff = f
    return best, sstep(0.06, 0.11, abs(l)), vv, ff

def path(u):
    pts = []
    for k in range(200):
        th = 0.05 + (math.pi * 0.985 - 0.05) * k / 199
        d = (A * math.cos(th) + (E1 * math.cos(u) + E2 * math.sin(u)) * math.sin(th)).normalized()
        hit = bvh_h.ray_cast(O, d)[0]
        if hit is None:
            if pts: break
            continue
        pts.append(hit.copy())
    for _ in range(8): pts = [pts[0]] + [(pts[j - 1] + pts[j] * 2 + pts[j + 1]) / 4 for j in range(1, len(pts) - 1)] + [pts[-1]]
    L = [0.0]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
    tdir = (pts[-1] - pts[-6]).normalized(); hem = L[-1]; w = wb(u)
    tdir = (tdir * (0.3 + 0.7 * w) + Vector((0, 0, -1)) * (0.7 * (1 - w))).normalized()      # 옆·뒤 머리는 끝선의 접선(턱 밑으로 말려 들어감)이 아니라 아래로 늘어뜨린다
    for q in range(1, EXTN): pts.append(pts[-1] + tdir * 0.006); L.append(L[-1] + 0.006)      # 끝선 너머로 조금 더 이어 둔다(앞머리를 길게 뺄 때 쓴다)
    bent = lock_bend(pts); back, fl = None, 0.0
    if bent is pts: bent, back, fl = bob_bend(pts)
    if bent is not pts:
        pts = bent; L = [0.0]
        for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
        hem = L[len(pts) - EXTN]
    return pts, L, hem, back, fl      # back: 귀 뒤 가닥이면 귓불 높이에서 귀 중심보다 얼마나 뒤에 있는가
def at(pts, L, t):
    t = min(max(t, 0.0), L[-1]); j = 0
    while j < len(L) - 2 and L[j + 1] < t: j += 1
    return pts[j].lerp(pts[j + 1], (t - L[j]) / max(1e-9, L[j + 1] - L[j]))

# 가닥 경계: 앞머리 쪽은 잘게, 옆·뒤는 넓게
BU = [UB - 0.50, UB - 0.14, UB + 0.21, UB + 0.59, UB + 1.04, UB + 1.50]      # 앞머리 갈래 경계(오른쪽 관자놀이 → 가르마(넷째) → 왼쪽 관자놀이). 끝선을 재서 정한 값
bnd = BU[:-1] + [BU[-1] + (BU[0] + 2 * math.pi - BU[-1]) * k / (N - NB) for k in range(N - NB)]
ctr = [(bnd[i] + (bnd[(i + 1) % N] + (2 * math.pi if i == N - 1 else 0))) / 2 for i in range(N)]
wbi = [wb(c) for c in ctr]
tone = [random.uniform(0.94, 1.0) for _ in range(N)]
wbi = [1.0 if i < NB else 0.0 for i in range(N)]      # 앞머리 갈래인가
stag = [random.uniform(0.992, 1.0) for _ in range(N)]
sub = [(random.uniform(-0.5, -0.2), random.uniform(0.15, 0.5)) for _ in range(N)]      # 가닥 안의 잔결 자리
dropk = [0.05] * N
hmax = [0.006 + 0.007 * w for w in wbi]
cols = []
for i in range(N):
    b0, b1 = bnd[i], (bnd[(i + 1) % N] + (2 * math.pi if i == N - 1 else 0))
    for k in range(C):
        x = 2 * k / C - 1; x = 0.55 * x + 0.45 * math.copysign(abs(x) ** 0.6, x); u = b0 + (b1 - b0) * (x + 1) / 2
        pts, L, hem, back, fl = path(u); cols.append(dict(i=i, x=x, u=u, du=b1 - b0, pts=pts, L=L, hem=hem, back=back, fl=fl))
NC = len(cols)
Lenv = [c["hem"] * 0.97 for c in cols]
med = [sorted(Lenv[(c + o) % NC] for o in (-2, -1, 0, 1, 2))[2] for c in range(NC)]
for _ in range(14): med = [(med[c - 1] + med[c] * 2 + med[(c + 1) % NC]) / 4 for c in range(NC)]
zlo = min(zs)
def low(c):      # 끝이 단발 아래 끝선에 닿는 세로줄만 길게 늘인다(볼 옆 머리선에서 끝나는 줄까지 늘이면 꼬리가 삐져나온다)
    z = at(cols[c]["pts"], cols[c]["L"], cols[c]["hem"]).z; t = min(1.0, max(0.0, (zlo + 0.11 - z) / 0.07)); return t * t * (3 - 2 * t)
ext = [BOB_EXT * low(c) * (0.0 if cols[c]["i"] < NB else 1.0) for c in range(NC)]
for _ in range(8): ext = [(ext[c - 1] + ext[c] * 2 + ext[(c + 1) % NC]) / 4 for c in range(NC)]
med = [med[c] + ext[c] for c in range(NC)]
INF = 9.0; cap = []
for col in cols:      # 세로줄이 귀 구역에 처음 들어서는 자리
    k = INF; dp = None
    for j, q in enumerate(col["pts"]):
        d, wl, _v, _f = ear_delta(q)
        if d < 0.004 and wl > 0.5:      # 경계를 넘는 자리를 두 점 사이에서 보간한다(점 간격만큼 끝선이 톱니처럼 들쭉날쭉해지지 않게)
            a = 0.0 if dp is None or dp <= d else min(1.0, max(0.0, (dp - 0.004) / (dp - d)))
            k = col["L"][max(0, j - 1)] + (col["L"][j] - col["L"][max(0, j - 1)]) * a; break
        dp = d
    cap.append(k)
fix = {}
for c in range(NC):      # 귀 뒤 테두리에서 어중간한 길이로 끊긴 줄은 짧은 이웃에 맞춘다(혼자 남으면 두께 없는 날개가 된다)
    for a, b in ((c - 1, (c + 1) % NC), ((c + 1) % NC, c - 1)):
        if cap[c] < INF and cap[b] >= INF and cols[b]["back"] is not None and cap[c] - cap[a] > 0.03: fix[c] = cap[a]
for c, k in fix.items(): cap[c] = k
print("EAR cut columns", sum(1 for k in cap if k < INF), "of", NC, "evened", len(fix))
ZB = [0.156, 0.186, 0.196, 0.216, 0.186, 0.156]      # 갈래 사이 골의 높이(넷째가 가르마: 이마가 세모로 보인다)
ZP = [0.150, 0.158, 0.170, 0.172, 0.152]             # 갈래 끝의 높이(눈썹 언저리)
XP = [-0.5, -0.5, -0.5, 0.5, 0.5]                    # 끝이 치우친 쪽: 가르마에서 먼 쪽(쓸어 넘긴 머리)
def bang_len(col):
    i, x = col["i"], col["x"]; xp = XP[i]; far = (x < xp) == (xp < 0)      # far: 끝을 지나 가르마 반대쪽 경계로 가는 짧은 변
    t = (xp - x) / (xp + 1) if x < xp else (x - xp) / (1 - xp)
    zb = ZB[i] if x < xp else ZB[i + 1]
    zt = ZP[i] + (zb - ZP[i]) * t ** (1.7 if far else 1.15)
    pts, L = col["pts"], col["L"]; j0 = max(range(len(pts)), key=lambda j: pts[j].z)
    for j in range(max(1, j0), len(pts)):
        if pts[j].z <= zt:
            a = (pts[j - 1].z - zt) / max(1e-9, pts[j - 1].z - pts[j].z); return L[j - 1] + (L[j] - L[j - 1]) * a
    return L[-1]
BACK0 = min([col["back"] for c, col in enumerate(cols) if col["back"] is not None and cap[c] >= INF] or [EAR_A])      # 단발 맨 앞 줄
def width(i):
    c0, c1 = i * C, ((i + 1) % N) * C
    return (at(cols[c0]["pts"], cols[c0]["L"], med[c0] * 0.9) - at(cols[c1]["pts"], cols[c1]["L"], med[c1] * 0.9)).length
drop = [dropk[i] * min(width(i), 0.06) for i in range(N)]
Le = []
for c, col in enumerate(cols):
    i, x = col["i"], col["x"]
    e = med[c] * stag[i] - drop[i] * abs(x) ** 1.8
    if x == -1.0:
        p = (i - 1) % N; e = min(med[c] * stag[i] - drop[i], med[c] * stag[p] - drop[p])
    if i < NB: e = bang_len(col)
    if col["back"] is not None and cap[c] >= INF:      # 단발의 앞쪽 끝 모서리를 둥글게 굴린다(원호 모양으로 맨 앞 줄이 가장 짧다)
        uu = min(1.0, max(0.0, (col["back"] - BACK0) / 0.085)); e -= 0.112 * (1 - math.sqrt(1 - (1 - uu) ** 2))
    e = min(e, cap[c] - 0.0012 * abs(x) ** 1.8)
    Le.append(max(e, 0.25 * med[c]))
ratio = [1.0] * NC; slit_pairs = {}      # 귀에서 끊긴 짧은 줄과 귀 뒤로 길게 휘어 내려오는 줄이 맞닿는 자리
for c in range(NC):
    n = (c + 1) % NC
    for a, b in ((c, n), (n, c)):
        if cap[a] < INF and cap[b] >= INF and cols[b]["back"] is not None and Le[b] - Le[a] > 0.04:
            ratio[a] = Le[b] / Le[a]; slit_pairs[(c, n)] = a      # 짧은 줄은 긴 줄과 같은 간격으로 내려가다 제 끝에서 모인다 → 끝난 뒤로는 두 줄을 잇지 않는다
def fade(s, w):      # 정수리는 매끈하게 두고 골은 아래로 내려가며 나타난다(앞머리 쪽은 가르마 가까이에서부터)
    s0, s1 = 0.2 - 0.12 * w, 0.55 - 0.25 * w; t = min(1.0, max(0.0, (s - s0) / (s1 - s0))); return t * t * (3 - 2 * t)
def prof(x):      # 넓고 평평한 등, 좁은 골
    xx = max(-1.0, min(1.0, x + 0.12 * (1 - x * x)))
    return (1 - abs(xx) ** 3.2) ** 0.6

bm = bmesh.new(); colL = bm.verts.layers.float_color.new("Color")
def V(co, g):
    v = bm.verts.new(co); v[colL] = (g, g, g, 1.0); return v
OUT, INN, TIP = [], [], []; HUGLOG = []
for c, col in enumerate(cols):
    i, x = col["i"], col["x"]; outs, inns = [], []
    for j in range(M):
        s = min(1.0, (1 - (1 - j / (M - 1)) ** 1.5) * ratio[c])
        p = at(col["pts"], col["L"], s * Le[c]); d = (p - O).normalized()
        p = keep_out(p - d * SINK, MIN_OUT)
        hw = 1.0 if i < NB else max(0.0, 1 - min(c - NB * C + 1, NC - c) / 7.0)      # 앞머리 옆의 관자놀이 줄도 조금씩 따라 내려앉는다(앞머리만 내리면 그 사이에 턱이 진다)
        if hw > 0:      # 앞머리: 끝으로 갈수록 이마에 내려앉는다
            ds0, loc0, nor0 = signed(p); wt = sstep(HUG0, 0.85, s) * hw
            if ds0 > FACE_OUT: p = loc0 + nor0 * (ds0 + (FACE_OUT - ds0) * wt); HUGLOG.append((round(s, 2), ds0))
        rho = ((p - O) - A * (p - O).dot(A)).length
        h = min(hmax[i], 0.3 * rho * col["du"]) * prof(x) * (1 - 0.3 * sum(math.exp(-((x - x0) / 0.075) ** 2) for x0 in sub[i])) * fade(s, wbi[i]) * (1 - 0.4 * max(0.0, (s - 0.8) / 0.2) ** 2)
        o = p + d * h
        ds, loc, nor = signed(p)
        k = min(1.0, max(0.0, (ds - D1) / (D2 - D1))); k = k * k * (3 - 2 * k)
        kz = min(1.0, max(0.0, (OZ - 0.02 - p.z) / 0.05)); k *= kz * kz * (3 - 2 * kz)      # 머리통 위에서는 언제나 두피까지 채운다
        n_in = loc + nor * GAP if FILL else (loc + nor * GAP).lerp(p - d * T, k)      # FILL: 늘어진 단발도 속을 살갗(목·턱·귀 뒤)까지 채운다 → 머리와 얼굴 사이에 빈 공간이 보이지 않는다
        e = max(0.0, (s - 0.74) / 0.26)      # 끝에서만 둥글게 만다(일찍부터 말면 아래로 갈수록 뾰족하게 좁아진다)
        sh = (loc - p).normalized() * ((CURL + BOB_CURL * col["fl"]) * min(1.0, Le[c] / 0.35) ** 2 * e * e)      # 단발 끝이 턱선 쪽으로 말린다(짧은 앞머리는 거의 말리지 않는다)
        o, n_in = keep_out(o + sh, GAP + 0.004), keep_out(n_in + sh, GAP)
        dl, wl, ve, fe = ear_delta(p)
        if dl < 0.12 and wl > 0:      # 귀 둘레: 끊긴 자리에서 얇고(1cm) 멀어질수록 제 부피를 되찾는다 → 귀 위로 차양처럼 튀어나오지 않는다
            ta = sstep(0.0, EAR_UP, ve)      # 귀 위쪽은 완만하게, 귀 뒤·아래는 금방 제 부피로(정면에서 귀 뒤로 단발이 보인다)
            allow = 0.015 - 0.003 * ta + (4.0 - 2.0 * ta) * max(0.0, dl) + (1 - wl) * 0.2
            tf = sstep(0.0, 0.02, fe) * (1 - sstep(EAR_UP - 0.005, EAR_UP + 0.090, ve))      # 귀 앞으로 내려온 옆머리는 볼에 붙여 얇게(귀가 그 뒤로 보인다)
            allow += (min(0.019 + 0.015 * sstep(0.035, 0.10, fe), 0.010 + 0.6 * max(0.0, dl)) - allow) * tf      # 귀 바로 앞은 얇게, 눈 쪽으로 갈수록 도톰하게
            below = -EAR_LOBE - ve      # 귓불 아래의 단발은 누르지 않는다(목 쪽으로 끌려 들어가 앞쪽 변이 말린 대롱처럼 된다)
            allow += 0.3 * max(sstep(0.01, 0.06, below) * (1 - sstep(-0.005, 0.015, fe)), sstep(0.05, 0.08, below))
            allow += BOB_FL * gprof(ve) * col["fl"]      # 귀 위쪽에서도 옆 볼륨만큼은 눌리지 않게(여기서 눌리면 귀 높이 아래에서 갑자기 부풀어 층이 진다)
            do, lo, no = signed(o)
            if do > allow: o = lo + no * allow; n_in = lo + no * GAP
        if col["back"] is not None:      # 단발의 앞쪽 변은 납작하게(두꺼우면 변이 안으로 말린 띠처럼 보인다). 뒤로 갈수록 제 두께
            tmax = 0.008 + 1.5 * max(0.0, col["back"] - BACK0 - 0.004); wt = sstep(0.0, 0.05, -EAR_LOBE - ve); th = (o - n_in).length
            if th > tmax and wt > 0 and not FILL: n_in = o + (n_in - o) * (1 + (tmax / th - 1) * wt)
        wa = (1 - k) * (1.0 if FILL else sstep(0.0, 0.004, GAP + 0.004 - signed(n_in)[0]))      # 머리통·얼굴 위에 놓인 가닥인가(안쪽 면이 살갗에 닿아 있다)
        e0 = 0.78 - 0.16 * wa; e2 = max(0.0, (s - e0) / (1 - e0)); kk = math.sqrt(max(0.0, 1 - e2 * e2))
        mid = n_in + (o - n_in) * ((0.74 if FILL else 0.5) * (1 - wa) + 0.06 * wa)      # 얼굴 위에서 끝나는 가닥은 끝이 살갗에 내려앉는다(허공에서 둥글게 끝나면 얼굴과 머리 사이가 떠 보인다). 허공에 늘어진 단발 끝은 그대로 가운데로 모은다
        g = tone[i] * (0.86 + 0.14 * (1 - abs(x) ** 3)) * (0.9 + 0.1 * min(1.0, s / 0.15))
        if j == M - 1: TIP.append(V(mid, g))
        else:
            e3 = max(0.0, (s - 0.9) / 0.1) if FILL and wa < 0.5 else e2; ki = math.sqrt(max(0.0, 1 - e3 * e3))      # 늘어진 끝의 밑면은 끝선 가까이에서만 살갗을 떠난다(밑이 평평하게 막힌다)
            outs.append(V(mid + (o - mid) * kk, g)); inns.append(V(mid + (n_in - mid) * ki, 0.72))
    OUT.append(outs); INN.append(inns)
for _ in range(8):      # 안쪽 면 펴기: 턱·볼에 밀려 구겨진 자리가 겉으로 비쳐 보이지 않게
    new = {}
    for c in range(NC):
        for j in range(1, M - 1):
            nb = [INN[(c - 1) % NC][j].co, INN[(c + 1) % NC][j].co, INN[c][j - 1].co, INN[c][j + 1].co if j + 1 < M - 1 else TIP[c].co]
            nb = [q if (q - INN[c][j].co).length < 0.02 else INN[c][j].co for q in nb]      # 길이가 크게 다른 옆줄(귀에서 끊긴 줄과 긴 줄)은 서로 끌어당기지 않는다
            new[(c, j)] = INN[c][j].co * 0.4 + sum(nb, Vector()) * 0.15
    for (c, j), co in new.items(): INN[c][j].co = keep_out(co, GAP)
print('HUG bang stand-off before: s>=0.9 mean %.4f, s 0.5-0.6 mean %.4f' % (sum(d for a, d in HUGLOG if a >= 0.9) / max(1, sum(1 for a, d in HUGLOG if a >= 0.9)), sum(d for a, d in HUGLOG if 0.5 <= a <= 0.6) / max(1, sum(1 for a, d in HUGLOG if 0.5 <= a <= 0.6))))
top_o = V(sum((OUT[c][0].co for c in range(NC)), Vector()) / NC, 0.9)
top_i = V(sum((INN[c][0].co for c in range(NC)), Vector()) / NC, 0.72)
slits = 0; walled = set()
def face_once(key, vs):      # 양쪽이 다 갈라진 줄은 옆벽을 한 번만 만든다
    if key not in walled: walled.add(key); bm.faces.new(vs)
for c in range(NC):      # 귀에서 끊긴 줄 ↔ 길게 휘는 줄: 짧은 줄이 끝난 뒤로는 두 줄 사이를 잇지 않고 가른다(이으면 그 사이에 돛 같은 면이 생긴다)
    n = (c + 1) % NC
    j0 = None
    if (c, n) in slit_pairs:
        r = ratio[slit_pairs[(c, n)]]; j0 = min(M - 2, next(j for j in range(M) if (1 - (1 - j / (M - 1)) ** 1.5) * r >= 1.0))
    for j in range(M - 2):
        if j0 is None or j < j0:
            bm.faces.new((OUT[c][j], OUT[c][j + 1], OUT[n][j + 1], OUT[n][j]))
            bm.faces.new((INN[c][j], INN[n][j], INN[n][j + 1], INN[c][j + 1]))
        else:      # 갈라진 자리: 두 줄 각각 겉면과 안쪽 면을 잇는 옆벽으로 막는다
            face_once((c, j), (OUT[c][j], OUT[c][j + 1], INN[c][j + 1], INN[c][j]))
            face_once((n, j), (OUT[n][j + 1], OUT[n][j], INN[n][j], INN[n][j + 1]))
    if j0 is None:
        bm.faces.new((OUT[c][M - 2], TIP[c], TIP[n], OUT[n][M - 2]))
        bm.faces.new((INN[c][M - 2], INN[n][M - 2], TIP[n], TIP[c]))
    else:
        slits += 1
        bm.faces.new((OUT[c][j0], OUT[n][j0], INN[n][j0], INN[c][j0]))
        face_once((c, M), (OUT[c][M - 2], TIP[c], INN[c][M - 2])); face_once((n, M), (OUT[n][M - 2], INN[n][M - 2], TIP[n]))
    bm.faces.new((top_o, OUT[c][0], OUT[n][0])); bm.faces.new((top_i, INN[n][0], INN[c][0]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
print("HAIR verts", len(bm.verts), "clumps", N, "bangs dir", round(UB, 2), "slits", slits, "non-manifold edges", sum(1 for e in bm.edges if not e.is_manifold))
bm.transform(hair.matrix_world.inverted()); bm.to_mesh(hair.data); bm.free()
if EARS: hair.name = "hair_ears"      # 페이지는 이 이름을 보고 귀를 드러낸다
mesh = hair.data; mesh.color_attributes.active_color = mesh.color_attributes["Color"]
for p in mesh.polygons: p.use_smooth = True
def rough(mat, r, color=None):
    if mat and mat.node_tree:
        for n in mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Roughness"].default_value = r
                if color: n.inputs["Base Color"].default_value = color
rough(mesh.materials[0] if mesh.materials else None, 0.47)      # 그림처럼 매끈한 윤기

# ══ 옷: 흰 티 + 앞이 열린 재킷 + 셔츠 깃 ══
tee = bpy.data.materials.new("tee_fixed"); tee.use_nodes = True; rough(tee, 0.85, (0.93, 0.93, 0.91, 1.0))
hood = bust.data.materials[0]

# 목 둘레 고리(페이지의 원래 깃 고리)의 자리·기울기·크기: 옷은 모두 이 고리를 기준으로 만든다
P = np.array([list(collar.matrix_world @ v.co) for v in collar.data.vertices]); cc = P.mean(0)
w_, vecs = np.linalg.eigh(np.cov((P - cc).T)); n = Vector(vecs[:, 0]); n = n if n.dot(UP) > 0 else -n
cc = Vector(cc); e1 = (F - n * F.dot(n)).normalized(); e2 = n.cross(e1)
rel = [Vector(p) - cc for p in P]
r = max(abs(q.dot(n)) for q in rel) / 1.08
R1, R2 = max(abs(q.dot(e1)) for q in rel) - r, max(abs(q.dot(e2)) for q in rel) - 0.8 * r
print("NECK ring R1 %.3f R2 %.3f tube %.3f n %.2f %.2f %.2f" % (R1, R2, r, n.x, n.y, n.z))
def ring_pt(phi, rad_off, h):      # 목 둘레 타원 위의 점(phi=0이 앞)
    return cc + e1 * (math.cos(phi) * (R1 + rad_off)) + e2 * (math.sin(phi) * (R2 + rad_off * 0.9)) + n * h

# 몸통: 원래는 앞뒤로 얇은 타원체라 윗면이 목 아래 끝·깃 고리보다 4~10cm 낮아 목과 깃이 허공에 떠 보였다.
# 타원체에 '목 밑동을 감싸는 어깨·가슴'을 더한 한 덩어리로 다시 만든다(목은 이 덩어리 속으로 1~4cm 들어간다).
BP = [bust.matrix_world @ v.co for v in bust.data.vertices]
bmn = Vector([min(p[i] for p in BP) for i in range(3)]); bmx_ = Vector([max(p[i] for p in BP) for i in range(3)])
c0 = (bmn + bmx_) / 2; EA, EB, EC = (bmx_ - bmn) / 2
DN, HN, YA, YB, KR, KU = 0.026, 0.012, 0.55, 6.0, 0.030, 0.012      # 고리→목 거리(여유 포함) · 목 둘레에서의 높이(고리 평면 위) · 어깨 기울기(1차, 2차) · 가슴 모서리 굴림 · 타원체와 잇는 굴림
def drape(u, v):      # 목 둘레에서 바깥으로 흘러내리는 윗면의 높이(고리 평면 기준). 목 안쪽은 평평하다(살갗에 가려 안 보인다)
    m = math.hypot(u, v); rho = math.hypot(u / R1, v / R2)
    s = max(0.0, (m * (1 - 1 / rho) if rho > 1e-6 else -1.0) + DN)
    return HN - YA * s - YB * s * s
def smax(a, b, k): h = max(k - abs(a - b), 0.0) / k; return max(a, b) + h * h * k * 0.25
def f_body(p):      # 0보다 작으면 몸통 안
    q = p - c0; d = p - cc
    fe = (math.sqrt((q.x / EA) ** 2 + (q.y / EB) ** 2 + (q.z / EC) ** 2) - 1) * EC
    g = smax(d.dot(n) - drape(d.dot(e1), d.dot(e2)), (math.hypot(q.x / EA, q.y / EB) - 1) * EA, KR)      # 윗면 아래 ∩ 타원체의 바닥 윤곽 안(앞·뒤는 곧게 선 가슴·등)
    g = smax(g, -q.z, 0.005)
    return -smax(-fe, -g, KU)
NT, NP, NTOP, TH_TOP = 44, 72, 28, math.radians(78)      # 격자: 세로 44줄 × 둘레 72칸(96×128에서 줄임: 파일 크기). 목·어깨·가슴 윗부분(78°까지)에 28줄을 몰아 주고 밋밋한 아래쪽은 성기게
bb = bmesh.new(); rows = []
for i in range(NT + 1):
    th = TH_TOP * i / NTOP if i <= NTOP else TH_TOP + (math.pi - TH_TOP) * (i - NTOP) / (NT - NTOP); row = []
    for j in range(NP if 0 < i < NT else 1):
        ph = 2 * math.pi * j / NP; dr = Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
        t = 0.02
        while t < 0.6 and f_body(c0 + dr * (t + 0.004)) < 0: t += 0.004
        lo, hi = t, t + 0.004
        for _ in range(18):
            md = (lo + hi) / 2
            if f_body(c0 + dr * md) < 0: lo = md
            else: hi = md
        row.append(bb.verts.new(c0 + dr * lo))
    rows.append(row)
for i in range(NT):
    a_, b_ = rows[i], rows[i + 1]
    for j in range(NP):
        k = (j + 1) % NP
        if len(a_) == 1: bb.faces.new((a_[0], b_[j], b_[k]))
        elif len(b_) == 1: bb.faces.new((a_[j], b_[0], a_[k]))
        else: bb.faces.new((a_[j], b_[j], b_[k], a_[k]))
outward(bb)
print("BUST rebuilt: top z %.3f (was %.3f), verts %d" % (max(v.co.z for v in bb.verts), bmx_.z, len(bb.verts)))
bb.transform(bust.matrix_world.inverted()); bb.to_mesh(bust.data); bb.free()
for p in bust.data.polygons: p.use_smooth = True

jk = bust.copy(); jk.data = bust.data.copy(); jk.name = "bust_jacket"; bpy.context.scene.collection.objects.link(jk)
bust.name = "bust_tee"; bust.data.materials.clear(); bust.data.materials.append(tee)
jb = bmesh.new(); jb.from_mesh(jk.data); jb.transform(jk.matrix_world)
jc = c0.copy()
for v in jb.verts: v.co = jc + Vector(((v.co.x - jc.x) * 1.045, (v.co.y - jc.y) * 1.04, (v.co.z - jc.z) * 1.035))
bvh_j = BVHTree.FromBMesh(jb)      # 앞섶을 열기 전의 재킷 겉면: 깃을 이 위에 얹는다
JT = 0.007                         # 재킷 두께(바깥으로)
HALF = 0.050      # 재킷 앞섶이 열린 폭의 절반
for sgn in (1, -1):
    bmesh.ops.bisect_plane(jb, geom=jb.verts[:] + jb.edges[:] + jb.faces[:], plane_co=Vector((0, jc.y + sgn * HALF, 0)), plane_no=Vector((0, 1, 0)))
bmesh.ops.delete(jb, geom=[f for f in jb.faces if abs(f.calc_center_median().y - jc.y) < HALF and (f.calc_center_median().x - jc.x) * F.x > 0], context="FACES")
jb.transform(jk.matrix_world.inverted()); jb.to_mesh(jk.data); jb.free()
m = jk.modifiers.new("thick", "SOLIDIFY"); m.thickness = JT; m.offset = 1.0
for p in jk.data.polygons: p.use_smooth = True

def new_obj(name, bmx, mat):
    me = bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(bmx, faces=bmx.faces[:]); bmx.to_mesh(me); bmx.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); ob.parent = collar.parent; return ob
# 셔츠 깃: 재킷 겉면에 얹힌다(안쪽 끝은 목 쪽으로 조금 서고, 바깥 끝은 어깨·가슴 위에 닿는다). 예전에는 고리 평면에 뜬 원반이라 밑이 비어 보였다
SG, TG = 80, 10
CT, CLR, STAND = 0.006, 0.0008, 0.006      # 깃 두께 · 재킷과의 틈 · 안쪽 끝이 서는 높이
cb = bmesh.new(); grid = []; miss = 0
for a in range(SG + 1):
    row = []; hp = rp = None
    for b in range(TG + 1):
        t = b / TG; g0 = 0.10 + 0.42 * t ** 1.2      # 깃 앞쪽: 안쪽 끝은 모이고 바깥 끝은 벌어져 뾰족한 깃 끝이 된다
        phi = g0 + (2 * math.pi - 2 * g0) * a / SG; ro = r * (-0.62 + 1.75 * t)
        q = ring_pt(phi, ro, 0.0); hit = bvh_j.ray_cast(q + n * 0.15, -n)[0]
        if hit is not None: h = (hit - cc).dot(n) + JT + CT / 2 + CLR + STAND * (1 - t) ** 2
        else: h = hp - 0.7 * (ro - rp); miss += 1      # 몸통 윤곽 밖으로 나간 깃 끝은 앞 기울기대로 조금 처진다
        hp, rp = h, ro
        row.append(cb.verts.new(q + n * h))
    grid.append(row)
for a in range(SG):
    for b in range(TG): cb.faces.new((grid[a][b], grid[a + 1][b], grid[a + 1][b + 1], grid[a][b + 1]))
co = new_obj("collar_jacket", cb, hood)
m = co.modifiers.new("thick", "SOLIDIFY"); m.thickness = CT; m.offset = 0.0
# 흰 티의 목둘레 단: 목 살갗에 바로 붙여 두른다(목과 옷 사이가 비어 보이지 않게)
tb = bmesh.new(); rings = []; TB = 0.0058; nr = []
for a in range(64):
    phi = 2 * math.pi * a / 64; ctr = cc + n * (HN + 0.002); dp = (e1 * (math.cos(phi) * R1) + e2 * (math.sin(phi) * R2)).normalized()
    hit = bvh_s.ray_cast(ctr + dp * 0.25, -dp, 0.25)[0]
    rn = (hit - ctr).dot(dp) if hit is not None else 0.8 * math.hypot(math.cos(phi) * R1, math.sin(phi) * R2); nr.append(rn)
    ring = []
    for b in range(10):
        al = 2 * math.pi * b / 10
        ring.append(tb.verts.new(ctr + dp * (rn + 0.0025 + TB * math.cos(al)) + n * (TB * math.sin(al))))
    rings.append(ring)
for a in range(64):
    for b in range(10): tb.faces.new((rings[a][b], rings[(a + 1) % 64][b], rings[(a + 1) % 64][(b + 1) % 10], rings[a][(b + 1) % 10]))
new_obj("collar_tee", tb, tee)
print("COLLAR on jacket: rays missed %d · neck radius %.3f..%.3f (ring %.3f/%.3f)" % (miss, min(nr), max(nr), R1, R2))
bpy.data.objects.remove(collar)

# ══ 귀: 코드로 그린 귀(ref_ear)와 같은 자리·크기·기울기로 새로 빚는다. 물체 이름 ear_L · ear_R → 페이지가 코드 귀 대신 쓴다 ══
# 귀 좌표: x 뒤 · y 위 · z 바깥(귓바퀴가 향하는 쪽), 1 = 0.002 m. 테두리(ρ = 1)는 코드 귀와 같은 타원이라 머리카락·헤드폰이 맞춰 둔 자리가 그대로 맞는다.
# 귓바퀴(위·뒤 테두리를 따라 도는 굵은 말림) · 그 안쪽 골 · 맞은귓바퀴(안쪽 둔덕) · 귓구멍 앞 오목한 곳 · 귀구슬 · 귓불, 그리고 뒤에서 머리에 이어 붙는 뿌리.
import os as _os
EAR_U = 0.002
def _old_ear():      # 페이지의 earGeo()와 같은 점들(자리 맞추기용)
    pts = []
    for r in range(19):
        for t in range(64):
            rho = r / 18; th = t / 64 * 2 * math.pi; c, sn = math.cos(th), math.sin(th); deg = math.degrees(th - 2 * math.pi if th > math.pi else th)
            x = 16 * rho * c * (1 - 0.22 * max(0.0, -sn)); y = 24 * rho * sn
            wr = sstep(-105, -50, deg) * (1 - sstep(130, 178, deg)); wa = sstep(-75, -20, deg) * (1 - sstep(65, 120, deg)); edge = math.sqrt(1 - rho ** 10)
            bowl = math.exp(-((rho * c + 0.12) ** 2 + (rho * sn + 0.06) ** 2) / 0.16); groove = wr * math.exp(-((rho - 0.67) / 0.07) ** 2)
            zf = (2.4 * math.sqrt(max(0.0, 1 - rho ** 4)) + 4.2 * wr * math.exp(-((rho - 0.83) / 0.12) ** 2) + 2.3 * wa * math.exp(-((rho - 0.5) / 0.1) ** 2) - 1.5 * groove) * edge - 4.6 * bowl * (1 - rho ** 6)
            pts.append((x, y, zf))
            if r < 18: pts.append((x, y, -3.4 * math.sqrt(1 - rho * rho)))
    return np.array(pts) * EAR_U
_eo = next(o for o in ear_objs if sum(((o.matrix_world @ v.co) for v in o.data.vertices), Vector()).dot(LEFT) > 0)      # 캐릭터의 왼쪽 귀(코드에서 뒤집지 않은 쪽)
_eb = bmesh.new(); _eb.from_mesh(_eo.data); _eb.transform(_eo.matrix_world); _bvh_e = BVHTree.FromBMesh(_eb)
_Pw = np.array([v.co[:] for v in _eb.verts]); _c = _Pw.mean(0); _w, _v = np.linalg.eigh(np.cov((_Pw - _c).T))
_ey = _v[:, 2] * (1 if np.dot(_v[:, 2], UP[:]) > 0 else -1); _ez = _v[:, 0] * (1 if np.dot(_v[:, 0], LEFT[:]) > 0 else -1); _ex = np.cross(_ey, _ez)
ER_ = np.column_stack([_ex, _ey, _ez]); _S0 = _old_ear(); ET_ = _c - ER_ @ _S0.mean(0)
for _it in range(60):      # 코드 귀의 점들을 내보낸 귀 그물에 맞춰 돌리고 옮긴다(크기는 그대로)
    _Q = _S0 @ ER_.T + ET_; _N = np.array([_bvh_e.find_nearest(Vector(q))[0][:] for q in _Q])
    _ms, _mn = _S0.mean(0), _N.mean(0); _U, _s, _Vt = np.linalg.svd((_S0 - _ms).T @ (_N - _mn)); _D = np.diag([1.0, 1.0, float(np.sign(np.linalg.det(_Vt.T @ _U.T)))])
    ER_ = _Vt.T @ _D @ _U.T; ET_ = _mn - ER_ @ _ms
_ry, _rz = -0.85, -0.12      # 페이지가 귀를 놓는 기울기(ear.rotation). 세 축을 그대로 계산해 쓰면 맞추기가 테두리를 따라 미끄러질 일이 없다
_Ra = np.array([[math.cos(_ry), 0, math.sin(_ry)], [0, 1, 0], [-math.sin(_ry), 0, math.cos(_ry)]]) @ np.array([[math.cos(_rz), -math.sin(_rz), 0], [math.sin(_rz), math.cos(_rz), 0], [0, 0, 1]])
_Ra = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]) @ _Ra      # three.js 좌표(y 위) → 블렌더 좌표(z 위)
if float(np.abs(_Ra - ER_).max()) < 0.08:      # 맞춘 결과와 거의 같을 때만(머리가 돌아가 있지 않다는 뜻) 계산한 축으로 바꾸고, 자리는 테두리의 크기로 정한다
    ER_ = _Ra; _L = _Pw @ ER_
    ET_ = ER_ @ np.array([(_L[:, 0].max() + _L[:, 0].min()) / 2, (_L[:, 1].max() + _L[:, 1].min()) / 2, _L[:, 2].min() + 3.4 * EAR_U])
_Q = _S0 @ ER_.T + ET_; _err = float(np.sqrt(np.mean([(Vector(q) - _bvh_e.find_nearest(Vector(q))[0]).length_squared for q in _Q])))
def EW(x, y, z): return Vector(ER_ @ (np.array((x, y, z)) * EAR_U) + ET_)      # 귀 좌표 → 머리 좌표
EZ_ = Vector(ER_[:, 2]); EY_ = Vector(ER_[:, 1]); EX_ = Vector(ER_[:, 0])
print("EAR frame: fit error %.5f · back %s · up %s · out %s" % (_err, tuple(round(a, 2) for a in EX_), tuple(round(a, 2) for a in EY_), tuple(round(a, 2) for a in EZ_)))
def _lin(h): return tuple((((h >> s & 255) / 255 + 0.055) / 1.055) ** 2.4 if (h >> s & 255) / 255 > 0.04045 else (h >> s & 255) / 255 / 12.92 for s in (16, 8, 0))
E_IN, E_EB, E_EP = _lin(0xc98672), _lin(0xf0c4ae), _lin(0xf0a696)      # 오목한 곳 · 바탕 · 테두리와 귓불의 분홍
ERN, ETN = int(_os.environ.get("EAR_R", "30")), int(_os.environ.get("EAR_T", "80"))
E_KG, E_KW, E_KP = float(_os.environ.get("EAR_KG", "0.85")), float(_os.environ.get("EAR_KW", "0.55")), float(_os.environ.get("EAR_KP", "0.5"))      # 골 · 귓바퀴 안쪽 벽 · 분홍의 세기
E_HX, E_HC, E_HW = float(_os.environ.get("EAR_HX", "5.0")), 0.86, 0.118      # 귓바퀴 말림의 높이 · 가운데 · 안쪽 벽까지의 폭
def ear_pt(rho, th):
    c, sn = math.cos(th), math.sin(th); u, w = rho * c, rho * sn; deg = math.degrees(th - 2 * math.pi if th > math.pi else th)
    x = 16 * u * (1 - 0.22 * max(0.0, -sn)); y = 24 * w
    wr = sstep(-118, -62, deg) * (1 - sstep(126, 172, deg)); edge = math.sqrt(max(0.0, 1 - rho ** 10))
    hx = 1.0 if rho >= E_HC else math.sqrt(max(0.0, 1 - ((E_HC - rho) / E_HW) ** 2))      # 안쪽은 둥근 대롱의 벽처럼 서서 골과 또렷이 갈린다
    gv = wr * math.exp(-((rho - 0.69) / 0.07) ** 2)
    ra = 0.50 + 0.05 * sstep(20, 95, deg); wa = sstep(-80, -32, deg) * (1 - sstep(72, 120, deg)); ah = wa * math.exp(-((rho - ra) / 0.085) ** 2)
    bowl = math.exp(-((u + 0.14) ** 2 + (w + 0.05) ** 2) / 0.125)
    tg = math.exp(-(((u + 0.80) / 0.15) ** 2 + ((w + 0.04) / 0.20) ** 2)); at = math.exp(-(((u + 0.10) / 0.15) ** 2 + ((w + 0.50) / 0.12) ** 2))
    lb = math.exp(-(((u - 0.02) / 0.30) ** 2 + ((w + 0.78) / 0.24) ** 2))
    zf = (2.2 * math.sqrt(max(0.0, 1 - rho ** 4)) + E_HX * wr * hx + 2.9 * ah - 1.4 * gv + 3.2 * tg + 2.0 * at + 1.5 * lb) * edge - 5.4 * bowl * (1 - rho ** 6)
    k = min(1.0, 0.95 * bowl + E_KG * gv + E_KW * wr * math.exp(-((rho - (E_HC - E_HW)) / 0.04) ** 2)); kp = E_KP * max(wr * hx * edge * sstep(0.80, 0.90, rho), lb)
    col = tuple((E_EB[i] + (E_EP[i] - E_EB[i]) * kp) * (1 - k) + E_IN[i] * k for i in range(3))
    return x, y, zf, col
def ear_back(rho, th, x, y):      # 뒷면: 테두리는 얇은 살, 가운데는 머리까지 내려가는 뿌리
    p = EW(x, y, 0.0); d = signed(p)[0]; dep = 0.0
    if d > 0:
        h = bvh_s.ray_cast(p, -EZ_, 0.08); dep = (h[3] if h[0] is not None else 0.0) / EAR_U
    m = 1 - sstep(0.40, 0.82, rho); thin = 3.0 * math.sqrt(max(0.0, 1 - rho * rho))
    return -(thin + (max(thin, min(30.0, dep + 1.5)) - thin) * m), m
ear_new = []
for _mir, _nm in ((False, "ear_L"), (True, "ear_R")):
    eb2 = bmesh.new(); cl = eb2.verts.layers.float_color.new("Color"); X = (lambda p: Vector((p.x, -p.y, p.z))) if _mir else (lambda p: p)
    def _v(x, y, z, col):
        v = eb2.verts.new(X(EW(x, y, z))); v[cl] = (col[0], col[1], col[2], 1.0); return v
    fr, bk_ = [], []
    for r in range(ERN + 1):
        rho = r / ERN; rowf, rowb = [], []
        for t in range(ETN if r else 1):
            th = t / ETN * 2 * math.pi; x, y, zf, col = ear_pt(rho, th); rowf.append(_v(x, y, zf, col))
            if r < ERN:
                zb, m = ear_back(rho, th, x, y); rowb.append(_v(x, y, zb, tuple(E_EB[i] * (1 - 0.30 * m) + E_IN[i] * 0.30 * m for i in range(3))))
        fr.append(rowf); bk_.append(rowb if r < ERN else rowf)
    for r in range(ERN):
        for t in range(ETN):
            t1 = (t + 1) % ETN
            if r == 0: eb2.faces.new((fr[0][0], fr[1][t], fr[1][t1])); eb2.faces.new((bk_[0][0], bk_[1][t1], bk_[1][t]))
            else: eb2.faces.new((fr[r][t], fr[r + 1][t], fr[r + 1][t1], fr[r][t1])); eb2.faces.new((bk_[r][t], bk_[r][t1], bk_[r + 1][t1], bk_[r + 1][t]))
    bmesh.ops.recalc_face_normals(eb2, faces=eb2.faces[:]); ear_new.append([v.co.copy() for v in eb2.verts])
    me = bpy.data.meshes.new(_nm); eb2.to_mesh(me); _nv = len(eb2.verts); eb2.free()
    for p in me.polygons: p.use_smooth = True
    me.color_attributes.active_color = me.color_attributes["Color"]; me.color_attributes.render_color_index = me.color_attributes.active_color_index      # 내보내기는 렌더용으로 고른 색을 쓴다
    mt = bpy.data.materials.new("ear_skin"); mt.use_nodes = True; rough(mt, 0.72, (0.87, 0.55, 0.42, 1.0)); me.materials.append(mt)
    ob = bpy.data.objects.new(_nm, me); bpy.context.scene.collection.objects.link(ob); ob.parent = hair.parent
    print("EAR mesh", _nm, "verts", _nv)

# ══ 헤드폰(꾸미기 2번): 블렌더 머리에 맞춰 만든다. 물체 이름 acc2_* → 페이지이 꾸미기에서 헤드폰을 골랐을 때만 보여 준다 ══
# 귀덮개: 귀를 다 덮는 타원. 머리 쪽 쿠션(산호색) + 둥근 겉판(짙은 색) + 겉판 위의 가는 테(산호색) + 가운데 이음쇠.
# 머리띠: 귀덮개 가운데에서 올라와 머리카락 겉면을 따라 정수리를 넘는 납작한 띠(짙은 색) + 그 밑의 쿠션(산호색).
import os as _os
HP_TILT = math.radians(float(_os.environ.get("HP_TILT", "22")))      # 머리띠가 정수리 쪽에서 앞으로 기운 정도(정면에서 띠가 보이게)
hb_ = bmesh.new(); hb_.from_mesh(hair.data); hb_.transform(hair.matrix_world); bvh_hair = BVHTree.FromBMesh(hb_)
EARV = []; SURF = [bvh_hair, bvh_s]
for o in ear_objs:
    eb = bmesh.new(); eb.from_mesh(o.data); eb.transform(o.matrix_world); SURF.append(BVHTree.FromBMesh(eb)); EARV.append([v.co.copy() for v in eb.verts])
def surf(origin, direction, dist=0.5):      # 바깥에서 안쪽으로 쏘아 가장 먼저 닿는 겉면(머리카락·살갗·귀)까지의 거리
    best = None
    for b in SURF:
        h = b.ray_cast(origin, direction, dist)
        if h[0] is not None and (best is None or h[3] < best): best = h[3]
    return best
def sm3(v): return v * v * (3 - 2 * v)
bf, bc = bmesh.new(), bmesh.new()      # 짙은 틀 · 산호색 쿠션
def revolve(bm, ctr, n, u, w, a, b, prof, segs=44):      # prof: (반지름 비율, 높이) 목록. 비율 0은 한 점으로 닫는다
    rings = []
    for rho, h in prof:
        if rho <= 1e-6: rings.append([bm.verts.new(ctr + n * h)])
        else: rings.append([bm.verts.new(ctr + (u * (a * math.cos(2 * math.pi * k / segs)) + w * (b * math.sin(2 * math.pi * k / segs))) * rho + n * h) for k in range(segs)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(segs):
            k1 = (k + 1) % segs
            if len(r0) == 1 and len(r1) == 1: continue
            if len(r0) == 1: bm.faces.new((r0[0], r1[k], r1[k1]))
            elif len(r1) == 1: bm.faces.new((r0[k], r1[0], r0[k1]))
            else: bm.faces.new((r0[k], r1[k], r1[k1], r0[k1]))
def torus(bm, ctr, n, u, w, a, b, minor, squash, segs=44, msegs=12):
    rings = []
    for k in range(segs):
        t = 2 * math.pi * k / segs; c = ctr + u * (a * math.cos(t)) + w * (b * math.sin(t)); rd = (u * (b * math.cos(t)) + w * (a * math.sin(t))).normalized()
        rings.append([bm.verts.new(c + rd * (minor * math.cos(2 * math.pi * s / msegs)) + n * (minor * squash * math.sin(2 * math.pi * s / msegs))) for s in range(msegs)])
    for k in range(segs):
        for s in range(msegs): bm.faces.new((rings[k][s], rings[(k + 1) % segs][s], rings[(k + 1) % segs][(s + 1) % msegs], rings[k][(s + 1) % msegs]))
def sweep(bm, pts, ws, ts, B, sec=16):      # 납작한 띠: 점들을 따라 둥근 네모 단면을 민다(B: 띠의 폭 방향)
    rings = []
    for i, p in enumerate(pts):
        T = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); Nn = T.cross(B).normalized(); ring = []
        for s in range(sec):
            al = 2 * math.pi * (s + 0.5) / sec; cx, sy = math.cos(al), math.sin(al)
            ring.append(bm.verts.new(p + B * (ws[i] / 2 * math.copysign(abs(cx) ** 0.35, cx)) + Nn * (ts[i] / 2 * math.copysign(abs(sy) ** 0.6, sy))))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for s in range(sec): bm.faces.new((r0[s], r1[s], r1[(s + 1) % sec], r0[(s + 1) % sec]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1])
EC = [sum(vs, Vector()) / len(vs) for vs in EARV]
AX = (EC[0] - EC[1]).normalized(); AX = AX if AX.dot(LEFT) > 0 else -AX      # 두 귀를 잇는 축(캐릭터의 왼쪽이 +)
C0h = (EC[0] + EC[1]) / 2
Uf = (F - AX * F.dot(AX)).normalized(); Wu = AX.cross(Uf); Wu = Wu if Wu.dot(UP) > 0 else -Wu      # 귀덮개 평면의 앞쪽·위쪽
tops = {}
for vs in EARV:
    c = sum(vs, Vector()) / len(vs); sg = 1.0 if (c - C0h).dot(AX) > 0 else -1.0; n0 = AX * sg
    fu = [(v - c).dot(Uf) for v in vs]; fw = [(v - c).dot(Wu) for v in vs]
    cc_ = c + Uf * ((max(fu) + min(fu)) / 2) + Wu * ((max(fw) + min(fw)) / 2)      # 귀 한가운데(옆에서 본 평면)
    a = min(0.050, max(0.036, (max(fu) - min(fu)) / 2 + 0.009)); b = min(0.058, max(0.043, (max(fw) - min(fw)) / 2 + 0.009))      # 귀를 다 덮는 크기
    # 쿠션이 닿는 면: 쿠션 둘레를 따라 머리 겉면까지의 거리를 재어 평면을 맞춘다(뒤통수 쪽 머리카락이 더 불룩하므로 귀덮개가 그만큼 돌아앉는다)
    S = []
    for k in range(32):
        t = 2 * math.pi * k / 32; x, y = 0.80 * a * math.cos(t), 0.80 * b * math.sin(t)
        d = surf(cc_ + Uf * x + Wu * y + n0 * 0.25, -n0)
        if d is not None: S.append((x, y, ((cc_ - C0h).dot(n0) + 0.25) - d))
    Ar = np.array([[x, y, 1.0] for x, y, _ in S]); gx, gy, l0 = np.linalg.lstsq(Ar, np.array([l for *_, l in S]), rcond=None)[0]
    lim = math.tan(math.radians(16)); gx, gy = max(-lim, min(lim, gx)), max(-lim, min(lim, gy))
    HP_PCT = float(_os.environ.get("HP_PCT", "0.70")); res = sorted(l - (gx * x + gy * y) for x, y, l in S); l0 = res[int(len(res) * HP_PCT)] - 0.0015      # 둘레의 대부분이 머리카락 위에 얹히게(낮추면 귀덮개가 머리카락에 묻혀 정면에서 안 보인다)
    n = (n0 - Uf * gx - Wu * gy).normalized(); u = (Uf - n * Uf.dot(n)).normalized(); w = n.cross(u); w = w if w.dot(UP) > 0 else -w
    Pc = cc_ + n0 * (l0 - (cc_ - C0h).dot(n0))      # 쿠션이 닿는 면의 한가운데
    emax = max((v - Pc).dot(n) for v in vs)      # 귀가 이 면 밖으로 나온 높이
    HB = 0.011; D = max(float(_os.environ.get("HP_D", "0.027")), emax - HB + 0.006)      # 겉판 밑 높이 · 겉판 두께(귀가 뚫고 나오지 않게)
    torus(bc, Pc + n * 0.006, n, u, w, 0.80 * a, 0.80 * b, 0.0115, 0.82)      # 쿠션
    prof = [(0.0, HB - 0.003), (0.80, HB - 0.003), (0.955, HB - 0.001), (1.0, HB + 0.16 * D)]
    for k in range(1, 13):
        ph = math.pi / 2 * k / 13; prof.append((math.cos(ph) ** 0.5, HB + 0.16 * D + 0.84 * D * math.sin(ph) ** 0.78))
    prof.append((0.0, HB + D)); revolve(bf, Pc, n, u, w, a, b, prof)      # 겉판
    ph = math.acos(0.60 ** 2); torus(bc, Pc + n * (HB + 0.16 * D + 0.84 * D * math.sin(ph) ** 0.78 + 0.0004), n, u, w, 0.60 * a, 0.60 * b, 0.0023, 1.0, 44, 8)      # 겉판 위의 가는 테
    top = HB + D; revolve(bf, Pc, n, u, w, 0.0105, 0.0105, [(0.0, top - 0.004), (1.0, top - 0.004), (1.0, top + 0.0032), (0.86, top + 0.0048), (0.0, top + 0.0048)], 28)      # 가운데 이음쇠
    tops[sg] = Pc + n * (top + 0.0030)
    print("HEADPHONE cup %+d: oval %.3f x %.3f · tilt %.1f deg · ear out %.3f · shell depth %.3f · gap under the pad up to %.4f · pressed into hair up to %.4f" % (sg, a, b, math.degrees(math.acos(max(-1, min(1, n.dot(n0))))), emax, D, res[int(len(res) * HP_PCT)] - 0.0015 - res[0], res[-1] - res[int(len(res) * HP_PCT)] + 0.0015))
# 머리띠
AL, AR = tops[1.0], tops[-1.0]; Cb = (AL + AR) / 2; el = (AL - AR).normalized(); ZC = (AL - AR).length / 2
Up0 = (UP - el * UP.dot(el)).normalized(); Fp = el.cross(Up0); Fp = Fp if Fp.dot(F) > 0 else -Fp
Upt = (Up0 * math.cos(HP_TILT) + Fp * math.sin(HP_TILT)).normalized(); Nb = el.cross(Upt).normalized()
NTH = 96; BW, BT, PT = 0.025, 0.0050, 0.0068; rs = []
for i in range(NTH + 1):
    th = math.pi * i / NTH; d = el * math.cos(th) + Upt * math.sin(th); best = None
    for o in (-BW / 2, 0.0, BW / 2):
        dd = surf(Cb + Nb * o + d * 0.4, -d, 0.4)
        if dd is not None and (best is None or 0.4 - dd > best): best = 0.4 - dd
    rs.append(best)
for i in range(NTH + 1):
    if rs[i] is None:
        a_ = next((rs[j] for j in range(i, -1, -1) if rs[j] is not None), None); b_ = next((rs[j] for j in range(i, NTH + 1) if rs[j] is not None), None); rs[i] = max(x for x in (a_, b_) if x is not None)
raw = rs[:]
for _ in range(3):
    c_ = rs[:]
    for i in range(1, NTH): rs[i] = max(c_[i], (c_[i - 1] + 2 * c_[i] + c_[i + 1]) / 4)
pts, ws, ts, ppts, pws, pts_t, rr_ = [], [], [], [], [], [], []
for i in range(NTH + 1):
    sn = math.sin(math.pi * i / NTH); k = sm3(min(1.0, sn / 0.52))
    r = ZC + (rs[i] + PT - 0.0015 + BT / 2 - ZC) * k      # 귀덮개 가운데에서 시작해 머리카락 겉면(+쿠션 두께)으로 옮겨 간다
    if sn > 0.46: r = max(r, raw[i] + 0.0025 + BT / 2)
    rr_.append(r)
for _ in range(6):
    c_ = rr_[:]
    for i in range(1, NTH): rr_[i] = max(c_[i], (c_[i - 1] + 2 * c_[i] + c_[i + 1]) / 4)
for i in range(NTH + 1):
    th = math.pi * i / NTH; sn = math.sin(th); d = el * math.cos(th) + Upt * sn; k = sm3(min(1.0, sn / 0.52)); r = rr_[i]
    pts.append(Cb + d * r); ws.append(0.0135 + (BW - 0.0135) * k); ts.append(BT)
    f = sm3(max(0.0, min(1.0, (sn - 0.60) / 0.16)))
    if f > 0.02: ppts.append(Cb + d * (r - BT / 2 - PT * f / 2 + 0.0008)); pws.append(0.0195 * (0.55 + 0.45 * f)); pts_t.append(PT * f)
sweep(bf, pts, ws, ts, Nb); sweep(bc, ppts, pws, pts_t, Nb)
print("HEADPHONE band: span %.3f · crown height %.3f above the ear line · hair radius %.3f..%.3f · tilt %.0f deg" % (2 * ZC, max((p - Cb).dot(Upt) for p in pts), min(raw), max(raw), math.degrees(HP_TILT)))
for bmx, nm, col in ((bf, "acc2_frame", (0.024, 0.020, 0.017, 1.0)), (bc, "acc2_cup", (0.89, 0.37, 0.28, 1.0))):
    bmesh.ops.recalc_face_normals(bmx, faces=bmx.faces[:]); me = bpy.data.meshes.new(nm); bmx.to_mesh(me); nv = len(bmx.verts); bmx.free()
    for p in me.polygons: p.use_smooth = True
    mt = bpy.data.materials.new(nm.replace("acc2", "acc")); mt.use_nodes = True; rough(mt, 0.5, col); me.materials.append(mt)
    ob = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(ob); ob.parent = hair.parent
    print("HEADPHONE mesh", nm, "verts", nv)

# ══ 안경(꾸미기 1번): 블렌더 얼굴에 맞춰 만든다. 물체 이름 acc1_* ══
# 둥근 테 두 개(눈보다 넉넉하게) + 코걸이 + 테 바깥 위쪽의 이음쇠에서 귀 위까지 머리 옆면을 따라가는 다리. 한쪽을 만들고 좌우로 뒤집어 쓴다.
G_A, G_B, G_P = float(_os.environ.get("GL_A", "0.039")), float(_os.environ.get("GL_B", "0.037")), 2.5      # 테의 반폭·반높이, 둥근 정도(2 = 타원)
G_GAP = float(_os.environ.get("GL_GAP", "0.0032"))      # 테 가운데 선과 살갗 사이
bg = bmesh.new()
MIR = lambda p: Vector((p.x, -p.y, p.z))
def loop_tube(bm, pts, nrm, rr, ra, msegs=10):      # 닫힌 고리. rr: 고리 평면 안에서의 굵기, ra: 평면에 수직인 쪽 굵기
    n_ = len(pts); rings = []
    for k in range(n_):
        t = (pts[(k + 1) % n_] - pts[k - 1]).normalized(); rd = t.cross(nrm).normalized()
        rings.append([bm.verts.new(pts[k] + rd * (rr * math.cos(2 * math.pi * s / msegs)) + nrm * (ra * math.sin(2 * math.pi * s / msegs))) for s in range(msegs)])
    for k in range(n_):
        for s in range(msegs): bm.faces.new((rings[k][s], rings[(k + 1) % n_][s], rings[(k + 1) % n_][(s + 1) % msegs], rings[k][(s + 1) % msegs]))
EYB = []
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.lower().startswith("ref_face"):
        P_ = [o.matrix_world @ v.co for v in o.data.vertices]; c_ = sum(P_, Vector()) / len(P_)
        if c_.dot(F) > 0.03: EYB.append((len(P_), o, P_))
EYB.sort(key=lambda e: -e[0])
eyeP = next(P_ for _n, _o, P_ in EYB[:2] if (sum(P_, Vector()) / len(P_)).dot(LEFT) > 0)
FS = [bvh_s]
for _n, o, _P in EYB:
    eb = bmesh.new(); eb.from_mesh(o.data); eb.transform(o.matrix_world); FS.append(BVHTree.FromBMesh(eb))
def fsurf(origin, direction, dist):      # 살갗·눈까지의 거리
    best = None
    for b in FS:
        h = b.ray_cast(origin, direction, dist)
        if h[0] is not None and (best is None or h[3] < best): best = h[3]
    return best
_ef, _el, _eu = [p.dot(F) for p in eyeP], [p.dot(LEFT) for p in eyeP], [p.dot(UP) for p in eyeP]
c0 = F * max(_ef) + LEFT * ((max(_el) + min(_el)) / 2 + float(_os.environ.get("GL_OUT", "0.003"))) + UP * ((max(_eu) + min(_eu)) / 2 + float(_os.environ.get("GL_UP", "-0.002")))
def rim_xy(t):
    cs, sn = math.cos(t), math.sin(t); return G_A * math.copysign(abs(cs) ** (2 / G_P), cs), G_B * math.copysign(abs(sn) ** (2 / G_P), sn)
NRIM = 72; S = []
for k in range(NRIM):
    x, y = rim_xy(2 * math.pi * k / NRIM); d = fsurf(c0 + LEFT * x + UP * y + F * 0.15, -F, 0.4)
    if d is not None: S.append((x, y, 0.15 - d, k))
Ar = np.array([[x, y, 1.0] for x, y, _l, _k in S]); gx, gy, l0 = np.linalg.lstsq(Ar, np.array([l for _x, _y, l, _k in S]), rcond=None)[0]
gx = max(-math.tan(math.radians(float(_os.environ.get("GL_WRAP", "10")))), min(0.0, gx)); gy = max(-math.tan(math.radians(float(_os.environ.get("GL_BACK", "4")))), min(math.tan(math.radians(8)), gy))      # 볼이 눈썹뼈보다 나와 있어 위가 뒤로 눕는다: 조금만 허용
res = [(l - (gx * x + gy * y), k) for x, y, l, k in S]; l0 = max(r for r, _k in res) + G_GAP
gn = (F - LEFT * gx - UP * gy).normalized(); gu = (LEFT - gn * LEFT.dot(gn)).normalized(); gw = gn.cross(gu); gw = gw if gw.dot(UP) > 0 else -gw
Pc = c0 + F * l0
RR, RA = 0.0025, 0.0021
for _ in range(30):      # 기운 평면에서 다시 재어, 테가 살갗에 닿으면 앞으로 뺀다
    rim = [Pc + gu * x + gw * y for x, y in (rim_xy(2 * math.pi * k / NRIM) for k in range(NRIM))]
    if min(signed(p)[0] for p in rim) >= RA + 0.0010: break
    Pc = Pc + gn * 0.0008
print("GLASSES lens: %.3f x %.3f · wrap %.1f deg · tilt %.1f deg · %.4f in front of the eye · rim to skin %.4f..%.4f · tightest at %d deg" % (
    2 * G_A, 2 * G_B, math.degrees(math.atan(-gx)), math.degrees(math.atan(gy)), (Pc - c0).dot(F), min(signed(p)[0] for p in rim), max(signed(p)[0] for p in rim), max(res)[1] * 360 // NRIM))
GSW = []      # (점들, 폭들, 두께들, 폭 방향)
# 코걸이: 두 테의 안쪽 위를 콧등 앞으로 살짝 솟은 곡선으로 잇는다
_x, _y = rim_xy(math.pi - 0.42); A_ = Pc + gu * _x + gw * _y; B_ = MIR(A_); Mb = (A_ + B_) / 2 + UP * 0.0028
for _ in range(60):
    if signed(Mb)[0] >= 0.0045: break
    Mb = Mb + F * 0.0008
Cq = Mb * 2 - (A_ + B_) / 2; bpts = []
for i in range(13):
    t = i / 12; p = A_ * (1 - t) ** 2 + Cq * (2 * (1 - t) * t) + B_ * t ** 2
    for _ in range(40):
        if i in (0, 12) or signed(p)[0] >= 0.0032: break
        p = p + F * 0.0006
    bpts.append(p)
bridge = (bpts, [0.0030] * 13, [0.0036] * 13, F)
# 다리: 이음쇠 → 귀 위. 머리 옆면(살갗)을 따라가므로 옆머리 밑으로 들어간다
_x, _y = rim_xy(0.62); H0 = Pc + gu * _x + gw * _y; H1 = H0 + gu * 0.0052 - gn * 0.0012
earL = ear_new[0]      # 새로 빚은 왼쪽 귀
f0, f1 = H1.dot(F), max(v.dot(F) for v in earL) - 0.016; z0, z1 = H1.dot(UP), max(v.dot(UP) for v in earL) + float(_os.environ.get('GL_REST', '0.0030')); lat0 = H1.dot(LEFT)
def side_lat(f, z):
    h = bvh_s.ray_cast(F * f + LEFT * 0.4 + UP * z, -LEFT, 0.4); return (0.4 - h[3]) if h[0] is not None else 0.0
NT = 30; tf, tz, tl = [], [], []
for i in range(1, NT + 1):
    s = i / NT; tf.append(f0 + (f1 - f0) * s); tz.append(z0 + (z1 - z0) * sm3(s)); tl.append(max(lat0, side_lat(tf[-1], tz[-1]) + 0.0036))
for df, dz in ((-0.004, -0.0012), (-0.0085, -0.0045), (-0.0125, -0.0095), (-0.0155, -0.0155), (-0.0175, -0.0220), (-0.0185, -0.0280)):      # 귀 위를 넘은 끝은 머리에 붙어 귓바퀴 뒤로 내려간다(옆에서는 귀에 가린다)
    tf.append(f1 + df); tz.append(z1 + dz); tl.append(side_lat(tf[-1], tz[-1]) + 0.0036)
for _ in range(3):
    c_ = tl[:]
    for i in range(1, len(tl) - 1): tl[i] = max(c_[i], (c_[i - 1] + 2 * c_[i] + c_[i + 1]) / 4)
tpts = [H0, H1] + [F * f + LEFT * l + UP * z for f, z, l in zip(tf, tz, tl)]
tws = [0.0050 + (0.0034 - 0.0050) * sm3(min(1.0, i / 8)) for i in range(len(tpts))]
print("GLASSES temple: hinge at f %.3f z %.3f lat %.3f → ear f %.3f z %.3f · lateral %.3f..%.3f" % (f0, z0, lat0, f1, z1, min(tl), max(tl)))
for mir in (False, True):
    X = MIR if mir else (lambda p: p)
    loop_tube(bg, [X(p) for p in rim], X(gn), RR, RA)
    sweep(bg, [X(p) for p in tpts], tws, [0.0022] * len(tpts), UP, 12)
sweep(bg, bridge[0], bridge[1], bridge[2], bridge[3], 12)
# 렌즈: 테 안을 채우는 얇은 판(앞으로 살짝 볼록). 가장자리는 테 속에 묻힌다. 물체 이름 acc1_lens → 페이지가 비치는 재질을 입힌다
bl, bp = bmesh.new(), bmesh.new(); LD, NLR = 0.0016, 5; _rxy = [rim_xy(2 * math.pi * k / NRIM) for k in range(NRIM)]
for mir in (False, True):
    X = MIR if mir else (lambda p: p)
    lr = [[bl.verts.new(X(Pc + gn * LD))]] + [[bl.verts.new(X(Pc + gu * (x * j / NLR) + gw * (y * j / NLR) + gn * (LD * (1 - (j / NLR) ** 2)))) for x, y in _rxy] for j in range(1, NLR + 1)]
    for k in range(NRIM):
        k1 = (k + 1) % NRIM; bl.faces.new((lr[0][0], lr[1][k], lr[1][k1]))
        for j in range(1, NLR): bl.faces.new((lr[j][k], lr[j + 1][k], lr[j + 1][k1], lr[j][k1]))
# 코받침: 테 안쪽 아래에서 가는 받침 다리가 뒤로 나와, 콧등 옆 살갗에 얹히는 작은 판을 잡는다
_x, _y = rim_xy(math.pi + float(_os.environ.get("GL_PAD_T", "0.62"))); Ap = Pc + gu * _x + gw * _y - gn * (RA * 0.6)
_q = Ap - gu * float(_os.environ.get("GL_PAD_IN", "0.0045")) - UP * 0.001; _d, _loc, _nor = signed(_q)
PADC = _loc + _nor * 0.0013; pw = (UP - _nor * UP.dot(_nor)).normalized(); pu = _nor.cross(pw)
arm = [Ap * (1 - t) ** 2 + (Ap - gn * ((Ap - PADC).dot(gn) * 0.75)) * (2 * (1 - t) * t) + (PADC + _nor * 0.0010) * t ** 2 for t in (i / 8 for i in range(9))]
print("GLASSES pad: rim to skin %.4f · arm length %.4f · pad at f %.3f lat %.3f z %.3f" % (_d, sum((b - a).length for a, b in zip(arm, arm[1:])), PADC.dot(F), PADC.dot(LEFT), PADC.dot(UP)))
for mir in (False, True):
    X = MIR if mir else (lambda p: p); Xd = (lambda d: Vector((d.x, -d.y, d.z))) if mir else (lambda d: d)
    sweep(bg, [X(p) for p in arm], [0.0013] * len(arm), [0.0013] * len(arm), UP, 8)
    revolve(bp, X(PADC), Xd(_nor), Xd(pu), Xd(pw), 0.0032, 0.0052, [(0.0, -0.0011), (0.55, -0.0010), (0.92, -0.0005), (1.0, 0.0), (0.92, 0.0005), (0.55, 0.0010), (0.0, 0.0011)], 20)

# ══ 학사모(꾸미기 3번): 머리카락 겉면에 맞춰 눌러쓴 모자. 물체 이름 acc3_* ══
# 머리를 감싸는 통(머리카락 둘레를 따라감) + 네모난 판(모서리가 앞을 향함) + 가운데 단추 + 옆 모서리로 넘어가 머리카락을 타고 늘어지는 술.
CAP_TILT = math.radians(float(_os.environ.get("CAP_TILT", "15"))); CAP_D = float(_os.environ.get("CAP_D", "0.048"))
bk, bo = bmesh.new(), bmesh.new()      # 짙은 남색 · 금색
Ac = (UP * math.cos(CAP_TILT) + F * math.sin(CAP_TILT)).normalized(); Uc = (F - Ac * F.dot(Ac)).normalized(); Vc = Ac.cross(Uc); Vc = Vc if Vc.dot(LEFT) > 0 else -Vc
HV = [hair.matrix_world @ v.co for v in hair.data.vertices]; ctop = max(p.dot(Ac) for p in HV)
_nu = [p.dot(Uc) for p in HV if p.dot(Ac) > ctop - CAP_D]; cu = (max(_nu) + min(_nu)) / 2
def cax(h): return Ac * h + Uc * cu
NS, NL = 64, 7; hs = [ctop - CAP_D + j * (CAP_D + 0.004) / (NL - 1) for j in range(NL)]; rr2 = []
for k in range(NS):
    d_ = Uc * math.cos(2 * math.pi * k / NS) + Vc * math.sin(2 * math.pi * k / NS); row = []
    for h in hs:
        dd = surf(cax(h) + d_ * 0.5, -d_, 0.5); row.append(0.5 - dd if dd is not None else 0.0)
    rr2.append(row)
rim0 = [rr2[k][0] + 0.0030 for k in range(NS)]
for _ in range(2):
    c_ = rim0[:]
    for k in range(NS): rim0[k] = max(c_[k], (c_[k - 1] + 2 * c_[k] + c_[(k + 1) % NS]) / 4)
def cpt(k, h, r):
    return cax(h) + (Uc * math.cos(2 * math.pi * k / NS) + Vc * math.sin(2 * math.pi * k / NS)) * r
rings = [[bk.verts.new(cpt(k, hs[0] + 0.0035, rr2[k][0] + 0.0006)) for k in range(NS)]]      # 아래 단의 안쪽 접힘(머리카락에 닿는다)
for j, h in enumerate(hs):
    rings.append([bk.verts.new(cpt(k, h, max(rim0[k] * (1 - 0.07 * j / (NL - 1)), rr2[k][j] + 0.0025))) for k in range(NS)])
for r0, r1 in zip(rings, rings[1:]):
    for k in range(NS): bk.faces.new((r0[k], r0[(k + 1) % NS], r1[(k + 1) % NS], r1[k]))
ct = bk.verts.new(cax(hs[-1]))
for k in range(NS): bk.faces.new((rings[-1][k], rings[-1][(k + 1) % NS], ct))
CAP_S = float(_os.environ.get("CAP_S", "0")) or float(_os.environ.get("CAP_K", "1.04")) * sum(rim0) / NS      # 판의 반폭
BT_, BV = 0.0085, 0.0016; ub, vb = (Uc + Vc).normalized(), (Vc - Uc).normalized(); Cbd = cax(hs[-1] + BT_ / 2 - 0.0005)
def perim(S_, cr=0.010):      # 모서리를 둥글린 네모(반시계 방향). 곧은 변에는 모서리 가까이에 점을 하나씩 더 둔다(매끈한 음영이 변 전체로 번지지 않게)
    out = []
    for q in range(4):
        a0 = math.pi / 2 * q; cx, cy = (S_ - cr) * math.sqrt(2) * math.cos(a0 + math.pi / 4), (S_ - cr) * math.sqrt(2) * math.sin(a0 + math.pi / 4)
        tx, ty = -math.sin(a0 + math.pi / 2) , math.cos(a0 + math.pi / 2)
        arc = [(cx + cr * math.cos(a0 + math.pi / 2 * i / 5), cy + cr * math.sin(a0 + math.pi / 2 * i / 5)) for i in range(6)]
        t0x, t0y = math.sin(a0), -math.cos(a0)      # 이 모서리로 들어오는 변의 방향(반대쪽)
        out.append((arc[0][0] + t0x * 0.008, arc[0][1] + t0y * 0.008)); out.extend(arc); out.append((arc[-1][0] - math.sin(a0 + math.pi / 2) * 0.008, arc[-1][1] + math.cos(a0 + math.pi / 2) * 0.008))
    return out
def bring(S_, z): return [bk.verts.new(Cbd + ub * x + vb * y + Ac * z) for x, y in perim(S_)]
brs = [bring(CAP_S - 3 * BV, -BT_ / 2), bring(CAP_S - BV, -BT_ / 2), bring(CAP_S, -BT_ / 2 + BV), bring(CAP_S, BT_ / 2 - BV), bring(CAP_S - BV, BT_ / 2), bring(CAP_S - 3 * BV, BT_ / 2)]
NPB = len(brs[0])
for r0, r1 in zip(brs, brs[1:]):
    for k in range(NPB): bk.faces.new((r0[k], r0[(k + 1) % NPB], r1[(k + 1) % NPB], r1[k]))
for ring, z in ((brs[0], -BT_ / 2), (brs[-1], BT_ / 2)):
    c_ = bk.verts.new(Cbd + Ac * z)
    for k in range(NPB): bk.faces.new((ring[k], ring[(k + 1) % NPB], c_))
Ctop = Cbd + Ac * (BT_ / 2)
revolve(bo, Ctop, Ac, Uc, Vc, 0.0095, 0.0095, [(0.0, -0.0005), (1.0, -0.0005), (1.0, 0.0022), (0.82, 0.0046), (0.45, 0.0060), (0.0, 0.0064)], 24)      # 단추
# 술: 단추에서 판 위를 지나 옆 모서리로 넘어간 뒤 아래로 늘어진다. 머리카락에 닿는 곳에서는 머리카락 겉면을 타고 내려간다
CORD = float(_os.environ.get("CAP_CORD", "0.075")); diag = CAP_S * math.sqrt(2); cpts = [Ctop + Ac * 0.0022 + Vc * (diag * t) for t in (0.04, 0.3, 0.6, 0.86)]
E2 = Ctop + Vc * (diag - 0.012 + 0.0075) - Ac * 0.003; cpts.append(Ctop + Ac * 0.0016 + Vc * (diag - 0.012)); cpts.append(E2)
hang = [E2 - UP * (0.008 * i) for i in range(1, int(CORD / 0.008) + 6)]; offs = []
for q in hang:
    dd = surf(q + LEFT * 0.3, -LEFT, 0.6); sl = (q.dot(LEFT) + 0.3 - dd) if dd is not None else -1.0
    offs.append(max(0.0, sl + 0.0045 - q.dot(LEFT)))
for _ in range(3):
    c_ = offs[:]
    for i in range(1, len(offs) - 1): offs[i] = max(c_[i], (c_[i - 1] + 2 * c_[i] + c_[i + 1]) / 4)
hang = [q + LEFT * o for q, o in zip(hang, offs)]; ncord = int(CORD / 0.008)
cpts += hang[:ncord]
sweep(bo, cpts, [0.0034] * len(cpts), [0.0034] * len(cpts), Uc, 10)
dT = (hang[ncord + 3] - hang[ncord - 1]).normalized(); tu = (Uc - dT * Uc.dot(dT)).normalized(); tw = dT.cross(tu)
revolve(bo, hang[ncord - 1], dT, tu, tw, 0.0100, 0.0100, [(0.0, -0.0035), (0.50, -0.0030), (0.66, 0.0005), (0.52, 0.0050), (0.50, 0.0072), (0.62, 0.0100), (0.86, 0.0260), (1.0, 0.0420), (0.94, 0.0445), (0.0, 0.0445)], 20)
print("CAP: axis tilt %.0f deg · crown %.3f · rim radius front %.3f side %.3f/%.3f back %.3f · board half-side %.3f (diagonal %.3f) · skull height %.3f · tassel pushed out up to %.4f" % (
    math.degrees(CAP_TILT), ctop, rim0[0], rim0[NS // 4], rim0[3 * NS // 4], rim0[NS // 2], CAP_S, 2 * diag, hs[-1] - hs[0], max(offs)))
# ══ 월계관(꾸미기 4번): 머리카락 겉면에 얹힌 잎 고리. 물체 이름 acc4_leaf ══
# 뒤통수 한가운데에서 시작한 두 가지가 양옆을 돌아 앞머리 위에서 마주 본다(앞은 조금 열려 있다). 잎은 줄기 양쪽에 짝지어 앞쪽으로 눕는다.
# 고리는 앞이 높고 뒤가 낮게 기운다. 잎은 머리카락의 골을 따라 울지 않게, 고리 둘레에서 잰 머리카락 겉면을 고르게 다듬은 면 위에 놓는다.
WR_TILT = math.radians(float(_os.environ.get("WR_TILT", "14"))); WR_DROP = float(_os.environ.get("WR_DROP", "0.12"))      # 고리의 기울기 · 정수리에서 고리 가운데까지 내려온 높이
WR_L, WR_W, WR_A, WR_STEP = float(_os.environ.get("WR_L", "0.070")), float(_os.environ.get("WR_W", "0.017")), math.radians(float(_os.environ.get("WR_A", "30"))), float(_os.environ.get("WR_STEP", "0.034"))      # 잎의 길이 · 반폭 · 줄기와 이루는 각 · 잎 짝 사이 간격
bw = bmesh.new(); _wr = random.Random(11)
An = (UP * math.cos(WR_TILT) - F * math.sin(WR_TILT)).normalized(); Uw = (F - An * F.dot(An)).normalized(); Vw = An.cross(Uw); Vw = Vw if Vw.dot(LEFT) > 0 else -Vw
Cw = UP * (max(p.dot(UP) for p in HV) - WR_DROP)
for _ in range(3):      # 고리 가운데: 고리 높이에서 머리카락 앞뒤 끝의 한가운데
    _nu = [(p - Cw).dot(Uw) for p in HV if abs((p - Cw).dot(An)) < 0.03]; Cw = Cw + Uw * ((max(_nu) + min(_nu)) / 2)
def wdir(phi): return Vw * math.sin(phi) - Uw * math.cos(phi)      # phi = 0 뒤통수 · +는 캐릭터의 왼쪽 · ±pi 앞
NSW, WDH = 180, 0.006; WHS = [-0.06 + WDH * j for j in range(21)]; RW = []
for k in range(NSW):
    d_ = wdir(-math.pi + 2 * math.pi * k / NSW); row = []
    for h in WHS:
        dd = surf(Cw + An * h + d_ * 0.5, -d_, 0.5); row.append(0.5 - dd if dd is not None else None)
    RW.append(row)
for k in range(NSW):
    for j in range(len(WHS)):
        if RW[k][j] is None:
            near = [RW[(k + a) % NSW][max(0, min(len(WHS) - 1, j + b))] for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2)]; near = [x for x in near if x is not None]; RW[k][j] = max(near) if near else 0.18
for _ in range(4):      # 골을 메운다(튀어나온 데는 그대로, 들어간 데만 이웃의 평균까지 올린다)
    c_ = [r[:] for r in RW]
    for k in range(NSW):
        for j in range(len(WHS)):
            ja, jb = max(0, j - 1), min(len(WHS) - 1, j + 1)
            RW[k][j] = max(c_[k][j], (c_[k - 1][j] + c_[(k + 1) % NSW][j] + c_[k][ja] + c_[k][jb] + 2 * c_[k][j]) / 6)
def wrad(phi, h):
    x = ((phi + math.pi) / (2 * math.pi) * NSW) % NSW; k0 = int(x) % NSW; fx = x - int(x); y = max(0.0, min(len(WHS) - 1.001, (h - WHS[0]) / WDH)); j0 = int(y); fy = y - j0
    return (RW[k0][j0] * (1 - fx) + RW[(k0 + 1) % NSW][j0] * fx) * (1 - fy) + (RW[k0][j0 + 1] * (1 - fx) + RW[(k0 + 1) % NSW][j0 + 1] * fx) * fy
def wpt(phi, h, off): return Cw + An * h + wdir(phi) * (wrad(phi, h) + off)
def wact(phi, h):      # 다듬기 전의 실제 겉면(머리카락·살갗)까지의 반지름. 귀는 빼고 잰다(귀 위를 지나는 잎이 귀를 타 넘느라 불룩해지지 않게)
    d_ = wdir(phi); best = None
    for b_ in SURF[:2]:
        hh = b_.ray_cast(Cw + An * h + d_ * 0.5, -d_, 0.5)
        if hh[0] is not None and (best is None or hh[3] < best): best = hh[3]
    return None if best is None else 0.5 - best
_wsh = lambda a: ((a + 0.04) ** 0.55) * ((1 - a) ** 0.75); _wmx = max(_wsh(i / 200) for i in range(200))
def wleaf(phi0, h0, g, sig, L, W_, ang, lift):      # 잎 한 장: 양 끝이 뾰족한 얇은 살(가운데 잎맥이 살짝 솟고 가장자리가 들린다). g: 가지의 방향(±1) · sig: 줄기의 위쪽(+1)·아래쪽(−1)
    R0 = wrad(phi0, h0); ex, eh = math.cos(ang), sig * math.sin(ang); px, ph = -eh, ex; rings = []
    def put(a, b, dz, floor=0.0012):      # floor: 실제 머리카락 겉면(다듬기 전)에서 적어도 이만큼은 띄운다(가닥의 등이 잎을 뚫고 나오지 않게)
        hw = W_ * _wsh(a) / _wmx; s = L * a * ex + b * hw * px; h = h0 + L * a * eh + b * hw * ph; phi = phi0 + g * s / R0
        r = wrad(phi, h) + 0.0034 + lift * a ** 1.6 + 0.0045 * (hw / W_) * abs(b) ** 1.6 + dz; ra = wact(phi, h)
        if ra is not None: r = max(r, ra + floor)
        return bw.verts.new(Cw + An * h + wdir(phi) * r)
    for a in (0.0, 0.07, 0.18, 0.32, 0.47, 0.62, 0.77, 0.90):
        th = 0.0020 * (0.5 + 0.5 * math.sin(math.pi * min(1.0, a + 0.15)))
        ft = 0.0014 + th; rings.append([put(a, -1.0, 0.0, 0.0018), put(a, -0.5, 0.0, ft), put(a, 0.0, 0.0011, ft + 0.0011), put(a, 0.5, 0.0, ft), put(a, 1.0, 0.0, 0.0018), put(a, 0.5, -th), put(a, 0.0, -th * 1.15), put(a, -0.5, -th)])
    tip = put(1.0, 0.0, 0.0, 0.0018)
    for r0, r1 in zip(rings, rings[1:]):
        for s in range(8): bw.faces.new((r0[s], r1[s], r1[(s + 1) % 8], r0[(s + 1) % 8]))
    bw.faces.new(rings[0])
    for s in range(8): bw.faces.new((rings[-1][s], tip, rings[-1][(s + 1) % 8]))
_Rf = wrad(math.pi, 0.0); WR_GAP = float(_os.environ.get("WR_GAP", "0.05")); phi_e = math.pi - WR_GAP - WR_L * math.cos(WR_A) / _Rf; nleaf = 0
for g in (1, -1):
    phi = 0.11
    while phi < phi_e:
        t = phi / phi_e; sc = 1.0 - 0.30 * sm3(max(0.0, min(1.0, (t - 0.70) / 0.30)))      # 앞쪽 끝으로 갈수록 잎이 작아진다
        for sig in (1, -1):
            wleaf(g * (phi + _wr.uniform(-0.006, 0.006)), sig * 0.0015, g, sig, WR_L * sc * _wr.uniform(0.93, 1.05), WR_W * sc * _wr.uniform(0.94, 1.04), WR_A + math.radians(_wr.uniform(-4, 4)), _wr.uniform(0.005, 0.009) * sc); nleaf += 1
        phi += WR_STEP * (0.85 + 0.15 * sc) / wrad(g * phi, 0.0)
    wleaf(g * phi_e, 0.0, g, 1, WR_L * 0.72, WR_W * 0.72, 0.0, 0.006); nleaf += 1      # 가지 끝의 잎 한 장(줄기와 같은 방향)
_sp = [-(phi_e + 0.02) + 2 * (phi_e + 0.02) * i / 140 for i in range(141)]; _st = [0.0048 * (0.45 + 0.55 * sm3(min(1.0, (phi_e + 0.02 - abs(p)) / 0.5))) for p in _sp]
_sr = []
for p, t_ in zip(_sp, _st):      # 줄기는 굵기만큼 머리카락 겉면 위로 띄운다(가닥의 등에 묻히면 머리를 잘랐을 때 안쪽에서 비쳐 보인다)
    acts = [x for x in (wact(p + dp, dh) for dp in (-0.006, 0.0, 0.006) for dh in (-0.003, 0.0, 0.003)) if x is not None]
    _sr.append(max([wrad(p, 0.0) + 0.0034] + [x + t_ / 2 + 0.0010 for x in acts]))
for _ in range(3):
    c_ = _sr[:]
    for i in range(1, len(_sr) - 1): _sr[i] = max(c_[i], (c_[i - 1] + 2 * c_[i] + c_[i + 1]) / 4)
sweep(bw, [Cw + wdir(p) * r for p, r in zip(_sp, _sr)], _st, _st, An, 8)      # 줄기
_kc = Cw + wdir(0.0) * (_sr[len(_sr) // 2] + 0.0030); revolve(bw, _kc, wdir(0.0), An, Vw, 0.0095, 0.0080, [(0.0, -0.004), (0.7, -0.003), (1.0, 0.0005), (0.8, 0.004), (0.0, 0.0055)], 16)      # 뒤통수의 매듭
print("WREATH: %d leaves · tilt %.0f deg · centre height %.3f · radius front %.3f side %.3f back %.3f · branch end %.2f rad · leaf %.3f x %.3f" % (nleaf, math.degrees(WR_TILT), Cw.dot(UP), _Rf, wrad(math.pi / 2, 0.0), wrad(0.0, 0.0), phi_e, WR_L, 2 * WR_W))
for bmx, nm, col in ((bg, "acc1_frame", (0.024, 0.020, 0.017, 1.0)), (bl, "acc1_lens", (0.80, 0.86, 0.90, 1.0)), (bp, "acc1_pad", (0.90, 0.88, 0.84, 1.0)), (bk, "acc3_cap", (0.018, 0.024, 0.052, 1.0)), (bo, "acc3_gold", (0.70, 0.45, 0.08, 1.0)), (bw, "acc4_leaf", (0.70, 0.45, 0.08, 1.0))):
    bmesh.ops.recalc_face_normals(bmx, faces=bmx.faces[:]); me = bpy.data.meshes.new(nm); bmx.to_mesh(me); nv = len(bmx.verts); bmx.free()
    for p in me.polygons: p.use_smooth = True
    mt = bpy.data.materials.new("acc_" + nm.split("_", 1)[1]); mt.use_nodes = True; rough(mt, 0.5, col); me.materials.append(mt)
    ob = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(ob); ob.parent = hair.parent
    print("ACCESSORY mesh", nm, "verts", nv)

bpy.ops.object.select_all(action="DESELECT")
for o in bpy.data.objects:
    if o.type == "MESH" and o.name.lower().startswith(("hair", "bust", "collar", "acc", "ear_")):
        o.select_set(True)
kw = dict(filepath=dst, export_format="GLB", use_selection=True, export_apply=True)
props = bpy.ops.export_scene.gltf.get_rna_type().properties
import os as _os
if _os.environ.get("DRACO"):      # 좌표 압축(드라코): DRACO="위치 비트,법선 비트,색 비트" 예) DRACO=14,10,10. 페이지에 푸는 도구(DRACOLoader)가 있어야 읽힌다
    _q = [int(x) for x in _os.environ["DRACO"].split(",")]
    kw.update(export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6, export_draco_position_quantization=_q[0], export_draco_normal_quantization=_q[1], export_draco_color_quantization=_q[2])
if "export_vertex_color" in props: kw["export_vertex_color"] = "ACTIVE"
if "export_all_vertex_colors" in props: kw["export_all_vertex_colors"] = False
bpy.ops.export_scene.gltf(**kw)
print("EXPORTED", dst)
