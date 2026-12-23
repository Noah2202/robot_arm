import math

import FreeCAD as App
import FreeCADGui as Gui
import Part

App.newDocument("Oberarm")

# Servos und Lager als durchsichtige Platzhalter, Kabelweg rot
SHOW_DUMMIES = True

# Schnittstelle zum Unterarm, muss zu lower_arm.py passen (Ursprung auf der Ellbogenachse)
ua_root_w = 54.0              # Ellbogen-Servokasten: Wand 1,5 + Servo 40,5 + Luft 0,5 + Kabelspalt 5,5 + Lagerwand 6
ua_root_h = 26.0
ua_root_r = 23.5              # hinten rund um die Ellbogenachse
ua_root_front = 41.0          # so weit reicht der Servokasten von seiner Achse in den Träger
side_wall = 1.5               # Wand über dem Servo-Gehäusedeckel (+y), außen ums Horn vertieft
ua_len = 205.0                # Ellbogenachse bis Handgelenkachse
eb_od = 21.0                  # Ellbogenlager 6801ZZ (12x21x5)
eb_id = 12.0
eb_w = 5.0
eb_lip_d = 15.0               # Durchgang hinter dem Lager, frei für den Innenring
bearing_fit = 0.1             # Lagersitz so viel größer als der Außenring (je nach Drucker anpassen)
horn_d = 24.0                 # rundes Alu-Horn 25T am Ellbogenservo
horn_recess = 0.6             # so tief ist die Wand außen ums Horn vertieft, damit es nicht schleift

# Ellbogenservo DS3235 (Maße wie in lower_arm.py), am eigenen Servo nachmessen
e_body_l = 40.0
e_body_w = 20.0
e_body_h = 40.5               # Gehäusehöhe ohne Abtrieb
e_shaft_off = 10.0            # Mitte Abtriebswelle bis zum nahen Gehäuseende
e_spline = 4.5                # Abtrieb steht so weit über dem Gehäusedeckel
e_boss_d = 12.0               # Bund um die Abtriebswelle
e_tab_l = 54.5                # Länge über die Befestigungslaschen
e_tab_t = 2.5
e_tab_y = 13.0                # Gehäusedeckel bis Unterseite der Laschen

# Handgelenkservo MG90S, am eigenen Servo nachmessen
w_body_l = 22.8
w_body_w = 12.2
w_body_h = 22.7
w_shaft_off = 6.0
w_spline = 7.0                # Außenseite der Servoscheibe über dem Gehäusedeckel (Aufsatz 4 + Scheibe 3)
w_boss_d = 11.8               # runder Aufsatz über der Welle
w_tab_l = 32.3
w_tab_t = 2.5
w_tab_y = 6.8

# Handgelenklager MR128ZZ (8x12x3,5), darin die hohle Handgelenkachse des Kopfes
wl_od = 12.0
wl_id = 8.0
wl_w = 3.5
wl_lip_d = 9.6

# Handgelenk-Servokasten, muss zu gripper.py passen (Ursprung auf der Handgelenkachse)
wb_w = 31.7                   # Wand 1 + Servo 22,7 + Luft 0,5 + Kabelspalt 3 + Rand 1 + Lager 3,5
wb_h = 24.0                   # so hoch wie das Trägerende
wb_r = 14.5                   # vorn rund um die Achse (umschließt die Laschen)
wb_front = 30.0               # so weit reicht der Kasten von der Achse in den Träger
w_side_wall = 1.0
w_gap = 3.0                   # Kabelspalt: Platz für die Kopfkabel

# Servokästen
s_clear = 0.5                 # Luft ums Servogehäuse
s_tab_clear = 0.15            # Luft der Laschen in ihren Schlitzen
s_z_clear = 0.25
lip_t = 1.0                   # Rand hinter dem Lager, darauf liegt der Außenring
gap_half = 4.5                # Kabelspalt zwischen Lagerwand und Servoboden: halbe Höhe
cable_pocket = 2.0            # Platz für den Kabelabgang hinter dem DS3235
box_chamfer = 6.0             # vordere Ecken der Servokästen (Draufsicht)
w_box_chamfer = 4.0
cover_clear = 0.15
pilot_depth_horn = 7.0
pilot_depth_gap = 5.0         # unter dem Kabelspalt nur 5 mm

