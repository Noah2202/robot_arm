import math

import FreeCAD as App
import FreeCADGui as Gui
import Part

App.newDocument("Drehteller")

# Drehteller mit Schultergabel, Nabe und Lagerdeckel für den Sockel aus base.py.
#
# Koordinaten: Ursprung auf der Drehachse in Höhe der Oberkante der Lagerplatte (Boden der Mulde
# vorne im Sockel), +x zeigt in Mittelstellung des Drehservos zum Brett, z nach oben.
# Im Sockel (base.py) liegt dieser Punkt bei x = tc_cx, y = tc_cy, z = deck_h.
#
# Aufbau von unten nach oben:
#   Drehservo (hinten im Sockel, kopfüber) -> Ritzel -> Zahnkranz unten an der Nabe ->
#   Nabe (läuft im Lager) -> Drehteller
#   Das Lager 6810 sitzt in der Lagerplatte und wird vom Lagerdeckel gehalten. Der Drehteller liegt
#   nur auf dem Innenring. Die Nabe klemmt den Innenring von unten, so kann der Drehteller
#   nicht abheben, auch wenn der Arm weit ausgestreckt kippen will.
#
# Kabelweg (alles innen, von außen nicht zu sehen):
#   Sockel -> unter dem Zahnkranz zur Drehachse -> durch die offene Nabe nach oben in die Tellermitte -> Kanal im
#   Teller (unter der Oberfläche) zur Lagerwange -> Kanal in der Lagerwange nach oben -> durch das
#   Fenster in die hohle Achskappe -> in der Schulterachse in den Unterarm (weiter: lower_arm.py).
#   Die Tellermitte ist oben mit der Tellerkappe verschlossen. Die Kabel laufen in der
#   Schulterachse: Schwenkt der Arm, ändert sich ihre Länge nicht. Beim Drehen des Tellers
#   verdrehen sie sich im Sockel, dort etwa 10 cm Schlaufe lassen (der Teller dreht nur +-90 Grad).
#
# Schulter: Der Schulterservo sitzt verdeckt in der Schulternabe des Unterarms. Seine Welle
#   schaut durch die Seitenwand des Unterarms und steckt im Servohorn, das in der Tasche der
#   Hornwange festgeschraubt ist. Dreht der Servo, dreht er sich samt Unterarm um das feste Horn.
#   Auf der anderen Seite sitzt ein Kugellager 6802 im Unterarm. Darin steckt die hohle
#   gedruckte Achskappe, die von außen durch die Lagerwange geschoben und an ihr festgeschraubt
#   wird. Ein Schlitz unten in der Achskappe lässt sie über die schon verlegten Kabel gleiten.
#   Die Tasche ist nach oben offen: Das Horn wird zuerst auf die Servowelle gesteckt und
#   gleitet beim Einsetzen des Unterarms von oben durch den Schlitz in die Tasche.
#
# Zusammenbau:
#   1. Lager von oben in die Lagerplatte drücken, Lagerdeckel mit 4x M3x10 (Senkkopf) festschrauben.
#   2. Nabe von unten durch das Lager schieben.
#   3. Drehteller oben aufsetzen, von unten 3x M3x25 durch Zahnkranz und Nabe in den Teller schrauben.
#   4. Lagerplatte in den Sockel setzen, Drehservo und Drehteller in Mittelstellung bringen,
#      Gehäuse mit dem Ritzel aufsetzen (Reihenfolge im Sockel: base.py).
#   5. Schulterservo im Unterarm in Mittelstellung fahren, Schulterhorn auf die Servowelle
#      stecken (noch ohne Hornschraube), so dass seine Löcher bei waagerechtem Arm zu den
#      Löchern der Hornwange passen.
#   6. Unterarm waagerecht von oben zwischen die Wangen setzen, das Horn gleitet dabei durch
#      den Schlitz in die Tasche. Die Kabel aus dem Unterarm stecken dabei noch im Arm.
#   7. Zugdraht von der Tellermitte durch den Kanal im Teller und in der Lagerwange schieben,
#      bis er im Achsloch der Lagerwange erscheint. Die Kabel aus dem Lager des Unterarms daran
#      befestigen und zur Tellermitte und weiter durch die Nabe in den Sockel ziehen.
#   8. Achskappe von außen mit dem Schlitz nach unten über die Kabel ins Kugellager des
#      Unterarms schieben und mit 3x M3x6 (Senkkopf) an die Wange schrauben (passt nur in
#      einer Lage, dann zeigt das Fenster zum Kanal).
#   9. Horn mit 4x M3x8 (Senkkopf) von außen durch die Hornwange festschrauben,
#      Hornschraube durch das Mittelloch der Hornwange in die Servowelle drehen.
#  10. Tellerkappe in die Tellermitte legen, 2x M3x6 (Senkkopf).
#
# Drucken: Drehteller mit der Unterseite aufs Bett, Nabe mit dem Zahnkranz aufs Bett,
# Lagerdeckel mit der Oberseite aufs Bett, Achskappe auf dem Flansch, Tellerkappe flach.
# Keine Stützen nötig (der Kanal im Teller ist eine Brücke).

