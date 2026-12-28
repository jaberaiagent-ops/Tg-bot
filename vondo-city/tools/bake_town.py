# Turns open map data of Amtali Pourashava (Overture Maps: OpenStreetMap + Google + Microsoft footprints) into assets/town.json.
# usage: python tools/bake_town.py <folder with bld/road/water/use .parquet> assets/town.json [debug.png]
import sys, json, math, random, heapq, collections
import pyarrow.parquet as pq, shapely
from shapely import affinity
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union, transform
from shapely.strtree import STRtree
SRC, OUT = sys.argv[1], sys.argv[2]
LON0, LAT0, KX, KY = 90.2300, 22.1368, 111320 * math.cos(math.radians(22.1368)), 110740
BX, BZ = 980, 1220; RND = random.Random(20261228)
P = lambda lon, lat: ((lon - LON0) * KX, (LAT0 - lat) * KY)
load = lambda f: pq.read_table(f'{SRC}/{f}.parquet').to_pylist()
def geo(r): return transform(lambda x, y, z=None: ((x - LON0) * KX, (LAT0 - y) * KY), shapely.force_2d(shapely.from_wkb(r['geometry'])))
name = lambda r: ((r.get('names') or {}).get('primary')) or ''
AREA, WIDE = box(-BX, -BZ, BX, BZ), box(-BX - 60, -BZ - 60, BX + 60, BZ + 60)
parts = lambda g, t: [q for q in getattr(g, 'geoms', [g]) if q.geom_type == t and not q.is_empty]
# ---------- roads ----------
WID = {'primary': 7.6, 'tertiary': 5.6, 'unclassified': 4.6, 'residential': 3.4, 'service': 3.0, 'footway': 2.2, 'path': 2.0}
BN = {'ঢাকা-কুয়াকাটা মহাসড়ক': 'ঢাকা-কুয়াকাটা মহাসড়ক', 'ফেরিঘাট সড়ক': 'ফেরিঘাট সড়ক', 'Barguna Road': 'বরগুনা রোড', 'M U School Rd': 'এম. ইউ. স্কুল রোড', 'College Rd': 'কলেজ রোড', 'Eid Gha Rd': 'ঈদগাহ রোড', 'Link Road': 'লিংক রোড', 'Launch Ghat Rd': 'লঞ্চঘাট রোড', 'Godown Rd': 'গোডাউন রোড', 'Pallobi Rd': 'পল্লবী রোড', 'TNT Rd': 'টিএন্ডটি রোড', 'Pashu Hospital Rd': 'পশু হাসপাতাল রোড', 'Pashu Hospital Road': 'পশু হাসপাতাল রোড', 'Akra Bari Rd': 'আখড়াবাড়ি রোড', 'Bondor Primary Rd': 'বন্দর প্রাইমারি রোড', 'Thana Road': 'থানা রোড', 'Sabujbag Rd': 'সবুজবাগ রোড', 'Girls School Rd': 'গার্লস স্কুল রোড', 'College Mosjid Rd': 'কলেজ মসজিদ রোড', 'Sulij Road': 'স্লুইস রোড'}
roads = []
for r in load('road'):
    if r['subtype'] != 'road' or r['class'] not in WID: continue
    for q in parts(geo(r).intersection(WIDE), 'LineString'):
        c = [(round(x, 1), round(z, 1)) for x, z in q.simplify(.35).coords]
        if len(c) > 1 and LineString(c).length > 3: roads.append((r['class'], BN.get(name(r), ''), c))
RL = [LineString(c) for _, _, c in roads]; RT = STRtree(RL)
corr = unary_union([l.buffer(WID[r[0]] / 2 + .9, cap_style=2) for l, r in zip(RL, roads)]); shapely.prepare(corr)
def near_road(x, z, cls=None, rad=60):
    b = (1e9, None)
    for i in RT.query(Point(x, z).buffer(rad)):
        if cls and roads[i][0] not in cls: continue
        d = RL[i].distance(Point(x, z)) - WID[roads[i][0]] / 2
        if d < b[0]: b = (d, i)
    return b
# ---------- water ----------
polys, lines = [], []
for r in load('water'):
    g = geo(r)
    if 'Polygon' in g.geom_type:
        for q in parts(g.buffer(0).intersection(WIDE.buffer(200)), 'Polygon'):
            if q.area > 60: polys.append(q.simplify(.8))
    else:
        for q in parts(g.intersection(WIDE), 'LineString'): lines.append((q.simplify(.6), {'river': 0, 'canal': 9}.get(r['class'], 4)))
