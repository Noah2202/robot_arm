import math

import FreeCAD as App
import FreeCADGui as Gui
import Part

App.newDocument("Unterarm")

# Unterarm als U-Träger mit runden Enden (wie der Unterarm in schachroboter_arm.py),
# passend zum Drehteller aus rotating_base.py (und damit zum Sockel aus base.py).
# Gebaut wird nur aus gedruckten Teilen, Schrauben, Kugellagern und Servos. Bewegt wird nur
# über Servos und Kugellager, von außen sieht man keinen Servo, kein Kabel und keine Anbauteile.
#
# Koordinaten: Ursprung auf der Schulterachse, +x entlang des Arms zum Ellbogen,
# +y zur Hornwange des Drehtellers, z nach oben (Arm waagerecht nach vorn).
# Im Drehteller (rotating_base.py) liegt dieser Punkt bei x = 0, y = 0, z = shoulder_z.
#
# Schulter: Der DS5160 sitzt ganz verdeckt in der runden Schulternabe. Er wird von unten
#   eingesetzt, seine Laschen gleiten dabei in Schlitze, die ihn halten. Der Servodeckel
#   verschließt die Nabe von unten (4 Schrauben auf der Unterseite).
#   Die Servowelle schaut durch die Seitenwand (+y), das Horn sitzt außen davor in der Hornwange
#   des Drehtellers. Auf der anderen Seite (-y) sitzt ein Kugellager 6802 bündig in der Wand,
#   darin steckt die hohle Achskappe des Drehtellers. Zwischen Lager und Servoboden liegt die
#   Kabelkammer, durch die alle Kabel zur Achse laufen.
#
# Profil: U offen nach unten, alle Längskanten gerundet. In dieses U klappt der Oberarm beim
#   Einklappen (Ellbogen -180 Grad). Der Greiferkopf dreht sich dabei auf 180 Grad und schaut
#   unten aus dem U heraus, in der Parkstellung nach vorn zum Brett. Nur sein oberer Teil um das
#   Handgelenk liegt im U, deshalb ist der Klappkanal 48 mm breit. So muss der Unterarm nur
#   85 mm länger sein als der Oberarm (läge der Kopf samt Backen im U, wären es 140 mm).
#   Die Kabel laufen in einem geschlossenen Kanal oben im Profil.
#
# Ellbogen: Gabel aus zwei Wangen, dazwischen dreht sich der Servokasten des Oberarms.
#   Der Ellbogenservo DS3235 sitzt im Oberarm, sein Horn ist in der Hornwange (+y) festgeschraubt
#   (Tasche nach vorn offen, der Oberarm wird mit aufgestecktem Horn von vorn eingeschoben).
#   Auf der anderen Seite sitzt ein Kugellager 6801 im Oberarm, darin die hohle Ellbogenachse,
#   die von außen durch die Lagerwange gesteckt und mit 3 Schrauben gehalten wird.
#   Der Oberarm selbst steht in upper_arm.py, der Greiferkopf in gripper.py.
#
# Kabelweg vom Greifer zum Sockel (alles innen, von außen nicht zu sehen):
#   Oberarm -> hohle Ellbogenachse -> Kanal in der Lagerwange -> Querkanal -> Kabelkanal oben im
#   Profil -> über dem Schulterservo nach hinten -> Schacht hinter dem Servo (dort kommt das
#   Kabel des Schulterservos dazu) -> Kabelkammer unter dem Servoboden -> hohle Achskappe in der
#   Schulterachse -> Kanal in der Lagerwange des Drehtellers -> Kanal im Teller -> Tellermitte ->
#   durch die Nabe in den Sockel (Weg im Drehteller: siehe rotating_base.py).
#   Durch die Schulter laufen die Kabel von Schulter-, Ellbogen- und Handgelenkservo und die
#   beiden Leitungen zum Greiferkopf (5 V und Masse für die ESP32-CAM und den Greiferservo, das
#   Kamerabild geht per WLAN). An beiden Gelenken laufen die Kabel durch die Achse, ihre Länge
#   ändert sich beim Schwenken nicht, sie verdrehen sich nur etwas. Weiche Silikonlitze verwenden
#   und lose (nicht verdrillt oder getapet) durchführen. Stecker passen nicht um die engen Ecken:
#   Pins mit einer Nadel aus dem Steckergehäuse lösen, nur die Litzen durchziehen und die Pins
#   danach wieder einstecken (oder Stecker erst danach crimpen).
#   In assembly.py zeigt der rote Platzhalter "Kabel" den ganzen Weg.
#
# Teile:
#   gedruckt: Unterarm_Schulter, Unterarm_Ellbogen (je kürzer als 220 mm), Servodeckel,
#             2x Verbinder (gleiches Teil), Ellbogenachse
#   Kugellager: 6802ZZ (15x24x5) in der Schulter, 6801ZZ (12x21x5) im Oberarm
#   Schrauben (Senkkopf, direkt ins Kernloch wie in base.py):
#     Servodeckel 2x M3x20 vorn, 2x M3x16 hinten; Verbinder 4x M3x14 (2 je Verbinder);
#     Ellbogenhorn 4x M3x8 (nicht länger, sonst schleift die Spitze am Oberarm);
#     Ellbogenachse 3x M3x6
#
# Zusammenbau:
#   1. Kugellager 6802 von außen in die Lagerwand der Schulter drücken.
#   2. Kabel für Ellbogen, Handgelenk und Greiferkopf durch beide Armteile ziehen (Zugdraht
#      hilft): Lagerwange am Ellbogen -> Kabelkanal -> Schacht -> Kabelkammer -> aus dem Lager
#      der Schulter heraus. Dann Unterarm_Schulter und Unterarm_Ellbogen zusammenstecken,
#      die beiden Verbinder von unten oben in die Ecken des U legen, je 2 Schrauben. Dazwischen
#      bleibt der Kanal frei für den eingeklappten Oberarm.
#   3. Schulterservo von unten in die Nabe schieben (Laschen in die Schlitze, Welle durch die
#      Seitenwand), sein Kabel nach hinten in den Schacht legen und ebenfalls durch die
#      Kabelkammer aus dem Lager führen. Servodeckel einsetzen, 4 Schrauben von unten.
#   4. Kugellager 6801 in den Servokasten des Oberarms drücken, Horn auf den Ellbogenservo stecken
#      (noch ohne Hornschraube). Oberarm von vorn in die Gabel schieben, die Kabel des Oberarms
#      liegen dabei im Schlitz der Ellbogenachse.
#   5. Ellbogenachse von außen durch die Lagerwange ins Lager stecken, 3 Schrauben.
#      Horn mit 4 Schrauben von außen festschrauben, Hornschraube durch das Mittelloch anziehen.
#   6. Unterarm von oben in die Gabel des Drehtellers setzen, Kabel durch die Lagerwange und den
#      Teller zur Tellermitte ziehen, Achskappe über die Kabel schieben (siehe rotating_base.py).
#
# Drucken (keine Stützen nötig, nur Brücken):
#   Unterarm_Schulter und Unterarm_Ellbogen stehend, Trennfläche aufs Bett (Rand/Brim verwenden).
#   Servodeckel auf der flachen -y-Seite, Verbinder flach, Ellbogenachse auf dem Flansch.

