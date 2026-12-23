import math

import FreeCAD as App
import FreeCADGui as Gui
import Part

App.newDocument("Sockel")

# Flacher Sockel zum Mitnehmen: In der Parkstellung klappt der Unterarm nach hinten und liegt flach
# auf dem Sockel, der Oberarm in seinem U. Eingepackt ist alles ein Stück, etwa so lang wie das Brett.
#
# Form: hinten flach (50 mm), dort liegt der eingeklappte Arm. Vorne eine offene Mulde, darin sitzt der
# Drehteller tief auf der Lagerplatte, die Schulter liegt nur 80 mm über dem Tisch. Links und rechts
# der Mulde je ein Flügel (70 mm hoch), im rechten hängt der Drehservo.
#
# Teile:
#   Gehäuse (kopfüber gedruckt): flacher Deckel, Wände um die Mulde, unter dem rechten Flügel offen.
#   2 Flügel (kopfüber gedruckt): Kappen auf dem Gehäuse, im rechten (+y) die Halter für den Drehservo,
#   im linken unter der Decke Mikrofon und Status-LED.
#   Lagerplatte: Boden der Mulde mit dem Sitz für das Lager 6810, flach gedruckt.
#   Bodenplatte: ESP32-Board, Spannungswandler, Ballastfach, 4 Säulen für die Lagerplatte, Frontleiste
#   unter der Mulde.
#   Ritzel: Zahnrad auf dem Servohorn des Drehservos.
#
# Antrieb: Unter dem Drehteller ist kein Platz für den Servo. Er hängt deshalb mit der Welle nach
# unten im rechten Flügel neben dem Drehteller und dreht ihn über das Ritzel und den Zahnkranz unten
# an der Nabe (rotating_base.py). Übersetzung 28:42, der Teller dreht sich 2/3 so weit wie der Servo:
# mit der 270-Grad-Ausführung des DS3218 PRO von -90 bis +90 Grad, das reicht für das ganze Brett
# samt Ablage daneben. Nebenbei wirkt das Spiel des Servos am Teller nur noch zu 2/3.
# Der Servo sitzt neben der Schulter, nicht hinter ihr: so bleibt hinten Platz für den flach
# liegenden Arm.
#
# Strom: Laptop-Ladegerät mit rundem Hohlstecker (19-20 V, ab 45 W). Hinten in der Wand sitzen die
# Einbaubuchse (DC-022, M8-Gewinde, Innenstift passend zum Stecker: 2,1 oder 2,5 mm) und ein Wippschalter
# (KCD1, Ausschnitt 19 x 13 mm). Der Spannungswandler XL4016 auf der Bodenplatte macht daraus 6 V für alle
# Servos. Von ihm geht es auf zwei Verteilerklemmen (+ und -), daran hängen die Servos, ein Elko
# 2200 uF / 16 V gegen Spannungseinbrüche und über eine Schottky-Diode (1N5819) VIN des ESP32.
# Die Diode verhindert, dass beim Programmieren der USB-Anschluss des ESP32 die Servos mitversorgen muss.
# Durchs Handgelenk laufen 6 V und Masse für ESP32-CAM und Greiferservo (der Regler der CAM verträgt das).

# Mikrofon und LED: oben im linken Flügel, dort deckt sie der eingeklappte Arm nicht ab und kein Servo
# sitzt darunter. Das Mikrofon (INMP441, I2S) liegt unter einem Kreis aus 7 kleinen Löchern. Die LED
# (WS2812B, eine RGB-LED auf kleiner Platine) leuchtet durch die Decke, die dort nur 0,6 mm dick ist:
# Mit hellem Filament sieht man von außen nur einen Lichtpunkt, solange sie an ist (mit dunklem Filament
# led_skin = 0 setzen, dann ist es ein Loch für einen klaren Stopfen). Ein feiner eingeprägter Ring außen
# zeigt auch bei ausgeschalteter LED, wo sie sitzt. Beide Platinen sitzen in kleinen
# Rahmen und werden mit Heißkleber gesichert. Die Kabel gehen durch ein Loch im Gehäusedeckel nach unten.

# Kippen: Die Drehachse sitzt nur 54 mm hinter der Vorderkante, der ausgestreckte Arm greift bis 45 cm
# weit. Ohne Ballast reicht das gerade so (MuJoCo-Kipptest: mit 100-g-Figur am Brettende kippt er).
# Deshalb hinten ein Ballastfach für mindestens 400 g Stahl (z. B. Klebe-Auswuchtgewichte oder
# M10-Unterlegscheiben), dazu im Programm weich anfahren und bremsen (mindestens 0,8 s je Fahrt).
#
# Kabel: vom ESP32 über den Boden unter dem Zahnkranz zur Drehachse und durch die offene Nabe nach oben.
#
# Zusammenbau:
#   1. Lager in die Lagerplatte drücken, Lagerdeckel mit 4x M3x10 festschrauben.
#   2. Nabe von unten durchs Lager, Drehteller oben aufsetzen, 3x M3x25 von unten durch den Zahnkranz.
#   3. Lagerplatte auf die Säulen der Bodenplatte setzen, 4x M3x25 von unten durch die Säulen.
#   4. Ballast ins Fach legen und festkleben (mindestens 400 g), ESP32-Board und Spannungswandler auf die Abstandshalter
#      schrauben (Wandler vorher am Ladegerät mit dem Multimeter auf 6,0 V einstellen). Buchse und Schalter
#      in die Rückwand setzen (Schalter rastet ein, Buchse mit der Mutter von innen). Verkabeln wie auf der
#      Skizzen-Seite (Abschnitt Elektronik).
#   5. Flügel auf das Gehäuse kleben (Außenkanten bündig).
#   6. Drehservo kopfüber an die Halter im rechten Flügel schrauben (4x Blechschraube 2,9 oder M3),
#      Servohorn mit Ritzel aufstecken. Servo und Teller in Mittelstellung bringen.
#   7. Gehäuse von oben über den Drehteller stülpen, das Ritzel greift dabei in den Zahnkranz.
#      4 Schrauben (16 mm) von unten durch die Ecken der Bodenplatte in die Gewindeeinsätze.
#      Vorher die Einsätze mit dem Lötkolben von oben in die Ecksäulen des Gehäuses schmelzen (das Gehäuse
#      liegt dabei kopfüber, die Säulen zeigen nach oben).