# Träger zwischen den Servokästen, verjüngt zum Handgelenk (siehe oben)
beam_top_r = 23.5             # Bogen oben um die Ellbogenachse, dreht sich frei in der Gabel des Unterarms
taper_x = 120.0               # ab hier so breit wie der Handgelenk-Servokasten (Platz für die Verbinder
                              # oben im U des Unterarms, wenn der Oberarm eingeklappt ist)
beam_side = 2.4               # Wand
beam_floor = 3.0              # Boden, darin sitzen die Senkköpfe des Verbinders
beam_ceiling = 2.4
beam_round = 4.0              # Radius der Außenkanten (Längskanten und Bögen)
in_z = 9.0                    # so hoch reichen die Durchgänge aus den Servokästen in den Träger

# Teilung für den Druck, innen mit dem Verbinder verschraubt
split_x = 100.0
joint_len = 40.0
joint_floor = 6.0
joint_wall = 2.0
joint_top_gap = 2.0           # Verbinder reicht vom Boden bis 2 mm unter die Decke
joint_clear = 0.2
joint_screw_dx = 12.0         # Abstand der Schrauben von der Trennstelle
joint_screw_y = 5.0
joint_pilot_depth = 5.5

screw_d = 3.4                 # M3 Durchgang
head_d = 6.6                  # Senkkopf M3
pilot_d = 2.6                 # Kernloch M3



def z_cylinder(r, z0, z1, x=0.0, y=0.0):
    return Part.makeCylinder(r, z1 - z0, App.Vector(x, y, z0), App.Vector(0, 0, 1))


def y_cylinder(r, y0, y1, x, z):
    return Part.makeCylinder(r, y1 - y0, App.Vector(x, y0, z), App.Vector(0, 1, 0))


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))


# Vieleck in der Draufsicht (x, y), in z extrudiert
def xy_prism(points, z0, z1):
    pts = [App.Vector(x, y, z0) for x, y in points]
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0, 0, z1 - z0))


# Vieleck in der Seitenansicht (x, z), in y extrudiert
def xz_prism(points, y0, y1):
    pts = [App.Vector(x, y0, z) for x, z in points]
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(App.Vector(0, y1 - y0, 0))


# Kanten runden, damit der Arm von außen weich aussieht: alle Kanten, die pick() auswählt, mit
# Radius r. Gelingt das nicht, bleibt die Form kantig und das Skript läuft trotzdem weiter.
def round_edges(shape, r, pick):
    edges = [e for e in shape.Edges if pick(e)]
    try:
        rounded = shape.makeFillet(r, edges)
        if rounded.isValid():
            return rounded
    except Exception:
        pass
    App.Console.PrintWarning("Kanten runden (Radius %.1f) ging nicht, die Form bleibt kantig\n" % r)
    return shape


# Außenkante: dort, wo eine Seitenwand auf Ober- oder Unterseite trifft (auch die Bögen an den
# Enden). Nicht gemeint sind senkrechte Kanten und Kanten quer zum Arm.
def outer_edge(e):
    b = e.BoundBox
    if b.XLength < 0.01 and (b.YLength < 0.01 or b.ZLength < 0.01):
        return False
    return min(abs(b.YMin), abs(b.YMax)) > 5.0


# Senkkopfbohrung M3 von unten, Kopf 0,5 mm unter der Fläche z_head
def z_countersink(x, y, z_head, z_top):
    head_h = (head_d - screw_d) / 2.0
    z0 = z_head + 0.5
    return z_cylinder(screw_d / 2.0, z_head - 10.0, z_top, x, y).fuse([
        z_cylinder(head_d / 2.0, z_head - 10.0, z0, x, y),
        Part.makeCone(head_d / 2.0, screw_d / 2.0, head_h, App.Vector(x, y, z0), App.Vector(0, 0, 1))])


def ring_y(r_in, r_out, y0, y1, x, z):
    return y_cylinder(r_out, y0, y1, x, z).cut(y_cylinder(r_in, y0 - 1.0, y1 + 1.0, x, z))