# Teile in der Ansicht: Lager, Servos und Unterarm als durchsichtige Platzhalter, Kabelweg rot
SHOW_DUMMIES = True

# Lager 6810 (50x65x7 mm), muss zu base.py passen
bearing_id = 50.0
bearing_od = 65.0
bearing_h = 7.0
bearing_inner_land_d = 54.0   # Außendurchmesser der Innenring-Schulter, am Lager nachmessen
bearing_outer_land_d = 60.0   # Innendurchmesser der Außenring-Schulter, am Lager nachmessen
bearing_top = 1.0             # Lager steht 1 mm über der Lagerplatte (Sitz in base.py 6 mm tief)

# Lagerdeckel: hält den Außenring von oben, 4x M3 in den Deckel
clamp_id = 61.6               # liegt 0,8 mm auf dem Außenring auf, berührt den Innenring nicht
clamp_od = 80.0
clamp_t = 2.0                 # Dicke über dem Lager
clamp_screw_r = 36.5          # muss zu tc_clamp_screw_r in base.py passen
clamp_screw_d = 3.4
clamp_head_d = 6.6            # Senkkopf M3

# Drehteller
disc_d = 100.0
disc_t = 12.0                 # 12 statt 9: Platz für den Kabelkanal im Teller
disc_z = bearing_top          # Unterseite liegt auf dem Innenring, 1 mm über dem Deckel
disc_hole_d = 36.0            # Öffnung in der Mitte für Kabel und Schraubendreher
disc_pocket_id = 57.0         # Freistich über Außenring und Lagerdeckel (dreht sich mit)
disc_pocket_od = 84.0
disc_pocket_h = 3.0           # 1 mm Luft über dem Lagerdeckel

# Tellerkappe: verschließt die Tellermitte oben bündig, abnehmbar für den Schraubendreher
cap_d = 48.0                  # Senkung im Teller
cap_t = 2.0
cap_clear = 0.2
cap_screw_r = 21.0            # 2x M3x6 (Senkkopf), neben den Nabenschrauben
cap_screw_angles = (30.0, 150.0)
cap_pilot_depth = 6.0

# Kabelkanal: im Teller von der Tellermitte zur Lagerwange, dann in der Lagerwange nach oben
cc_r = 5.0                    # halbe Kanalbreite
cc_skin = 2.0                 # Wand zur Innenseite der Lagerwange
cc_depth = 5.0
duct_floor = 2.0              # Boden über dem Freistich und Decke unter der Telleroberseite

# Unterarm (lower_arm.py): Der Schulterservo sitzt verdeckt in der Schulternabe des Unterarms.
# Seine Welle schaut auf der +y-Seite durch die Wand, das Horn ist in der Hornwange festgeschraubt:
# Der Servo dreht sich samt Unterarm um das feste Horn. Auf der -y-Seite läuft der Unterarm
# mit einem Kugellager auf der Achskappe. Diese Maße muss der Unterarm einhalten.
arm_root_w = 70.0             # Breite der Schulternabe (Wand 2 + Servo 57,5 + Luft 0,5 + Kabelkammer 5 + Lager 5)
arm_root_r = 32.0             # größter Abstand der Schulternabe von der Schulterachse
arm_w = 38.0                  # Breite des U-Profils hinter der Schulternabe (nur Platzhalter)
arm_h = 50.0                  # Höhe des U-Profils (nur Platzhalter)
arm_side_wall = 2.0           # Wand des Unterarms über dem Servo-Gehäusedeckel, Horn sitzt außen davor
arm_gap = 0.75                # Luft zwischen Unterarm und Lagerwange
horn_side_gap = 1.0           # Luft zwischen Unterarm und Hornwange
shoulder_h = 51.0             # Schulterachse über der Tellerunterseite: Teller 12 + 7 mm Luft + Nabe (R 32)
shoulder_z = disc_z + shoulder_h