# Außenmaße des Gehäuses
width = 372                  # Länge zum Brett hin: der eingeklappte Arm liegt ganz auf dem Sockel
depth = 212                  # Breite: Platz für den Drehservo im Flügel neben dem Drehteller
height = 50                  # flacher Teil, darüber liegt der eingeklappte Arm (Unterseite 53 mm)
wing_h = 70.0                # Flügel neben der Mulde, im rechten hängt der Drehservo
wall = 4.0
radius = 18.0                # große Rundung an den senkrechten Kanten, passend zum gerundeten Arm
top_round = 3.0              # Rundung der oberen Kante

# Netzteil-Anschluss hinten in der Wand (x = 0), beides in halber Höhe des Innenraums
switch_cut_y = 19.2          # KCD1-Wippschalter, Ausschnitt quer x hoch
switch_cut_z = 13.0
switch_panel_t = 2.0         # die Rastnasen halten nur in 1-2 mm Wand: innen ausgedünnt
switch_y = 86.0
power_z = (wall + height - wall) / 2.0

# Einbaubuchse DC-022 für den Hohlstecker: Loch für das M8-Gewinde, hinter dem Spannungswandler
jack_hole_d = 8.0
jack_y = 56.0

# ESP32-Schraubklemmen-Board (68 mm in X, 53 mm in Y)
tb_hole_dx = 62.0
tb_hole_dy = 47.0
tb_standoff_h = 5.0
tb_standoff_od = 7.0
tb_standoff_id = 2.6

# USB-C-Aussparung für den ESP32
usb_cut_w = 14.0
usb_cut_h = 8.0

# Boden-Verschraubung in den 4 Ecken (von unten): Schrauben in eingeschmolzene Gewindeeinsätze, weil der
# Sockel für Ballast und Elektronik öfter geöffnet wird. Einsätze außen 6,8 mm, 8 mm lang, Schrauben 16 mm.
# Durchgang und Senkung passen für M4 und M5 (Gewinde noch offen).
boss_d = 12.0                # Säule im Gehäuse: um den Einsatz bleiben 2,6 mm Wand
insert_hole_d = 6.4          # Loch für den Einsatz, etwas kleiner als außen über die Rändel (6,8)
insert_len = 8.0
insert_screw_d = 5.5         # Durchgang in der Bodenplatte und Platz für die Schraubenspitze über dem Einsatz
insert_head_d = 9.5          # Senkung für den Kopf (M5-Zylinderkopf 8,5 mm, M4 7 mm)
insert_head_h = 5.5          # M5-Zylinderkopf ist 5 mm hoch
corner_pad_h = 4.0           # Polster auf der Bodenplatte um die Eckschrauben, so lässt sich der Kopf ganz versenken
screw_len = 16.0
# M3 für die Säulen unter der Lagerplatte
screw_d = 3.4
head_d = 6.2
head_h = 2.5
corner_offset = 14.0         # weiter innen, wegen der großen Eckenrundung

# Drehkranz-Mitte im Deckel (wie im Bild: 45 mm hinter Sockelmitte)
# Jetzt ganz vorne in der Mulde, sie reicht bis zur Vorderkante. Dahinter liegt der eingeklappte Arm.
tc_cx = width - 54.0
tc_cy = depth / 2.0

# Offene Mulde vorne um den Drehteller (Teller 100 mm, Gabelwangen und Schulternabe bleiben darin)
pocket_r = 54.0
deck_h = 28.0                # Oberkante der Lagerplatte über dem Tisch: hier liegt der Ursprung von rotating_base.py
deck_t = 4.0
deck_clear = 0.3             # Luft zwischen Lagerplatte und Muldenwand
post_r = 4.0                 # Säulen der Bodenplatte unter der Lagerplatte
post_dist = 49.5             # Abstand von der Drehachse, außerhalb des Zahnkranzes
post_angles = (45.0, -45.0, 180.0, 270.0)   # nicht beim Ritzel und nicht im Kabelweg
# Lager 6810 (50x65x7 mm) statt 61802: großes Loch in der Mitte, durch das alle Kabel
# vom Sockel nach oben laufen, und es hält das Kippen des langen Arms aus.
# Muss zu rotating_base.py passen.
tc_bearing_seat_d = 65.15
tc_bearing_seat_depth = 6.0  # Lager steht 1 mm über dem Deckel, der Drehteller liegt nur auf dem Innenring
tc_shoulder_d = 58.0         # Auflage für den Außenring, innen frei für Nabe und Kabel
tc_shoulder_h = 2.0
tc_bearing_boss_d = 84.0     # Ring unter dem Deckel, trägt Lagersitz und Schrauben des Lagerdeckels
tc_clamp_screw_r = 36.5      # 4x M3 für den Lagerdeckel
tc_clamp_screw_hole = 2.6
tc_clamp_screw_depth = 7.0