# Maße eines Servokastens. Gerechnet wird in einem eigenen x: 0 auf der Achse, positiv in den Träger.
# ax ist die Lage der Achse im Oberarm, sx die Richtung in den Träger (+1 Ellbogen, -1 Handgelenk).
# servo = (Länge, Breite, Höhe, Wellenabstand, Abtrieb, Bund, Laschenlänge, -dicke, -lage),
# bearing = (Außendurchmesser, Breite, Durchgang dahinter), outline = (Radius, Höhe, Länge),
# passage = Durchgang in den Träger (y von, bis), screws = Deckelschrauben (x, y, Kernlochtiefe)
def servo_spec(ax, sx, w, wall, servo, bearing, outline, chamfer, passage, pocket, recess, hd, screws):
    l, bw, h, off, spline, boss_d, tab_l, tab_t, tab_y = servo
    od, b_w, lip_d = bearing
    yh = w / 2.0
    case_top = yh - wall
    spec = {
        "ax": ax, "sx": sx, "yh": yh, "bw": bw, "case_top": case_top, "wall_in": case_top + 0.1,
        "x0": -off, "x1": l - off, "bottom": case_top - h, "tab_ext": (tab_l - l) / 2.0,
        "tab_y0": case_top - tab_y, "tab_y1": case_top - tab_y + tab_t, "cav_z": bw / 2.0 + s_z_clear,
        "cav_y0": case_top - h - s_clear, "lip_y": -yh + b_w, "gap_y0": -yh + b_w + lip_t,
        "boss_d": boss_d, "boss_r": boss_d / 2.0 + 0.25, "horn_y1": case_top + spline,
        "od": od, "lip_d": lip_d, "r": outline[0], "h": outline[1] / 2.0, "front": outline[2],
        "chamfer": chamfer, "passage": passage, "pocket": pocket, "recess": recess, "horn_d": hd,
    }
    y_gap = (spec["gap_y0"] + spec["cav_y0"]) / 2.0
    spec["screws"] = [(x, y_gap if y is None else y, d) for x, y, d in screws]
    return spec


def elbow_spec():
    return servo_spec(0.0, 1.0, ua_root_w, side_wall,
                      (e_body_l, e_body_w, e_body_h, e_shaft_off, e_spline, e_boss_d, e_tab_l, e_tab_t, e_tab_y),
                      (eb_od, eb_w, eb_lip_d), (ua_root_r, ua_root_h, ua_root_front), box_chamfer, (-19.0, 6.0),
                      cable_pocket, horn_recess, horn_d,
                      [(-15.0, 21.0, pilot_depth_horn), (34.0, 21.0, pilot_depth_horn),
                       (-15.0, None, pilot_depth_gap), (34.0, None, pilot_depth_gap)])


# Handgelenk: das MG90S-Kabel kommt vorn heraus (kein Platz dahinter nötig), keine Hornvertiefung
# (die Scheibe sitzt 3 mm vor der Wand). Die hinteren Deckelschrauben sitzen in der Rundung.
def wrist_spec():
    return servo_spec(ua_len, -1.0, wb_w, w_side_wall,
                      (w_body_l, w_body_w, w_body_h, w_shaft_off, w_spline, w_boss_d, w_tab_l, w_tab_t, w_tab_y),
                      (wl_od, wl_w, wl_lip_d), (wb_r, wb_h, wb_front), w_box_chamfer, (-10.0, 4.0),
                      0.0, 0.0, 20.0,
                      [(-9.0, 12.8, 5.0), (23.5, 12.8, 6.0), (-9.0, None, 4.0), (23.5, -12.8, 6.0)])


# Umrechnung vom eigenen x eines Servokastens ins Oberarm-x
def gx(s, x):
    return s["ax"] + s["sx"] * x


def lbox(s, x0, x1, y0, y1, z0, z1):
    a, b = gx(s, x0), gx(s, x1)
    return box(min(a, b), max(a, b), y0, y1, z0, z1)


def l_ycyl(s, r, y0, y1, x=0.0, z=0.0):
    return y_cylinder(r, y0, y1, gx(s, x), z)


def l_prism(s, points, z0, z1):
    return xy_prism([(gx(s, x), y) for x, y in points], z0, z1)


# Unterseite eines Servokastens an der Stelle x (eigenes x): hinter der Achse rund
def box_bottom(s, x):
    if x >= 0.0:
        return -s["h"]
    return -min(s["h"], math.sqrt(max(s["r"] ** 2 - x * x, 0.0)))


# Servokasten außen: Seitenansicht rund um die Achse, Draufsicht vorn mit gefasten Ecken
def box_outline(s):
    yh, r, h, f, c = s["yh"], s["r"], s["h"], s["front"], s["chamfer"]
    side = l_ycyl(s, r, -yh - 1.0, yh + 1.0).common(lbox(s, -r - 1.0, 0.0, -yh - 1.0, yh + 1.0, -h, h)).fuse(
        lbox(s, 0.0, f, -yh - 1.0, yh + 1.0, -h, h))
    top = l_prism(s, [(-r - 1.0, -yh), (f - c, -yh), (f, -yh + c), (f, yh - c), (f - c, yh), (-r - 1.0, yh)],
                  -h - 1.0, h + 1.0)
    return side.common(top)