big = unary_union(polys); L2 = [(l.difference(big.buffer(-2)), w) for l, w in lines if w]; L2 = [(q, w) for l, w in L2 for q in parts(l, 'LineString') if q.length > 6]
wet = unary_union([big] + [l.buffer(w / 2) for l, w in L2]); shapely.prepare(wet)
# ---------- buildings ----------
def mrr(g):
    c = list(g.minimum_rotated_rectangle.exterior.coords)[:4] if g.minimum_rotated_rectangle.geom_type == 'Polygon' else None
    if not c: return None
    (a, b), (e, f), (p, q) = c[0], c[1], c[2]; w, d = math.hypot(e - a, f - b), math.hypot(p - e, q - f); m = g.centroid if g.area / max(w * d, .1) < .8 else g.minimum_rotated_rectangle.centroid
    return [m.x, m.y, w, d, math.atan2(-(f - b), e - a), g.area / max(w * d, .1)]
def rect(x, z, w, d, yaw): # yaw: rotation about +y, local +z is the front
    c, s = math.cos(yaw), math.sin(yaw); return Polygon([(x + a * c + b * s, z - a * s + b * c) for a, b in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))])
def face(x, z, w, d, yaw, px, pz): # turn so that the front looks at (px,pz)
    best = max(range(4), key=lambda k: (math.sin(yaw + k * math.pi / 2) * (px - x) + math.cos(yaw + k * math.pi / 2) * (pz - z)) - (w if k % 2 == 0 else d) * -.0); 
    return (w, d, yaw + best * math.pi / 2) if best % 2 == 0 else (d, w, yaw + best * math.pi / 2)
B, NAMED = [], {}
for r in load('bld'):
    g = geo(r); c = g.centroid
    if not AREA.contains(c): continue
    m = mrr(g)
    if not m or m[2] < 1.8 or m[3] < 1.8: continue
    x, z, w, d, yaw, fill = m; k = math.sqrt(min(1, max(fill, .5))); w *= k; d *= k
    dist, i = near_road(x, z, rad=90)
    if i is not None:
        n = RL[i].interpolate(RL[i].project(Point(x, z))); w, d, yaw = face(x, z, w, d, yaw, n.x, n.y); ok = False
        for sh in (0, .7, 1.5, 2.5, 3.5):
            for sc in (1, .86):
                l = math.hypot(x - n.x, z - n.y) or 1; X, Z = x + (x - n.x) / l * sh, z + (z - n.y) / l * sh
                if not corr.intersects(rect(X, Z, w * sc, d * sc, yaw)): ok = True; break
            if ok: break
        if not ok: continue
        x, z, w, d = X, Z, w * sc, d * sc
    B.append(dict(x=x, z=z, w=w, d=d, yaw=yaw, n=name(r), road=i, dist=dist, fl=r['num_floors'], src=r['sources'][0]['dataset']))
polyB = [rect(b['x'], b['z'], b['w'], b['d'], b['yaw']) for b in B]; T = STRtree(polyB); drop = set()
for i, p in enumerate(polyB):
    if i in drop: continue
    for j in T.query(p):
        if j <= i or j in drop or i in drop: continue
        a = p.intersection(polyB[j]).area; s = min(p.area, polyB[j].area)
        if a > .35 * s: drop.add(j if polyB[j].area < p.area else i)
        elif a > .02 * s:
            for q in (i, j): B[q]['w'] *= .94; B[q]['d'] *= .94
B = [b for i, b in enumerate(B) if i not in drop]
# ---------- places everybody knows ----------
ll = P; LM = []
def clear(poly, keep=0):
    global B
    B = [b for b in B if not poly.intersects(Point(b['x'], b['z']).buffer(min(b['w'], b['d']) * .45))]
def big_near(lon, lat, rad, minw=0): # the largest footprint near a point
    x, z = ll(lon, lat); c = [b for b in B if math.hypot(b['x'] - x, b['z'] - z) < rad]; return max(c, key=lambda b: b['w'] * b['d']) if c else None