# Zahnräder (Modul 2, Eingriffswinkel 20 Grad): Ritzel auf dem Drehservo, Zahnkranz an der Nabe
gear_module = 2.0
gear_ring_teeth = 42         # muss zu rotating_base.py passen
gear_pinion_teeth = 28
gear_backlash = 0.2          # Flankenspiel
gear_center = gear_module * (gear_ring_teeth + gear_pinion_teeth) / 2.0
gear_z0 = deck_h - 18.5      # Zahnebene: 5,5 mm über dem Boden, darunter laufen die Kabel
gear_z1 = gear_z0 + 8.0
servo_angle = 90.0           # Servowelle genau neben der Drehachse (+y), im rechten Flügel
ts_x = tc_cx - gear_center * math.cos(math.radians(servo_angle))
ts_y = tc_cy + gear_center * math.sin(math.radians(servo_angle))

# DS3218 PRO / MG996R Servo
servo_clearance = 0.5
servo_body_l = 40.7 + servo_clearance
servo_body_w = 20.0 + servo_clearance
servo_mount_h = 28.0
servo_wall = 4.0
servo_hole_dx = 48.0
servo_hole_dy = 10.0
servo_shaft_offset = 10.0
servo_case_h = 40.5          # Gehäusehöhe ohne Abtrieb
servo_face_z = gear_z1 + 5.0 # Gehäuseseite mit der Welle (zeigt nach unten): Horn und Abtrieb dazwischen
servo_flange_z = servo_face_z + servo_case_h - servo_mount_h   # Auflage der Laschen an den Haltern

# Ballastfach hinten auf der Bodenplatte: möglichst weit weg von der Vorderkante, über die der Arm kippen will
ballast_x0 = 26.0            # innen, dahinter Platz für Buchse und Schalter
ballast_x1 = 90.0
ballast_y0 = 96.0
ballast_y1 = 196.0
ballast_h = 16.0             # innen 64 x 100 x 16 mm: bis 800 g Stahl
# ESP32-Board auf der Bodenplatte, USB-Buchse an der linken Seitenwand
tb_cx = 130.0
tb_cy = 50.0
# Spannungswandler XL4016 (19 V -> 6 V) auf 4 Abstandshaltern zwischen Rückwand und ESP32.
# Die Module schwanken je nach Händler: Größe und Lochabstand am eigenen Modul nachmessen.
xl_cx = 60.0
xl_cy = 47.0
xl_l = 60.0                  # in x
xl_w = 51.0                  # in y
xl_h = 24.0                  # mit Kühlkörper
xl_hole_dx = 53.0
xl_hole_dy = 44.0

# Flügel: von kurz hinter der Drehachse bis zur Vorderkante, innen an der Mulde
wing_x0 = tc_cx - 44.0
wing_in = 54.0               # Abstand der Flügel-Innenseite von der Mitte (= Wand der Mulde)
wing_top_t = 1.0             # Dicke der Flügeldecke

# Mikrofon und Status-LED im linken Flügel (Platinen nachmessen)
mic_x = 340.0
mic_y = 26.0
mic_pcb = 14.0               # INMP441-Modul, rund oder quadratisch bis 14 mm
mic_hole_d = 1.2
mic_hole_r = 2.5             # 6 Löcher im Kreis und eins in der Mitte, über der Schallöffnung
led_x = 304.0
led_y = 26.0
led_pcb = 10.0               # WS2812B auf runder oder quadratischer Platine bis 10 mm
led_window_d = 7.0
led_skin = 0.6               # Restdecke über der LED, 0 = durchgehendes Loch
led_ring_d = 10.0            # eingeprägter Ring außen um die LED-Stelle (Mitte der Rille), 0 = kein Ring
led_ring_w = 0.8
led_ring_depth = 0.4
frame_h = 1.5                # Rahmen um die Platinen
frame_t = 1.2
wire_hole_x = 318.0          # Kabelloch im Gehäusedeckel unter dem linken Flügel
wire_hole_y = 26.0

# Rastnase
def make_printable_clip_x(x, y, z, height, depth, width, overhang, direction):
    arm_x = x if direction == 1 else x - width
    arm = Part.makeBox(width, depth, height, App.Vector(arm_x, y, z))

    if direction == 1:
        nose_base_x = x + width
        p1 = App.Vector(0, 0, 0)
        p2 = App.Vector(overhang, 0, overhang)
        p3 = App.Vector(overhang, 0, overhang + 1.5)
        p4 = App.Vector(0, 0, 2 * overhang + 1.5)
    else:
        nose_base_x = x - width
        p1 = App.Vector(0, 0, 0)
        p2 = App.Vector(-overhang, 0, overhang)
        p3 = App.Vector(-overhang, 0, overhang + 1.5)
        p4 = App.Vector(0, 0, 2 * overhang + 1.5)

    wire = Part.makePolygon([p1, p2, p3, p4, p1])
    face = Part.Face(wire)
    nose = face.extrude(App.Vector(0, depth, 0))
    nose.translate(App.Vector(nose_base_x, y, z + height - overhang))
    return arm.fuse(nose)

# Für die Schrauben
def make_standoff(cx, cy, z, h, od, id_):
    outer = Part.makeCylinder(od / 2.0, h, App.Vector(cx, cy, z))
    inner = Part.makeCylinder(id_ / 2.0, h + 1.0, App.Vector(cx, cy, z))
    return outer.cut(inner)

def get_corner_positions():
    return [
        (corner_offset, corner_offset),
        (width - corner_offset, corner_offset),
        (corner_offset, depth - corner_offset),
        (width - corner_offset, depth - corner_offset),
    ]