# Lage des Kabelkanals (y) in der Lagerwange und Höhe (z) des Kanals im Teller
pin_cheek_in = -(arm_root_w / 2.0 + arm_gap)
cc_y1 = pin_cheek_in - cc_skin
cc_y0 = cc_y1 - cc_depth
duct_z0 = disc_z + disc_pocket_h + duct_floor
duct_z1 = disc_z + disc_t - duct_floor

# Achskappe: gedruckte hohle Achse mit Flansch, steckt im Kugellager 6802 (15x24x5) des Unterarms.
# Die Kabel kommen aus dem Kanal der Lagerwange durch das Fenster unten in die Achse.
axle_d = 15.0                 # Innenring des Lagers
axle_hole_d = 15.2            # Loch in der Lagerwange
axle_bore = 11.0              # Innen hohl für die Kabel
axle_slot_w = 6.0             # Schlitz unten, so lässt sich die Achskappe über die Kabel schieben
axle_flange_d = 32.0
axle_flange_t = 2.5           # liegt bündig in einer Senkung der Lagerwange
axle_screw_r = 12.0           # 3x M3x6 (Senkkopf) in Kernlöcher der Wange
axle_screw_angles = (30.0, 150.0, 210.0)  # neben dem Kanal, ungleich verteilt: passt nur in einer Lage
axle_screw_d = 3.4
axle_screw_head = 6.6
axle_pilot_d = 2.6
axle_pilot_depth = 5.0
arm_bearing_od = 24.0         # Lager 6802 im Unterarm (nur Platzhalter)
arm_bearing_w = 5.0

# Gabelwangen
cheek_t = 8.0
pin_cheek_t = 10.0            # Lagerwange, innen der Kabelkanal
cheek_r = 19.0

# Schulterservo DS5160 (nur Platzhalter und Horn): Maße am eigenen Servo nachmessen
s_body_l = 65.5               # Gehäuselänge (liegt im Unterarm entlang des Arms)
s_body_w = 30.0               # Gehäusebreite
s_body_h = 57.5               # Gehäusehöhe ohne Abtrieb (quer zum Arm)
s_shaft_off = 16.0            # Mitte Abtriebswelle bis zum hinteren Gehäuseende
s_spline = 5.0                # Abtrieb steht so weit über dem Gehäuse
s_horn_d = 26.0               # Servohorn (rund, Alu): Durchmesser
s_horn_t = 3.0                # Dicke der Hornscheibe
s_horn_holes_d = 14.0         # Lochkreis im Horn
s_horn_hole = 3.4             # M3, von außen durch die Wange ins Horn
s_horn_head = 6.6             # Senkkopf
s_horn_center_d = 7.0         # Durchgang für die Hornschraube

# Nabe: läuft im Lager, unten der Zahnkranz, innen ganz offen für die Kabel
hub_od = bearing_id - 0.1
hub_id = 39.0
hub_lower_d = bearing_inner_land_d - 0.5  # unter dem Lager breiter, klemmt den Innenring
gear_module = 2.0             # muss zu base.py passen (Ritzel mit 28 Zähnen am Drehservo)
gear_teeth = 42
gear_backlash = 0.2
gear_z1 = -10.5               # Oberkante Zahnkranz, 2,5 mm unter dem Lagersitz der Lagerplatte
gear_z0 = gear_z1 - 8.0       # darunter 5,5 mm Platz für die Kabel bis zum Boden
hub_screw_r = 22.0
hub_screw_d = 3.4
hub_screw_head_d = 6.0
hub_screw_head_h = 3.0
hub_pilot_d = 2.6             # Kernloch M3 im Teller
hub_pilot_depth = 8.0
hub_screw_angles = (60.0, 180.0, 300.0)


def z_cylinder(r, z0, z1, x=0.0, y=0.0):
    return Part.makeCylinder(r, z1 - z0, App.Vector(x, y, z0), App.Vector(0, 0, 1))