# Servos, Lager, Horn und Oberarm als durchsichtige Platzhalter
SHOW_DUMMIES = True
# Stellung des Oberarm-Platzhalters in Grad: 0 = gestreckt, negativ = nach unten eingeklappt.
# Frei beweglich von -35 bis -180 Grad (ganz eingeklappt, Greiferkopf dabei auf 180 Grad).
# Gestreckter stößt der Bogen oben am Oberarm an die Gabel: im Programm auf -35 Grad begrenzen.
# Ganz eingeklappt haben Handgelenkkasten und Kopf oben nur gut 2 mm Luft: die Endstellung am
# Servo genau einstellen.
ELBOW_ANGLE = -180.0
# Stellung des Greiferkopf-Platzhalters in Grad (Handgelenk, siehe gripper.py)
WRIST_ANGLE = 180.0

# Schnittstelle zum Drehteller, muss zu rotating_base.py passen
arm_root_w = 70.0             # Breite der Schulternabe: Wand 2 + Servo 57,5 + Luft 0,5 + Kabelkammer 5 + Lager 5
arm_root_r = 32.0             # Schulternabe: Radius um die Schulterachse
arm_side_wall = 2.0           # Wand über dem Servo-Gehäusedeckel (+y), das Horn sitzt außen davor
horn_recess_d = 27.5          # flache Vertiefung außen ums Schulterhorn, damit es nicht schleift
horn_recess_t = 0.6
sb_od = 24.0                  # Schulterlager 6802ZZ (15x24x5) in der Lagerwand (-y), innen die hohle Achskappe
sb_w = 5.0
sb_lip_d = 19.5               # Durchgang hinter dem Lager, frei für den Innenring
bearing_fit = 0.1             # Lagersitz so viel größer als der Außenring (je nach Drucker anpassen)
ch_half = 4.5                 # Kabelkammer zwischen Lager und Servoboden: halbe Breite (Tiefe 5 mm)

# Schulterservo DS5160, Maße am eigenen Servo nachmessen
s_body_l = 65.5
s_body_w = 30.0
s_body_h = 57.5               # Gehäusehöhe ohne Abtrieb (quer zum Arm)
s_shaft_off = 16.0            # Mitte Abtriebswelle bis zum hinteren Gehäuseende
s_spline = 5.0                # Abtrieb steht so weit über dem Gehäusedeckel
s_boss_d = 14.0               # Bund um die Abtriebswelle auf dem Gehäusedeckel
s_tab_l = 84.0                # Länge über die Befestigungslaschen
s_tab_t = 2.5                 # Dicke der Laschen
s_tab_y = 15.0                # Gehäusedeckel bis Unterseite der Laschen
s_clear = 0.5                 # Luft ums Servogehäuse
s_tab_clear = 0.15            # Luft der Laschen in ihren Schlitzen
s_z_clear = 0.25
box_front = 66.0              # Vorderkante des Servokastens (vordere Lasche + 6,5 mm Wand)