# Das Gehäuse wird kopfüber gebaut (Deckel unten, so wird es auch gedruckt). hy/hz rechnen einen
# Punkt des aufgebauten Sockels (z = 0 auf dem Tisch) ins Gehäuse um, siehe flip_y weiter unten.
def hy(y):
    return depth - y

def hz(z):
    return height - z

def hcyl(r, x, y, z0, z1):
    return Part.makeCylinder(r, z1 - z0, App.Vector(x, hy(y), hz(z1)))

def hbox(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, hy(y1), hz(z1)))

# Senkrechtes Prisma über einem Umriss aus (x, y), wahlweise im Gehäuse (kopfüber)
def prism(points, z0, z1, housing=False):
    if housing:
        pts = [App.Vector(x, hy(y), hz(z1)) for x, y in points]
    else:
        pts = [App.Vector(x, y, z0) for x, y in points]
    face = Part.Face(Part.makePolygon(pts + [pts[0]]))
    return face.extrude(App.Vector(0, 0, z1 - z0))

# Rechteck mit der Längsachse (ux, uy) um den Punkt (cx, cy): a entlang der Achse, b quer dazu
def oriented_rect(cx, cy, ux, uy, a0, a1, b0, b1):
    vx, vy = -uy, ux
    return [(cx + ux * a + vx * b, cy + uy * a + vy * b) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]

# Umriss eines Stirnrads mit Evolventen-Flanken (Eingriffswinkel 20 Grad) um (cx, cy)
def gear_points(teeth, module, cx=0.0, cy=0.0, backlash=0.2, phase=0.0, steps=6):
    pa = math.radians(20.0)
    rp = module * teeth / 2.0
    rb = rp * math.cos(pa)
    ra = rp + module
    rf = rp - 1.25 * module
    inv = lambda a: math.tan(a) - a
    half = math.pi / (2.0 * teeth) - backlash / (4.0 * rp)    # halbe Zahndicke am Teilkreis (Winkel)

    def psi(r):
        if r <= rb:
            return half + inv(pa)
        return half + inv(pa) - inv(math.acos(rb / r))

    r0 = max(rf, rb)
    radii = [r0 + (ra - r0) * i / steps for i in range(steps + 1)]
    pts = []
    for k in range(teeth):
        c = math.radians(phase) + 2.0 * math.pi * k / teeth
        flank = [(rf, c - psi(rf))] + [(r, c - psi(r)) for r in radii]
        flank += [(r, c + psi(r)) for r in reversed(radii)] + [(rf, c + psi(rf))]
        flank.append((rf, c + math.pi / teeth))              # Mitte der Zahnlücke
        pts += [(cx + r * math.cos(a), cy + r * math.sin(a)) for r, a in flank]
    return pts

# Zahnstellung des Ritzels (Grad), so dass es in Mittelstellung in den Zahnkranz greift
# (dort zeigt ein Zahn genau zum Brett)
def pinion_phase():
    theta = math.degrees(math.atan2(ts_y - tc_cy, ts_x - tc_cx))
    tr = 360.0 / gear_ring_teeth
    gap = (round(theta / tr - 0.5) + 0.5) * tr
    return theta + 180.0 - (gap - theta) * gear_ring_teeth / gear_pinion_teeth

def pocket_shape(r, z0, z1, x1, housing=True):
    if housing:
        return hcyl(r, tc_cx, tc_cy, z0, z1).fuse(hbox(tc_cx, x1, tc_cy - r, tc_cy + r, z0, z1))
    disc = Part.makeCylinder(r, z1 - z0, App.Vector(tc_cx, tc_cy, z0))
    return disc.fuse(Part.makeBox(x1 - tc_cx, 2 * r, z1 - z0, App.Vector(tc_cx, tc_cy - r, z0)))

def post_positions():
    return [(tc_cx + post_dist * math.cos(math.radians(a)), tc_cy + post_dist * math.sin(math.radians(a)))
            for a in post_angles]

# Drehservo kopfüber: Längsachse quer zur Richtung Drehachse -> Servowelle, die Welle sitzt am
# vorderen Ende, das Gehäuse reicht nach hinten zur Sockelmitte
def servo_frame():
    a = math.radians(servo_angle)
    ux, uy = math.sin(a), math.cos(a)
    body_c = (servo_body_l / 2.0 - servo_shaft_offset)
    return ts_x - ux * body_c, ts_y - uy * body_c, ux, uy

# Halter für den Drehservo: hängen im rechten Flügel vom Deckel bis auf die Laschen
def make_servo_mount():
    cx, cy, ux, uy = servo_frame()
    half_l, half_w = servo_body_l / 2.0, servo_body_w / 2.0 + 1.0   # schmal: daneben steht die Wand der Mulde
    z0, z1 = servo_flange_z, wing_h - wall + 0.1
    mount = None
    for a0, a1 in ((-half_l - 8.0, -half_l), (half_l, half_l + 8.0)):
        post = prism(oriented_rect(cx, cy, ux, uy, a0, a1, -half_w, half_w), z0, z1)
        mount = post if mount is None else mount.fuse(post)
    for da in (-servo_hole_dx / 2.0, servo_hole_dx / 2.0):
        for db in (-servo_hole_dy / 2.0, servo_hole_dy / 2.0):
            x, y = cx + ux * da - uy * db, cy + uy * da + ux * db
            mount = mount.cut(Part.makeCylinder(1.3, 10.0, App.Vector(x, y, z0 - 1.0)))
    return mount