# Träger, Seitenansicht oben: Berührpunkt der Tangente vom Bogen um die Ellbogenachse zur
# Oberkante des Handgelenk-Servokastens, und dieser Endpunkt
def beam_tangent():
    px, pz = ua_len - wb_front, wb_h / 2.0
    a = math.atan2(pz, px) + math.acos(beam_top_r / math.hypot(px, pz))
    return (beam_top_r * math.cos(a), beam_top_r * math.sin(a)), (px, pz)


# Oberkante des Trägers an der Stelle x
def beam_top(x):
    (tx, tz), (px, pz) = beam_tangent()
    if x <= tx:
        return math.sqrt(max(beam_top_r ** 2 - x * x, 0.0))
    return tz + (pz - tz) * (x - tx) / (px - tx)


# Unterkante: vom Ellbogen-Servokasten (13 unter der Achse) gerade zum Handgelenk-Servokasten (12)
def beam_bottom(x):
    x0, x1 = ua_root_front, ua_len - wb_front
    t = min(max((x - x0) / (x1 - x0), 0.0), 1.0)
    return -(ua_root_h + (wb_h - ua_root_h) * t) / 2.0


# halbe Breite: vorn am Ellbogen-Servokasten so breit wie dessen Fasen, bis taper_x auf die
# Breite des Handgelenk-Servokastens
def beam_half_w(x):
    w0 = ua_root_w / 2.0 - box_chamfer
    t = min(max((x - ua_root_front) / (taper_x - ua_root_front), 0.0), 1.0)
    return w0 + (wb_w / 2.0 - w0) * t


# Querschnitt des Trägers an der Stelle x: Rechteck mit gerundeten Ecken (Radius r), als Drahtzug
def beam_section(x, half_w, z0, z1, r):
    v = lambda y, z: App.Vector(x, y, z)
    k = r * (1.0 - math.sqrt(0.5))                  # Abstand der Bogenmitte von der Ecke
    w = half_w
    pts = [(-w + r, z0), (w - r, z0), (w - k, z0 + k), (w, z0 + r), (w, z1 - r), (w - k, z1 - k), (w - r, z1),
           (-w + r, z1), (-w + k, z1 - k), (-w, z1 - r), (-w, z0 + r), (-w + k, z0 + k)]
    edges = []
    for i in range(0, 12, 3):
        a, m, b = pts[i + 1], pts[i + 2], pts[(i + 3) % 12]
        edges.append(Part.LineSegment(v(*pts[i]), v(*a)).toShape())
        edges.append(Part.Arc(v(*a), v(*m), v(*b)).toShape())
    return Part.Wire(edges)


# Stellen, an denen sich der Träger knickt: (x, halbe Breite, Unterkante, Oberkante). Vom Ende der
# vollen Breite des Ellbogen-Servokastens über dessen Fasen und die Verjüngung bis über die Fasen
# des Handgelenk-Servokastens hinweg (sonst bliebe dort eine Kerbe).
def beam_stations():
    (tx, tz), (px, pz) = beam_tangent()
    x0 = ua_root_front
    out = []
    for x, hw in ((x0 - box_chamfer, ua_root_w / 2.0), (x0, ua_root_w / 2.0 - box_chamfer),
                  (taper_x, wb_w / 2.0), (px, wb_w / 2.0), (px + w_box_chamfer + 1.0, wb_w / 2.0)):
        out.append((x, hw, beam_bottom(x), beam_top(min(x, px))))
    return out


# Träger zwischen den Enden: Loft durch die gerundeten Querschnitte, gerade dazwischen
def beam_loft():
    return Part.makeLoft([beam_section(x, hw, z0, z1, beam_round) for x, hw, z0, z1 in beam_stations()],
                         True, True)