def y_cylinder(r, y0, y1, x, z):
    return Part.makeCylinder(r, y1 - y0, App.Vector(x, y0, z), App.Vector(0, 1, 0))


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))


def ring(r_in, r_out, z0, z1):
    return z_cylinder(r_out, z0, z1).cut(z_cylinder(r_in, z0 - 1.0, z1 + 1.0))


def polar(r, deg):
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a)


# Umriss eines Stirnrads mit Evolventen-Flanken (Eingriffswinkel 20 Grad), wie in base.py
def gear_points(teeth, module, backlash=0.2, steps=6):
    pa = math.radians(20.0)
    rp = module * teeth / 2.0
    rb = rp * math.cos(pa)
    ra = rp + module
    rf = rp - 1.25 * module
    inv = lambda a: math.tan(a) - a
    half = math.pi / (2.0 * teeth) - backlash / (4.0 * rp)

    def psi(r):
        if r <= rb:
            return half + inv(pa)
        return half + inv(pa) - inv(math.acos(rb / r))

    r0 = max(rf, rb)
    radii = [r0 + (ra - r0) * i / steps for i in range(steps + 1)]
    pts = []
    for k in range(teeth):
        c = 2.0 * math.pi * k / teeth
        flank = [(rf, c - psi(rf))] + [(r, c - psi(r)) for r in radii]
        flank += [(r, c + psi(r)) for r in reversed(radii)] + [(rf, c + psi(rf))]
        flank.append((rf, c + math.pi / teeth))
        pts += [(r * math.cos(a), r * math.sin(a)) for r, a in flank]
    return pts


def make_gear(teeth, module, z0, z1):
    pts = [App.Vector(x, y, z0) for x, y in gear_points(teeth, module, gear_backlash)]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(App.Vector(0, 0, z1 - z0))


# Lagerdeckel: Unterseite gestuft, innen auf dem Außenring (z = bearing_top), außen auf dem Deckel
def make_bearing_clamp():
    top = bearing_top + clamp_t
    step_r = bearing_od / 2.0 + 0.3
    clamp = ring(step_r, clamp_od / 2.0, 0.0, top).fuse(ring(clamp_id / 2.0, step_r + 0.1, bearing_top, top))
    for i in range(4):
        x, y = polar(clamp_screw_r, 45.0 + 90.0 * i)
        clamp = clamp.cut(z_cylinder(clamp_screw_d / 2.0, -1.0, top + 1.0, x, y))
        head_h = (clamp_head_d - clamp_screw_d) / 2.0
        sink = Part.makeCone(clamp_screw_d / 2.0, clamp_head_d / 2.0, head_h,
                             App.Vector(x, y, top - head_h), App.Vector(0, 0, 1))
        clamp = clamp.cut(sink).cut(z_cylinder(clamp_head_d / 2.0, top - 0.01, top + 1.0, x, y))
    return clamp.removeSplitter()


# Nabe: oben Rohr durch das Lager, darunter breiter (klemmt den Innenring), unten der Zahnkranz
def make_hub():
    bearing_bottom = bearing_top - bearing_h
    hub = make_gear(gear_teeth, gear_module, gear_z0, gear_z1)
    hub = hub.fuse(z_cylinder(hub_lower_d / 2.0, gear_z1 - 0.1, bearing_bottom))
    hub = hub.fuse(z_cylinder(hub_od / 2.0, bearing_bottom - 0.5, disc_z))
    hub = hub.cut(z_cylinder(hub_id / 2.0, gear_z0 - 1.0, disc_z + 1.0))

    # Schrauben zum Drehteller, Kopf von unten im Zahnkranz versenkt
    for a in hub_screw_angles:
        x, y = polar(hub_screw_r, a)
        hub = hub.cut(z_cylinder(hub_screw_d / 2.0, gear_z0 - 1.0, disc_z + 1.0, x, y))
        hub = hub.cut(z_cylinder(hub_screw_head_d / 2.0, gear_z0 - 1.0, gear_z0 + hub_screw_head_h, x, y))
    return hub.removeSplitter()


# Form einer Gabelwange: unten eckig, oben rund um die Schulterachse
def make_cheek(y0, y1):
    z0 = disc_z + disc_t - 0.5
    cheek = box(-cheek_r, cheek_r, y0, y1, z0, shoulder_z)
    return cheek.fuse(y_cylinder(cheek_r, y0, y1, 0.0, shoulder_z))