# Flügel links und rechts der Mulde: Kappen auf dem flachen Gehäuse, unten offen.
# Gedruckt kopfüber (Deckel aufs Bett), aufgeklebt. Im rechten (+y) hängt der Drehservo.
def make_wing_caps():
    caps = []
    for side in (1, -1):
        y0, y1 = (tc_cy + wing_in, depth) if side == 1 else (0.0, tc_cy - wing_in)
        cap = Part.makeBox(width - wing_x0, y1 - y0, wing_h - height, App.Vector(wing_x0, y0, height))
        outer_y = depth if side == 1 else 0.0
        vert = [e for e in cap.Edges if abs(e.Vertexes[0].Z - e.Vertexes[1].Z) > 0.1]
        corner = [e for e in vert if abs(e.Vertexes[0].X - width) < 0.01 and abs(e.Vertexes[0].Y - outer_y) < 0.01]
        cap = cap.makeFillet(radius, corner)
        vert = [e for e in cap.Edges if abs(e.Vertexes[0].Z - e.Vertexes[1].Z) > 0.1]
        rest = [e for e in vert if not (abs(e.Vertexes[0].X - width) < radius + 0.1 and abs(e.Vertexes[0].Y - outer_y) < radius + 0.1)]
        cap = cap.makeFillet(3.0, rest)
        top = [e for e in cap.Edges if abs(e.Vertexes[0].Z - wing_h) < 0.01 and abs(e.Vertexes[1].Z - wing_h) < 0.01]
        cap = cap.makeFillet(1.5, top)
        inner = Part.makeBox(width - wing_x0 - 2 * wall, y1 - y0 - 2 * wall, wing_h - height,
                             App.Vector(wing_x0 + wall, y0 + wall, height - 1.0))
        inner_vert = [e for e in inner.Edges if abs(e.Vertexes[0].Z - e.Vertexes[1].Z) > 0.1]
        inner = inner.makeFillet(radius - wall, inner_vert)
        cap = cap.cut(inner)
        if side == 1:
            cap = cap.fuse(make_servo_mount())
        else:
            cap = add_mic_and_led(cap)
        caps.append(cap.removeSplitter())
    return caps[0].fuse(caps[1])


# Rahmen (offen zur Kabelseite -x) unter der Flügeldecke, darin liegt eine Platine an der Decke an
def pcb_frame(cx, cy, size):
    z1 = wing_h - wing_top_t + 0.1
    z0 = z1 - 0.1 - frame_h
    h = size / 2.0 + 0.2
    frame = box_xyz(cx - h - frame_t, cx + h + frame_t, cy - h - frame_t, cy + h + frame_t, z0, z1)
    frame = frame.cut(box_xyz(cx - h, cx + h, cy - h, cy + h, z0 - 1.0, z1 + 1.0))
    return frame.cut(box_xyz(cx - h - frame_t - 1.0, cx - h + 0.1, cy - h + 2.0, cy + h - 2.0, z0 - 1.0, z1 + 1.0))

def add_mic_and_led(cap):
    cap = cap.fuse(pcb_frame(mic_x, mic_y, mic_pcb)).fuse(pcb_frame(led_x, led_y, led_pcb))
    z = wing_h - wing_top_t - 1.0
    holes = [(0.0, 0.0)] + [(mic_hole_r * math.cos(math.radians(a)), mic_hole_r * math.sin(math.radians(a)))
                            for a in range(0, 360, 60)]
    for dx, dy in holes:
        cap = cap.cut(Part.makeCylinder(mic_hole_d / 2.0, wing_top_t + 2.0, App.Vector(mic_x + dx, mic_y + dy, z)))
    cap = cap.cut(Part.makeCylinder(led_window_d / 2.0, wing_top_t - led_skin + 1.0, App.Vector(led_x, led_y, z)))
    # Ring außen: zeigt, wo die LED sitzt, auch wenn sie aus ist. Die Decke bleibt geschlossen.
    if led_ring_d > 0:
        z_ring = wing_h - led_ring_depth
        ring = Part.makeCylinder(led_ring_d / 2.0 + led_ring_w / 2.0, led_ring_depth + 1.0, App.Vector(led_x, led_y, z_ring))
        ring = ring.cut(Part.makeCylinder(led_ring_d / 2.0 - led_ring_w / 2.0, led_ring_depth + 2.0,
                                          App.Vector(led_x, led_y, z_ring - 0.5)))
        cap = cap.cut(ring)
    return cap


def box_xyz(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))