# Ellbogen-Ende: Seitenansicht aus dem Bogen um die Ellbogenachse und der Tangente, volle Breite,
# reicht bis zur ersten Stelle des Loft. Die Kanten an den Seitenwänden sind gerundet.
def elbow_end():
    (tx, tz), _ = beam_tangent()
    x1 = beam_stations()[0][0]
    zb, r, y0 = beam_bottom(0.0), beam_top_r, -ua_root_w / 2.0
    xr = -math.sqrt(r * r - zb * zb)                        # Bogen trifft hinten die Unterkante
    a0, a1 = math.atan2(zb, xr) + 2.0 * math.pi, math.atan2(tz, tx)
    am = (a0 + a1) / 2.0
    v = lambda x, z: App.Vector(x, y0, z)
    pts = [v(xr, zb), v(x1, zb), v(x1, beam_top(x1)), v(tx, tz)]
    edges = [Part.LineSegment(a, b).toShape() for a, b in zip(pts, pts[1:])]
    edges.append(Part.Arc(v(tx, tz), v(r * math.cos(am), r * math.sin(am)), v(xr, zb)).toShape())
    end = Part.Face(Part.Wire(edges)).extrude(App.Vector(0, ua_root_w, 0))
    return round_edges(end, beam_round, lambda e: outer_edge(e) and e.BoundBox.XMin < x1 - 0.5)


# Handgelenk-Ende: der Handgelenk-Servokasten ab der letzten Stelle des Loft, vorn rund
def wrist_end():
    x1 = beam_stations()[-1][0]
    end = box_outline(wrist_spec()).common(box(x1, ua_len + wb_r + 1.0, -wb_w, wb_w, -wb_h, wb_h))
    return round_edges(end, beam_round, lambda e: outer_edge(e) and e.BoundBox.XMax > x1 + 0.5)


# Hohlraum im Träger für die Kabel, x0 bis x1, Wände wie oben angegeben
def beam_hollow(x0, x1):
    side = xz_prism([(x0, beam_bottom(x0) + beam_floor), (x1, beam_bottom(x1) + beam_floor),
                     (x1, beam_top(x1) - beam_ceiling), (x0, beam_top(x0) - beam_ceiling)], -40.0, 40.0)
    xs = [x for x in (x0, taper_x, x1) if x0 <= x <= x1]
    half = [(x, beam_half_w(x) - beam_side) for x in xs]
    top = xy_prism([(x, -h) for x, h in half] + [(x, h) for x, h in reversed(half)], -40.0, 40.0)
    return side.common(top)


# Außenform des Oberarms: Ellbogen-Ende, Träger und Handgelenk-Ende, alle Außenkanten gerundet.
# Der Ellbogen-Servokasten liegt ganz im Ellbogen-Ende, der Handgelenk-Servokasten zum Teil im Träger.
def make_outline():
    return elbow_end().fuse([beam_loft(), wrist_end()]).removeSplitter()


def horn_recess_cut(s):
    return l_ycyl(s, s["horn_d"] / 2.0 + 0.5, s["yh"] - s["recess"], s["yh"] + 1.0)


# Servoschacht mit Laschenschlitzen, Schlitz für den Wellenbund, Hornvertiefung, Lagersitz,
# Kabelspalt unter dem Servoboden und Durchgang in den Träger
def cut_servo_box(body, s):
    c, tc = s_clear, s_tab_clear
    x0, x1, cz, yh, ext = s["x0"], s["x1"], s["cav_z"], s["yh"], s["tab_ext"]
    body = body.cut(lbox(s, x0 - c, x1 + c, s["cav_y0"], s["wall_in"], -cz, cz))
    for a, b in ((x0 - ext - tc, x0 + 0.01), (x1 - 0.01, x1 + ext + tc)):
        body = body.cut(lbox(s, a, b, s["tab_y0"] - tc, s["tab_y1"] + tc, -cz, cz))
    # Wellenbund durch die Hornwand, beim Einsetzen von unten durch den Schlitz (Zunge des Deckels)
    br = s["boss_r"]
    body = body.cut(lbox(s, -br, br, s["wall_in"] - 0.01, yh + 1.0, -60.0, 0.0))
    body = body.cut(l_ycyl(s, br, s["wall_in"] - 0.01, yh + 1.0))
    if s["recess"] > 0.0:
        body = body.cut(horn_recess_cut(s))
    # Lagersitz von außen, dahinter der Rand (frei für den Innenring) und der Kabelspalt
    body = body.cut(l_ycyl(s, (s["od"] + bearing_fit) / 2.0, -yh - 1.0, s["lip_y"]))
    body = body.cut(l_ycyl(s, s["lip_d"] / 2.0, s["lip_y"] - 0.01, s["cav_y0"] + 0.01))
    p = s["pocket"]
    body = body.cut(lbox(s, x0 - c - p, x1 + c + 4.0, s["gap_y0"], s["cav_y0"] + 0.01, -gap_half, gap_half))
    # Kabelabgang hinter dem Servo (je nach Servo kommt das Kabel vorn oder hinten heraus)
    if p > 0.0:
        body = body.cut(lbox(s, x0 - c - p, x0 - c + 0.01, s["gap_y0"], -8.0, -gap_half, gap_half))
    # Durchgang vom Kabelspalt in den Träger, vor dem Servo
    y0, y1 = s["passage"]
    return body.cut(lbox(s, x1, s["front"] + 0.01, y0, y1, -gap_half, in_z))