# Servodeckel unten an der Schulternabe
cover_margin = 5.0            # so weit greift der Deckel unter die Lagerwand
cover_clear = 0.15
cover_pilot_depth = 10.0      # vorn
cover_pilot_depth_rear = 8.0  # hinten, darüber liegt der Kabelschacht

# Profil (z = 0 ist die Achslinie Schulter - Ellbogen)
arm_len = 290.0               # Schulterachse bis Ellbogenachse. 85 mm länger als der Oberarm: so liegt
                              # sein eingeklappter Handgelenkkasten noch vor dem Schulterservo
arm_w = 58.0                  # Klappkanal 48 + 2x 5 mm Wand
arm_h = 54.0                  # Profilhöhe, das Ellbogenende ist rund mit arm_h/2. Eingeklappt reicht
                              # der Greiferkopf bis 2 mm unter die Kanaldecke und schaut unten heraus
round_r = 5.0                 # Radius der Längskanten (unten laufen die 5 mm dicken Wände des U rund aus)
root_side_end = 100.0         # bis hier läuft die Nabe (Seitenansicht) auf die Profilhöhe aus
root_top_end = 95.0           # bis hier läuft der Servokasten (Draufsicht) auf die Profilbreite aus
channel_w = 48.0              # Klappkanal: Greiferkopf 45,7 mm + Luft (der Oberarm ist höchstens 42 mm breit)
channel_top = 14.5            # Decke des Klappkanals, der Oberarm reicht bis 13, der Greiferkopf bis 12,5
tunnel_w = 11.0               # Kabelkanal im Profil, geschlossen
tunnel_z0 = 17.5
tunnel_z1 = 24.0
shaft_x0 = -28.5              # Kabelschacht hinter dem Servo, unten zu (Boden auf Höhe der Kabelkammer)
shaft_y1 = 6.0
shaft_wall = 3.0              # Wand zwischen Schacht und runder Rückseite

# Teilung für den Druck, innen mit zwei Verbindern verschraubt. Die Verbinder sitzen oben in den
# Ecken des U, gleich hinter dem eingeklappten Greiferkopf (reicht bis x = 110) neben dem
# Oberarm: Der ist dort nur so breit wie sein Handgelenk-Servokasten (31,7 mm).
split_x = 141.0
joint_len = 40.0
joint_h = 6.0
joint_clear = 0.2
joint_y0 = 16.8               # Innenkante der Verbinder: Servokasten 15,85 + Luft
joint_screw_dx = 12.0         # Abstand der Schrauben von der Trennstelle
joint_pilot_depth = 9.0
screw_d = 3.4                 # M3 Durchgang
head_d = 6.6                  # Senkkopf M3
pilot_d = 2.6                 # Kernloch M3

# Oberarm-Schnittstelle: diese Maße hält upper_arm.py ein (Ursprung auf der Ellbogenachse)
ua_root_w = 54.0              # Servokasten: Wand 1,5 + Servo 40,5 + Luft 0,5 + Kabelspalt 5,5 + Lagerwand 6
ua_root_h = 26.0
ua_root_r = 23.5              # Servokasten hinten rund um die Ellbogenachse
ua_root_front = 41.0
ua_side_wall = 1.5            # Wand über dem Servo-Gehäusedeckel (+y), außen 0,6 mm ums Horn vertiefen
ua_top_r = 23.5               # Träger oben: Bogen um die Ellbogenachse, tangential zum Handgelenk-Servokasten
ua_taper_x = 120.0            # Träger in der Draufsicht: von 42 mm hier auf die Breite des Handgelenkkastens
ua_len = 205.0                # Ellbogenachse bis Handgelenkachse
ua_wb_w = 31.7                # Handgelenk-Servokasten am Ende des Oberarms
ua_wb_h = 24.0
ua_wb_r = 14.5
ua_wb_front = 30.0
# Greiferkopf als Platzhalter, Maße aus gripper.py (Ursprung auf der Handgelenkachse, Greifer zu)
gh_x0, gh_x1 = -12.5, 25.0
gh_y0, gh_y1 = -22.6, 23.05
gh_z0, gh_z1 = -40.6, 12.5
gj_x0, gj_x1 = -9.6, 14.4     # Backen
gj_y0, gj_y1 = 0.6, 6.1
gj_z0 = -72.0
eb_od = 21.0                  # Ellbogenlager 6801ZZ (12x21x5), bündig in der -y-Wand des Servokastens
eb_id = 12.0
eb_w = 5.0
eb_lip_d = 15.0

# Ellbogenservo DS3235, am eigenen Servo nachmessen
e_body_l = 40.0
e_body_w = 20.0
e_body_h = 40.5               # Gehäusehöhe ohne Abtrieb
e_shaft_off = 10.0            # Mitte Abtriebswelle bis zum hinteren Gehäuseende
e_spline = 4.5                # Abtrieb steht so weit über dem Gehäuse
e_horn_d = 24.0               # rundes Alu-Horn 25T
e_horn_t = 3.0
e_horn_holes_d = 14.0         # Lochkreis im Horn
e_horn_center_d = 7.0         # Durchgang für die Hornschraube