def make_bottom_plate():
    plate = Part.makeBox(width, depth, wall, App.Vector(0, 0, 0))
    vertical_edges = [e for e in plate.Edges if abs(e.Vertexes[0].Z - e.Vertexes[1].Z) > 0.1]
    plate = plate.makeFillet(radius, vertical_edges)
    bottom_edges = [e for e in plate.Edges if abs(e.Vertexes[0].Z) < 0.01 and abs(e.Vertexes[1].Z) < 0.01]
    plate = plate.makeFillet(1.5, bottom_edges)

    # 4 Eck-Bohrungen mit Polster obendrauf: Kopf von unten ganz versenkt
    for cx, cy in get_corner_positions():
        plate = plate.fuse(Part.makeCylinder(boss_d / 2.0, corner_pad_h + 0.1, App.Vector(cx, cy, wall - 0.1)))
    for cx, cy in get_corner_positions():
        through_hole = Part.makeCylinder(insert_screw_d / 2.0, wall + corner_pad_h + 1.0, App.Vector(cx, cy, -0.5))
        counterbore = Part.makeCylinder(insert_head_d / 2.0, insert_head_h + 0.5, App.Vector(cx, cy, -0.5))
        plate = plate.cut(through_hole).cut(counterbore)

    # Ballastfach: niedrige Wände auf der Bodenplatte
    tray = box_xyz(ballast_x0 - 2.0, ballast_x1 + 2.0, ballast_y0 - 2.0, ballast_y1 + 2.0, wall - 0.1, wall + ballast_h)
    tray = tray.cut(box_xyz(ballast_x0, ballast_x1, ballast_y0, ballast_y1, wall - 1.0, wall + ballast_h + 1.0))
    plate = plate.fuse(tray)

    # ESP32-Schraubklemmen-Board
    for dx in (-tb_hole_dx / 2.0, tb_hole_dx / 2.0):
        for dy in (-tb_hole_dy / 2.0, tb_hole_dy / 2.0):
            standoff = make_standoff(tb_cx + dx, tb_cy + dy, wall, tb_standoff_h, tb_standoff_od, tb_standoff_id)
            plate = plate.fuse(standoff)

    # Spannungswandler XL4016
    for dx in (-xl_hole_dx / 2.0, xl_hole_dx / 2.0):
        for dy in (-xl_hole_dy / 2.0, xl_hole_dy / 2.0):
            plate = plate.fuse(make_standoff(xl_cx + dx, xl_cy + dy, wall, tb_standoff_h, tb_standoff_od, tb_standoff_id))

    # Die Servo-Halterung hängt jetzt im rechten Flügel

    # Säulen unter der Lagerplatte, von unten verschraubt (M3x25, Kopf versenkt)
    post_h = deck_h - 2 * deck_t - wall    # bis unter die Verdickungen der Lagerplatte
    for cx, cy in post_positions():
        plate = plate.fuse(Part.makeCylinder(post_r, post_h + 0.1, App.Vector(cx, cy, wall - 0.1)))
    for cx, cy in post_positions():
        plate = plate.cut(Part.makeCylinder(screw_d / 2.0, deck_h, App.Vector(cx, cy, -0.5)))
        plate = plate.cut(Part.makeCylinder(head_d / 2.0, head_h + 0.5, App.Vector(cx, cy, -0.5)))

    # Frontleiste: schließt den Sockel vorne unter der Mulde, die Lagerplatte liegt darauf
    plate = plate.fuse(Part.makeBox(wall, 2 * pocket_r, deck_h - deck_t - wall + 0.1,
                                    App.Vector(width - wall, tc_cy - pocket_r, wall - 0.1)))
    return plate.removeSplitter()


# Lagerplatte: Boden der Mulde, unten der Ring mit dem Lagersitz (wie früher unter dem Deckel)
# und Verdickungen über den Säulen für die Schrauben
def make_deck_plate():
    z0 = deck_h - deck_t
    plate = pocket_shape(pocket_r - deck_clear, z0, deck_h, width, housing=False)
    boss_bottom = deck_h - tc_bearing_seat_depth - tc_shoulder_h
    plate = plate.fuse(Part.makeCylinder(tc_bearing_boss_d / 2.0, z0 - boss_bottom + 0.1,
                                         App.Vector(tc_cx, tc_cy, boss_bottom)))
    for cx, cy in post_positions():
        plate = plate.fuse(Part.makeCylinder(post_r, deck_t + 0.1, App.Vector(cx, cy, z0 - deck_t)))
        plate = plate.cut(Part.makeCylinder(tc_clamp_screw_hole / 2.0, 7.0, App.Vector(cx, cy, z0 - deck_t - 1.0)))
    plate = plate.cut(Part.makeCylinder(tc_bearing_seat_d / 2.0, tc_bearing_seat_depth + 1.0,
                                        App.Vector(tc_cx, tc_cy, deck_h - tc_bearing_seat_depth)))
    # Durchgang unter dem Lager für Nabe und Kabel
    plate = plate.cut(Part.makeCylinder(tc_shoulder_d / 2.0, deck_h, App.Vector(tc_cx, tc_cy, boss_bottom - 1.0)))
    plate = plate.cut(Part.makeCone(tc_shoulder_d / 2.0 + 1.0, tc_shoulder_d / 2.0, 1.0,
                                    App.Vector(tc_cx, tc_cy, boss_bottom)))
    # Kernlöcher für die Schrauben des Lagerdeckels
    for i in range(4):
        a = math.radians(45.0 + 90.0 * i)
        hx = tc_cx + tc_clamp_screw_r * math.cos(a)
        hy_ = tc_cy + tc_clamp_screw_r * math.sin(a)
        plate = plate.cut(Part.makeCylinder(tc_clamp_screw_hole / 2.0, tc_clamp_screw_depth + 1.0,
                                            App.Vector(hx, hy_, deck_h - tc_clamp_screw_depth)))
    return plate.removeSplitter()


# Ritzel: wird mit 4x M3x8 von unten an das runde Alu-Servohorn geschraubt,
# durch das Mittelloch erreicht man die Hornschraube
def make_pinion():
    pinion = prism(gear_points(gear_pinion_teeth, gear_module, ts_x, ts_y, gear_backlash, pinion_phase()),
                   gear_z0, gear_z1)
    pinion = pinion.cut(Part.makeCylinder(3.5, 20.0, App.Vector(ts_x, ts_y, gear_z0 - 1.0)))
    for i in range(4):
        a = math.radians(45.0 + 90.0 * i)
        x, y = ts_x + 7.0 * math.cos(a), ts_y + 7.0 * math.sin(a)
        pinion = pinion.cut(Part.makeCylinder(1.6, 20.0, App.Vector(x, y, gear_z0 - 1.0)))
        pinion = pinion.cut(Part.makeCylinder(3.2, 4.5, App.Vector(x, y, gear_z0 - 1.0)))
    return pinion.removeSplitter()


