"""Vehicle models -> apps/hanover/cars/<name>.bin(.gz) + <name>.webp atlas. One vertex format, wheels tagged per vertex, 3 LODs.
usage: build_cars.py [names]   Frame: metres, y up, nose at -z, x right, origin on the ground midway between the axles.
Vertex (20 bytes): pos i16x3 (scaled by hdr.s) part u8 k u8 | nrm i8x3 metal u8 | rgb u8x3 rough u8 | uv u16x2
part: 0 body, i wheel i-1, 120+i what sits still inside wheel i-1 (calipers), 100 propeller, 110 the driver.  k: class + 16 textured + 32 inside the cabin."""
from datadir import DATA
import sys, re, io, json, gzip, math, numpy as np, meshoptimizer as mo
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from glbinfo import load, mats
from matinfo import acc
from geo import *
import ctypes as ct_; from meshoptimizer._loader import lib
_v, _s, _f = ct_.c_void_p, ct_.c_size_t, ct_.c_float
lib.meshopt_simplifyWithAttributes.argtypes = [_v, _v, _s, _v, _s, _s, _v, _s, _v, _s, _v, _s, _f, ct_.c_uint, _v]; lib.meshopt_simplifyWithAttributes.restype = _s   # the wrapper forgets these
G = f'{DATA}/obja/glb'; O = f'{APP}/cars'; os.makedirs(O, exist_ok=True)
GEN, PAINT, CHROME, GLASS, HEAD, TAIL, BLINK, TYRE, OPT, ALLOY, LENS, PLATE, MIRROR, DISC, BEACON, REV = range(16)
SHADOW, PROPDISC = 13, 14                          # classes of the see-through segment, next to GLASS and LENS; decals are a segment of their own
NAMES = 'gen paint chrome glass head tail blink tyre optic alloy lens plate mirror disc beacon rev'.split()
# one letter per surface: class, linear colour (None keeps the model's), metal, roughness
CODE = dict(P=(PAINT, None, 0, .4), Q=(PAINT, 'tex', 0, .4), K=(GEN, (.022, .022, .023), 0, .48), k=(GEN, (.03, .03, .03), 0, .8), U=(GEN, (.016, .015, .014), 0, .92), C=(CHROME, (.66, .67, .69), 1, .06), A=(ALLOY, (.50, .51, .53), .9, .30), a=(ALLOY, (.045, .045, .048), .5, .32),
            S=(GEN, (.42, .43, .45), .85, .38), W=(GEN, (.62, .62, .60), 0, .45), G=(GLASS, (.5, .5, .5), 0, .03), L=(LENS, (.8, .8, .8), 0, .04), H=(HEAD, (.72, .74, .78), .3, .14), T=(TAIL, (.30, .008, .008), 0, .16), B=(BLINK, (.62, .20, .02), 0, .18), R=(REV, (.62, .63, .65), 0, .18),
            Y=(TYRE, (.021, .021, .022), 0, .86), D=(DISC, (.40, .39, .38), .9, .34), M=(MIRROR, (.8, .82, .84), 1, .03), J=(GEN, (.30, .015, .012), .1, .4), j=(GEN, (.10, .10, .10), .5, .5), I=(GEN, (.040, .038, .037), 0, .88), i=(GEN, (.20, .185, .165), 0, .85), O=(OPT, 'tex', 0, .16), V=(PAINT, 'tex', 0, .4), Z=(BEACON, None, 0, .15))
def at_wheel(c): return c['part'] > 0
def fix_cascadia(c):
    n, p, x, k = c['nm'], c['c'], c['part'], c['code']; y, z = p[:, 1], p[:, 2]; body, blue, orange = n == 'Material__26', n == 'Material__29', n == 'Material__27'; hi = y > 1.75
    k[body] = 'P'; k[body & (x > 0)] = 'Y'; k[body & (x == 0) & (z > c['cab']) & (y < 1.35)] = 'U'; k[body & (abs(p[:, 0]) < .62) & (y < 1.0)] = 'U'; k[blue] = 'C'; k[blue & (x > 0)] = 'A'; k[blue & (x == 0) & hi & (c['csz'] > .45)] = 'G'
    k[orange] = 'A'; k[orange & (x == 0) & hi] = 'G'; k[n == 'Material__25'] = 'P'; k[(n == 'Material__25') & (z > -1.2)] = 'k'; k[n == 'Material__30'] = 'P'; k[(n == 'Material__30') & (z < c['nose'] + .75) & (y < 2.0)] = 'K'; k[n == 'wire_118118118'] = 'C'; k[n == 'Material__46'] = 'H'; k[n == 'Material__35'] = 'K'; k[(n == 'Material__35') & (z < c['cab'] + 1) & (y > 1.0) & (y < 2.0) & (abs(p[:, 0]) > .9)] = 'P'; k[(n == 'Material__25') & (y > 1.0) & (abs(p[:, 0]) > .9)] = 'P'; k[n == 'Material__28'] = 'S'
def fix_camaro(c):
    k, y, z = c['code'], c['c'][:, 1], c['c'][:, 2]; g = c['nm'] == 'Glass'; ends = (z < c['nose'] + .75) | (z > c['tail'] - .55); k[g & ends & (y < .92)] = 'L'; k[g & (z > c['tail'] - .55) & (y < .95)] = 'T'; w = c['part'] > 0; k[w & (c['nm'] == 'Black_Difffuse')] = 'Y'; k[w & (c['nm'] == 'White_Glossy')] = 'A'; k[(~w) & (c['nm'] == 'White_Glossy')] = 'C'
def fix_bronco(c):
    k, w, n = c['code'], c['part'] > 0, c['nm']; spare = (c['c'][:, 2] > c['tail'] - .42) & (np.hypot(c['c'][:, 0] - c['sx'], c['c'][:, 1] - c['sy']) < .45); b = np.char.endswith(n, 'black') & ~np.char.endswith(n, 'dinghyblack') & ~np.char.endswith(n, 'latticeblack'); k[b & w & (c['rr'] > .62)] = 'Y'; k[b & w & (c['rr'] <= .62)] = 'a'
    k[b & spare & (np.hypot(c['c'][:, 0] - c['sx'], c['c'][:, 1] - c['sy']) > .24)] = 'Y'; g = k == 'L'; k[g & (c['c'][:, 2] > c['tail'] - .9)] = 'T'
def ytyre(ratio): 
    def f(c): k, w = c['code'], c['part'] > 0; m = np.isin(k, ['K', 'k', 'U', 'N']) & w; k[m & (c['rr'] > ratio)] = 'Y'
    return f