# Ellbogengabel
fork_gap_pin = 0.75           # Luft zwischen Oberarm und Lagerwange
fork_gap_horn = 1.0           # Luft zwischen Oberarm und Hornwange
fork_t_pin = 9.0              # Lagerwange, innen der Kabelkanal
fork_t_horn = 7.0             # Hornwange: Tasche 2 mm + 5 mm Wand
fork_len = 50.0               # gerades Stück der Gabel vor der Ellbogenachse
fork_taper = 30.0             # Übergang von der Profilbreite auf die Gabelbreite
fold_clear = 1.5              # Luft um den Servokasten des Oberarms beim Klappen

# Ellbogenachse: gedruckt, hohl für die Kabel, Flansch bündig in der Lagerwange
ax_d = eb_id
ax_bore = 8.5
ax_hole_d = 12.2
ax_flange_d = 28.0
ax_flange_t = 2.5
ax_screw_r = 10.5
ax_screw_angles = (60.0, 200.0, 300.0)   # ungleich verteilt: passt nur in einer Lage
ax_pilot_depth = 5.0
ax_slot_w = 5.0               # Schlitz für die Kabel, so lässt sich die Achse über sie schieben

# Kabelkanal in der Lagerwange
cc_skin = 2.0                 # Wand zur Gabelinnenseite
cc_depth = 4.0
cc_r = 4.0                    # halbe Kanalbreite
cross_x0 = 296.0              # Querkanal von der Lagerwange zum Kabelkanal
cross_len = 8.0

# Abgeleitete Maße
hw = arm_w / 2.0
yh = arm_root_w / 2.0
r_end = arm_h / 2.0
case_top = yh - arm_side_wall               # Servo-Gehäusedeckel (+y)
wall_in = case_top + 0.1                    # Innenseite der Hornwand
s_x0 = -s_shaft_off
s_x1 = s_body_l - s_shaft_off
s_bottom_y = case_top - s_body_h
tab_ext = (s_tab_l - s_body_l) / 2.0
tab_y0 = case_top - s_tab_y
tab_y1 = tab_y0 + s_tab_t
cav_z = s_body_w / 2.0 + s_z_clear
z_cut = -cav_z                              # Oberseite des Servodeckels
cav_y0 = s_bottom_y - s_clear
lip_y = -yh + sb_w
boss_r = s_boss_d / 2.0 + 0.25
pin_in = -(ua_root_w / 2.0 + fork_gap_pin)
pin_out = pin_in - fork_t_pin
horn_in = ua_root_w / 2.0 + fork_gap_horn
horn_out = horn_in + fork_t_horn
e_case_top = ua_root_w / 2.0 - ua_side_wall
e_horn_y1 = e_case_top + e_spline
e_horn_y0 = e_horn_y1 - e_horn_t
fork_x0 = arm_len - fork_len
inner_x0 = fork_x0 + 4.0                    # ab hier liegt der eingeklappte Servokasten des Oberarms
cc_y1 = pin_in - cc_skin
cc_y0 = cc_y1 - cc_depth
ax_cb_y = pin_out + ax_flange_t             # Boden der Flanschsenkung
ax_end_y = -ua_root_w / 2.0 + eb_w - 0.2    # Achse endet kurz vor dem Bund hinter dem Lager
cross_mid = (cross_x0 + cross_len / 2.0, (tunnel_z0 + tunnel_z1) / 2.0)
cc_angle = math.degrees(math.atan2(cross_mid[1], cross_mid[0] - arm_len))
joint_screw_y = (joint_y0 + channel_w / 2.0 - joint_clear) / 2.0


def z_cylinder(r, z0, z1, x=0.0, y=0.0):
    return Part.makeCylinder(r, z1 - z0, App.Vector(x, y, z0), App.Vector(0, 0, 1))


def y_cylinder(r, y0, y1, x, z):
    return Part.makeCylinder(r, y1 - y0, App.Vector(x, y0, z), App.Vector(0, 1, 0))


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))


def polar(r, deg):
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a)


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


# Langloch mit Radius r zwischen zwei Punkten der Seitenansicht (x, z), in y extrudiert
def xz_slot(p0, p1, r, y0, y1):
    (x0, z0), (x1, z1) = p0, p1
    length = math.hypot(x1 - x0, z1 - z0)
    nx, nz = -(z1 - z0) / length * r, (x1 - x0) / length * r
    band = xz_prism([(x0 + nx, z0 + nz), (x1 + nx, z1 + nz), (x1 - nx, z1 - nz), (x0 - nx, z0 - nz)], y0, y1)
    return band.fuse([y_cylinder(r, y0, y1, x0, z0), y_cylinder(r, y0, y1, x1, z1)])


# Senkkopfbohrung M3 in y-Richtung: Kopf an der Fläche y_head, Schraube zeigt in Richtung direction
def y_countersink(x, z, y_head, length, direction):
    head_h = (head_d - screw_d) / 2.0
    y0, y1 = sorted((y_head, y_head + direction * length))
    hole = y_cylinder(screw_d / 2.0, y0, y1, x, z)
    if direction > 0:
        cone = Part.makeCone(head_d / 2.0, screw_d / 2.0, head_h, App.Vector(x, y_head, z), App.Vector(0, 1, 0))
    else:
        cone = Part.makeCone(screw_d / 2.0, head_d / 2.0, head_h, App.Vector(x, y_head - head_h, z),
                             App.Vector(0, 1, 0))
    return hole.fuse(cone)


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