# Platzhalter zur Kontrolle (werden nicht gedruckt): Drehservo, Servohorn, Netzteilbuchse, Spannungswandler,
# Schalter, ESP32-Board, Mikrofon, LED,
# Ballast (400 g Stahl, 64 x 100 x 8 mm)
def make_dummies():
    cx, cy, ux, uy = servo_frame()
    l, w = servo_body_l - servo_clearance, servo_body_w - servo_clearance
    body = prism(oriented_rect(cx, cy, ux, uy, -l / 2.0, l / 2.0, -w / 2.0, w / 2.0),
                 servo_face_z, servo_face_z + servo_case_h)
    flange = prism(oriented_rect(cx, cy, ux, uy, -27.0, 27.0, -w / 2.0, w / 2.0),
                   servo_flange_z - 2.5, servo_flange_z)
    horn = Part.makeCylinder(12.5, servo_face_z - gear_z1, App.Vector(ts_x, ts_y, gear_z1))
    x_dir = App.Vector(1, 0, 0)
    jack = Part.makeCylinder(jack_hole_d / 2.0 - 0.1, wall + 14.0, App.Vector(-2.0, jack_y, power_z), x_dir)
    jack = jack.fuse(Part.makeCylinder(5.5, 2.0, App.Vector(-2.0, jack_y, power_z), x_dir))
    xl_z = wall + tb_standoff_h
    converter = box_xyz(xl_cx - xl_l / 2.0, xl_cx + xl_l / 2.0, xl_cy - xl_w / 2.0, xl_cy + xl_w / 2.0, xl_z, xl_z + 1.6)
    converter = converter.fuse(box_xyz(xl_cx - xl_l / 2.0 + 4.0, xl_cx + xl_l / 2.0 - 4.0, xl_cy - xl_w / 2.0 + 4.0,
                                       xl_cy + xl_w / 2.0 - 4.0, xl_z + 1.6, xl_z + xl_h))
    switch = Part.makeBox(2.0, 21.0, 15.0, App.Vector(-2.0, switch_y - 10.5, power_z - 7.5))
    switch = switch.fuse(Part.makeBox(22.0, switch_cut_y - 0.2, switch_cut_z - 0.2,
                                      App.Vector(0.0, switch_y - switch_cut_y / 2.0 + 0.1, power_z - switch_cut_z / 2.0 + 0.1)))
    board_z = wall + tb_standoff_h
    board = Part.makeBox(68.0, 53.0, 1.6, App.Vector(tb_cx - 34.0, tb_cy - 26.5, board_z))
    board = board.fuse(Part.makeBox(52.0, 28.0, 14.0, App.Vector(tb_cx - 26.0, tb_cy - 14.0, board_z + 1.6)))
    zt = wing_h - wing_top_t
    mic = box_xyz(mic_x - mic_pcb / 2.0, mic_x + mic_pcb / 2.0, mic_y - mic_pcb / 2.0, mic_y + mic_pcb / 2.0, zt - 1.0, zt)
    mic = mic.fuse(box_xyz(mic_x - 2.0, mic_x + 2.0, mic_y - 1.5, mic_y + 1.5, zt - 2.0, zt - 1.0))
    led = box_xyz(led_x - led_pcb / 2.0, led_x + led_pcb / 2.0, led_y - led_pcb / 2.0, led_y + led_pcb / 2.0, zt - 2.6, zt - 1.0)
    led = led.fuse(box_xyz(led_x - 2.5, led_x + 2.5, led_y - 2.5, led_y + 2.5, zt - 1.0, zt))
    return {"Drehservo_DS3218": body.fuse(flange), "Servohorn_Dreh": horn, "Mikrofon": mic, "LED": led,
            "Netzteilbuchse": jack, "Spannungswandler": converter, "Schalter": switch, "ESP32_Board": board,
            "Ballast": box_xyz(ballast_x0 + 0.5, ballast_x1 - 0.5, ballast_y0 + 0.5, ballast_y1 - 0.5, wall, wall + 8.0)}

# Das Gehäuse wird kopfüber gebaut (Deckel unten, so wird es auch gedruckt) und zum
# Zusammenbau um die x-Achse gedreht. Dabei wird aus y die Position depth - y: Ausschnitte,
# die nach dem Umdrehen vorne (y = 0) beim ESP32 liegen sollen, müssen im
# Gehäuse an der hinteren Wand sitzen. x bleibt gleich, die Drehachse liegt in y in der Mitte.
def flip_y(y0, length):
    return depth - y0 - length