# length m, wheelbase m, yaw so the nose ends at -z, m: 'regex=code' pairs tried before the guesses, plate: heights of the plates (front, rear)
C = {
 'f150': dict(L=5.89, wb=3.68, yaw=180, plate=(.62, .72), fix=ytyre(.60), m='beige_ford|ford_blue|Ford_Body_Color|^carpaint$=P;Color_M06=K;Color_002$=C;Color_002_1=C;Color_007$=K;Color_008$=K;Color_008_2|Color_009=U;material_47=S;material_25=k;0131_Silver=A;0135_DarkGray_1=D;0135_DarkGray_2=L;Red_Glass|DarkRed|0020_Red|material_42=T;Glass_Blue|rear_window=G;Metal_Steel=S;Color_M07|Color_007_1|Carpet|material_75|Wood|Formica|Color_L25=I;Color_M03|Color_M00=i;Fencing=X;chrome=C'),
 'ram': dict(L=5.82, wb=3.57, yaw=180, plate=(.62, .66), drop='^0-', m='^Base$=P;interior=I;pure_black=U;black_plastic=K;EVM_chrome=C;Tires=Y;^Glass$=G;hl_lamps=H;plexiglass=L;taillight=T;^mirror$=M;grey_plastic=S;hl_blink=B;chrome1=C'),
 'model3': dict(L=4.69, wb=2.875, yaw=0, plate=(.42, .86), m='^primary$=P;^glass=G;tembus_red=L;JUST_BLACK=U;wheels.6|wheels.4=A;wheels.3|wheels.2=Y;wheels|hub_=D;mirror_inside=M;black_lights|front_black=K;back_chrome|aluminium|movsteer_1.0.1=S;right_front_light|left_front_light|foglight=H;rear_light|breaklight|light_pant|pantulans=T;revlight=R;indicator=B;platnomor=X;satin_red=J;Seat|Putih=i;Carpet|Plastic|belt|dvor|movsteer|door|suspensi|hitam=I;light_night=S'),
 'civic': dict(L=4.63, wb=2.70, unsteer=-23, paint=34000, rim=.72, yaw=90, plate=(.44, .80), fix=ytyre(.66), m='main_material=P;^black$|blackk|black_chrom|jaring=K;^kaca$=G;chrom_1$|Honda=A;^chrom$|texture=C;kaca_lampu=L;Lampu_belakang|emiter_Back|^material$=T;kuning=B;^emiter$=H;spion=M'),
 'tucson': dict(L=4.48, wb=2.67, yaw=180, plate=(.52, .86), m='varnish=P;black_plastic=K;sits|panel=I;^interior$=i;^glass$=G;rubber=Y;^metal$=C;metal_dark=A;chrome=C;brakelights=T;^brakes$=J;mirror_=M;front_lamps=H;blink=B;rearlights=R'),
 'q7': dict(L=5.05, wb=2.994, yaw=180, plate=(.50, .92), m='varnish=P;black_plastic=K;sits|panel=I;^interior$=i;^glass$=G;rubber=Y;^metal$=C;metal_dark=A;chrome=C;brakelights=T;^brakes$=J;mirror_=M;front_lamps=H;blink=B;rearlights=R'),
 'bronco': dict(L=4.81, wb=2.95, yaw=180, plate=(.66, .75), old=0, fix=fix_bronco, m='Carbonized=P;Wildtrak_black=K;leather|seats|ceinture=I;generic_gl=G;vitres_ext=L;generic_ty=A;yellow=J;Color_M03|lights_red|red2|dinghy=T;Brake_disk=D;generic_sm|scarab=H;lights_orange|Signals=B;^material$=X;4door|fordlogo=S'),
 'suburban': dict(L=5.70, wb=3.302, yaw=90, plate=(.52, .98), m='^default$=P;blackplast1$=K;blackplast$=K;tyre=Y;^Chrome$=C;inter01|Material__73|Material__75|Material__95=I;stuf=K;sticker=N;Material__9570=X;frlight=H;logo=L;tree|Material__12|wire|6873|9457=X', fix=lambda c: fix_suburban(c), cab=1),
 'compass': dict(L=4.40, wb=2.636, yaw=180, plate=(.50, .92), fix=lambda c: fix_compass(c), m='mat_13_1$=P;mat_13$=K;mat_16$=I;mat_20=I;mat_18$=P;mat_17|mat_10$|mat_18_1=K;mat_4_2|mat_4_3=G;mat_4_1=L;mat_10_3=K;mat_11$=A;Nissan=Y;mat_19=D;mat_11_1=C;mat_11_2=M;mat_10_1=X;mat_0_1=K;mat_0$=N'),
 'passat': dict(L=4.77, wb=2.79, yaw=0, plate=(.48, .84), drop='Default_Mat|Platform|platforma', twin=1, fix=ytyre(.66), m='prim_env=P;FF0C0C0C=I;FF040404=U;FF060606=k;A0333D3C=G;FF0F0F0F=K;FF999999__env_19=C;FF999999__env_12=A;FF640000=T;8C333333=L;9B7C3333=T;FFCCCCCC=I;FFFFDFB9=H;vehiclelights=H'),
 'camaro': dict(rim=0.77, L=4.84, wb=2.852, yaw=180, plate=(.36, .62), drop='Asphalt', fix=fix_camaro, m='Yellow=P;Black=K;White=C;^Glass$=G;Grey=S;Chevrolet=N;Carbon=K'),
 'corvette': dict(L=4.63, wb=2.722, yaw=0, plate=(.30, .72), drop='Invisible|Engine', m='Body_Color=P;^Interior|Carpet|Seats|Gauges|Bolt|Trim|Grill_4|Mat_super=I;^Black$|Plastic|Painted_Black|Carbon|Grille=K;^Misc=U;^material$=a;Tire=Y;Brake_Disc=D;Other_Gl|Dark_Engine|Windshield=G;^Lights$=K;Aluminium=S;Chrome=C;Taillights|Brake_Lights=T;License=X;^Mirror$=M;Indicator=B;Reverse=R;Day_Lights|Headlights=H', fix=lambda c: fix_corvette(c)),
 'cruze': dict(L=4.60, wb=2.685, yaw=180, plate=(.36, .86), old=0, m='material_0$=P;material_14$|material_13$|material_28$|material_15$=I;material_3$|material_21$|material_18$=K;material_27$=Y;material_29$=G;material_26$=K;material_4$=D;material_17$|material_16$=A;material_7$=X;material_8$=T;material_1$|material_2$|material_19$=C;material_22$|material_24$|material_20$|material_5$=L;material_10$=J;material_11$|material_25$|material_9$|material_12$=X;material_6$=R;material_23$=B'),
 'mustang': dict(rim=0.74, L=4.79, wb=2.72, yaw=180, plate=(.36, .62), drop='engine', m='^Paint$=P;paint1=P;interior|Interior|_o$=I;^Base$=U;^Coloured$|Grille|Textured|Coloured=K;Wheel2A=Y;Wheel1A=a;wire_=K;GlassRed=T;Glass=G;^Lights$=H;Badge=S;Calliper=J', fix=lambda c: fix_mustang(c)),
 'sprinter': dict(L=5.91, wb=3.665, yaw=180, plate=(.52, 1.02), m='Carrosserie=Q;Interr=I;Chassis=N;Autre=N;^material$=N;Vitre=G;Phare=O;Porte=X', wt=1),
 'cascadia': dict(L=9.1, wb=0, yaw=180, plate=(.62, .72), m='Material=N', fix=fix_cascadia, cab=1, door=('GREY HIGHLANDS', 'TRANSPORT LTD')),
 'dump': dict(L=8.0, wb=0, yaw=180, pca=1, plate=(.62, .95), tint=[(.30, .45)], m='Material_0$=Q;Mat.2|Mat.1=X;Default_Material$=N;^material$=N', wt=1, dark=1),
 'crownvic': dict(L=5.4, wb=2.913, yaw=180, plate=(.50, .80), m='main_frame=Q;interior=I;wheels=N;fs_vector=N;plate=X;glass=N', wt=1, fix=lambda c: fix_crownvic(c)),
 'explorer': dict(L=5.05, wb=3.025, yaw=0, pca=1, plate=(.62, .98), m='Armor1Mtl.001=P;Armor1Mtl$|Meshpart2Mtl.002=G;Meshpart25|3Mtl.005=C;Meshpart1Mtl.011=N;Plate1=X;part10Mtl$=T;Td61|Fb|Rb|Hl11=N', fix=lambda c: fix_explorer(c)),
 'tractor': dict(L=5.2, wb=0, yaw=270, eye=[0, 2.55, 1.05], m='wheelFlap|hull|roof|body=Q'),
 'sedan10': dict(L=4.75, wb=2.8, yaw=90, plate=(.40, .82), m='solar_body=P;solar_void=I;solar_glass$=G;glass_rim=K;headlights=O;07_=C;bottom=K;tier=A', wt=1), 'suvgen': dict(L=4.75, wb=2.75, yaw=90, plate=(.50, .92), m='dust_body=P;dust_void=I;dust_glass$=G;glass_rim=K;headlights=O;bottom=K;tier=A', wt=1),
 'pickup90': dict(L=5.4, wb=3.34, yaw=90, plate=(.56, .70), m='^body$=P;Numberplates=X;lights=O;INTERIOR=N;GLASS=G;BOTTOM=N;Stamped=N', wt=1),
 'cessna': dict(L=7.85, wb=0, yaw=180, plane=1, m='fuse|tail|wings|pants|controll=Q;glass=G;black=K;chair|inside=N;spinner=C', reg='C-FHNV'), 'piper': dict(L=7.25, wb=0, yaw=90, plane=1, m='DefaultWhite$=Q;transparent=G', reg='C-FKGD'),
 'harley': dict(L=2.4, wb=0, yaw=180, eye=[0, 1.52, .36], drop='wingblack', m='^chrome$=C;tire=Y;body_color=P;seat=N;brakedisc=D;brakelight=O;headlight=O;reflect=O;spdglass=L;Mirror=M;black_chrome=K;black=K'),
}
for n, k, L in [('schoolbus', 'school_bus', 9.6), ('firetruck', 'fire_truck', 9.6), ('ambulance', 'ambulance', 6.9), ('garbage', 'garbage_truck', 9.2), ('towtruck', 'towtruck', 7.9), ('postvan', 'postvan', 5.9), ('service', 'rdservtruck', 5.6)]: C[n] = dict(f='civil', nodes='^' + k, L=L, wb=0, yaw=180 if n in ('schoolbus', 'firetruck', 'garbage', 'towtruck') else 0, pca=1, grade=1, wt=1, m='(?i)glass=G;optics=O;decal=V;.=Q', plate=dict(schoolbus=(.72, .82), firetruck=(.60, .62), ambulance=(.62, .52), garbage=(.70, .75), towtruck=(.58, .60), postvan=(.52, .60), service=(.60, .72))[n])
C['postvan'].update(tint=[(.55, .72), (.10, .19)], decals={'postvan_decal': 'COURIER'}); C['schoolbus'].update(decals={'decals_tex_1': 'schoolbus'}); C['firetruck'].update(decals={'firetruck_decals': 'fire'})
for n, k, w, L, t in [('minivan', 'minivan', 'D', 4.95, [(0, .04), (.95, 1)]), ('hatch', 'Hatchback', 'B', 4.1, [(.10, .2)]), ('compact', 'Compact', 'C', 3.9, [(.44, .62)])]: C[n] = dict(f='pack', nodes=f'^{k}|^Wheel_{w}\\d*_', L=L, wb=0, yaw=180 if n == 'hatch' else 0, pca=1, tint=t, wt=1, m='(?i)glass=G;optics=O;Body=Q;Whee[lk]=N', plate=(.42, .82))
def fix_suburban(c):
    k, n, z, y = c['code'], c['nm'], c['c'][:, 2], c['c'][:, 1]; flat = (n == 'blackplast1') & (y > 1.12) & (y < 1.82) & (c['csz'] > .30); k[flat] = 'G'; k[(n == 'blackplast') & (z > c['tail'] - .75) & (y > 1.12) & (y < 1.85) & (c['csz'] > .4) & (abs(c['g'][:, 2]) > .3)] = 'G'; k[(n == 'logo') & (z > 0)] = 'T'; k[(n == 'Chrome') & (c['part'] > 0)] = 'A'
def fix_compass(c): k, p = c['code'], c['c']; k[(p[:, 2] > c['tail'] - .62) & (abs(p[:, 0]) > .40) & (p[:, 1] > .88) & (p[:, 1] < 1.10) & np.isin(k, ['K', 'G', 'L', 'I', 'N'])] = 'T'
def fix_corvette(c): g = c['nm'] == 'Other_Glasses_than_Windshield'; z = c['c'][:, 2]; c['code'][g & (c['c'][:, 1] < .86) & (z < c['nose'] + 1.2)] = 'L'; c['code'][g & (z > c['tail'] - .5)] = 'T'
def fix_mustang(c): g = c['code'] == 'G'; z, y = c['c'][:, 2], c['c'][:, 1]; c['code'][g & (z < c['nose'] + .9) & (y < .85)] = 'L'
def fix_crownvic(c): c['code'][(c['nm'] == 'glass')] = 'G'; z, y = c['c'][:, 2], c['c'][:, 1]; e = (c['nm'] == 'glass') & ((z < c['nose'] + .8) | (z > c['tail'] - .6)) & (y < .95); c['code'][e] = 'O'
def fix_explorer(c):
    k, n, p = c['code'], c['nm'], c['c']; k[(n == 'Armor1Mtl') & (p[:, 1] < 1.0) & (p[:, 2] < c['nose'] + .8)] = 'L'; k[(n == 'Armor1Mtl') & (p[:, 1] < 1.15) & (p[:, 2] > c['tail'] - .45)] = 'T'; w = c['part'] > 0; k[w & (c['rr'] > .68)] = 'Y'