# Längskante: läuft mindestens min_dx entlang des Arms. Gibt die mittlere Höhe zurück, sonst None
def long_edge_z(e, min_dx):
    v = e.Vertexes
    if len(v) < 2 or abs(v[0].X - v[-1].X) < min_dx:
        return None
    return (v[0].Z + v[-1].Z) / 2.0


# Senkkopfbohrung M3 von unten, Kopf 0,5 mm unter der Fläche z_head
def z_countersink(x, y, z_head, z_top):
    head_h = (head_d - screw_d) / 2.0
    z0 = z_head + 0.5
    return z_cylinder(screw_d / 2.0, z_head - 10.0, z_top, x, y).fuse([
        z_cylinder(head_d / 2.0, z_head - 10.0, z0, x, y),
        Part.makeCone(head_d / 2.0, screw_d / 2.0, head_h, App.Vector(x, y, z0), App.Vector(0, 0, 1))])


# Seitenansicht der Nabe: Kreis um die Schulterachse, läuft tangential auf die Profilhöhe aus.
# Gibt die beiden Berührpunkte der oberen Tangente zurück.
def root_tangent():
    a = math.acos((arm_root_r - r_end) / root_side_end)
    return polar(arm_root_r, math.degrees(a)), (root_side_end + r_end * math.cos(a), r_end * math.sin(a))


# Unterkante der Seitenansicht an der Stelle x (für die Schrauben des Servodeckels)
def outline_bottom(x):
    (x1, z1), (x2, z2) = root_tangent()
    if x <= x1:
        return -math.sqrt(max(arm_root_r ** 2 - x * x, 0.0))
    if x <= x2:
        return -(z1 + (z2 - z1) * (x - x1) / (x2 - x1))
    return -r_end


# Außenform: Seitenansicht (Nabe, Profil, rundes Ellbogenende) geschnitten mit der Draufsicht
# (Servokasten, Übergang, Profil, Übergang, Gabel)
def make_outline():
    y0, y1 = -60.0, 60.0
    (x1, z1), (x2, z2) = root_tangent()
    side = y_cylinder(arm_root_r, y0, y1, 0.0, 0.0).fuse([
        xz_prism([(x1, z1), (x2, z2), (x2, -z2), (x1, -z1)], y0, y1),
        y_cylinder(r_end, y0, y1, root_side_end, 0.0),
        box(root_side_end, arm_len, y0, y1, -r_end, r_end),
        y_cylinder(r_end, y0, y1, arm_len, 0.0)])
    f0 = fork_x0 - fork_taper
    end = arm_len + r_end + 1.0
    back = -arm_root_r - 1.0
    top = xy_prism([(back, -yh), (box_front, -yh), (root_top_end, -hw), (f0, -hw), (fork_x0, pin_out),
                    (end, pin_out), (end, horn_out), (fork_x0, horn_out), (f0, hw), (root_top_end, hw),
                    (box_front, yh), (back, yh)], -60.0, 60.0)
    return round_edges(side.common(top), round_r, lambda e: long_edge_z(e, 15.0) is not None)


# Grundriss des Servodeckels (x, y): unter dem Servo, den Laschen und der Lagerwand.
# c = Luft zum Unterarm.
def cover_outline(c):
    xr = s_x0 - tab_ext - s_tab_clear - 1.0
    yl = cav_y0 - cover_margin
    return [(xr + c, yl + c), (box_front - c, yl + c), (box_front - c, wall_in - c), (xr + c, wall_in - c)]


# Schrauben des Servodeckels (x, y, Tiefe des Kernlochs): zwei in der Lagerwand, eine vorn, eine hinten
def cover_screws():
    y = cav_y0 - cover_margin + 3.5
    return [(-21.0, y, cover_pilot_depth_rear), (40.0, y, cover_pilot_depth),
            (box_front - 3.5, 25.0, cover_pilot_depth), (-21.0, 25.5, cover_pilot_depth_rear)]


# Bereich unter dem Servo, der zum Servodeckel gehört, mit der Zunge im Schlitz der Hornwand
def cover_region(c):
    region = xy_prism(cover_outline(c), -60.0, z_cut)
    x = boss_r - c
    tongue = box(-x, x, wall_in - c, yh + 1.0, -60.0, z_cut).fuse(
        box(-x, x, case_top + 0.05, yh + 1.0, z_cut - 0.01, 0.0)).cut(
        y_cylinder(boss_r + c, wall_in - 2.0, yh + 2.0, 0.0, 0.0))
    return region.fuse(tongue)