# Lagerwange auf der Seite ohne Servo (-y): Loch und Senkung für die Achskappe, 3 Kernlöcher,
# innen der Kabelkanal vom Teller bis zur Achse
def make_pin_cheek():
    y1 = pin_cheek_in
    y0 = y1 - pin_cheek_t
    cheek = make_cheek(y0, y1).cut(y_cylinder(axle_hole_d / 2.0, y0 - 1.0, y1 + 1.0, 0.0, shoulder_z))
    cheek = cheek.cut(y_cylinder(axle_flange_d / 2.0 + 0.2, y0 - 1.0, y0 + axle_flange_t, 0.0, shoulder_z))
    for a in axle_screw_angles:
        x, dz = polar(axle_screw_r, a)
        cheek = cheek.cut(y_cylinder(axle_pilot_d / 2.0, y0 + axle_flange_t - 0.1,
                                     y0 + axle_flange_t + axle_pilot_depth, x, shoulder_z + dz))
    return cheek


# Kabelkanal: im Teller von der Tellermitte bis unter die Lagerwange, dann in ihr nach oben zur Achse
def cable_duct():
    return box(-cc_r, cc_r, cc_y0, -disc_hole_d / 2.0 + 1.0, duct_z0, duct_z1).fuse(
        box(-cc_r, cc_r, cc_y0, cc_y1, duct_z0, shoulder_z))


# Achskappe: Flansch bündig in der Lagerwange, hohle Achse durch die Wange ins Kugellager des
# Unterarms. Die Kabel kommen aus dem Kanal der Lagerwange durch das Fenster unten in die Achse
# und verlassen sie am inneren Ende in die Kabelkammer des Unterarms. Der Schlitz bis zum Ende
# lässt die Achskappe über die schon verlegten Kabel gleiten.
def make_axle_cap():
    y0 = pin_cheek_in - pin_cheek_t
    y_flange = y0 + axle_flange_t
    y_end = -arm_root_w / 2.0 + arm_bearing_w - 0.3      # endet kurz vor der Kabelkammer hinter dem Lager
    cap = y_cylinder(axle_flange_d / 2.0, y0, y_flange, 0.0, shoulder_z).fuse(
        y_cylinder(axle_d / 2.0, y_flange - 0.01, y_end, 0.0, shoulder_z))
    cap = cap.cut(y_cylinder(axle_bore / 2.0, cc_y0, y_end + 1.0, 0.0, shoulder_z))
    cap = cap.cut(box(-cc_r, cc_r, cc_y0, cc_y1, shoulder_z - axle_d, shoulder_z))
    cap = cap.cut(box(-axle_slot_w / 2.0, axle_slot_w / 2.0, cc_y0, y_end + 1.0, shoulder_z - axle_d, shoulder_z))
    head_h = (axle_screw_head - axle_screw_d) / 2.0
    for a in axle_screw_angles:
        x, dz = polar(axle_screw_r, a)
        cap = cap.cut(y_cylinder(axle_screw_d / 2.0, y0 - 1.0, y_flange + 1.0, x, shoulder_z + dz))
        cap = cap.cut(Part.makeCone(axle_screw_head / 2.0, axle_screw_d / 2.0, head_h,
                                    App.Vector(x, y0, shoulder_z + dz), App.Vector(0, 1, 0)))
    return cap.removeSplitter()