def make_top_housing():
    outer_box = Part.makeBox(width, depth, height - wall, App.Vector(0, 0, 0))
    vertical_edges = [e for e in outer_box.Edges if abs(e.Vertexes[0].Z - e.Vertexes[1].Z) > 0.1]
    outer_box = outer_box.makeFillet(radius, vertical_edges)
    top_edges = [e for e in outer_box.Edges if abs(e.Vertexes[0].Z) < 0.01 and abs(e.Vertexes[1].Z) < 0.01]
    outer_box = outer_box.makeFillet(top_round, top_edges)

    inner_box = Part.makeBox(width - 2 * wall, depth - 2 * wall, height, App.Vector(wall, wall, wall))
    inner_vert = [e for e in inner_box.Edges if abs(e.Vertexes[0].Z - e.Vertexes[1].Z) > 0.1]
    inner_box = inner_box.makeFillet(radius - wall, inner_vert)
    housing = outer_box.cut(inner_box)

    # Ecksäulen bis auf die Polster der Bodenplatte, unten (im Gehäuse: oben) der Gewindeeinsatz,
    # dahinter Platz für die Schraubenspitze
    boss_h = (height - wall) - wall - corner_pad_h
    under_head = wall + corner_pad_h - insert_head_h          # Material unter dem Schraubenkopf
    tip = screw_len - under_head - insert_len + 1.0           # so weit ragt die Schraube über den Einsatz
    for cx, cy in get_corner_positions():
        boss = Part.makeCylinder(boss_d / 2.0, boss_h + 0.1, App.Vector(cx, cy, wall - 0.1))
        end = wall + boss_h
        boss = boss.cut(Part.makeCylinder(insert_hole_d / 2.0, insert_len + 0.5, App.Vector(cx, cy, end - insert_len - 0.5)))
        boss = boss.cut(Part.makeCylinder(insert_screw_d / 2.0, tip + 0.6, App.Vector(cx, cy, end - insert_len - tip)))
        housing = housing.fuse(boss)

    # Mulde vorne: Wand ringsum von der Lagerplatte bis zum Deckel, innen offen bis zur Vorderkante.
    # Der Lagersitz für das 6810-Lager (50x65x7 mm) ist jetzt in der Lagerplatte.
    z_low = deck_h - deck_t
    pocket_wall = pocket_shape(pocket_r + wall, z_low, height + 1.0, width + 1.0).common(outer_box)
    housing = housing.fuse(pocket_wall)
    housing = housing.cut(pocket_shape(pocket_r, z_low - 0.01, height + 2.0, width + 2.0))
    # Vorne unter der Mulde offen bis zum Boden, dort sitzt die Frontleiste der Bodenplatte
    housing = housing.cut(hbox(width - wall - 1.0, width + 1.0, tc_cy - pocket_r, tc_cy + pocket_r, -1.0, z_low + 0.01))

    # Öffnung im Deckel unter dem rechten Flügel: dort hängt der Drehservo von oben herein
    housing = housing.cut(hbox(wing_x0 + wall, tc_cx + 22.0, tc_cy + wing_in + wall, depth - wall,
                               height - wall - 1.0, height + 1.0))

    # USB-C-Aussparung vorne beim ESP32-Board
    usb_cut = Part.makeBox(
        usb_cut_w,
        wall + 2.0,
        usb_cut_h,
        App.Vector(tb_cx - usb_cut_w / 2.0, flip_y(-1.0, wall + 2.0), (height - wall) - tb_standoff_h - 6.0 - usb_cut_h)
    )
    housing = housing.cut(usb_cut)

    # Kabelloch für Mikrofon und LED nach oben in den linken Flügel
    housing = housing.cut(hbox(wire_hole_x - 6.0, wire_hole_x + 6.0, wire_hole_y - 4.0, wire_hole_y + 4.0,
                               height - wall - 1.0, height + 1.0))

    # Netzteilbuchse und Wippschalter hinten in der Wand (x = 0)
    housing = housing.cut(Part.makeCylinder(jack_hole_d / 2.0, wall + 2.0,
                                            App.Vector(-1.0, hy(jack_y), hz(power_z)), App.Vector(1, 0, 0)))
    housing = housing.cut(hbox(-1.0, wall + 1.0, switch_y - switch_cut_y / 2.0, switch_y + switch_cut_y / 2.0,
                               power_z - switch_cut_z / 2.0, power_z + switch_cut_z / 2.0))
    housing = housing.cut(hbox(switch_panel_t, wall + 1.0, switch_y - switch_cut_y / 2.0 - 3.0,
                               switch_y + switch_cut_y / 2.0 + 3.0, power_z - switch_cut_z / 2.0 - 3.0,
                               power_z + switch_cut_z / 2.0 + 3.0))

    return housing.removeSplitter()

# True: Gehäuse umgedreht auf der Bodenplatte zeigen, zum Prüfen, ob die Ausschnitte passen
SHOW_ASSEMBLY = False

housing = make_top_housing()
bottom_plate = make_bottom_plate()
deck_plate = make_deck_plate()
pinion = make_pinion()
wings = make_wing_caps()

housing_obj = Part.show(housing, "TopHousing")
bottom_obj = Part.show(bottom_plate, "BottomPlate")
deck_obj = Part.show(deck_plate, "Lagerplatte")
pinion_obj = Part.show(pinion, "Ritzel")
wings_obj = Part.show(wings, "Fluegel")
wings_obj.ViewObject.ShapeColor = (0.2, 0.2, 0.2)

housing_obj.ViewObject.ShapeColor = (0.2, 0.2, 0.2)
bottom_obj.ViewObject.ShapeColor = (0.2, 0.2, 0.2)
deck_obj.ViewObject.ShapeColor = (0.35, 0.35, 0.35)
pinion_obj.ViewObject.ShapeColor = (0.5, 0.5, 0.5)
if SHOW_ASSEMBLY:
    housing_obj.Placement = App.Placement(App.Vector(0, depth, height), App.Rotation(App.Vector(1, 0, 0), 180))
    housing_obj.ViewObject.Transparency = 60
    for name, shape in make_dummies().items():
        obj = Part.show(shape, name)
        obj.ViewObject.ShapeColor = (0.8, 0.5, 0.1)
        obj.ViewObject.Transparency = 70
else:
    # Bodenplatte, Lagerplatte und Ritzel neben das Gehäuse legen
    for obj in (bottom_obj, deck_obj, pinion_obj):
        obj.Placement.Base = App.Vector(width + 20, 0, 0)
    # Flügel wie beim Druck: kopfüber, die Decke liegt auf dem Tisch, neben der Bodenplatte
    wings_obj.Placement = App.Placement(App.Vector(width + 20, 2 * depth + 30, wing_h),
                                        App.Rotation(App.Vector(1, 0, 0), 180))

Gui.activeDocument().activeView().viewIsometric()
Gui.SendMsgToActiveView("ViewFit")