# Schulternabe: Servoschacht mit Laschenschlitzen, Schlitz für den Wellenbund, Lagersitz,
# Kabelkammer zwischen Lager und Servoboden, Kabelschacht hinter dem Servo
def cut_shoulder(body):
    c = s_clear
    tc = s_tab_clear
    body = body.cut(box(s_x0 - c, s_x1 + c, cav_y0, wall_in, z_cut, cav_z))
    for x0, x1 in ((s_x0 - tab_ext - tc, s_x0 + 0.01), (s_x1 - 0.01, s_x1 + tab_ext + tc)):
        body = body.cut(box(x0, x1, tab_y0 - tc, tab_y1 + tc, z_cut, cav_z))
    # Wellenbund durch die Hornwand, beim Einsetzen von unten durch den Schlitz (Zunge des Deckels)
    body = body.cut(box(-boss_r, boss_r, wall_in - 0.01, yh + 1.0, -60.0, 0.0))
    body = body.cut(y_cylinder(boss_r, wall_in - 0.01, yh + 1.0, 0.0, 0.0))
    # Lagersitz 6802 von außen. Dahinter die Kabelkammer: rund um die Achse (frei für den
    # Innenring, der Außenring liegt auf dem Rand) und als Schlitz unter dem Servoboden nach hinten
    body = body.cut(y_cylinder((sb_od + bearing_fit) / 2.0, -yh - 1.0, lip_y, 0.0, 0.0))
    body = body.cut(y_cylinder(sb_lip_d / 2.0, lip_y - 0.01, cav_y0 + 0.01, 0.0, 0.0))
    body = body.cut(box(s_x0 - c - 1.0, 0.0, lip_y, cav_y0 + 0.01, -ch_half, ch_half))
    # Kabelschacht: oben zum Kabelkanal, unten zur Kabelkammer, hinten 3 mm Wand
    inside = y_cylinder(arm_root_r - shaft_wall, -yh, yh, 0.0, 0.0)
    shaft = box(shaft_x0, s_x0 - c + 0.01, lip_y, shaft_y1, -ch_half, tunnel_z1).common(inside)
    return body.cut(shaft)


def horn_recess():
    return y_cylinder(horn_recess_d / 2.0, yh - horn_recess_t, yh + 1.0, 0.0, 0.0)


# Kabelkanal oben im Profil, Querkanal und Kanal in der Lagerwange
def cut_cables(body):
    body = body.cut(box(s_x0 - 1.5, cross_x0 + cross_len, -tunnel_w / 2.0, tunnel_w / 2.0, tunnel_z0, tunnel_z1))
    body = body.cut(box(cross_x0, cross_x0 + cross_len, cc_y0, -tunnel_w / 2.0 + 0.01, tunnel_z0, tunnel_z1))
    return body.cut(xz_slot((arm_len, 0.0), cross_mid, cc_r, cc_y0, cc_y1))


# Klappkanal (U offen nach unten) und Gabelinneres, in dem sich der Servokasten des Oberarms dreht
def cut_channels(body):
    body = body.cut(box(box_front, inner_x0 + 0.01, -channel_w / 2.0, channel_w / 2.0, -60.0, channel_top))
    body = body.cut(box(inner_x0, arm_len + r_end + 1.0, pin_in, horn_in, -60.0, channel_top))
    return body.cut(y_cylinder(ua_root_r + fold_clear, pin_in, horn_in, arm_len, 0.0))


# Hornwange (+y) mit Horntasche, Lagerwange (-y) mit Loch und Senkung für die Ellbogenachse
def cut_elbow(body):
    x = arm_len
    pocket_r = e_horn_d / 2.0 + 0.5
    # Horntasche, nach vorn offen
    body = body.cut(y_cylinder(pocket_r, horn_in - 1.0, e_horn_y1, x, 0.0))
    body = body.cut(box(x, x + r_end + 1.0, horn_in - 1.0, e_horn_y1, -pocket_r, pocket_r))
    body = body.cut(y_cylinder(e_horn_center_d / 2.0, horn_in, horn_out + 1.0, x, 0.0))
    for i in range(4):
        dx, dz = polar(e_horn_holes_d / 2.0, 45.0 + 90.0 * i)
        body = body.cut(y_countersink(x + dx, dz, horn_out, horn_out - horn_in + 1.0, -1))
    # Ellbogenachse
    body = body.cut(y_cylinder(ax_hole_d / 2.0, pin_out - 1.0, pin_in + 1.0, x, 0.0))
    body = body.cut(y_cylinder(ax_flange_d / 2.0 + 0.2, pin_out - 1.0, ax_cb_y, x, 0.0))
    for a in ax_screw_angles:
        dx, dz = polar(ax_screw_r, a)
        body = body.cut(y_cylinder(pilot_d / 2.0, ax_cb_y - 0.1, ax_cb_y + ax_pilot_depth, x + dx, dz))
    return body


# Kernlöcher für den Verbinder (von unten) und den Servodeckel
def cut_pilots(body):
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = split_x + sx * joint_screw_dx, sy * joint_screw_y
            body = body.cut(z_cylinder(pilot_d / 2.0, channel_top - 0.1, channel_top + joint_pilot_depth, x, y))
    for x, y, depth in cover_screws():
        body = body.cut(z_cylinder(pilot_d / 2.0, z_cut - 0.1, z_cut + depth, x, y))
    return body