for k, n, sub, lon, lat, rad in [
    ('school', 'আমতলী এ.কে. পাইলট হাই স্কুল', 'সরকারি', 90.2326, 22.1419, 30), ('school', 'আমতলী সরকারি কলেজ', 'প্রশাসনিক ভবন', 90.2294, 22.1347, 25), ('school', 'আমতলী এম. ইউ. বালিকা মাধ্যমিক বিদ্যালয়', '', 90.2293, 22.1385, 25),
    ('school', 'আমতলী এম. ইউ. মাধ্যমিক বিদ্যালয়', '', 90.2247, 22.1367, 60), ('school', 'আমতলী বন্দর হোসাইনিয়া কামিল মাদ্রাসা', '', 90.2290, 22.1396, 45), ('office', 'উপজেলা নির্বাহী কর্মকর্তার কার্যালয়', 'আমতলী, বরগুনা', 90.2292, 22.1364, 25),
    ('office', 'কৃষি রেডিও ৯৮.৮ এফএম', 'আমতলী', 90.2296, 22.1351, 22), ('office', 'সিনিয়র জুডিশিয়াল ম্যাজিস্ট্রেট আদালত', 'আমতলী', 90.2288, 22.1354, 28), ('mosque', 'উপজেলা পরিষদ জামে মসজিদ', '', 90.2295, 22.1361, 18), ('mosque', 'হাজীবাড়ি জামে মসজিদ', '', 90.2335, 22.1369, 18),
    ('mosque', 'স্বাস্থ্য কমপ্লেক্স জামে মসজিদ', '', 90.2311, 22.1301, 30), ('mosque', 'বাজার জামে মসজিদ', '', 90.2262, 22.1412, 40), ('mosque', 'কলেজ জামে মসজিদ', '', 90.2309, 22.1322, 40), ('mosque', 'ফেরিঘাট জামে মসজিদ', '', 90.2243, 22.1342, 45), ('godown', 'সরকারি খাদ্য গুদাম', 'আমতলী', 90.2273, 22.1349, 25)]:
    b = big_near(lon, lat, rad)
    if not b: print('no building for', n); continue
    if k == 'mosque': b['w'], b['d'] = max(9, min(b['w'], 15)), max(9, min(b['d'], 15))
    B.remove(b); LM.append(dict(k=k, n=n, s=sub, x=b['x'], z=b['z'], w=b['w'], d=b['d'], yaw=b['yaw']))
lmP = lambda: [rect(l['x'], l['z'], l['w'] + 2, l['d'] + 2, l['yaw']) for l in LM]
for p in lmP(): clear(p)
# ---------- places you can walk into: put on real plots beside real roads, taking as few neighbours as possible ----------
taken = lmP(); shops, homes = [], []
def site(cx, cz, rad, w, d, cls, gap, step=5, avoid=12, front=0):
    best = None; T = STRtree([rect(b['x'], b['z'], b['w'], b['d'], b['yaw']) for b in B]); 
    for i in RT.query(Point(cx, cz).buffer(rad)):
        if roads[i][0] not in cls: continue
        l = RL[i]; s = 2
        while s < l.length - 2:
            p, q = l.interpolate(s), l.interpolate(s + .5); s += step
            if math.hypot(p.x - cx, p.y - cz) > rad: continue
            t = math.atan2(q.y - p.y, q.x - p.x)
            for side in (1, -1):
                nx, nz = -math.sin(t) * side, math.cos(t) * side; o = WID[roads[i][0]] / 2 + gap + d / 2; x, z = p.x + nx * o, p.y + nz * o; yaw = math.atan2(-nx, -nz); R = rect(x, z, w + .8, d + .8, yaw); F = rect(x - nx * (d / 2 + 1), z - nz * (d / 2 + 1), w, 2 * gap, yaw) 
                if not AREA.buffer(-40).contains(R) or wet.intersects(R.buffer(1)) or corr.intersects(R) or any(R.buffer(1).intersects(k) for k in taken): continue
                c = sum(R.intersection(T.geometries[j]).area for j in T.query(R)) / (w * d) + math.hypot(p.x - cx, p.y - cz) / rad * .5
                if best is None or c < best[0]: best = (c, x, z, yaw)
    if not best: return None
    _, x, z, yaw = best; R = rect(x, z, w + .8, d + .8, yaw); taken.append(rect(x, z, w + avoid * .1, d + avoid * .1, yaw)); global_clear(R); return dict(x=x, z=z, yaw=yaw)
def global_clear(R):
    global B
    B = [b for b in B if not R.intersects(rect(b['x'], b['z'], b['w'] * .97, b['d'] * .97, b['yaw']))]