# Grundriss eines Servodeckels: unter dem Servo und den Laschen, bis an die Lagerwand. c = Luft
def cover_outline(s, c):
    xr = s["x0"] - s["tab_ext"] - s_tab_clear - 2.0
    xf = s["x1"] + s["tab_ext"] + s_tab_clear + 1.0
    return [(xr + c, s["lip_y"] + c), (xf - c, s["lip_y"] + c), (xf - c, s["wall_in"] - c), (xr + c, s["wall_in"] - c)]


# Bereich unter dem Servo, der zum Deckel gehört, mit der Zunge im Schlitz der Hornwand
def cover_region(s, c):
    cz, yh = s["cav_z"], s["yh"]
    region = l_prism(s, cover_outline(s, c), -60.0, -cz)
    x = s["boss_r"] - c
    tongue = lbox(s, -x, x, s["wall_in"] - c, yh + 1.0, -60.0, -cz).fuse(
        lbox(s, -x, x, s["case_top"] + 0.05, yh + 1.0, -cz - 0.01, 0.0)).cut(
        l_ycyl(s, s["boss_r"] + c, s["wall_in"] - 2.0, yh + 2.0))
    return region.fuse(tongue)


def joint_screws():
    return [(split_x + sx * joint_screw_dx, sy * joint_screw_y) for sx in (-1, 1) for sy in (-1, 1)]


def make_arm_body():
    e, w = elbow_spec(), wrist_spec()
    body = make_outline().cut(beam_hollow(e["front"] - 1.0, ua_len - w["front"] + 1.0))
    for s in (e, w):
        body = cut_servo_box(body, s)
        for x, y, depth in s["screws"]:
            body = body.cut(z_cylinder(pilot_d / 2.0, -s["cav_z"] - 0.1, -s["cav_z"] + depth, gx(s, x), y))
        body = body.cut(cover_region(s, 0.0))
    for x, y in joint_screws():
        body = body.cut(z_countersink(x, y, beam_bottom(x), beam_bottom(x) + beam_floor + 1.0))
    return body


# Oberarm an der Trennstelle in die beiden Druckteile schneiden
def make_arm_parts():
    body = make_arm_body()
    big = 200.0
    return {
        "Oberarm_Ellbogen": body.common(box(-big, split_x, -big, big, -big, big)).removeSplitter(),
        "Oberarm_Handgelenk": body.common(box(split_x, ua_len + big, -big, big, -big, big)).removeSplitter(),
    }


# Servodeckel: füllt den Servokasten unter dem Servo, Zunge im Schlitz der Hornwand, 4 Schrauben von unten
def make_cover(s):
    cover = make_outline().common(cover_region(s, cover_clear))
    if s["recess"] > 0.0:
        cover = cover.cut(horn_recess_cut(s))
    for x, y, depth in s["screws"]:
        cover = cover.cut(z_countersink(gx(s, x), y, box_bottom(s, x), -s["cav_z"] + 1.0))
    return cover.removeSplitter()


def make_covers():
    return {"Ellbogendeckel": make_cover(elbow_spec()), "Handgelenkdeckel": make_cover(wrist_spec())}