def make_arm_body():
    body = make_outline()
    body = cut_shoulder(body)
    body = body.cut(horn_recess())
    body = cut_cables(body)
    body = cut_channels(body)
    body = cut_elbow(body)
    body = cut_pilots(body)
    return body.cut(cover_region(0.0))


# Unterarm an der Trennstelle in die beiden Druckteile schneiden
def make_arm_parts():
    body = make_arm_body()
    big = 100.0
    return {
        "Unterarm_Schulter": body.common(box(-big, split_x, -big, big, -big, big)).removeSplitter(),
        "Unterarm_Ellbogen": body.common(box(split_x, arm_len + big, -big, big, -big, big)).removeSplitter(),
    }


# Servodeckel: füllt die Nabe unter dem Servo, Zunge im Schlitz der Hornwand, 4 Schrauben von unten
def make_cover():
    cover = make_outline().common(cover_region(cover_clear)).cut(horn_recess())
    for x, y, depth in cover_screws():
        cover = cover.cut(z_countersink(x, y, outline_bottom(x), z_cut + 1.0))
    return cover.removeSplitter()


# Verbinder: zwei Leisten an der Trennstelle oben in den Ecken des U, je eine Schraube in beide Teile
def make_joint():
    w = channel_w / 2.0 - joint_clear
    z0 = channel_top - joint_h
    joints = []
    for sy in (-1, 1):
        y0, y1 = sorted((sy * joint_y0, sy * w))
        joint = box(split_x - joint_len / 2.0, split_x + joint_len / 2.0, y0, y1, z0, channel_top)
        for sx in (-1, 1):
            joint = joint.cut(z_countersink(split_x + sx * joint_screw_dx, sy * joint_screw_y, z0, channel_top + 1.0))
        joints.append(joint.removeSplitter())
    return joints[0].fuse(joints[1])


# Ellbogenachse: Flansch bündig in der Lagerwange, hohle Achse im Lager des Oberarms.
# Die Kabel kommen aus dem Oberarm in die Achse und verlassen sie durch das Fenster
# in den Kanal der Lagerwange; der Schlitz bis zum Ende lässt die Achse über die Kabel gleiten.
def make_elbow_axle():
    x = arm_len
    axle = y_cylinder(ax_flange_d / 2.0, pin_out, ax_cb_y, x, 0.0).fuse(
        y_cylinder(ax_d / 2.0, ax_cb_y - 0.01, ax_end_y, x, 0.0))
    axle = axle.cut(y_cylinder(ax_bore / 2.0, cc_y0, ax_end_y + 1.0, x, 0.0))
    tip = (x + 10.0 * math.cos(math.radians(cc_angle)), 10.0 * math.sin(math.radians(cc_angle)))
    axle = axle.cut(xz_slot((x, 0.0), tip, cc_r, cc_y0, cc_y1))
    axle = axle.cut(xz_slot((x, 0.0), tip, ax_slot_w / 2.0, cc_y0, ax_end_y + 1.0))
    for a in ax_screw_angles:
        dx, dz = polar(ax_screw_r, a)
        axle = axle.cut(y_countersink(x + dx, dz, pin_out, ax_flange_t + 1.0, 1))
    return axle.removeSplitter()


def ring_y(r_in, r_out, y0, y1, x, z):
    return y_cylinder(r_out, y0, y1, x, z).cut(y_cylinder(r_in, y0 - 1.0, y1 + 1.0, x, z))