# Hornwange (+y): innen eine Tasche, in der das Servohorn sitzt, von außen 4x M3 ins Horn.
# Durch das Mittelloch erreicht man die Hornschraube in der Servowelle.
# Die Tasche ist nach oben offen, damit der Unterarm mit aufgestecktem Horn von oben eingesetzt
# werden kann (Servowelle und Horn stehen weiter über als die Luft zwischen den Wangen).
# Die äußeren 4 mm der Wange bleiben geschlossen und tragen die Hornschrauben.
def make_horn_cheek():
    y0 = arm_root_w / 2.0 + horn_side_gap
    y1 = y0 + cheek_t
    cheek = make_cheek(y0, y1)
    pocket_depth = s_spline - horn_side_gap - arm_side_wall
    pocket_r = s_horn_d / 2.0 + 0.5
    cheek = cheek.cut(y_cylinder(pocket_r, y0 - 1.0, y0 + pocket_depth, 0.0, shoulder_z))
    cheek = cheek.cut(box(-pocket_r, pocket_r, y0 - 1.0, y0 + pocket_depth,
                          shoulder_z, shoulder_z + cheek_r + 1.0))
    cheek = cheek.cut(y_cylinder(s_horn_center_d / 2.0, y0, y1 + 1.0, 0.0, shoulder_z))
    head_h = (s_horn_head - s_horn_hole) / 2.0
    for i in range(4):
        x, dz = polar(s_horn_holes_d / 2.0, 45.0 + 90.0 * i)
        cheek = cheek.cut(y_cylinder(s_horn_hole / 2.0, y0, y1 + 1.0, x, shoulder_z + dz))
        sink = Part.makeCone(s_horn_hole / 2.0, s_horn_head / 2.0, head_h,
                             App.Vector(x, y1 - head_h, shoulder_z + dz), App.Vector(0, 1, 0))
        cheek = cheek.cut(sink)
    return cheek


def make_turntable():
    top = disc_z + disc_t
    disc = z_cylinder(disc_d / 2.0, disc_z, top)
    table = disc.fuse([make_pin_cheek(), make_horn_cheek()])

    # Öffnung für Kabel und Schraubendreher, oben die Senkung für die Tellerkappe
    table = table.cut(z_cylinder(disc_hole_d / 2.0, disc_z - 1.0, top + 1.0))
    table = table.cut(z_cylinder(cap_d / 2.0, top - cap_t, top + 1.0))
    for a in cap_screw_angles:
        x, y = polar(cap_screw_r, a)
        table = table.cut(z_cylinder(hub_pilot_d / 2.0, top - cap_t - cap_pilot_depth, top, x, y))
    # Freistich über Lagerdeckel und Außenring
    table = table.cut(ring(disc_pocket_id / 2.0, disc_pocket_od / 2.0, disc_z - 1.0, disc_z + disc_pocket_h))
    # Kernlöcher für die Nabenschrauben
    for a in hub_screw_angles:
        x, y = polar(hub_screw_r, a)
        table = table.cut(z_cylinder(hub_pilot_d / 2.0, disc_z - 1.0, disc_z + hub_pilot_depth, x, y))
    return table.cut(cable_duct()).removeSplitter()


# Tellerkappe: liegt bündig in der Senkung der Tellermitte, 2 Senkkopfschrauben
def make_center_cap():
    top = disc_z + disc_t
    cap = z_cylinder(cap_d / 2.0 - cap_clear, top - cap_t, top)
    head_h = (axle_screw_head - axle_screw_d) / 2.0
    for a in cap_screw_angles:
        x, y = polar(cap_screw_r, a)
        cap = cap.cut(z_cylinder(axle_screw_d / 2.0, top - cap_t - 1.0, top + 1.0, x, y))
        cap = cap.cut(Part.makeCone(axle_screw_d / 2.0, axle_screw_head / 2.0, head_h,
                                    App.Vector(x, y, top - head_h), App.Vector(0, 0, 1)))
    return cap.removeSplitter()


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


# Kabelweg im Drehteller als Platzhalter (Bündel 3 mm dick): aus dem Sockel unter dem Zahnkranz
# durch die offene Nabe nach oben, unter der Tellerkappe in den Kanal im Teller, in der Lagerwange nach
# oben und durch die Achskappe in die Schulterachse. Weiter im Unterarm: make_cable() in lower_arm.py
def make_cable():
    y_in = -12.0
    y_cc = (cc_y0 + cc_y1) / 2.0
    z_duct = (duct_z0 + duct_z1) / 2.0
    return make_tube([(-60.0, y_in, gear_z0 - 3.0), (0.0, y_in, gear_z0 - 3.0), (0.0, y_in, z_duct), (0.0, y_cc, z_duct),
                      (0.0, y_cc, shoulder_z), (0.0, -arm_root_w / 2.0, shoulder_z)], 1.5)