s2l = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); l2s = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
def weld(p, q): _, i = np.unique(np.round(p / q).astype('i8') @ np.array([1, 2097169, 4398050705407]), return_inverse=True); return i.ravel()
def comps(p, t, q=1e-4): i = weld(p, q); a = i[t]; n = i.max() + 1; _, l = connected_components(coo_matrix((np.ones(len(a) * 2), (np.r_[a[:, 0], a[:, 1]], np.r_[a[:, 1], a[:, 2]])), shape=(n, n)), directed=False); return l[a[:, 0]]
def boxes(P, T, cp): nc = cp.max() + 1; lo, hi = np.full((nc, 3), 1e9), np.full((nc, 3), -1e9); [(np.minimum.at(lo, cp, P[T[:, k]]), np.maximum.at(hi, cp, P[T[:, k]])) for k in range(3)]; return lo, hi
# ---------------------------------------------------------------- what can be seen
def samples(P, T): a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; gn = np.cross(b - a, c - a); ar = np.linalg.norm(gn, axis=1) / 2; k = np.clip((ar / .0006).astype(int) + 2, 2, 4000); ti = np.repeat(np.arange(len(T)), k); r = np.random.default_rng(1); u, v = r.random((2, len(ti))); m = u + v > 1; u[m], v[m] = 1 - u[m], 1 - v[m]; return a[ti] + (b - a)[ti] * u[:, None] + (c - a)[ti] * v[:, None], ti, gn
def visible(P, T, glass, L, eyes, tol=.02):
    """Per triangle: seen from outside with the glass opaque, seen from outside through the glass, seen from the seat, and how often its front and its back were seen."""
    S, ti, gn = samples(P, T); n = len(T); ext, thr, seat = np.zeros((3, n), bool); fr, bk, f2, b2 = np.zeros((4, n)); op = ~glass[ti]; res = L / 260
    def put(i, h, sel, d, out, t):
        D = np.full(1024 * 1024, -1e9); np.maximum.at(D, i[sel], h[sel]); s = h > D[i] - t; out[ti[s]] = True; f = (gn[ti] @ d if d.ndim == 1 else (gn[ti] * d).sum(1)) > 0; a, b = (fr, bk) if out is ext else (f2, b2); np.add.at(a, ti[s & f], 1); np.add.at(b, ti[s & ~f], 1)
    for el in (-4, 12, 35, 65, 89):
        for az in (range(0, 360, 30) if el < 80 else [0]):
            e, z = math.radians(el), math.radians(az + el); d = np.array([math.cos(e) * math.sin(z), math.sin(e), math.cos(e) * math.cos(z)]); x = np.array([math.cos(z), 0, -math.sin(z)]); y = np.cross(d, x); i = ((S @ x) / res + 400).astype(int) * 1024 + ((S @ y) / res + 400).astype(int); h = S @ d; put(i, h, np.ones(len(S), bool), d, ext, tol); put(i, h, op, d, thr, tol)
    for eye in eyes:
        q = S - eye; ax = np.abs(q).argmax(1); m = np.take_along_axis(np.abs(q), ax[:, None], 1)[:, 0] + 1e-6; s = np.take_along_axis(q, ax[:, None], 1)[:, 0] > 0; o = np.array([[1, 2], [0, 2], [0, 1]])[ax]; uv = np.take_along_axis(q, o, 1) / m[:, None]; i = (ax * 2 + s) * 160000 + ((uv[:, 0] * .5 + .5) * 399).astype(int) * 400 + ((uv[:, 1] * .5 + .5) * 399).astype(int); put(i, -np.linalg.norm(q, axis=1), op, -q, seat, .04)
    e = fr + bk > 0; return ext, thr, seat, np.where(e, fr, f2), np.where(e, bk, b2)
def comp_side(cp, fr, bk): f, b = np.bincount(cp, fr), np.bincount(cp, bk); return (b > 3 * f)[cp]      # the whole piece must be inside out, not one triangle of it
def simp(V, T, n, err, at, lock=False, keep=False):
    if len(T) <= n: return T
    ix = T.astype('u4').ravel().copy(); d = np.empty_like(ix); k = mo.simplify_with_attributes(d, ix, V.astype('f4'), at.astype('f4'), np.full(at.shape[1], .35, 'f4'), target_index_count=n * 3, target_error=err, options=(mo.SIMPLIFY_LOCK_BORDER if lock else 0) | (0 if keep else mo.SIMPLIFY_PRUNE)); o = d[:k].reshape(-1, 3)
    if not lock and len(o) > n * 1.5 and err > .2: d = np.empty_like(ix); k = mo.simplify_sloppy(d, ix, V.astype('f4'), target_index_count=n * 3, target_error=err * 2.5); o = d[:k].reshape(-1, 3)
    return o.astype('i8')
def far(V, T, n, err, at, wk):
    # the distant levels: join vertices that differ only in their normal, thin that out, then give every corner back the original vertex that suits its new triangle
    if len(T) <= n: return T
    us, inv = np.unique(T, return_inverse=True); T1 = wk[us][inv].reshape(T.shape); u, T1 = np.unique(T1, return_inverse=True); T1 = T1.reshape(-1, 3); T1 = T1[(T1[:, 0] != T1[:, 1]) & (T1[:, 1] != T1[:, 2]) & (T1[:, 0] != T1[:, 2])]; P1 = np.zeros((len(u), 3)); N1 = np.zeros((len(u), at.shape[1])); c = np.zeros(len(u)); g = np.searchsorted(u, wk[us]); np.add.at(N1, g, at[us]); np.add.at(c, g, 1); P1[g] = V[us]; N1 /= c[:, None]
    o = simp(P1, T1, n, err, N1); fn = np.cross(P1[o[:, 1]] - P1[o[:, 0]], P1[o[:, 2]] - P1[o[:, 0]]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
    od = np.argsort(g, kind='stable'); st = np.searchsorted(g[od], np.arange(len(u) + 1)); q = o.ravel(); f = np.repeat(fn, 3, 0); ln = (st[1:] - st[:-1])[q]; row = np.repeat(np.arange(len(q)), ln); cand = us[od[np.repeat(st[q], ln) + np.arange(len(row)) - np.repeat(np.cumsum(ln) - ln, ln)]]; sc = (at[cand][:, :3] * f[row]).sum(1); so = np.lexsort((-sc, row)); fst = np.unique(row[so], return_index=True)[1]; return cand[so[fst]].reshape(-1, 3)
# ---------------------------------------------------------------- artwork
FT = '/System/Library/Fonts/Supplemental/'
def font(f, s): return ImageFont.truetype(FT + f, s)
def text(d, xy, t, f, s, fill, w=None):
    x, y = xy; q = font(f, s); l, u, r, b = d.textbbox((0, 0), t, font=q)
    if w and r - l > w: q = font(f, int(s * w / (r - l))); l, u, r, b = d.textbbox((0, 0), t, font=q)
    d.text((x - (l + r) / 2, y - (u + b) / 2), t, font=q, fill=fill)
def art(kind, flip=False):
    if kind == 'hps':                                  # Hanover: white car, a blue sweep edged in gold
        im = Image.new('RGBA', (2048, 512), (20, 45, 120, 0)); d = ImageDraw.Draw(im); B, Y = (16, 40, 112, 255), (214, 160, 36, 255)
        def band(o, c, h): top = [(x, 250 - 150 * (x / 2048) ** 1.6 + o) for x in range(0, 2049, 32)]; d.polygon(top + [(x, y + h * (.25 + .75 * x / 2048)) for x, y in reversed(top)], fill=c)
        band(0, B, 110); band(-26, Y, 16); im = im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im; d = ImageDraw.Draw(im); return im
    if kind == 'police': im = Image.new('RGBA', (1024, 256), (16, 40, 112, 0)); d = ImageDraw.Draw(im); text(d, (512, 110), 'POLICE', 'Arial Black.ttf', 210, (16, 40, 112, 255), 990); text(d, (512, 226), 'HANOVER POLICE SERVICE', 'Arial Bold.ttf', 52, (16, 40, 112, 255), 900); return im
    if kind == 'policeW': im = Image.new('RGBA', (1024, 256), (240, 240, 240, 0)); d = ImageDraw.Draw(im); text(d, (512, 110), 'POLICE', 'Arial Black.ttf', 210, (244, 244, 240, 255), 990); return im
    if kind == 'opp': im = Image.new('RGBA', (1024, 512), (12, 28, 84, 0)); d = ImageDraw.Draw(im); text(d, (512, 150), 'O.P.P.', 'Arial Black.ttf', 280, (12, 28, 84, 255), 980); d.rectangle((40, 300, 984, 316), fill=(200, 150, 40, 255)); text(d, (512, 372), 'ONTARIO PROVINCIAL POLICE', 'Arial Bold.ttf', 72, (12, 28, 84, 255), 980); return im.crop((0, 0, 1024, 420))
    if kind == '911': im = Image.new('RGBA', (512, 256), (240, 240, 240, 0)); d = ImageDraw.Draw(im); text(d, (256, 90), 'EMERGENCY', 'Arial Bold.ttf', 60, (238, 238, 234, 255)); text(d, (256, 180), '9-1-1', 'Arial Black.ttf', 120, (238, 238, 234, 255)); return im
    if kind.startswith('reg:'): im = Image.new('RGBA', (1024, 192), (18, 24, 40, 0)); d = ImageDraw.Draw(im); text(d, (512, 96), kind[4:], 'Arial Bold.ttf', 200, (18, 24, 40, 255), 1000); return im
    if kind.startswith('door:'): a, b = kind[5:].split('|'); im = Image.new('RGBA', (1024, 384), (240, 240, 236, 0)); d = ImageDraw.Draw(im); text(d, (512, 120), a, 'Arial Bold Italic.ttf', 150, (236, 236, 230, 255), 990); d.rectangle((60, 205, 964, 214), fill=(236, 236, 230, 255)); text(d, (512, 280), b, 'Arial Bold.ttf', 92, (236, 236, 230, 255), 900); return im
def redecal(kind, im):                                 # the pack's lettering is stored upside down; keep its layout
    im = im.transpose(Image.FLIP_TOP_BOTTOM); d = ImageDraw.Draw(im); w, h = im.size
    if kind == 'COURIER': im = Image.new('RGBA', im.size, (30, 60, 130, 0)); d = ImageDraw.Draw(im); text(d, (w * .5, h * .3), 'GREY BRUCE', 'Arial Bold.ttf', int(h * .3), (24, 52, 120, 255), w * .76); text(d, (w * .5, h * .72), 'COURIER', 'Arial Black.ttf', int(h * .34), (24, 52, 120, 255), w * .76)
    if kind == 'schoolbus':
        a = np.array(im); y0, y1 = int(h * .19), int(h * .31); a[y0:y1] = 0; im = Image.fromarray(a); d = ImageDraw.Draw(im); text(d, (w * .5, h * .25), 'GREY BRUCE STUDENT TRANSIT', 'Arial Bold.ttf', int(h * .09), (12, 12, 12, 255), w * .92)
    if kind == 'fire': a = np.array(im); y0, y1 = int(h * .57), int(h * .70); a[y0:y1] = 0; im = Image.fromarray(a); d = ImageDraw.Draw(im); text(d, (w * .5, h * .635), 'HANOVER FIRE DEPT', 'Arial Bold.ttf', int(h * .085), (236, 232, 220, 255), w * .94)
    return im.transpose(Image.FLIP_TOP_BOTTOM)
# ---------------------------------------------------------------- simple solids: triangles (n,3,3) with normals
def ball(c, r, nu=10, nv=7):
    a = np.linspace(0, 2 * math.pi, nu + 1); b = np.linspace(-math.pi / 2, math.pi / 2, nv + 1); v = lambda i, j: np.array([math.cos(b[j]) * math.cos(a[i]), math.sin(b[j]), math.cos(b[j]) * math.sin(a[i])]); t = []
    for i in range(nu):
        for j in range(nv): q = [v(i, j), v(i, j + 1), v(i + 1, j + 1), v(i + 1, j)]; t += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    n = np.array(t); r = np.array(r) * np.ones(3); p = n * r + c; n = n / r; return p, n / np.linalg.norm(n, axis=2, keepdims=True)
def limb(a, b, ra, rb, k=8):
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); u = np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(d, u); t, m = [], []
    for i in range(k): e, f = [u * math.cos(x) + w * math.sin(x) for x in (2 * math.pi * i / k, 2 * math.pi * (i + 1) / k)]; q = [a + e * ra, b + e * rb, b + f * rb, a + f * ra]; t += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]; m += [[e, e, f], [e, f, f]]
    return np.array(t), np.array(m)