# Platzhalter, die mit dem Unterarm fest verbunden sind (werden nicht gedruckt)
def make_dummies():
    servo = box(s_x0, s_x1, s_bottom_y, case_top, -s_body_w / 2.0, s_body_w / 2.0).fuse([
        box(s_x0 - tab_ext, s_x1 + tab_ext, tab_y0, tab_y1, -s_body_w / 2.0, s_body_w / 2.0),
        y_cylinder(s_boss_d / 2.0, case_top - 0.01, case_top + 1.5, 0.0, 0.0),
        y_cylinder(3.0, case_top + 1.4, case_top + s_spline, 0.0, 0.0)])
    return {
        "Schulterservo_DS5160": servo,
        "Schulterlager_6802": ring_y(7.5, sb_od / 2.0, -yh, lip_y, 0.0, 0.0),
        "Ellbogenhorn": y_cylinder(e_horn_d / 2.0, e_horn_y0, e_horn_y1, arm_len, 0.0),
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


# Kabelweg im Unterarm als Platzhalter (Bündel 3 mm dick): vom Oberarm durch die Ellbogenachse,
# Lagerwange, Querkanal und Kabelkanal nach hinten, durch den Schacht in die Kabelkammer und
# durch die Achskappe aus der Schulter. Weiter im Drehteller: make_cable() in rotating_base.py
def make_cable():
    cz = (tunnel_z0 + tunnel_z1) / 2.0
    ccy = (cc_y0 + cc_y1) / 2.0
    chy = (lip_y + cav_y0) / 2.0
    return make_tube([(arm_len, ax_end_y + 1.0, 0.0), (arm_len, ccy, 0.0), (cross_mid[0], ccy, cz),
                      (cross_mid[0], 0.0, cz), (-19.0, 0.0, cz), (-20.0, 0.0, 0.0), (-20.0, chy, 0.0),
                      (0.0, chy, 0.0), (0.0, -yh, 0.0)], 1.5)


# Oberarm und Greiferkopf als Platzhalter, Ursprung auf der Ellbogenachse, Oberarm gestreckt
# entlang +x, Greiferkopf um WRIST_ANGLE gedreht
def make_upper_arm_dummies():
    w, h = ua_root_w / 2.0, ua_root_h / 2.0
    root = box(0.0, ua_root_front, -w, w, -h, h).fuse(
        y_cylinder(ua_root_r, -w, w, 0.0, 0.0).common(box(-ua_root_r - 1.0, 0.0, -w - 1.0, w + 1.0, -h, h)))
    # Lagersitz, Durchgang dahinter und Hornvertiefung
    cuts = [y_cylinder(eb_od / 2.0, -w - 1.0, -w + eb_w, 0.0, 0.0), y_cylinder(eb_lip_d / 2.0, -w, 0.0, 0.0, 0.0),
            y_cylinder(e_horn_d / 2.0 + 0.5, w - 0.6, w + 1.0, 0.0, 0.0)]
    for c in cuts:
        root = root.cut(c)
    servo = box(-e_shaft_off, e_body_l - e_shaft_off, e_case_top - e_body_h, e_case_top,
                -e_body_w / 2.0, e_body_w / 2.0)
    x_wb = ua_len - ua_wb_front
    wb = ua_wb_w / 2.0
    # Träger wie in upper_arm.py: oben Bogen um die Ellbogenachse und Tangente, verjüngt
    hb = ua_wb_h / 2.0
    a = math.atan2(hb, x_wb) + math.acos(ua_top_r / math.hypot(x_wb, hb))
    tx, tz = ua_top_r * math.cos(a), ua_top_r * math.sin(a)
    side = y_cylinder(ua_top_r, -w, w, 0.0, 0.0).fuse(
        xz_prism([(0.0, 0.0), (tx, tz), (x_wb, hb), (x_wb, -hb), (ua_root_front, -h), (0.0, -h)], -w, w))
    side = side.common(box(-ua_top_r - 1.0, x_wb, -w, w, -h, ua_top_r))
    c = w - (ua_root_front - 35.0)
    top = xy_prism([(-ua_top_r - 1.0, -w), (35.0, -w), (ua_root_front, -c), (ua_taper_x, -wb), (x_wb, -wb),
                    (x_wb, wb), (ua_taper_x, wb), (ua_root_front, c), (35.0, w), (-ua_top_r - 1.0, w)],
                   -h - 1.0, ua_top_r + 1.0)
    beam = side.common(top).fuse([
        box(x_wb - 0.01, ua_len, -wb, wb, -hb, hb),
        y_cylinder(ua_wb_r, -wb, wb, ua_len, 0.0).common(
            box(ua_len, ua_len + ua_wb_r + 1.0, -wb, wb, -hb, hb))])
    for c in cuts:
        beam = beam.cut(c)
    head = box(gh_x0, gh_x1, gh_y0, gh_y1, gh_z0, gh_z1).fuse(box(gj_x0, gj_x1, gj_y0, gj_y1, gj_z0, gh_z0 + 0.01))
    head.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), -WRIST_ANGLE)
    head.translate(App.Vector(ua_len, 0, 0))
    return {"Oberarm_Servokasten": root, "Ellbogenservo_DS3235": servo, "Oberarm": beam,
            "Ellbogenlager_6801": ring_y(eb_id / 2.0, eb_od / 2.0, -w, -w + eb_w, 0.0, 0.0),
            "Greiferkopf": head}


# Oberarm-Platzhalter in die Stellung ELBOW_ANGLE drehen und an die Ellbogenachse setzen
def place_upper(shape, angle):
    placed = shape.copy()
    placed.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), -angle)
    placed.translate(App.Vector(arm_len, 0, 0))
    return placed


def show(shape, name, color, transparency=0):
    obj = Part.show(shape, name)
    obj.ViewObject.ShapeColor = color
    obj.ViewObject.Transparency = transparency
    return obj


for part_name, part_shape in make_arm_parts().items():
    show(part_shape, part_name, (0.2, 0.2, 0.2))
show(make_cover(), "Servodeckel", (0.3, 0.3, 0.3))
show(make_joint(), "Verbinder", (0.45, 0.45, 0.45))
show(make_elbow_axle(), "Ellbogenachse", (0.35, 0.35, 0.35))

if SHOW_DUMMIES:
    for part_name, part_shape in make_dummies().items():
        show(part_shape, part_name, (0.8, 0.5, 0.1), 70)
    show(make_cable(), "Kabel", (0.85, 0.1, 0.1))
    for part_name, part_shape in make_upper_arm_dummies().items():
        show(place_upper(part_shape, ELBOW_ANGLE), part_name, (0.8, 0.5, 0.1), 70)

Gui.activeDocument().activeView().viewIsometric()
Gui.SendMsgToActiveView("ViewFit")