M1, M2, M3 = ('primary', 'tertiary'), ('primary', 'tertiary', 'unclassified', 'residential'), ('residential', 'unclassified')
AK, CH, BZR, LK = ll(90.2333, 22.1422), ll(90.2302, 22.1334), ll(90.2270, 22.1413), ll(90.2286, 22.1405)
def shop(i, c, rad, w=14.4, d=12, cls=M2, gap=2.6):
    s = site(c[0], c[1], rad, w, d, cls, gap)
    if s: shops.append(dict(id=i, w=w, d=d, **s))
    else: print('no site for', i)
x, z = ll(90.2311, 22.1300); shop('hospital', (x, z), 160, 32, 16, M1, 9)
for i, c, r in [('grocery', AK, 130), ('food', AK, 140), ('cafe', AK, 170), ('tech', LK, 130), ('cloth', BZR, 160), ('grocery', BZR, 200), ('salon', LK, 170), ('bank', LK, 220), ('food', CH, 150), ('hub', CH, 170), ('cafe', CH, 190), ('grocery', CH, 210), ('cloth', AK, 220), ('tech', CH, 230)]: shop(i, c, r)
for c in [(90.2349, 22.1407), (90.2362, 22.1427), (90.2347, 22.1372), (90.2362, 22.1342), (90.2350, 22.1322), (90.2290, 22.1290), (90.2282, 22.1312), (90.2260, 22.1372), (90.2262, 22.1335), (90.2282, 22.1457), (90.2305, 22.1465), (90.2240, 22.1440)]:
    s = site(*ll(*c), 190, 15, 14, M3, 3.4)
    if s: homes.append(s)
print('shops', len(shops), 'homes', len(homes))
# ---------- open grounds ----------
def ground_rect(cx, cz, rad, w, d, tol=0): # the emptiest w x d rectangle around a point
    T = STRtree([rect(b['x'], b['z'], b['w'], b['d'], b['yaw']) for b in B]); best = None
    for dx in range(-rad, rad + 1, 8):
        for dz in range(-rad, rad + 1, 8):
            for a in range(0, 180, 15):
                R = rect(cx + dx, cz + dz, w, d, math.radians(a))
                if corr.intersects(R) or wet.intersects(R) or any(R.intersects(k) for k in taken): continue
                c = sum(R.intersection(T.geometries[j]).area for j in T.query(R)) / (w * d) * 6 + math.hypot(dx, dz) / rad
                if best is None or c < best[0]: best = (c, cx + dx, cz + dz, math.radians(a))
    if not best: return None
    _, x, z, a = best; R = rect(x, z, w + 1, d + 1, a); taken.append(R); global_clear(R); return dict(x=x, z=z, yaw=a, w=w, d=d)
g = ground_rect(*ll(90.2326, 22.1412), 72, 62, 42) or ground_rect(*ll(90.2326, 22.1412), 140, 58, 40)
if g: LM.append(dict(k='field', n='এ.কে. স্কুল মাঠ', s='', **g))
g = ground_rect(*ll(90.2264, 22.1408), 96, 46, 30) or ground_rect(*ll(90.2264, 22.1408), 130, 36, 28)
if g: LM.append(dict(k='bazar', n='আমতলী কাঁচা বাজার', s='', **g))
g = ground_rect(*ll(90.2340, 22.1423), 110, 40, 22)
if g: LM.append(dict(k='stand', n='আমতলী বাস স্ট্যান্ড', s='এ.কে. স্কুল', **g))
g = ground_rect(*ll(90.2285, 22.1343), 110, 46, 32)
if g: LM.append(dict(k='eidgah', n='আমতলী কেন্দ্রীয় ঈদগাহ', s='', **g))
# ghats on the Payra: straight out from the end of the road into the river
def ghat(k, n, lon, lat, L):
    x, z = ll(lon, lat); r = max(polys, key=lambda q: q.area); e = r.exterior; p = e.interpolate(e.project(Point(x, z))); b = max(((a, r.intersection(LineString([(p.x, p.y), (p.x + math.sin(a) * L, p.y + math.cos(a) * L)])).length) for a in [i * math.pi / 36 for i in range(72)]), key=lambda q: q[1] - abs(math.atan2(math.sin(q[0] + math.pi / 2), math.cos(q[0] + math.pi / 2))) * 3)
    LM.append(dict(k=k, n=n, s='', x=p.x, z=p.y, yaw=b[0], w=4, d=L))