# Verbinder: U im Träger an der Trennstelle, die Kabel laufen durch das U, je 2 Schrauben von unten.
# Der Träger wird zum Handgelenk enger, deshalb ist der Verbinder abgestuft: Jede Hälfte hat den
# Querschnitt der engsten Stelle ihrer Trägerhälfte und lässt sich von der Trennstelle her einschieben.
def make_joint():
    parts = []
    for a, b in ((split_x - joint_len / 2.0, split_x), (split_x, split_x + joint_len / 2.0)):
        w = beam_half_w(b) - beam_side - joint_clear
        z0 = beam_bottom(b) + beam_floor
        z1 = beam_top(b) - beam_ceiling - joint_top_gap
        piece = box(a, b, -w, w, z0, z1).cut(box(a - 1.0, b + 1.0, -w + joint_wall, w - joint_wall,
                                                 z0 + joint_floor, z1 + 1.0))
        for x, y in joint_screws():
            if a <= x <= b:
                piece = piece.cut(z_cylinder(pilot_d / 2.0, z0 - 0.1, z0 + joint_pilot_depth, x, y))
        parts.append(piece)
    return parts[0].fuse(parts[1]).removeSplitter()


def servo_dummy(s):
    x0, x1, ct, h, ext = s["x0"], s["x1"], s["case_top"], s["bw"] / 2.0, s["tab_ext"]
    return lbox(s, x0, x1, s["bottom"], ct, -h, h).fuse([
        lbox(s, x0 - ext, x1 + ext, s["tab_y0"], s["tab_y1"], -h, h),
        l_ycyl(s, s["boss_d"] / 2.0, ct - 0.01, ct + 1.5),
        l_ycyl(s, 2.4, ct + 1.4, s["horn_y1"] - 2.0)])


# Platzhalter, die mit dem Oberarm fest verbunden sind (werden nicht gedruckt)
def make_dummies():
    e, w = elbow_spec(), wrist_spec()
    return {
        "Ellbogenservo_DS3235": servo_dummy(e),
        "Handgelenkservo_MG90S": servo_dummy(w),
        "Ellbogenlager_6801": ring_y(eb_id / 2.0, eb_od / 2.0, -e["yh"], e["lip_y"], 0.0, 0.0),
        "Handgelenklager_MR128": ring_y(wl_id / 2.0, wl_od / 2.0, -w["yh"], w["lip_y"], ua_len, 0.0),
    }


# Rohr mit Radius r entlang eines Linienzugs aus Punkten (x, y, z), Ecken gerundet
def make_tube(points, r):
    tube = None
    for (x0, y0, z0), (x1, y1, z1) in zip(points, points[1:]):
        length = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2 + (z1 - z0) ** 2)
        piece = Part.makeCylinder(r, length, App.Vector(x0, y0, z0), App.Vector(x1 - x0, y1 - y0, z1 - z0))
        tube = piece if tube is None else tube.fuse(piece)
    for x, y, z in points[1:-1]:
        tube = tube.fuse(Part.makeSphere(r, App.Vector(x, y, z)))
    return tube


# Kabelweg im Oberarm als Platzhalter (Bündel 3 mm dick): aus der Handgelenkachse durch den
# Kabelspalt und den Durchgang in den Träger, am Ellbogen wieder hinaus in die Ellbogenachse.
# Weiter im Unterarm: make_cable() in lower_arm.py, im Greiferkopf: make_cable() in gripper.py
def make_cable():
    e, w = elbow_spec(), wrist_spec()
    ye = (e["gap_y0"] + e["cav_y0"]) / 2.0
    yw = (w["gap_y0"] + w["cav_y0"]) / 2.0
    xw = ua_len - w["x1"] - 1.5
    return make_tube([(0.0, e["lip_y"] + 0.8, 0.0), (0.0, ye, 0.0), (31.0, ye, 0.0), (38.0, 0.0, 3.0),
                      (xw - 12.0, 0.0, 3.0), (xw, yw, 0.0), (ua_len, yw, 0.0), (ua_len, w["lip_y"] - 0.5, 0.0)], 1.5)


def show(shape, name, color, transparency=0):
    obj = Part.show(shape, name)
    obj.ViewObject.ShapeColor = color
    obj.ViewObject.Transparency = transparency
    return obj


for part_name, part_shape in make_arm_parts().items():
    show(part_shape, part_name, (0.2, 0.2, 0.2))
for part_name, part_shape in make_covers().items():
    show(part_shape, part_name, (0.3, 0.3, 0.3))
show(make_joint(), "Oberarm_Verbinder", (0.45, 0.45, 0.45))

if SHOW_DUMMIES:
    for part_name, part_shape in make_dummies().items():
        show(part_shape, part_name, (0.8, 0.5, 0.1), 70)
    show(make_cable(), "Kabel", (0.85, 0.1, 0.1))

Gui.activeDocument().activeView().viewIsometric()
Gui.SendMsgToActiveView("ViewFit")