# Platzhalter zur Kontrolle, werden nicht gedruckt.
# Namen mit "Arm_" bewegen sich in assembly.py mit der Schulter.
def make_dummies():
    dummies = {}
    dummies["Lager_6810"] = ring(bearing_id / 2.0, bearing_od / 2.0, bearing_top - bearing_h, bearing_top)

    # Servohorn: sitzt fest in der Tasche der Hornwange
    case_top = arm_root_w / 2.0 - arm_side_wall
    horn_y1 = case_top + s_spline
    dummies["Servohorn_Schulter"] = y_cylinder(s_horn_d / 2.0, horn_y1 - s_horn_t, horn_y1, 0.0, shoulder_z)

    # Schulterservo im Unterarm: Gehäusedeckel liegt innen an der Seitenwand des Unterarms
    dummies["Arm_Schulterservo_DS5160"] = box(-s_shaft_off, s_body_l - s_shaft_off,
                                              case_top - s_body_h, case_top,
                                              shoulder_z - s_body_w / 2.0, shoulder_z + s_body_w / 2.0)
    dummies["Arm_Abtrieb"] = y_cylinder(3.0, case_top, horn_y1, 0.0, shoulder_z)
    dummies["Arm_Lager_6802"] = y_cylinder(arm_bearing_od / 2.0, -arm_root_w / 2.0,
                                           -arm_root_w / 2.0 + arm_bearing_w, 0.0, shoulder_z).cut(
        y_cylinder(axle_d / 2.0, -arm_root_w / 2.0 - 1.0, 0.0, 0.0, shoulder_z))

    # Unterarm vereinfacht (genau in lower_arm.py): runde Schulternabe, die in der Seitenansicht
    # auf die Profilhöhe und in der Draufsicht auf die Profilbreite ausläuft
    hw = arm_root_w / 2.0
    ph = arm_h / 2.0
    a = math.acos((arm_root_r - ph) / 100.0)
    x1, z1 = polar(arm_root_r, math.degrees(a))
    side = [(x1, z1), (100.0 + ph * math.cos(a), ph * math.sin(a)), (180.0, ph), (180.0, -ph),
            (100.0 + ph * math.cos(a), -ph * math.sin(a)), (x1, -z1), (x1, z1)]
    body = Part.Face(Part.makePolygon([App.Vector(x, -hw, shoulder_z + z) for x, z in side])).extrude(
        App.Vector(0, 2.0 * hw, 0)).fuse(y_cylinder(arm_root_r, -hw, hw, 0.0, shoulder_z))
    top = [(-40.0, -hw), (66.0, -hw), (95.0, -arm_w / 2.0), (180.0, -arm_w / 2.0), (180.0, arm_w / 2.0),
           (95.0, arm_w / 2.0), (66.0, hw), (-40.0, hw), (-40.0, -hw)]
    top_prism = Part.Face(Part.makePolygon([App.Vector(x, y, 0.0) for x, y in top])).extrude(
        App.Vector(0, 0, shoulder_z + 50.0))
    seat = y_cylinder(arm_bearing_od / 2.0, -hw - 1.0, -hw + arm_bearing_w, 0.0, shoulder_z)
    dummies["Arm_Unterarm"] = body.common(top_prism).cut(seat)
    return dummies


turntable = make_turntable()
hub = make_hub()
clamp = make_bearing_clamp()
axle_cap = make_axle_cap()
center_cap = make_center_cap()

turntable_obj = Part.show(turntable, "Drehteller")
hub_obj = Part.show(hub, "Nabe")
clamp_obj = Part.show(clamp, "Lagerdeckel")
axle_cap_obj = Part.show(axle_cap, "Achskappe")
center_cap_obj = Part.show(center_cap, "Tellerkappe")

turntable_obj.ViewObject.ShapeColor = (0.2, 0.2, 0.2)
hub_obj.ViewObject.ShapeColor = (0.35, 0.35, 0.35)
clamp_obj.ViewObject.ShapeColor = (0.5, 0.5, 0.5)
axle_cap_obj.ViewObject.ShapeColor = (0.5, 0.5, 0.5)
center_cap_obj.ViewObject.ShapeColor = (0.5, 0.5, 0.5)

if SHOW_DUMMIES:
    for name, shape in make_dummies().items():
        obj = Part.show(shape, name)
        obj.ViewObject.ShapeColor = (0.8, 0.5, 0.1)
        obj.ViewObject.Transparency = 70
    cable_obj = Part.show(make_cable(), "Kabel")
    cable_obj.ViewObject.ShapeColor = (0.85, 0.1, 0.1)

Gui.activeDocument().activeView().viewIsometric()
Gui.SendMsgToActiveView("ViewFit")