ghat('launch', 'আমতলী লঞ্চঘাট', 90.2239, 22.1373, 40); ghat('ferry', 'আমতলী ফেরিঘাট', 90.2229, 22.1345, 40)
for l in LM:
    if l['k'] in ('launch', 'ferry'): clear(LineString([(l['x'] - math.sin(l['yaw']) * 12, l['z'] - math.cos(l['yaw']) * 12), (l['x'] + math.sin(l['yaw']) * 40, l['z'] + math.cos(l['yaw']) * 40)]).buffer(5))
# ---------- measured heights: the radar-like picture sits 4.5 m off the footprints (found by correlation), so shift it ----------
import numpy as np, os
def utm(lat,lon,z=46):
    a=6378137;f=1/298.257223563;e=f*(2-f);k=.9996;p=math.radians(lat);l=math.radians(lon-(z*6-183));e2=e/(1-e);N=a/math.sqrt(1-e*math.sin(p)**2);T=math.tan(p)**2;C=e2*math.cos(p)**2;A=l*math.cos(p)
    M=a*((1-e/4-3*e*e/64-5*e**3/256)*p-(3*e/8+3*e*e/32+45*e**3/1024)*math.sin(2*p)+(15*e*e/256+45*e**3/1024)*math.sin(4*p)-35*e**3/3072*math.sin(6*p))
    return k*N*(A+(1-T+C)*A**3/6+(5-18*T+T*T+72*C-58*e2)*A**5/120)+500000,k*(M+N*math.tan(p)*(A*A/2+(5-T+9*C+4*C*C)*A**4/24+(61-58*T+T*T+600*C-330*e2)*A**6/720))
HJ = json.load(open(os.path.join(SRC, 'hgt.json'))); HA = np.load(os.path.join(SRC, 'hgt.npy'))
def measured(x, z, w, d, yaw, q=85):
    c, s = math.cos(yaw), math.sin(yaw); v = []
    for i in np.arange(-w / 2 + .4, w / 2, 1.):
        for j in np.arange(-d / 2 + .4, d / 2, 1.):
            E, N = utm(LAT0 - (z - i * s + j * c) / KY, LON0 + (x + i * c + j * s) / KX); a, b = int((HJ['y0'] - N) * 2) - 9, int((E - HJ['x0']) * 2) + 1
            if 0 <= a < HA.shape[1] and 0 <= b < HA.shape[2]: v.append(HA[1, a, b])
    return float(np.percentile(v, q)) if v else 0.
floors = lambda h: 1 if h < 5 else 2 if h < 7.6 else 3 if h < 10.2 else 4 if h < 12.8 else 5
for b in B: b['hm'] = measured(b['x'], b['z'], b['w'], b['d'], b['yaw'])
for l in LM:
    if l['k'] in ('school', 'office', 'mosque', 'godown'): l['fl'] = floors(measured(l['x'], l['z'], l['w'], l['d'], l['yaw'], 92))
for l in shops:
    if l['id'] == 'hospital': l['fl'] = max(2, floors(max([b['hm'] for b in B if math.hypot(b['x'] - l['x'], b['z'] - l['z']) < 60] or [0])))
# public places with a name on the map (Overture Places), put on the nearest building; private homes stay nameless
NAMED = [('আমতলী কম্পিউটার ট্রেনিং সেন্টার', 7, -547, 428), ('Masum Telecom', 3, -416, 33), ('Cafe Delight', 5, -316, -207), ('শ্বশুর বাড়ী ক্যাফে এন্ড রেস্টুরেন্ট', 5, -262, -268), ('মেসার্স প্রিন্স ইলেকট্রনিকস', 3, -142, -470),
  ('Global Computer Training Center', 7, -130, -276), ('Singer Showroom', 3, -100, -422), ('Abdullah Super Market', 0, -78, -470), ('DBBL Agent Bank · Amtali Branch', 7, -63, -239), ('মিজান ইলেকট্রনিক্স এন্ড সিসিটিভি ক্যামেরা জোন', 3, -59, 329),
  ('Amtali Computer Training Center', 7, -51, -194), ('Food Bank', 5, 4, 102), ('ঐ.কার.আর্ট', 7, 22, 209), ('Lake View Market', 0, 30, 215), ('মামা ভাগিনা গার্মেন্টস', 1, 51, 363), ('Hotel Moon Residential', 5, 55, 475), ('Hasina Diagnostic Center', 2, 90, 660),
  ('Amtali Digital Diagnostic Centre', 2, 103, 660), ('আমতলী আইটি একাডেমি', 7, 103, 290), ('Bellivue Diagnostic Center', 2, 122, 774), ('Shomoy Medicare and Hospice', 2, 133, 725), ('Tea Station', 5, 289, -561), ('পলাশী ফার্ণিচার', 4, 338, -780),
  ('ইউনিক স্পেশালাইজড হসপিটাল', 2, 346, -386), ('পল্লী বিদ্যুৎ সাবস্টেশন', 4, 258, 1053), ('দক্ষিণবঙ্গ এগ্রো ফার্ম', 4, 638, 320), ('Ma Pure Mushroom Centre', 0, 896, 29)]