def slab(lo, hi, tilt=0):
    lo, hi = np.array(lo, float), np.array(hi, float); c = (lo + hi) / 2; t, m = [], []
    for ax in range(3):
        for s in (-1, 1):
            u, v = [(1, 2), (2, 0), (0, 1)][ax]; q = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): p = c.copy(); p[ax] += s * (hi - lo)[ax] / 2; p[u] += a * (hi - lo)[u] / 2; p[v] += b * (hi - lo)[v] / 2; q.append(p)
            n = np.zeros(3); n[ax] = s; t += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]; m += [[n] * 3] * 2
    t, m = np.array(t), np.array(m); R = np.array([[1, 0, 0], [0, math.cos(tilt), -math.sin(tilt)], [0, math.sin(tilt), math.cos(tilt)]]); b = np.array([c[0], lo[1], c[2]]); return (t - b) @ R.T + b, m @ R.T
def person(eye, wheel):                                # sits with the eyes at `eye`, hands on the wheel
    x, y, z = eye; o = []; skin, shirt, hair = (.40, .24, .17), (.07, .09, .13), (.03, .02, .015); add = lambda s, c: o.append((*s, c))
    add(ball((x, y - .01, z + .07), (.075, .115, .095)), skin); add(ball((x, y + .035, z + .085), (.082, .095, .100)), hair); add(limb((x, y - .10, z + .08), (x, y - .19, z + .10), .055, .065), skin); add(ball((x, y - .34, z + .12), (.205, .19, .125)), shirt); add(limb((x, y - .34, z + .12), (x, y - .66, z + .12), .175, .165, 10), shirt)
    for s in (-1, 1): el = (x + s * .27, y - .50, z - .06); add(limb((x + s * .18, y - .25, z + .10), el, .055, .045), shirt); add(limb(el, (x + s * .15, wheel[1] + .08, wheel[2] + .03), .042, .035), skin)
    return o
def cabin(ws, eye, W):                                 # seats, dash and wheel for shells that come without an inside
    zb, yb, zt, yt, hw = ws; o = []; dk, sd, md = (.030, .029, .028), (.055, .052, .048), (.045, .044, .043); f = eye[1] - 1.08; hw = min(hw, W / 2 - .12)
    o.append((*slab((-hw, f, zb + .12), (hw, yb - .03, zb + .62), 0), dk)); o.append((*slab((-hw, f - .05, zb), (hw, f, eye[2] + 1.6)), md))
    for s in (-1, 1): x = eye[0] * -s; o += [(*slab((x - .24, f + .22, eye[2] - .28), (x + .24, f + .42, eye[2] + .24)), sd), (*slab((x - .23, f + .40, eye[2] + .16), (x + .23, f + .98, eye[2] + .30), .16), sd), (*slab((x - .13, f + 1.0, eye[2] + .28), (x + .13, f + 1.20, eye[2] + .37), .12), sd)]
    c = np.array([eye[0], eye[1] - .36, eye[2] - .48]); k = 14; a = [c + .19 * (np.array([math.cos(t), 0, 0]) + math.sin(t) * np.array([0, math.cos(.45), -math.sin(.45)])) for t in np.linspace(0, 2 * math.pi, k + 1)]; o += [(*limb(a[i], a[i + 1], .016, .016, 5), dk) for i in range(k)]; o += [(*limb(c, a[i], .014, .014, 4), dk) for i in (0, 7, 10)]; return o
def clip(tri, box):                                    # tri: rows of (u, v, extra...); keep the part inside the box
    for ax, lim, s in ((0, box[0], 1), (0, box[1], -1), (1, box[2], 1), (1, box[3], -1)):
        out = []; 
        for i in range(len(tri)): a, b = tri[i - 1], tri[i]; da, db = (a[ax] - lim) * s, (b[ax] - lim) * s; (da >= 0) != (db >= 0) and out.append(a + (b - a) * (da / (da - db))); db >= 0 and out.append(b)
        tri = out
        if len(tri) < 3: return []
    return tri
# ---------------------------------------------------------------- one vehicle
def one(name):
    c = C[name]; g, b = load(f"{G}/{c.get('f', name)}.glb"); W = mats(g); P, N, UV, T, M = [], [], [], [], []; off = 0; rules = [r.rsplit('=', 1) for r in c['m'].split(';')]
    for i, nd in enumerate(g['nodes']):
        if 'mesh' not in nd or i not in W or (c.get('nodes') and not re.search(c['nodes'], nd.get('name', ''))): continue
        for p in g['meshes'][nd['mesh']]['primitives']:
            m = p.get('material', -1); mn = g['materials'][m].get('name', '') if m >= 0 else ''
            if p.get('mode', 4) != 4 or c.get('drop') and re.search(c['drop'], mn): continue
            v = acc(g, b, p['attributes']['POSITION']).astype('f8'); t = (acc(g, b, p['indices']).ravel() if 'indices' in p else np.arange(len(v))).reshape(-1, 3).astype('i8'); A = W[i]; v = v @ A[:3, :3].T + A[:3, 3]
            if np.linalg.det(A[:3, :3]) < 0: t = t[:, ::-1]
            if 'NORMAL' in p['attributes']: n = acc(g, b, p['attributes']['NORMAL']).astype('f8') @ np.linalg.inv(A[:3, :3])
            else: n = np.zeros_like(v); f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); [np.add.at(n, t[:, k], f) for k in range(3)]
            n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; u = acc(g, b, p['attributes']['TEXCOORD_0']).astype('f8') if 'TEXCOORD_0' in p['attributes'] else np.zeros((len(v), 2)); P.append(v); N.append(n); UV.append(u); T.append(t + off); M.append(np.full(len(t), m)); off += len(v)
    P, N, UV, T, M = (np.concatenate(a) for a in (P, N, UV, T, M))
    # ---- orient and scale
    a = 0
    if c.get('pca'): q = P[:, [0, 2]] - P[:, [0, 2]].mean(0); w, e = np.linalg.eigh(q.T @ q); a = math.atan2(e[0, 1], e[1, 1])
    rot = lambda a: np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]]); R = rot(math.radians(c['yaw'])) @ rot(a); P, N = P @ R.T, N @ R.T; lo, hi = np.percentile(P, .05, 0), np.percentile(P, 99.95, 0); P -= [(lo[0] + hi[0]) / 2, P[:, 1].min(), (lo[2] + hi[2]) / 2]; P *= c['L'] / (hi[2] - lo[2])
    # ---- wheels: tyre-shaped components near the ground
    if c.get('unsteer'):                               # the source was posed with its front wheels turned
        cp = comps(P, T); lo, hi = boxes(P, T, cp); sz, ct = hi - lo, (lo + hi) / 2
        for sd in (-1, 1):
            q = (sz[:, 1] > .5) & (sz[:, 1] < .7) & (sz[:, 2] > .45) & (sz[:, 2] < .75) & (sz[:, 0] < .55) & (ct[:, 0] * sd > .55) & (ct[:, 0] * sd < 1) & (ct[:, 2] < 0); v = np.unique(T[q[cp]]); m0 = (P[v].min(0) + P[v].max(0)) / 2; R_ = (P[v, 1].max() - P[v, 1].min()) / 2
            g_ = (np.abs(lo[:, 1:] - m0[1:]).max(1) < R_ * 1.08) & (np.abs(hi[:, 1:] - m0[1:]).max(1) < R_ * 1.08) & (np.abs(ct[:, 0] - m0[0]) < .30); g_ = g_[cp]; v = np.unique(T[g_]); an = math.radians(c['unsteer']); Rm = np.array([[math.cos(an), 0, math.sin(an)], [0, 1, 0], [-math.sin(an), 0, math.cos(an)]]); print(name, 'front wheel at', m0.round(3), 'radius', round(R_, 3), int(g_.sum()), 'triangles turned', flush=True)
            P[v] = (P[v] - m0) @ Rm.T + m0; N[v] = N[v] @ Rm.T
    cp = comps(P, T); lo, hi = boxes(P, T, cp); sz, ct = hi - lo, (lo + hi) / 2; big = 2.1 if name == 'tractor' else 1.2; mr = .28 if not c.get('plane') else .25; ty = (abs(sz[:, 1] - sz[:, 2]) < .07 * sz[:, 1].clip(.3)) & (sz[:, 1] > mr * 1.6) & (sz[:, 1] < big) & (sz[:, 0] < (.75 if c['wb'] else 1.1) * sz[:, 1]) & (sz[:, 0] > .05) & (lo[:, 1] < .14); wh = []
    for i in sorted(np.where(ty)[0], key=lambda i: (-round(sz[i, 1], 1), -round(abs(ct[i, 0]), 2), -sz[i, 1])):
        if not any(abs(ct[i, 2] - w[2]) < .3 * sz[i, 1] and abs(ct[i, 0] - w[0]) < .45 for w in wh): wh.append([*ct[i], sz[i, 1] / 2, sz[i, 0]])
    lone = []
    for w in list(wh):                                 # a tyre fused to other parts: trust its mirror twin
        if abs(w[0]) > .4 and not c.get('plane') and not any(abs(v[2] - w[2]) < .25 and v[0] * w[0] < 0 for v in wh): wh.append([-w[0], *w[1:]]); lone.append(w)
    if wh and c['wb']:
        z = np.array([w[2] for w in wh]); s = c['wb'] / (z.max() - z.min()) if z.max() - z.min() > 1 else 1
        if .85 < s < 1.18: P *= s; lo *= s; hi *= s; ct *= s; sz *= s; lone = [[v * s for v in w] for w in lone]; wh = [[v * s for v in w] for w in wh]
    if name == 'tractor': f = wh[0][2]; wh += [[x, 1.05, f + 3.15, 1.05, .6] for x in (-1.45, 1.45)]        # rear tyres are fused to the fenders
    inw = lambda w: ((e := np.maximum(abs(lo[:, 1:] - [w[1], w[2]]), abs(hi[:, 1:] - [w[1], w[2]])).max(1)) < w[3] * 1.02) & (np.hypot(ct[:, 1] - w[1], ct[:, 2] - w[2]) < w[3] * .75) & (abs(ct[:, 0] - w[0]) < w[4] * .5 + .16) & (sz[:, 0] < w[4] + .15)
    if c.get('twin'):                                  # wheels modelled on one side only: mirror them
        nt = len(T)
        for w in lone: s = np.r_[inw(w)[cp], np.zeros(len(T) - nt, bool)]; t = T[s]; u, ix = np.unique(t, return_inverse=True); T = np.r_[T, ix.reshape(-1, 3)[:, ::-1] + len(P)]; M = np.r_[M, M[s]]; P, N, UV = np.r_[P, P[u] * [-1, 1, 1]], np.r_[N, N[u] * [-1, 1, 1]], np.r_[UV, UV[u]]
        cp = comps(P, T); lo, hi = boxes(P, T, cp); sz, ct = hi - lo, (lo + hi) / 2
    zc = (max(w[2] for w in wh) + min(w[2] for w in wh)) / 2 if wh and not c.get('plane') else 0; gy = min(w[1] - w[3] for w in wh) if wh else 0; sh = np.array([0, gy, zc]); P -= sh; lo -= sh; hi -= sh; ct -= sh; wh = [[w[0], w[1] - gy, w[2] - zc, w[3], w[4]] for w in wh]; wh.sort(key=lambda w: (round(w[2]), w[0])); part = np.zeros(len(T), 'i8')
    for k, w in enumerate(wh): part[inw(w)[cp]] = k + 1
    for k, w in enumerate(wh):                         # every tyre stands on the ground
        dy = w[1] - w[3]
        if abs(dy) > .002 and not c.get('plane'): ix = np.unique(T[part == k + 1]); P[ix, 1] -= dy; w[1] = w[3]
    # ---- two skins on the same triangle (SketchUp fronts and backs): keep the one that faces out
    wi = np.sort(weld(P, 4e-4)[T], 1); _, inv, cnt = np.unique(wi, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); twin = cnt[inv] > 1
    # ---- materials: a letter for every triangle, then what the letter means
    mats_ = g.get('materials', []); auto, tex = {}, {}; code = np.full(len(T), 'N', '<U1'); nm = np.array([mats_[m].get('name', '') if m >= 0 else '' for m in M]); opacity = {}
    for m in np.unique(M):
        d = mats_[m] if m >= 0 else {}; n = d.get('name', ''); p = d.get('pbrMetallicRoughness', {}); f = p.get('baseColorFactor', [1, 1, 1, 1]); me, ro = p.get('metallicFactor', 1 if 'metallicRoughnessTexture' not in p else 0), p.get('roughnessFactor', 1); tx = p.get('baseColorTexture'); sg = d.get('extensions', {}).get('KHR_materials_pbrSpecularGlossiness')
        if sg: f = sg.get('diffuseFactor', [1, 1, 1, 1]); sp = max(sg.get('specularFactor', [1, 1, 1])); me, ro = float(sp > .5), 1 - sg.get('glossinessFactor', 1); tx = sg.get('diffuseTexture'); f = [*(np.array(sg.get('specularFactor', f)) if me else np.array(f[:3])), f[3]]
        al = f[3]; h = np.array(f[:3]); red = h[0] > .25 and h[1] < .25 * h[0] and h[2] < .3 * h[0]; amb = h[0] > .5 and .2 < h[1] < .75 * h[0] and h[2] < .2 * h[0]; blend = d.get('alphaMode') == 'BLEND'; k = next((q for r, q in rules if re.search(r, n)), None)
        if k is None: k = 'T' if (re.search(r'(?i)red', n) or red) and (blend or re.search(r'(?i)tail|brake|emit|light', n)) else 'B' if amb and (blend or re.search(r'(?i)blink|signal|turn', n)) else 'G' if re.search(r'(?i)glass|windsh', n) or blend and al < .97 else 'H' if re.search(r'(?i)headl|front_lamp', n) else 'Y' if re.search(r'(?i)tire|tyre|rubber', n) else 'C' if re.search(r'(?i)chrom', n) and h.mean() > .3 or me > .8 and h.mean() > .45 and not tx else 'N'
        code[M == m] = k; auto[m] = (h, 0 if tx else min(me, .6), np.clip(ro, .3, 1))
        if tx is not None and 'images' in g: tex[m] = tx['index']
    gc = P[T].mean(1); gn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); ar = np.linalg.norm(gn, axis=1); gn /= ar[:, None] + 1e-12; csz = sz.max(1)[cp]; rr = np.zeros(len(T)); body = part == 0; nose, tail = np.percentile(P[T[body]][:, :, 2], [.2, 99.8])
    for k, w in enumerate(wh): s = part == k + 1; rr[s] = np.hypot(gc[s, 1] - w[1], gc[s, 2] - w[2]) / w[3]
    sp = body & (gc[:, 2] > tail - .4) & (gc[:, 1] > .8); X = dict(nm=nm, code=code, c=gc, g=gn, part=part, rr=rr, csz=csz, nose=nose, tail=tail, cab=0, sx=0, sy=1.0)
    if name == 'cascadia': cabz = gc[(nm == 'Material__26') & (gc[:, 1] > 2.6)][:, 2].max(); X['cab'] = cabz - .1
    if name == 'bronco' and sp.any(): q = P[T[sp]].reshape(-1, 3); X['sx'], X['sy'] = np.median(q[:, 0]), np.median(q[:, 1])
    if c.get('fix'): c['fix'](X)
    if c.get('wt'): s = (part > 0) & np.isin(code, ['N', 'A']); code[s & (rr > .66)] = 'Y'          # painted tyres become rubber, the rim keeps its picture
    s = (code == 'T') & body & (gc[:, 2] < nose + 1.2); code[s] = np.where(gc[s][:, 1] < 1.2, 'L', 'B')      # nothing red faces forwards
    s = np.isin(code, ['H']) & body & (gc[:, 2] > 0); code[s] = np.where(gc[s][:, 1] > .8, 'T', 'R')
    if name != 'corvette': code[((code == 'L') | (code == 'G') & (gc[:, 1] < .64 * np.percentile(P[:, 1], 99.5)) & (csz < .8)) & body & (gc[:, 2] > tail - .75) & (gc[:, 1] > .5) & (abs(gc[:, 0]) > .3)] = 'T'
    old = None
    if c.get('plate') and c.get('old', 1): q = (code == 'X') & np.array([bool(re.search(r'(?i)plat|License|_9570|material_(11|25)$|mat_10_1|Wildtrak|^material$|Numberpl', n)) for n in nm]); old = [gc[q & s][:, 1].mean() if (q & s).any() else None for s in (gc[:, 2] < 0, gc[:, 2] > 0)]
    # calipers do not spin
    for k in range(1, len(wh) + 1): part[(part == k) & np.isin(code, ['J', 'j'])] = 119 + k
    if c.get('plane'):                                 # the blades: thin and tall at the very front
        s = (lo[:, 2] < nose + .55) & (sz[:, 2] < .4) & (np.maximum(sz[:, 0], sz[:, 1]) > .55) & (np.hypot(ct[:, 0], 0) < 1.2) & (hi[:, 1] > .9); part[s[cp]] = 100
    s = (part > 0) & (part < 100) & np.isin(code, ['A', 'a', 'C', 'S']) & (rr > (.70 if name == 'camaro' else .82)); code[s] = 'Y'
    glass = np.isin(code, ['G', 'L', 'V']); ends = lambda z, y: 0
    # ---- windshield and the driver's eyes
    Hh = np.percentile(P[:, 1], 99.5)
    if Hh < 2.3 and not c.get('plane'): code[(code == 'G') & body & (gc[:, 2] < nose + 1.0) & (gc[:, 1] < .55 * Hh)] = 'L'      # lamp covers, not windows
    ws = eye = None; tall = P[:, 1].max() > 2.3; s = (code == 'G') & body & (ar > 0) & ((abs(gn[:, 2]) > .5) & (gc[:, 1] > .42 * np.percentile(P[:, 1], 99)) & (gc[:, 2] < nose + .38 * (tail - nose)) if tall else (gn[:, 1] * np.sign(gn[:, 2] + 1e-9) * -1 > .12) & (abs(gn[:, 2]) > .2) & (gc[:, 1] > .52 * Hh) & (gc[:, 2] < nose + .55 * (tail - nose)))
    if s.any() and not c.get('plane') and name not in ('harley', 'tractor'):
        q = P[T[s]].reshape(-1, 3); q = q[q[:, 1] > q[:, 1].max() - 1.05]; top, bot = q[q[:, 1] >= np.percentile(q[:, 1], 88)], q[q[:, 1] <= np.percentile(q[:, 1], 12)]; ws = [bot[:, 2].min(), bot[:, 1].min(), np.median(top[:, 2]), top[:, 1].max(), np.percentile(abs(q[:, 0]), 99)]; eye = [-max(.34, ws[4] * .52), ws[3] - (.10 if c['wb'] else .22), max(ws[2] + .30, ws[0] + 1.02)]
    if c.get('eye'): eye = c['eye']
    see = eye if ws or c.get('plane') else None
    if c.get('plane'): eye = [-.26, 1.62, -1.02] if name == 'cessna' else [-.27, 1.50, -.85]
    # ---- keep what can be seen; the rest of what shows through the glass is the inside
    ext, thr, seat, fr, bk = visible(P, T, glass, c['L'], [see, [0, see[1] - .1, see[2] + .5]] if see else []); keep = (ext | thr | seat) & (code != 'X') & (~((part > 0) & (part < 100)) | ext | thr)
    if twin.any(): score = (fr + 1) / (fr + bk + 2) + .2 * np.isin(code, ['P', 'C', 'G']); best = np.full(cnt.shape, -1.); np.maximum.at(best, inv, score); first = np.full(cnt.shape, 1 << 40); ii = np.arange(len(T)); ok = score >= best[inv] - 1e-9; np.minimum.at(first, inv[ok], ii[ok]); keep &= ~twin | (first[inv] == ii)
    inside = keep & ~ext & (part == 0) & ~glass if not c.get('plane') and see else np.zeros(len(T), bool); code[inside & np.isin(code, ['P', 'Q', 'C'])] = 'I'
    out = keep & ext & (bk > 6 * fr + 6) & (comp_side(cp, fr, bk) if len(cp) == len(T) else True)      # modelled inside out: turn it round
    if out.any(): b0 = len(P); T = T.copy(); N0 = N[T[out]].reshape(-1, 3); f = np.repeat(-gn[out], 3, 0); N0 = np.where((N0 * f).sum(1, keepdims=True) < 0, -N0, N0); P, N, UV = np.r_[P, P[T[out]].reshape(-1, 3)], np.r_[N, N0], np.r_[UV, UV[T[out]].reshape(-1, 2)]; T[out] = (b0 + np.arange(len(N0)).reshape(-1, 3))[:, ::-1]; gn = np.where(out[:, None], -gn, gn)
    Sm, si, _ = samples(P, T); solid = keep & ext & (part == 0) & ~np.isin(code, ['G', 'V']); face = Sm[solid[si]]
    T, M, code, part, inside, cp = (a[keep] for a in (T, M, code, part, inside, cp)); gn = gn[keep]; gc = gc[keep]
    # ---- flat triangle records
    n = len(T); K = np.array([CODE[q][0] if q != 'N' else GEN for q in code]); tp, tn, uvt = P[T], N[T], UV[T].copy(); rgb = np.zeros((n, 3)); met, rou = np.zeros(n), np.zeros(n); flags = np.zeros(n, bool); use = []; im = {}; tint = c.get('tint'); isdec = {}
    def img(ti):
        if ti not in im: q = g['images'][g['textures'][ti].get('source', g['textures'][ti].get('extensions', {}).get('EXT_texture_webp', {}).get('source', 0))]; v = g['bufferViews'][q['bufferView']]; o = v.get('byteOffset', 0); im[ti] = Image.open(io.BytesIO(b[o:o + v['byteLength']])).convert('RGBA')
        return im[ti]
    for (m, q) in {(m, q) for m, q in zip(M, code)}:
        s = (M == m) & (code == q); h, me, ro = auto[m]
        if q in CODE: _, col, me, ro = CODE[q]
        else: col = None
        if col is not None and col != 'tex': rgb[s] = col; met[s], rou[s] = me, ro; continue
        met[s], rou[s] = me, ro
        if m not in tex: rgb[s] = h; continue
        t = uvt[s]; f = np.floor(t.mean(1) + 1e-6); t -= f[:, None]; inn = ((t > -.02) & (t < 1.02)).all((1, 2)); I = np.asarray(img(tex[m]), 'f4') / 255; std = I[..., :3].std((0, 1)).max(); area = np.linalg.norm(np.cross(tp[s, 1] - tp[s, 0], tp[s, 2] - tp[s, 0]), axis=1).sum() / 2; al = I[..., 3:].clip(.02)
        rgb[s] = h * s2l((I[..., :3] * al).sum((0, 1)) / al.sum((0, 1)))
        if inn.mean() > .85 and std > .02 and area > .004 and q != 'P': uvt[s] = np.clip(t, 0, 1); ti = tex[m]; use.append((area, ti)); w = np.where(s)[0][inn]; flags[w] = True; isdec[ti] = isdec.get(ti, 0) or (q == 'V'); src = np.full(n, -1) if not use[:-1] else src; src[w] = ti
    if not use: src = np.full(n, -1)
    # ---- lamps: position inside the lamp instead of a texture coordinate, and where the light comes from
    lamps = []; lu = np.zeros((n, 3, 2)); isl = np.zeros(n, bool); mz = (nose + tail) / 2
    for kk in (HEAD, TAIL, BLINK, REV, LENS, OPT):
        s = np.where((K == kk) & (part == 0) & ~inside)[0]
        if not len(s): continue
        q = tp[s]; sd = (q.mean(1)[:, 0] > 0) * 1 + (q.mean(1)[:, 2] > mz) * 2 + (abs(q.mean(1)[:, 0]) < .12) * 4; cl = comps(q.reshape(-1, 3), np.arange(len(q) * 3).reshape(-1, 3), .02)
        for a, k in {(a, k) for a, k in zip(sd, cl)}:
            w = s[(sd == a) & (cl == k)]; v = tp[w].reshape(-1, 3); l, h = v.min(0), v.max(0); d = np.maximum(h - l, .02); A = np.linalg.norm(np.cross(tp[w, 1] - tp[w, 0], tp[w, 2] - tp[w, 0]), axis=1).sum() / 2; lamps.append((kk, int(a), A, ((l + h) / 2).tolist(), d.tolist()))
            if kk != OPT: ax = 0 if d[0] > .6 * d[2] or d[0] > .1 else 2; lu[w, :, 0] = (tp[w][:, :, ax] - l[ax]) / d[ax]; lu[w, :, 1] = (tp[w][:, :, 1] - l[1]) / d[1]; isl[w] = True
    # ---- extras: written as they are, never simplified.  each: tris, normals, uv, class, part, rgb, metal, rough, source picture, level mask, inside
    EX = []; ex = lambda p, m, uv, k, pt=0, col=(1, 1, 1), me=0, ro=.5, sr=-1, lv=7, ins=0: EX.append((np.asarray(p, float).reshape(-1, 3, 3), np.asarray(m, float).reshape(-1, 3, 3), np.zeros((len(np.asarray(p).reshape(-1, 3, 3)), 3, 2)) if uv is None else np.asarray(uv, float).reshape(-1, 3, 2), k, pt, col, me, ro, sr, lv, ins))
    def rect(cx, cy, z, w, h, s, k, **a):             # upright rectangle facing -z (s -1) or +z (s 1); u runs left to right for the reader
        r = s; q = [[cx - r * w / 2, cy - h / 2, z], [cx + r * w / 2, cy - h / 2, z], [cx + r * w / 2, cy + h / 2, z], [cx - r * w / 2, cy + h / 2, z]]; u = [[0, 1], [1, 1], [1, 0], [0, 0]]; ix = [0, 1, 2, 0, 2, 3]; ex([q[i] for i in ix], [[0, 0, s]] * 6, [u[i] for i in ix], k, **a)
    W2 = np.percentile(abs(face[:, 0]), 99.5) if len(face) else 1; plates = []
    if c.get('plate'):
        for s, y0, od in ((-1, c['plate'][0], old and old[0]), (1, c['plate'][1], old and old[1])):
            y = od or y0; q = face[(abs(face[:, 0]) < .17) & (abs(face[:, 1] - y) < .085) & (face[:, 2] * s > .55 * (tail if s > 0 else -nose))]
            if not len(q): continue
            z = np.percentile(q[:, 2] * s, 99) * s + s * .014; rect(0, y, z, .305, .1525, s, PLATE, ro=.35, lv=3); plates.append([round(float(y), 3), round(float(z), 3)])
    pick = {}
    for kk, a, A, p, d in lamps:                       # the biggest lamp of each corner carries the glow
        if a & 4 or kk == LENS and any(q[0] in (HEAD, OPT) and q[1] == a for q in lamps): continue
        t = 'h' if kk in (HEAD, LENS, OPT) and not a & 2 else 't' if a & 2 and kk in (TAIL, OPT) else None
        if t and A > pick.get((t, a & 1), [0])[0]: pick[t, a & 1] = (A, p, d)
    lamp = dict(h=[], t=[])
    for (t, a), (A, p, d) in pick.items(): lamp[t].append([round(v, 3) for v in p] + [round(max(min(d[0], d[1]) * .5, .04), 3)])
    for t, v in (c.get('lamp') or {}).items(): lamp[t] = v
    prop = None
    if (part == 100).any():
        q = tp[part == 100].reshape(-1, 3); l, h = q.min(0), q.max(0); R0 = np.hypot(h[0] - l[0], h[1] - l[1]) / 2; k = np.bincount((part == 100) * 1); hub = ((l + h) / 2); hub[0] = 0; sp_ = tp[np.array([bool(re.search('spinner', x)) for x in np.array([mats_[m].get('name', '') for m in M])])].reshape(-1, 3); hub = np.r_[0, sp_.mean(0)[1:2], hub[2]] if len(sp_) else hub; R0 = np.hypot(q[:, 0] - hub[0], q[:, 1] - hub[1]).max(); prop = [*hub, R0]; rect(hub[0], hub[1], hub[2], R0 * 2, R0 * 2, -1, PROPDISC, col=(.5, .5, .5))
    if eye and not c.get('plane') and ws:
        wc = [eye[0], eye[1] - .36, eye[2] - .48]
        for p, m, col in person(eye, wc): ex(p, m, None, GEN, pt=110, col=col, ro=.8, lv=1, ins=1)
        if c.get('cab'):
            for p, m, col in cabin(ws, eye, W2 * 2): ex(p, m, None, GEN, col=col, ro=.85, lv=3, ins=1)
    if name == 'harley':
        for p, m, col in person(eye, [0, .98, -.22]): ex(p, m, None, GEN, pt=110, col=col, ro=.7, lv=7)
        for s in (-1, 1): a, k, f = (s * .10, eye[1] - .68, eye[2] + .10), (s * .24, eye[1] - .76, eye[2] - .38), (s * .22, .34, eye[2] - .30); [ex(*limb(u, v, ra, rb), None, GEN, pt=110, col=(.03, .035, .05), ro=.85, lv=7) for u, v, ra, rb in ((a, k, .085, .065), (k, f, .06, .045))]; ex(*slab((s * .22 - .05, .26, eye[2] - .48), (s * .22 + .05, .36, eye[2] - .22)), None, GEN, pt=110, col=(.02, .02, .02), ro=.6, lv=3)
        ex(*ball((0, eye[1] + .03, eye[2] + .08), (.135, .15, .16), 14, 10), None, PAINT, pt=110, col=(.03, .03, .03), ro=.2, lv=7)
    # ---- decals: the skin under the box, clipped, with the picture projected on it
    D = []; mid = (gc[:, 1] > .3)
    def decal(pic, side, u0, v0, w, h, lv=7):
        key = 'art' + str(len(im)); im[key] = pic; use.append((w * h * 3, key)); isdec[key] = 1; ax, sg = dict(L=(0, -1), R=(0, 1), F=(2, -1), B=(2, 1))[side]; ua = 2 if ax == 0 else 0; us = {'L': 1, 'R': -1, 'F': -1, 'B': 1}[side]; s = np.where((gn[:, ax] * sg * np.sign((gn * tn.mean(1)).sum(1)) > .30) & (part == 0) & ~inside & ~np.isin(K, [GLASS, LENS]) & (gc[:, ax] * sg > 0))[0]; bx = (-w / 2, w / 2, -h / 2, h / 2); tp_, tn_, tu_ = [], [], []
        for i in s:
            q = np.c_[(tp[i][:, ua] - u0) * us, tp[i][:, 1] - v0, tp[i], tn[i]]
            if q[:, 0].min() > bx[1] or q[:, 0].max() < bx[0] or q[:, 1].min() > bx[3] or q[:, 1].max() < bx[2]: continue
            r = clip(list(q), bx)
            for k in range(1, len(r) - 1):
                for v in (r[0], r[k], r[k + 1]): nn = v[5:8] / (np.linalg.norm(v[5:8]) + 1e-9); tp_.append(v[2:5] + nn * .003); tn_.append(nn); tu_.append([v[0] / w + .5, .5 - v[1] / h])
        if tp_: ex(tp_, tn_, tu_, PAINT, sr=key, ro=.35, lv=lv)
    belt = ws[1] if ws else 1
    if name == 'explorer':
        L2 = tail - nose
        for sd in 'LR': decal(art('hps', sd == 'R'), sd, (nose + tail) / 2 + .1, .88, L2 * .90, .62); decal(art('police'), sd, .05, .58, 1.10, .275)
    if name == 'crownvic':
        for sd in 'LR': decal(art('opp'), sd, -.02, .56, 1.5, .44); decal(art('911'), sd, tail - .62, .78, .46, .22)
        decal(art('policeW'), 'B', 0, .97, .9, .17)
    if c.get('reg'):
        zt = dict(cessna=1.95, piper=1.6)[name]; yt = dict(cessna=1.18, piper=1.02)[name]; [decal(art('reg:' + c['reg']), sd, zt, yt, 1.45, .28) for sd in 'LR']
    if c.get('door') and eye: [decal(art('door:' + '|'.join(c['door'])), sd, eye[2] - .02, ws[1] - .24, 1.05, .40) for sd in 'LR']
    # ---- atlas.  alpha is the picture's own for decals; elsewhere 1 means "as painted", .5 means "takes the car's colour"
    def finish(t):
        i = img(t) if not isinstance(t, str) else im[t]
        if isdec.get(t):
            nmz = next((mats_[m].get('name') for m in tex if tex[m] == t), None); i = redecal(c['decals'][nmz], i) if c.get('decals') and nmz in c['decals'] else i; a = np.array(i, 'f4'); al = a[..., 3:] / 255; mean = (a[..., :3] * al).sum((0, 1)) / max(al.sum(), 1); k = al[..., 0] < .02
            if len(np.unique((a[..., :3][al[..., 0] > .5] // 64).astype(int), axis=0)) < 60: a[k, :3] = mean
            a[..., 3] = a[..., 3].clip(3); return Image.fromarray(a.astype('u1'), 'RGBA')
        a = np.array(i, 'f4') / 255; al = a[..., 3:]; a[..., :3] = a[..., :3] * al + (a[..., :3] * al).sum((0, 1)) / al.sum() * (1 - al); a[..., 3] = 1; r = a[..., :3]
        if name == 'crownvic' and i.size[0] == 1024 and r.mean() > .1 and (r > .9).mean() > .08 and (r > .9).mean() < .5:       # paint over the old lettering
            for x0, y0, x1, y1 in ((884, 96, 1002, 120), (902, 112, 930, 142), (856, 166, 972, 188), (926, 182, 956, 212)): X0, Y0, X1, Y1 = [int(v * 1.7067) for v in (x0 - 600, y0, x1 - 600, y1)]; r[Y0:Y1, X0:X1] = .90
            for x0, y0, x1, y1 in ((796, 10, 856, 44), (1080, 10, 1118, 26), (796, 64, 856, 80), (846, 120, 872, 138), (800, 130, 842, 144), (1086, 124, 1120, 146), (742, 192, 776, 212), (984, 188, 1010, 204), (1014, 198, 1056, 210)): X0, Y0, X1, Y1 = [int(v * 1.7067) for v in (x0 - 600, y0, x1 - 600, y1)]; r[Y0:Y1, X0:X1] = .035
        if c.get('grade'): l = (r @ np.array([.3, .59, .11]))[..., None]; r[:] = (l + (r - l) * .80).clip(0, 1) * .90
        if tint and not re.search('(?i)optic', str([mats_[m].get('name') for m in tex if tex[m] == t])):
            mx, mn = r.max(-1), r.min(-1); d = mx - mn + 1e-6; hu = np.where(mx == r[..., 0], ((r[..., 1] - r[..., 2]) / d) % 6, np.where(mx == r[..., 1], (r[..., 2] - r[..., 0]) / d + 2, (r[..., 0] - r[..., 1]) / d + 4)) / 6; k = np.zeros(mx.shape, bool)
            for h0, h1 in tint: k |= (hu >= h0) & (hu <= h1)
            k &= (d / (mx + 1e-6) > .45) & (mx > .10)
            if k.mean() > .02:
                near = np.asarray(Image.fromarray((k * 255).astype('u1')).filter(ImageFilter.MaxFilter(7))) > 0; k |= near & (d / (mx + 1e-6) > .10) & (mx > .05)
                q = np.percentile(mx[k], 80) if not c.get('dark') else np.percentile(mx[k], 60); v = (l2s((s2l(mx) / s2l(np.array(q))).clip(0, 1.0) ** .55) * .97).clip(0, 1); r[k] = v[k][:, None]; a[..., 3] = np.where(k, .5, 1)
        return Image.fromarray((a.clip(0, 1) * 255 + .5).astype('u1'), 'RGBA')
    bytex = {}
    for a, t in use: bytex[t] = bytex.get(t, 0) + a
    order = sorted(bytex, key=lambda t: -bytex[t]); S = 2048 if c.get('plane') or name in ('crownvic', 'explorer', 'sprinter') else 1024; atlas = Image.new('RGBA', (S, S), (128, 128, 128, 255)); rects = {}; free = [(0, 0, S)]; tot = sum(bytex.values()) or 1
    for t in order:                                    # buddy allocation, big textures first
        i = finish(t); w = min(max(i.size), S); want = min(w, S if len(order) == 1 else S // 2 if bytex[t] / tot > .10 else S // 4 if bytex[t] / tot > .02 else S // 8); want = max(want, min(w, S // 4)) if isinstance(t, str) else want; want = max(want, (S // 2 if name == 'schoolbus' else S // 4) if bytex[t] > 1 else 0) if isinstance(t, str) else want; want = 2 ** int(math.log2(max(want, 32))); r = None
        while want >= 16 and r is None:
            f = [q for q in free if q[2] >= want]
            if not f: want //= 2; continue
            q = min(f, key=lambda q: q[2]); free.remove(q); x, y, s = q
            while s > want: s //= 2; free += [(x + s, y, s), (x, y + s, s), (x + s, y + s, s)]
            r = (x, y, s)
        if r: rects[t] = r; atlas.paste(i.resize((r[2], r[2]), Image.LANCZOS), r[:2])
    def place(uv, t): r = rects[t]; e = .6 / r[2]; return (np.array(r[:2]) + (uv * (1 - 2 * e) + e) * r[2]) / S
    for t in set(src[src >= 0].tolist()) if len(src) else []:
        s = src == t
        if t in rects: uvt[s] = place(uvt[s], t); rgb[s] = 1
        else: flags[s] = False
    uvt = np.where(flags[:, None, None], uvt, np.where(isl[:, None, None], lu, 0))
    # ---- append the extras
    lvl = np.zeros(n, int); K[np.isin(K, [TAIL, HEAD, BLINK]) & (part > 0) & (part < 100)] = GEN      # a red caliper is not a lamp
    for k, w in enumerate(wh):                         # heavy tyres are turned again on a lathe: rounder than a thinned-out tread, and far cheaper
        t = (part == k + 1) & (K == TYRE) & ~flags
        if t.sum() > 60 and not c.get('plane'):        # some models were posed with the wheels turned: put the axle straight
            q = tp[t].reshape(-1, 3); m0 = (q.min(0) + q.max(0)) / 2; ax_ = np.linalg.eigh(np.cov((q - q.mean(0)).T))[1][:, 0]; ax_ = ax_ * np.sign(ax_[0]); ang = math.degrees(math.acos(min(1, abs(ax_[0]))))
            if 1.5 < ang < 35:
                v = np.cross(ax_, [1., 0, 0]); co = ax_[0]; X = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); Rm = np.eye(3) + X + X @ X / (1 + co); wd = np.ptp(q[:, 0]); wn = np.ptp((q - m0) @ Rm.T, axis=0)[0]
            if 1.5 < ang < 35 and wn < wd * .96 and name != 'harley':
                g_ = (part == k + 1) | (part == 121 + k); tp[g_] = (tp[g_] - m0) @ Rm.T + m0; tn[g_] = tn[g_] @ Rm.T; print(name, 'wheel', k, 'straightened', round(ang, 1), flush=True)
                q = tp[t].reshape(-1, 3); m1 = (q.min(0) + q.max(0)) / 2; w[0], w[2] = float(m1[0]), float(m1[2]); d_ = w[1] - m1[1]; tp[g_, :, 1] += d_
        if t.sum() < 600 or c.get('plane') or name == 'harley': continue
        q = tp[t].reshape(-1, 3) - [w[0], w[1], w[2]]; R = np.hypot(q[:, 1], q[:, 2]); ro = min(np.percentile(R, 99.5), w[1]); x0, x1 = np.percentile(q[:, 0], [1, 99]); hw = (x1 - x0) / 2; xm = (x0 + x1) / 2; ri = max(np.percentile(R[np.abs(q[:, 0] - xm) > hw * .55], 2), ro * c.get('rim', .55)); h = ro - ri
        if h < .02 or hw < .05: continue
        for li, (ns, pr) in enumerate([(56, [(.80, 0), (.93, .10), (1, .42), (.985, .70), (.93, .88), (.84, .97), (.70, 1)]), (24, [(.82, 0), (1, .45), (.92, .90), (.72, 1)]), (12, [(.9, 0), (.95, .85), (.75, 1)])]):
            P_ = np.array([(xm - a * hw, ri + b * h) for a, b in pr] + [(xm + a * hw, ri + b * h) for a, b in pr[::-1]]); m = len(P_); e = np.diff(P_, axis=0); en = np.c_[-e[:, 1], e[:, 0]]; en /= np.linalg.norm(en, axis=1, keepdims=True); vn = np.r_[en[:1], en[:-1] + en[1:], en[-1:]]; vn /= np.linalg.norm(vn, axis=1, keepdims=True); an = np.arange(ns + 1) * 2 * math.pi / ns; ca, sa = np.cos(an), np.sin(an)
            Gp = lambda i, j: np.array([P_[i, 0], P_[i, 1] * ca[j], P_[i, 1] * sa[j]]) + [w[0], w[1], w[2]]; N_ = lambda i, j: np.array([vn[i, 0], vn[i, 1] * ca[j], vn[i, 1] * sa[j]])
            A, B = [], []
            for i in range(m - 1):
                for j in range(ns):
                    for tr in (((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1))): A.append([Gp(*v) for v in tr]); B.append([N_(*v) for v in tr])
            A, B = np.array(A), np.array(B)
            if (np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]) * B.sum(1)).sum() < 0: A, B = A[:, ::-1], B[:, ::-1]
            EX.append((A, B, np.zeros((len(A), 3, 2)), TYRE, k + 1, rgb[t].mean(0), 0., .85, -1, 1 << li, False))
        Rt = np.hypot(tp[..., 1] - w[1], tp[..., 2] - w[2]).min(1); lvl[t | (part == k + 1) & (Rt > ri + h * .12) & (lvl == 0) & (np.arange(len(part)) < n)[:len(part)]] = 8      # in no level
    for p, m, uv, k, pt, col, me, ro, sr, lv, ins in EX:
        if sr != -1 and sr not in rects: continue
        q = len(p); tp, tn = np.r_[tp, p], np.r_[tn, m]; uvt = np.r_[uvt, place(uv, sr) if sr != -1 else uv]; K = np.r_[K, np.full(q, k)]; part = np.r_[part, np.full(q, pt)]; rgb = np.r_[rgb, np.tile(col, (q, 1))]; met, rou = np.r_[met, np.full(q, me)], np.r_[rou, np.full(q, ro)]; flags = np.r_[flags, np.full(q, sr != -1)]; inside = np.r_[inside, np.full(q, bool(ins))]; lvl = np.r_[lvl, np.full(q, lv)]
    # ---- weld, then simplify
    n = len(tp); rep = np.repeat(np.arange(n), 3); p, nn, uv = tp.reshape(-1, 3), tn.reshape(-1, 3), uvt.reshape(-1, 2); rgb8 = np.clip(l2s(np.clip(rgb, 0, 1)) * 255, 0, 255).round().astype('i8')[rep]; kk = (K + flags * 16 + inside * 32)[rep]; pt = part[rep]; mt, ru = met[rep], rou[rep]
    key = np.c_[np.round(p * 2000), np.round(nn * 2.2), np.round(uv * 2048), rgb8, np.round(ru * 50), pt, kk, lvl[rep]].astype('i8'); _, fi, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); q = np.zeros((len(fi), 3)); np.add.at(q, inv, nn); q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-9
    V = dict(p=p[fi], n=q, uv=uv[fi], rgb=rgb8[fi], met=mt[fi], rou=ru[fi], k=kk[fi], pt=pt[fi]); T2 = inv.reshape(-1, 3); good = (T2[:, 0] != T2[:, 1]) & (T2[:, 1] != T2[:, 2]) & (T2[:, 0] != T2[:, 2]); T2 = T2[good]; pt2 = part[good]; lv2 = lvl[good]; K2 = K[good]; in2 = inside[good]; sgm = np.zeros(n, int); sgm[np.isin(K, [GLASS, LENS]) | (lvl > 0) & np.isin(K, [SHADOW, PROPDISC])] = 1; sgm[(lvl > 0) & (K == PAINT) & (part == 0)] = 2; sgm[:len(code)][code == 'V'] = 2; gl = sgm[good]; ix, lods = [], []; at = np.c_[V['n'], V['rgb'] / 255 * .6]; pos = V['p']
    for li, (tb, tw, err) in enumerate([(34000, 4600, .003), (7000, 560, .005), (2600, 150, .008)]):
        wk = np.unique(np.c_[np.round(V['p'] * [2000, 300, 45][li]), V['pt'], V['k'], V['rgb'] // 8, np.where((V['k'] & 16) > 0, np.round(V['uv'][:, 0] * 2048), 0), np.where((V['k'] & 16) > 0, np.round(V['uv'][:, 1] * 2048), 0)].astype('i8'), axis=0, return_inverse=True)[1].ravel()
        if c.get('plane'): tb = [80000, 16000, 2600][li]
        sg = []
        for G2 in (0, 1, 2):
            o = [T2[(lv2 > 0) & (lv2 >> li & 1 == 1) & (gl == G2)]]; o = [simp(pos, o[0], [2500, 700, 150][li], [.002, .006, .02][li], at)] if G2 == 2 and len(o[0]) else o; base = (gl == G2) & (lv2 == 0)
            for w in np.unique(pt2[base]):
                a = base & (pt2 == w)
                for s_, (s, share) in enumerate(((a & (K2 == PAINT), .5), (a & (K2 != PAINT) & ~in2, .5), (a & in2, [.25, .12, 0][li])) if w in (0, 100) else ((a & (K2 == TYRE), .3), (a & (K2 != TYRE), .7))):      # paint is simplified on its own so it never bleeds into trim
                    t = T2[s]
                    if not len(t) or not share: continue
                    n_, e_ = (tb * share if w in (0, 100) else tw * share * (1 if not 119 < w else .3)), (.0008 if li == 0 and s_ == 0 else err) if w == 0 else err * 1.5; n_ = c['paint'] if li == 0 and w == 0 and s_ == 0 and not G2 and c.get('paint') else n_; n_ = max(int(tb // 8 if G2 else n_), 12); lk = li == 0 and w == 0; t0 = t; t = far(pos, t0, n_, e_, at, wk) if li else simp(pos, t0, n_, e_, at, lk, lk and s_ == 0)      # panel edges stay put close up, or the shut lines tear open
                    while len(t) > n_ * 1.35 and e_ < ([.0016, .018, .05][li] if w == 0 and s_ == 0 else [.03, .04, .07][li]): e_ *= 2; t = far(pos, t0, n_, e_, at, wk) if li else simp(pos, t0, n_, e_, at, lk, lk and s_ == 0)
                    o.append(t)
            o = np.concatenate(o); sg.append((sum(len(a) for a in ix) * 3, len(o) * 3)); ix.append(o)
        lods.append(sg)
    I = np.concatenate(ix); used, I = np.unique(I, return_inverse=True); I = I.reshape(-1, 3); V = {k: v[used] for k, v in V.items()}; nv = len(used); s = np.abs(V['p']).max() / 32767
    r = np.zeros(nv, [('p', '<i2', 3), ('pt', 'u1'), ('k', 'u1'), ('n', 'i1', 3), ('m', 'u1'), ('c', 'u1', 3), ('r', 'u1'), ('uv', '<u2', 2)]); r['p'] = np.round(V['p'] / s); r['pt'] = V['pt']; r['k'] = V['k']; r['n'] = np.round(V['n'] * 127); r['m'] = np.round(V['met'] * 255); r['c'] = V['rgb']; r['r'] = np.round(V['rou'] * 255); r['uv'] = np.round(V['uv'].clip(0, 1) * 65535)
    sol = V['p'][(V['pt'] < 100) & ((V['k'] & 15) != SHADOW)] if len(V['p']) else V['p']; lo, hi = sol.min(0), sol.max(0); f3 = lambda a: [round(float(v), 3) for v in a]
    hdr = dict(n=name, s=s, nv=nv, ni=int(I.size), lods=lods, wheels=[[round(float(v), 4) for v in w] for w in wh], lo=f3(lo), hi=f3(hi), tex=bool(rects), lamp=lamp, ground=f3([W2, nose, tail]), **({'ws': f3(ws)} if ws else {}), **({'eye': f3(eye)} if eye else {}), **({'prop': f3(prop)} if prop else {})); j = json.dumps(hdr).encode(); j += b' ' * (-(len(j) + 4) % 4)
    raw = len(j).to_bytes(4, 'little') + j + r.tobytes() + I.astype('<u4').tobytes(); open(f'{O}/{name}.bin', 'wb').write(gzip.compress(raw, 9, mtime=0))
    if rects: atlas.save(f'{O}/{name}.webp', quality=84, method=6, exact=True)
    cl = {NAMES[k]: int((K == k).sum()) for k in np.unique(K[lvl == 0])}
    return f"{name}: {np.round(hi - lo, 2).tolist()} m, wheels {[tuple(float(round(w[k], 2)) for k in (0, 2, 3)) for w in wh]}, tris {[tuple(q[1] // 3 for q in l) for l in lods]}, verts {nv}, {os.path.getsize(f'{O}/{name}.bin') // 1024} kB, tex {len(rects)}, twins {int(twin.sum())}, inside {int(inside.sum())}, ws {hdr.get('ws')}, eye {hdr.get('eye')}, lamps {lamp}, plates {plates}, prop {hdr.get('prop')}, {cl}"
def safe(n):
    try: return one(n)
    except Exception as e: import traceback; return f'{n}: FAILED {' | '.join(l.strip()[:200] for l in traceback.format_exc().splitlines()[-5:])}'
if __name__ == '__main__':
    with Pool(int(os.environ.get('N', 4))) as p:
        for r in p.imap_unordered(safe, sys.argv[1:] or list(C), 1): print(r, flush=True)