for n, g, x, z in NAMED:
    c = sorted((b for b in B if 'nm' not in b and b['w'] > 4 and b['d'] > 4 and near_road(b['x'], b['z'])[0] - b['d'] / 2 < 14), key=lambda b: math.hypot(b['x'] - x, b['z'] - z))[:1]
    if c and math.hypot(c[0]['x'] - x, c[0]['z'] - z) < 60: c[0]['nm'] = (n, g)
    else: print('no building for', n)
# ---------- what each building is ----------
BZP = Point(*BZR)
for b in B:
    a = b['w'] * b['d']; r = b['road']; cls = roads[r][0] if r is not None else ''; dd = near_road(b['x'], b['z'])[0] - b['d'] / 2; h = RND.random(); bz = BZP.distance(Point(b['x'], b['z']))
    main = (cls in ('primary', 'tertiary') and dd < 9) or (bz < 260 and dd < 5); core = bz < 330 or cls in ('primary', 'tertiary')
    if a < 14: t, f = 5, 1
    elif main and a < 45: t, f = (3, 1) if h < .55 else (4, 1 if h < .85 else 2)
    elif main: t, f = 4, (1 if h < .3 else 2 if h < .62 else 3 if h < .85 else 4 if h < .96 else 5)
    elif a < 38: t, f = (0, 1) if h < .8 else (1, 1)
    elif a > 420: t, f = 6, 1 + (h > .4)
    elif h < (.38 if core else .62): t, f = 0, 1
    elif h < (.68 if core else .86): t, f = 1, 1
    else: t, f = 2, (2 if h < .88 else 3 if h < .96 else 4)
    f = min(8, b['fl'] or floors(b['hm'])) # floors: measured, not guessed
    if a < 14: f = 1
    if 'nm' in b: t = 4
    if t in (0, 1, 5) and f > 1: t = 2
    if t == 2 and f == 1: t = 1
    if t == 3 and f > 1: t = 4
    if t == 6: f = max(f, 1)
    b['t'], b['f'] = t, f
# ---------- trees, poles ----------
allP = [rect(b['x'], b['z'], b['w'] + 1, b['d'] + 1, b['yaw']) for b in B] + taken; TP = STRtree(allP); trees = []; cell = collections.defaultdict(list)
def tree(k, x, z, s, sp):
    p = Point(x, z)
    if not AREA.contains(p) or corr.contains(p) or wet.contains(p) or len(TP.query(p, 'intersects')): return
    c = (int(x // 8), int(z // 8))
    for i in range(-1, 2):
        for j in range(-1, 2):
            if any(math.hypot(x - a, z - q) < sp for a, q in cell[c[0] + i, c[1] + j]): return
    cell[c].append((x, z)); trees.append((k, x, z, s))
for b in B:
    if b['t'] in (3, 4) and RND.random() < .8: continue
    for _ in range(3 if b['t'] in (0, 1, 2) else 1):
        if RND.random() < .52: a = RND.random() * 6.283; r = max(b['w'], b['d']) * .6 + 1.5 + RND.random() * 7; k = RND.choices([0, 1, 2, 3, 4, 5, 6], [30, 3, 2, 2, 30, 22, 14])[0]; tree(k, b['x'] + math.cos(a) * r, b['z'] + math.sin(a) * r, RND.uniform(.7, 1.12) * (.8 if k == 2 else 1), 2.2 if k > 4 else 3.6)
for q in polys + [l.buffer(w / 2) for l, w in L2]:
    e = q.exterior; s = 0
    while s < e.length: p = e.interpolate(s); s += RND.uniform(9, 26); a = RND.random() * 6.283; tree(RND.choice([4, 4, 4, 0, 5, 6]), p.x + math.cos(a) * 4, p.y + math.sin(a) * 4, RND.uniform(.8, 1.15), 4)
for i, (c, n, pts) in enumerate(roads):
    if c in ('primary', 'tertiary'):
        s = 0
        while s < RL[i].length: p = RL[i].interpolate(s); q = RL[i].interpolate(s + .5); s += RND.uniform(14, 40); t = math.atan2(q.y - p.y, q.x - p.x); sd = RND.choice((1, -1)); o = WID[c] / 2 + 2.6; tree(RND.choice([0, 0, 1, 2, 3, 0]), p.x - math.sin(t) * sd * o, p.y + math.cos(t) * sd * o, RND.uniform(.75, 1.05), 7)
for _ in range(1500): x, z = RND.uniform(-BX, BX), RND.uniform(-BZ, BZ); tree(RND.choice([0, 4, 4, 5, 6, 2]), x, z, RND.uniform(.7, 1.1), 9) if len(TP.query(Point(x, z).buffer(26), 'intersects')) else None
poles = []
for i, (c, n, pts) in enumerate(roads):
    if c not in ('primary', 'tertiary', 'unclassified', 'residential') or RL[i].length < 40: continue
    run = []; s = 8; sd = 1 if i % 2 else -1
    while s < RL[i].length:
        p, q = RL[i].interpolate(s), RL[i].interpolate(s + .5); t = math.atan2(q.y - p.y, q.x - p.x); s += 32; o = WID[c] / 2 + .75; x, z = p.x - math.sin(t) * sd * o, p.y + math.cos(t) * sd * o; pt = Point(x, z)
        if not AREA.contains(pt) or wet.contains(pt) or RT.geometries[RT.nearest(pt)].distance(pt) < 1.6 or any(Polygon(allP[k]).buffer(-.55).contains(pt) for k in TP.query(pt)):
            if len(run) > 1: poles.append(run)
            run = []; continue
        run.append((x, z, round(-t, 2)))
    if len(run) > 1: poles.append(run)
# ---------- routes for traffic and walkers ----------
def graph(cls):
    G = collections.defaultdict(dict)
    for (c, n, pts) in roads:
        if c in cls:
            for a, b in zip(pts, pts[1:]): l = math.dist(a, b); G[a][b] = (l, WID[c]); G[b][a] = (l, WID[c])
    ks = list(G)
    for i, a in enumerate(ks): # join ends that miss each other by rounding
        for b in ks[i + 1:]:
            if abs(a[0] - b[0]) < 1.2 and abs(a[1] - b[1]) < 1.2: G[a][b] = G[b][a] = (.5, 3.4)
    return G
def path(G, a, tgt, lim=1e9):
    D = {a: 0}; pr = {}; h = [(0, a)]
    while h:
        d, u = heapq.heappop(h)
        if d > D[u]: continue
        if tgt(u, d): break
        for v, (l, w) in G[u].items():
            if v in D and D[v] <= d + l or d + l > lim: continue
            D[v] = d + l; pr[v] = u; heapq.heappush(h, (d + l, v))
    else: return None
    o = [u]
    while u in pr: u = pr[u]; o.append(u)
    return [(x, z, G[o[i]][o[i + 1]][1] if i + 1 < len(o) else G[o[i]][o[i - 1]][1]) for i, (x, z) in enumerate(o)]
ins = lambda k: abs(k[0]) < BX - 20 and abs(k[1]) < BZ - 20
def routes(cls, n, lo, hi, centres, spread, tries=40):
    G = graph(cls); K = [k for k in G if ins(k) and k[0] > -700]; out = []
    for i in range(n):
        for _ in range(tries):
            c = centres[i % len(centres)]; S = [k for k in K if math.hypot(k[0] - c[0], k[1] - c[1]) < spread]
            if not S: break
            a = RND.choice(S); L = RND.uniform(lo, hi); p = path(G, a, lambda u, d: d > L and ins(u), hi * 1.4)
            if p and all(ins(k) for k in p) and len(p) > 1: out.append(p); break
    return out
C = [AK, CH, BZR, LK, ll(90.2349, 22.1385), ll(90.2309, 22.1300), ll(90.2293, 22.1375), ll(90.2255, 22.1345)]
RV = routes(('primary', 'tertiary'), 34, 500, 1500, C, 420); RR = routes(('primary', 'tertiary', 'unclassified', 'residential'), 30, 260, 700, C, 300); RW = routes(('primary', 'tertiary', 'unclassified', 'residential', 'service'), 120, 60, 260, [AK, CH, BZR, LK, BZR, LK, AK] + C, 230)
G = graph(('primary',)); hw = sorted([k for k in G if ins(k)], key=lambda k: k[1]); top, bot = hw[0], [k for k in hw if k[0] > 0][-1]; bus = path(G, top, lambda u, d: u == bot)
# ---------- write ----------
i1 = lambda v: int(round(v * 10)); flat = lambda c: [i1(v) for p in c for v in p]
norm = lambda a: round(math.atan2(math.sin(a), math.cos(a)), 3)
W = dict(src='© OpenStreetMap contributors, Overture Maps Foundation, Google Open Buildings (2D, 2.5D Temporal), Microsoft, Meta — ODbL / CC BY 4.0', date='2026-12-16', bx=BX, bz=BZ,
  roads=[[c, n, flat(p)] for c, n, p in roads], wid=WID, water=[[flat(q.exterior.coords)] + [flat(r.coords) for r in q.interiors] for q in polys], canals=[[w, flat(l.coords)] for l, w in L2],
  b=[v for b in B for v in (i1(b['x']), i1(b['z']), i1(b['w']), i1(b['d']), int(round(norm(b['yaw']) * 1000)), b['t'] * 10 + b['f'] - 0)], lm=[{k: (round(v, 2) if isinstance(v, float) else v) for k, v in l.items()} for l in LM],
  shops=[{k: (round(v, 2) if isinstance(v, float) else v) for k, v in l.items()} for l in shops], homes=[{k: round(v, 2) for k, v in l.items()} for l in homes], names=[[i, *b['nm']] for i, b in enumerate(B) if 'nm' in b], trees=[v for k, x, z, s in trees for v in (k, i1(x), i1(z), int(s * 100))],
  poles=[[v for x, z, t in r for v in (i1(x), i1(z), int(t * 100))] for r in poles], rv=[flat(p) for p in RV], rr=[flat(p) for p in RR], rw=[flat(p) for p in RW], bus=flat(bus or []))
json.dump(W, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
print('floors', collections.Counter(b['f'] for b in B), 'named', sum('nm' in b for b in B), [(l['n'][:16], l['fl']) for l in LM if 'fl' in l]); print('buildings', len(B), collections.Counter(b['t'] for b in B), 'roads', len(roads), 'trees', len(trees), 'poles', sum(map(len, poles)), 'routes', len(RV), len(RR), len(RW), len(bus or []), 'lm', [(l['k'], round(l['x']), round(l['z']), round(l['w']), round(l['d'])) for l in LM])
if len(sys.argv) > 3:
    from PIL import Image, ImageDraw
    k = 2; I = Image.new('RGB', (BX * 2 * k, BZ * 2 * k), '#cfdcb8'); D = ImageDraw.Draw(I); S = lambda c: [((p[0] + BX) * k, (p[1] + BZ) * k) for p in c]
    for q in polys: D.polygon(S(q.exterior.coords), fill='#7fb4d8')
    for l, w in L2: D.line(S(l.coords), fill='#7fb4d8', width=w * k)
    for c, n, p in roads: D.line(S(p), fill='#777', width=int(WID[c] * k))
    for b in B: D.polygon(S(rect(b['x'], b['z'], b['w'], b['d'], b['yaw']).exterior.coords), fill=['#b98', '#caa', '#a77', '#db5', '#d63', '#999', '#86a'][b['t']])
    for t, x, z, s in trees: x, z = S([(x, z)])[0]; D.ellipse((x - 3, z - 3, x + 3, z + 3), fill='#2a7a2a')
    for l in LM: D.polygon(S(rect(l['x'], l['z'], l['w'], l['d'], l['yaw']).exterior.coords), fill='#c0f')
    for l in shops: D.polygon(S(rect(l['x'], l['z'], l['w'], l['d'], l['yaw']).exterior.coords), fill='#f00')
    for l in homes: D.polygon(S(rect(l['x'], l['z'], 15, 14, l['yaw']).exterior.coords), fill='#00f')
    I.save(sys.argv[3])
