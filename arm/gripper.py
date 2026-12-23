import math

import FreeCAD as App
import FreeCADGui as Gui
import Part

App.newDocument("Greifer")

# Greiferkopf am Ende des Oberarms (upper_arm.py): kleiner Kasten mit zwei Greifbacken nach unten,
# darin eine ESP32-CAM, deren Kamera vorn unten schräg nach vorn aufs Brett schaut.
# Gebaut wird nur aus gedruckten Teilen, Schrauben, Kugellagern und Servos. Von außen sieht man
# keinen Servo, kein Kabel und keine Mechanik.
# Eingeklappt (lower_arm.py) dreht sich der Kopf auf 180 Grad: Sein oberer Teil um das
# Handgelenk liegt dann im U des Unterarms, der Rest schaut unten heraus. Dafür ist er nur
# 45,7 mm breit und reicht nur 12,5 mm über die Handgelenkachse.
#
# Koordinaten: Ursprung auf der Handgelenkachse, +x nach vorn (Kopf waagerecht), +y zur
# Hornwange, z nach oben. Im Oberarm (upper_arm.py) liegt dieser Punkt bei x = ua_len, y = 0, z = 0.
#
# Handgelenk: Der Kopf ist selbst die Gabel um den Handgelenk-Servokasten des Oberarms, genauso
#   wie die Gabel des Unterarms am Ellbogen: Lagerwange (-y) mit der hohlen Handgelenkachse im
#   Kugellager MR128 des Oberarms und einem Kabelkanal innen, Hornwange (+y) mit der Tasche für
#   die runde Servoscheibe des MG90S. Zwischen den Wangen ist der Kopf oben, vorn und hinten
#   offen (Schlitz), darin dreht sich der Servokasten.
#   Beweglich von -15 bis +185 Grad (0 = Kopf in Verlängerung des Oberarms). Darunter stößt der
#   Servokasten hinten unten an den Kopf. Beim Greifen hält der Handgelenkservo den Kopf
#   waagerecht (Handgelenk = -(Schulter + Ellbogen)), eingeklappt steht er auf 180 Grad, in der
#   Scanstellung neigt er den Kopf, damit die Kamera aufs Brett schaut. Gebraucht werden 18 bis
#   180 Grad, das schafft der MG90S (Servoscheibe so aufstecken, dass dieser Bereich passt).
#
# Greifer: Ein 3,7-g-Mini-Servo liegt quer im Kopf, seine Welle zeigt nach +y. Auf seinem Horn
#   sitzt Backe A, Backe B dreht sich daneben auf einer M3-Schraube. Beide Backen haben oben am
#   Drehpunkt einen Zahnkranz, die Zahnkränze greifen ineinander: Dreht der Servo Backe A, dreht
#   sich Backe B gleich weit in die Gegenrichtung, die Backen öffnen und schließen wie eine
#   Zange. Öffnung an der Spitze 2 bis 40 mm, dafür dreht der Servo nur etwa 28 Grad. Bei 24 mm
#   stehen die Greifflächen senkrecht, eine flache V-Nut in jeder Fläche zentriert runde Figuren.
#   Die Backen ragen 30 mm unter dem Kopf heraus. Gegriffen wird etwa 6 mm über der Spitze, also
#   etwa 22 mm unter der Oberkante der Figur (beim König unter der Krone), sonst stößt der Kopf
#   oben an. Greifmitte für die Steuerung: grasp_x, grasp_y, grasp_z (unten bei den Maßen).
#   Die Greifmitte liegt 3,35 mm neben der Armmitte (+y): die Drehung des Sockels gleicht das aus.
#
# Kamera: Die ESP32-CAM (40,5 x 27 x 4,5 mm) liegt flach oben im Kopf, Bauteile nach oben.
#   Das Kameramodul OV2640 sitzt an einem 75-mm-Flexkabel vorn unten im Greifereinsatz, 15 Grad
#   nach vorn geneigt, und schaut durch ein Fenster im Boden. Die Backen liegen dahinter. Mit
#   geschlossenem Greifer sieht das normale Objektiv sie nicht, mit Weitwinkelobjektiv erscheinen
#   sie am Bildrand (in der Software ausblenden). Das Flexkabel läuft vorn um die Platine herum
#   zum Stecker. Die ESP32-CAM sendet das Bild per WLAN, durchs Handgelenk laufen nur 5 V und Masse.
#   Den Greiferservo steuert die ESP32-CAM selbst (z.B. GPIO 14, die SD-Karte wird nicht
#   gebraucht). Wer das nicht will, legt eine dritte Leitung zum ESP32 im Sockel.
#
# Kabelweg: aus dem Oberarm durch die hohle Handgelenkachse, durch ihren Schlitz in den Kanal der
#   Lagerwange und darin nach unten in den Kopf zu 5 V und GND der ESP32-CAM (siehe upper_arm.py).
#   Servokabel und Flexkabel bleiben im Kopf.
#
# Teile:
#   gedruckt: Greiferkopf, Greifereinsatz (Boden mit Servohalter, Zwischenwand, Deckwand und
#             Kamerahalter), Backe_A, Backe_B, Handgelenkachse
#   Elektronik: ESP32-CAM (ohne Stiftleisten bestellen oder sie ablöten), Kameramodul OV2640 mit
#               75-mm-Flexkabel (das kurze Original reicht nicht bis nach vorn), am besten mit
#               Weitwinkelobjektiv (120 Grad)
#   Servos: 3,7-g-Mini-Servo mit einarmigem Horn (auf 6 mm kürzen), Handgelenk MG90S: siehe
#           upper_arm.py, dessen runde Servoscheibe wird hier angeschraubt
#   Schrauben:
#     Greifereinsatz 3x M3x8 Senkkopf (von unten), Drehpunkt Backe B 1x M3x12 Zylinderkopf,
#     Handgelenkachse 3x M2x6 Senkkopf, Servoscheibe 4x M2x4 Senkkopf (nicht länger, sonst
#     schleift die Spitze am Servo) und die Hornschraube des MG90S,
#     Mini-Servo: 2 Laschenschrauben (liegen bei), 2 kleine Schrauben vom Horn in Backe A und die
#     Hornschraube durch das Loch in der Mitte von Backe A
#
# Zusammenbau:
#   1. Kameramodul von oben in seine schräge Tasche im Einsatz drücken, Linse nach unten, Flexkabel
#      nach vorn: Dann liegt die lange Bildseite quer zum Arm, so passt das Brett ins Bild.
#   2. Horn des Mini-Servos auf 6 mm kürzen und mit 2 kleinen Schrauben von hinten in die Nut von
#      Backe A schrauben. Servo auf Mitte stellen, Horn mit Backe A senkrecht nach unten
#      aufstecken, Hornschraube durch das Mittelloch der Backe.
#   3. Backe B von oben in den Spalt zwischen Zwischenwand und Deckwand stellen, Arm durch den
#      Bodenschlitz. Servo mit Backe A von oben einsetzen: Gehäuse in den Servohalter, Laschen
#      vorn auf den Halter, Backe A neben Backe B. Beide Backen dabei ganz schließen, nur so
#      passen sie durch den Schlitz. 2 Laschenschrauben.
#   4. Backe B so drehen, dass die Zähne ineinandergreifen und beide Backen gleich weit offen
#      sind. M3x12 von vorn durch die Deckwand und Backe B in die Zwischenwand drehen.
#   5. Flexkabel des Kameramoduls an die ESP32-CAM stecken, Servokabel anlöten.
#   6. Handgelenk: Servoscheibe auf den MG90S stecken (noch ohne Hornschraube), Kopf von hinten
#      über den Handgelenk-Servokasten schieben (die Scheibe gleitet in ihre Tasche). Die beiden
#      Leitungen aus dem Lager mit einer Pinzette durch das Achsloch der Lagerwange ziehen und
#      unten in den Kanal schieben, bis sie unten im Kopf herauskommen. Handgelenkachse mit dem
#      Schlitz nach unten über die Leitungen ins Lager stecken, 3 Schrauben. Scheibe mit
#      4 Schrauben von außen festschrauben, Hornschraube durch das Loch in der Mitte anziehen.
#   7. Die beiden Leitungen an 5 V und GND der ESP32-CAM löten. ESP32-CAM mit den Bauteilen nach
#      oben auf die vier Stützen des Einsatzes legen, Einsatz von unten in den Kopf schieben
#      (die Platine liegt dann zwischen den Stützen oben und unten), 3 Schrauben von unten.
#
# Drucken:
#   Greiferkopf mit der offenen Unterseite aufs Bett (die Decke über dem Innenraum ist eine
#   Brücke von 35 mm), Greifereinsatz auf dem Boden, Backen flach auf der Rückseite (die Zähne
#   liegen dann in der Druckebene), Handgelenkachse auf dem Flansch. Die Zähne sind fein
#   (Modul 0,8): langsam drucken, mit einer 0,25-mm-Düse werden sie sauberer.

# Servos, Kamera, Horn und Oberarm als durchsichtige Platzhalter, Kabelweg rot
SHOW_DUMMIES = True
# Abstand der Backenspitzen in mm (2 bis 40)
GRIP_GAP = 24.0
# Stellung des Oberarm-Platzhalters in Grad (Handgelenk, siehe oben)
WRIST_ANGLE = 60.0

# Schnittstelle zum Oberarm, muss zu upper_arm.py passen (Ursprung auf der Handgelenkachse)
wb_w = 31.7                   # Handgelenk-Servokasten
wb_h = 24.0
wb_r = 14.5                   # vorn rund um die Handgelenkachse
wb_front = 30.0               # so weit reicht der Servokasten in den Träger (nur für den Platzhalter)
# Ende des Oberarm-Trägers, nur für den Platzhalter: (x, halbe Breite, Oberkante, Unterkante)
ua_end = ((-90.0, 16.18, 16.0, -12.4), (-85.0, 15.85, 15.6, -12.4), (-30.0, 15.85, 12.0, -12.0))
wl_od = 12.0                  # Kugellager MR128ZZ (8x12x3,5) im Oberarm
wl_id = 8.0
wl_w = 3.5
horn_d = 20.0                 # runde Servoscheibe des MG90S
horn_t = 2.0
horn_y1 = 21.85               # Außenseite der Scheibe (Gehäusedeckel 14,85 + Aufsatz + Scheibe)
horn_holes_d = 14.0           # Lochkreis für die Schrauben in die Scheibe (an der Scheibe nachmessen)
horn_center_d = 5.5           # Durchgang für die Hornschraube

# Gabel am Handgelenk
fork_gap = 0.75               # Luft zwischen Servokasten und Wangen
cheek_t_pin = 6.0             # Lagerwange, innen der Kabelkanal
horn_wall = 1.2               # Wand außen über der Servoscheibe

# Handgelenkachse: gedruckt, hohl für die Kabel, Flansch bündig in der Lagerwange
ax_d = wl_id
ax_bore = 5.0
ax_flange_d = 17.0
ax_flange_t = 1.6
ax_screw_r = 6.0
ax_screw_angles = (30.0, 150.0, 225.0)   # ungleich verteilt: passt nur in einer Lage
ax_pilot_depth = 3.5

# Kabelkanal in der Lagerwange, von der Achse nach unten in den Kopf
cc_skin = 1.2                 # Wand zum Schlitz
cc_depth = 2.4
cc_r = 2.0                    # halbe Kanalbreite

# Kopf
head_x0 = -12.5               # Rückseite
head_x1 = 25.0                # Vorderseite
head_top = 12.5               # Oberkante der Wangen, hinten rund um die Handgelenkachse: eingeklappt
                              # 2 mm unter der Decke des Klappkanals
front_round = 6.0
slot_floor = -16.5            # Boden des Schlitzes: Servokasten (Radius 14,5) + 2 mm Luft
wall = 1.5                    # Decke und Vorderwand
back_wall = 1.2
inner_y = 20.5                # Innenraum +-20,5: Platz für die 40,5 mm lange ESP32-CAM
boss_r = 3.0                  # Buchsen für die Schrauben des Einsatzes an den Seitenwänden
boss_top = -25.3
boss_pilot_depth = 8.0
insert_screws = ((-4.0, 17.5), (4.0, 17.5), (20.0, -17.5))
insert_clear = 0.2
floor_t = 2.0

# ESP32-CAM, am eigenen Modul nachmessen
cam_board_l = 40.5            # quer im Kopf (y)
cam_board_w = 27.0
cam_board_x0 = -10.8
cam_pcb_t = 1.0
cam_top_h = 3.5               # Bauteile oben (ESP32-Modul), mit der Platine die 4,5 mm des Händlers
cam_bottom_h = 2.0            # SD-Kartenhalter unten
post = 3.0                    # Stützen an den Ecken der Platine, oben am Kopf und unten am Einsatz
posts_xy = ((-9.3, -18.75), (14.7, -18.75), (-9.3, 18.75), (14.7, 18.75))

# Kameramodul OV2640 am langen Flexkabel, am eigenen Modul nachmessen
cam_mod = 8.0                 # Platine des Moduls (quadratisch)
cam_mod_t = 1.0
cam_holder = 6.5              # Objektivhalter
cam_holder_h = 3.5
cam_lens_d = 6.0
cam_lens_h = 2.0
cam_x = 19.0                  # Mitte der Linse unten
cam_y = 12.5
cam_tilt = 15.0               # Blick so viel nach vorn geneigt (0 = senkrecht nach unten)

# Greifer: Zahnkränze an den Backen
module = 0.8
teeth = 14                    # Teilkreis 11,2 mm, Drehpunkte 11,2 mm auseinander
pressure_angle = 20.0
backlash = 0.08               # Zähne so viel dünner (Spiel)
jaw_a_x = 8.0                 # Drehpunkt Backe A = Servowelle
jaw_t = 5.5
root_half = 3.25              # Backe am Drehpunkt: so weit nach außen
root_in = 2.25                # und so weit nach innen (sonst kreuzen sich die Arme ganz geschlossen)
face_w = 4.5                  # Backe oben an der Greiffläche
tip_w = 3.0                   # Backe an der Spitze
face_top = -52.0              # Greiffläche von hier bis zur Spitze
design_gap = 24.0             # bei dieser Öffnung stehen die Greifflächen senkrecht
tip_limit = -72.0             # tiefster Punkt der Spitzen
groove_depth = 0.8            # V-Nut in der Greiffläche
groove_w = 3.0
grip_min = 2.0
grip_max = 40.0

# Greiferservo 3,7 g, am eigenen Servo nachmessen
g_body_l = 20.0
g_body_w = 8.5
g_body_h = 17.0               # Gehäuse ohne Aufsatz
g_shaft_off = 4.5             # Mitte Abtriebswelle bis zum nahen Gehäuseende
g_tower_d = 6.5               # runder Aufsatz über der Welle
g_tower_h = 2.0
g_spline_h = 2.5
g_tab_l = 27.0
g_tab_t = 1.2
g_tab_y = 4.5                 # Gehäusedeckel bis Unterseite der Laschen
g_hole_dist = 23.5            # Abstand der Laschenlöcher
g_pilot_d = 1.6
gh_hub_d = 5.0                # einarmiges Horn, auf 6 mm gekürzt
gh_h = 3.0
gh_arm_t = 1.2
gh_arm_w = 4.0
gh_len = 6.0
plate_t = 2.5                 # Servohalter

screw_d = 3.4                 # M3 Durchgang
head_d = 6.6                  # Senkkopf M3
pilot_d = 2.6                 # Kernloch M3
m2_d = 2.4                    # M2 Durchgang
m2_head_d = 4.0               # Senkkopf M2
m2_pilot_d = 1.6              # Kernloch M2

# Abgeleitete Maße
wb_half = wb_w / 2.0
pin_in = -(wb_half + fork_gap)
pin_out = pin_in - cheek_t_pin
horn_in = wb_half + fork_gap
horn_out = horn_y1 + horn_wall
cc_y1 = pin_in - cc_skin
cc_y0 = cc_y1 - cc_depth
ax_cb_y = pin_out + ax_flange_t             # Boden der Flanschsenkung
ax_end_y = -wb_half + wl_w - 0.2            # Achse endet kurz vor dem Rand hinter dem Lager
ceil_z = slot_floor - wall                  # Decke des Innenraums
in_x0 = head_x0 + back_wall
in_x1 = head_x1 - wall
pcb_top = ceil_z - cam_top_h - 0.3
pcb_bot = pcb_top - cam_pcb_t
board_bot = pcb_bot - cam_bottom_h
pitch_r = module * teeth / 2.0
gear_ra = pitch_r + module
jaw_b_x = jaw_a_x - 2.0 * pitch_r
jaw_mid = (jaw_a_x + jaw_b_x) / 2.0
pivot_z = board_bot - 0.5 - gear_ra         # Drehpunkte der Backen, Zahnkränze knapp unter der Platine
floor_top = pivot_z - gear_ra - 0.5
z_bot = floor_top - floor_t                 # Unterseite des Kopfes
neck_z = z_bot - 1.5
g_bottom_y = -inner_y + 0.3
g_case_top_y = g_bottom_y + g_body_h
g_tower_top = g_case_top_y + g_tower_h
gh_y0 = g_tower_top + 0.1                   # Horn: Nabe ab hier, Arm oben auf der Nabe
gh_arm_y0 = gh_y0 + gh_h - gh_arm_t
jaw_y0 = gh_arm_y0 - 0.1                    # Rückseite der Backen
jaw_y1 = jaw_y0 + jaw_t
g_center_x = jaw_a_x - g_body_l / 2.0 + g_shaft_off
plate_y1 = g_case_top_y - g_tab_y           # Servohalter: Laschen liegen vorn auf
plate_y0 = plate_y1 - plate_t
face_x = jaw_mid + design_gap / 2.0         # Greiffläche Backe A bei senkrechter Stellung
tip_dx = face_x + tip_w - jaw_a_x
tip_z = pivot_z - math.sqrt((pivot_z - tip_limit) ** 2 - tip_dx ** 2)
grasp_x = jaw_mid                           # Greifmitte (für die Steuerung)
grasp_y = (jaw_y0 + jaw_y1) / 2.0
grasp_z = tip_z + 6.0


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


# Senkkopfbohrung in y-Richtung: Kopf an der Fläche y_head, Schraube zeigt in Richtung direction
def y_countersink(x, z, y_head, length, direction, d=screw_d, hd=head_d):
    head_h = (hd - d) / 2.0
    y0, y1 = sorted((y_head, y_head + direction * length))
    hole = y_cylinder(d / 2.0, y0, y1, x, z)
    if direction > 0:
        cone = Part.makeCone(hd / 2.0, d / 2.0, head_h, App.Vector(x, y_head, z), App.Vector(0, 1, 0))
    else:
        cone = Part.makeCone(d / 2.0, hd / 2.0, head_h, App.Vector(x, y_head - head_h, z), App.Vector(0, 1, 0))
    return hole.fuse(cone)


# Senkkopfbohrung M3 von unten, Kopf 0,2 mm unter der Fläche z_head
def z_countersink(x, y, z_head, z_top):
    head_h = (head_d - screw_d) / 2.0
    z0 = z_head + 0.2
    return z_cylinder(screw_d / 2.0, z_head - 10.0, z_top, x, y).fuse([
        z_cylinder(head_d / 2.0, z_head - 10.0, z0, x, y),
        Part.makeCone(head_d / 2.0, screw_d / 2.0, head_h, App.Vector(x, y, z0), App.Vector(0, 0, 1))])


# Seitenansicht des Kopfes: Block, hinten oben rund um die Handgelenkachse, vorn oben gerundet
def head_block(y0, y1):
    rf = front_round
    return box(head_x0, head_x1, y0, y1, z_bot, 0.0).fuse([
        y_cylinder(head_top, y0, y1, 0.0, 0.0),
        box(0.0, head_x1 - rf, y0, y1, 0.0, head_top),
        y_cylinder(rf, y0, y1, head_x1 - rf, head_top - rf),
        box(head_x1 - rf - 0.01, head_x1, y0, y1, 0.0, head_top - rf)])


# Buchse an der Seitenwand für eine Schraube des Einsatzes (von unten)
def insert_boss(x, y):
    wall_y = inner_y + 0.01 if y > 0 else -inner_y - 0.01
    return z_cylinder(boss_r, floor_top, boss_top, x, y).fuse(
        box(x - boss_r, x + boss_r, min(y, wall_y), max(y, wall_y), floor_top, boss_top))


def make_head():
    body = head_block(pin_out, horn_out)
    body = body.cut(box(head_x0 - 1.0, head_x1 + 1.0, pin_in, horn_in, slot_floor, head_top + 1.0))
    body = body.cut(box(in_x0, in_x1, -inner_y, inner_y, z_bot - 1.0, ceil_z))
    # Buchsen für den Einsatz, Stützen, die die ESP32-CAM von oben halten
    body = body.fuse([insert_boss(x, y) for x, y in insert_screws])
    for x, y in posts_xy:
        y0, y1 = (y - post / 2.0, inner_y + 0.01) if y > 0 else (-inner_y - 0.01, y + post / 2.0)
        body = body.fuse(box(x - post / 2.0, x + post / 2.0, y0, y1, pcb_top, ceil_z + 0.01))
    for x, y in insert_screws:
        body = body.cut(z_cylinder(pilot_d / 2.0, floor_top - 0.1, floor_top + boss_pilot_depth, x, y))
    # Hornwange: Tasche nach hinten offen (die Scheibe gleitet beim Aufschieben hinein), Loch für die
    # Hornschraube, 4 Senkschrauben M2 in die Scheibe
    pocket_r = horn_d / 2.0 + 0.5
    body = body.cut(y_cylinder(pocket_r, horn_in - 1.0, horn_y1, 0.0, 0.0))
    body = body.cut(box(head_x0 - 1.0, 0.0, horn_in - 1.0, horn_y1, -pocket_r, pocket_r))
    body = body.cut(y_cylinder(horn_center_d / 2.0, horn_in, horn_out + 1.0, 0.0, 0.0))
    for i in range(4):
        dx, dz = polar(horn_holes_d / 2.0, 45.0 + 90.0 * i)
        body = body.cut(y_countersink(dx, dz, horn_out, horn_out - horn_y1 + 1.0, -1, m2_d, m2_head_d))
    # Lagerwange: Loch und Senkung für die Handgelenkachse, Kabelkanal nach unten in den Kopf
    body = body.cut(y_cylinder(ax_d / 2.0 + 0.15, pin_out - 1.0, pin_in + 1.0, 0.0, 0.0))
    body = body.cut(y_cylinder(ax_flange_d / 2.0 + 0.2, pin_out - 1.0, ax_cb_y, 0.0, 0.0))
    for a in ax_screw_angles:
        dx, dz = polar(ax_screw_r, a)
        body = body.cut(y_cylinder(m2_pilot_d / 2.0, ax_cb_y - 0.1, ax_cb_y + ax_pilot_depth, dx, dz))
    body = body.cut(xz_slot((0.0, 0.0), (0.0, ceil_z - 1.0), cc_r, cc_y0, cc_y1))
    return body.removeSplitter()


# Kameramodul in eigenen Koordinaten: Linse vorn im Ursprung, Blick nach -z. c = Luft, up = so weit
# wird die Tasche der Modulplatine nach oben verlängert (zum Einsetzen), down = Fenster unter der Linse
def camera_shape(c=0.0, up=0.0, down=0.0):
    m, h = cam_mod / 2.0 + c, cam_holder / 2.0 + c
    z1 = cam_lens_h + cam_holder_h
    shape = z_cylinder(cam_lens_d / 2.0 + c, -down, cam_lens_h + 0.01).fuse([
        box(-h, h, -h, h, cam_lens_h, z1 + 0.01),
        box(-m, m, -m, m, z1, z1 + cam_mod_t + up)])
    shape.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), -cam_tilt)
    shape.translate(App.Vector(cam_x, cam_y, z_bot + 0.3 + cam_lens_d / 2.0 * math.sin(math.radians(cam_tilt))))
    return shape


# Greifereinsatz: Boden mit Schlitz für die Backen, Servohalter, Zwischenwand mit dem Drehpunkt
# von Backe B, Deckwand vor den Zahnkränzen, Kamerahalter und vier Stützen unter der ESP32-CAM
def make_insert():
    c = insert_clear
    gw = g_body_w / 2.0 + 0.25
    plate_top = pivot_z + 6.5
    part = box(in_x0 + c, in_x1 - c, -inner_y + c, inner_y - c, z_bot, floor_top)
    # Servohalter: oben offen, der Servo wird von oben eingesetzt, die Laschen liegen vorn auf
    plate = box(in_x0 + 0.3, g_center_x + g_tab_l / 2.0 + 0.6, plate_y0, plate_y1, floor_top - 0.01, plate_top)
    plate = plate.cut(box(jaw_a_x - g_body_l + g_shaft_off - 0.25, jaw_a_x + g_shaft_off + 0.25,
                          plate_y0 - 1.0, plate_y1 + 1.0, pivot_z - gw, plate_top + 1.0))
    for sx in (-1, 1):
        plate = plate.cut(y_cylinder(g_pilot_d / 2.0, plate_y0 - 0.1, plate_y1 + 0.1,
                                     g_center_x + sx * g_hole_dist / 2.0, pivot_z))
    bridge = box(jaw_b_x - 5.5, jaw_b_x + 4.5, g_case_top_y + 0.3, jaw_y0 - 0.3, floor_top - 0.01, pivot_z + 4.5)
    front = box(jaw_b_x - 7.5, jaw_a_x + 7.0, jaw_y1 + 0.3, jaw_y1 + 1.8, floor_top - 0.01, pivot_z + 6.6).fuse(
        box(jaw_b_x - 3.5, jaw_b_x + 3.5, jaw_y1 + 1.79, jaw_y1 + 4.8, floor_top - 0.01, pivot_z + 3.5))
    holder = box(cam_x - 7.0, in_x1 - c, jaw_y1 + 1.79, inner_y - c, floor_top - 0.01, z_bot + 9.5)
    part = part.fuse([plate, bridge, front, holder])
    for x, y in posts_xy:
        part = part.fuse(box(x - post / 2.0, x + post / 2.0, y - post / 2.0, y + post / 2.0, floor_top - 0.01, pcb_bot))
    # Drehpunkt Backe B: M3 von vorn, Gewinde in der Deckwand, Spitze in der Zwischenwand
    part = part.cut(y_cylinder(pilot_d / 2.0, jaw_y1, jaw_y1 + 5.0, jaw_b_x, pivot_z))
    part = part.cut(y_cylinder(1.6, g_case_top_y, jaw_y0, jaw_b_x, pivot_z))
    # Zugang zur Hornschraube des Mini-Servos, Schlitz für die Backen, Kameratasche mit Fenster
    part = part.cut(y_cylinder(2.5, jaw_y1, jaw_y1 + 2.0, jaw_a_x, pivot_z))
    part = part.cut(box(jaw_b_x - 6.3, jaw_a_x + 6.0, jaw_y0 - 0.3, jaw_y1 + 0.3, z_bot - 1.0, floor_top + 1.0))
    part = part.cut(camera_shape(0.2, 12.0, 6.0))
    for x, y in insert_screws:
        part = part.cut(z_countersink(x, y, z_bot, floor_top + 1.0))
    return part.removeSplitter()


# Umriss eines Zahnkranzes in der Seitenansicht (x, z) um (cx, cz): Evolventenzähne, ein Zahn
# zeigt in Richtung angle (Grad)
def gear_points(cx, cz, angle):
    r = pitch_r
    ra = r + module
    rf = r - 1.25 * module
    alpha = math.radians(pressure_angle)
    rb = r * math.cos(alpha)
    inv_alpha = math.tan(alpha) - alpha
    psi_p = math.pi / (2.0 * teeth) - backlash / (2.0 * r)

    def psi(rho):
        a = math.acos(min(1.0, rb / rho))
        return psi_p + inv_alpha - (math.tan(a) - a)

    flank = [(rf, psi(max(rb, rf)))] + [(rb + (ra - rb) * i / 6.0, psi(rb + (ra - rb) * i / 6.0)) for i in range(7)]
    pts = []
    for i in range(teeth):
        a0 = math.radians(angle) + 2.0 * math.pi * i / teeth
        for rho, p in flank:
            pts.append((cx + rho * math.cos(a0 - p), cz + rho * math.sin(a0 - p)))
        for rho, p in reversed(flank):
            pts.append((cx + rho * math.cos(a0 + p), cz + rho * math.sin(a0 + p)))
    return pts


# Drehwinkel der Backen in Grad (positiv = öffnen) für eine Öffnung an der Spitze
def jaw_angle(gap):
    gap = max(grip_min, min(gap, grip_max))
    dx, dz = face_x - jaw_a_x, tip_z - pivot_z

    def gap_at(a):
        t = math.radians(a)
        return 2.0 * (jaw_a_x + dx * math.cos(t) - dz * math.sin(t) - jaw_mid)

    lo, hi = -40.0, 40.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        lo, hi = (mid, hi) if gap_at(mid) < gap else (lo, mid)
    return (lo + hi) / 2.0


# Backe in senkrechter Stellung: Zahnkranz um den Drehpunkt, Arm gerade nach unten durch den Boden,
# dann schräg nach außen zur Greiffläche. Backe B ist das Spiegelbild, ihr Zahnkranz um einen
# halben Zahn verdreht, damit beide ineinandergreifen.
def jaw_profile(side):
    def m(x):
        return x if side > 0 else 2.0 * jaw_mid - x
    xa = jaw_a_x
    pts = [(xa - root_in, pivot_z), (xa - root_in, neck_z), (face_x, face_top), (face_x, tip_z),
           (face_x + tip_w, tip_z), (face_x + face_w, face_top + 1.5), (xa + root_half, neck_z + 1.0),
           (xa + root_half, pivot_z)]
    jaw = xz_prism([(m(x), z) for x, z in pts], jaw_y0, jaw_y1)
    angle = 180.0 if side > 0 else 180.0 / teeth
    jaw = jaw.fuse(xz_prism(gear_points(m(xa), pivot_z, angle), jaw_y0, jaw_y1))
    # V-Nut in der Greiffläche
    g = groove_w / 2.0
    ym = (jaw_y0 + jaw_y1) / 2.0
    fx = m(face_x)
    out = -0.01 * side
    return jaw.cut(xy_prism([(fx + out, ym - g), (fx + out, ym + g), (fx + groove_depth * side, ym)],
                            tip_z - 1.0, face_top + 0.5))


def make_jaw_a():
    jaw = jaw_profile(1)
    # Nut für das Horn auf der Rückseite (innen offen), Nabe, 2 Schräubchen, Loch für die Hornschraube
    w = gh_arm_w / 2.0 + 0.2
    jaw = jaw.cut(box(jaw_a_x - root_in - 1.0, jaw_a_x + w, jaw_y0 - 0.1, gh_arm_y0 + gh_arm_t + 0.2,
                      pivot_z - gh_len - 0.5, pivot_z))
    jaw = jaw.cut(y_cylinder(gh_hub_d / 2.0 + 0.2, jaw_y0 - 0.1, gh_arm_y0 + gh_arm_t + 0.2, jaw_a_x, pivot_z))
    for dz in (3.0, 5.0):
        jaw = jaw.cut(y_cylinder(0.5, gh_arm_y0 + gh_arm_t, gh_arm_y0 + 4.0, jaw_a_x, pivot_z - dz))
    jaw = jaw.cut(y_cylinder(2.0, jaw_y0 - 1.0, jaw_y1 + 1.0, jaw_a_x, pivot_z))
    return jaw.removeSplitter()


def make_jaw_b():
    jaw = jaw_profile(-1)
    jaw = jaw.cut(y_cylinder(screw_d / 2.0, jaw_y0 - 1.0, jaw_y1 + 1.0, jaw_b_x, pivot_z))
    return jaw.removeSplitter()


# Backen in die Stellung für eine Öffnung gap drehen (A öffnet nach +x, B nach -x)
def make_jaws(gap=None):
    a = jaw_angle(GRIP_GAP if gap is None else gap)
    jaw_a, jaw_b = make_jaw_a(), make_jaw_b()
    jaw_a.rotate(App.Vector(jaw_a_x, 0, pivot_z), App.Vector(0, 1, 0), -a)
    jaw_b.rotate(App.Vector(jaw_b_x, 0, pivot_z), App.Vector(0, 1, 0), a)
    return {"Backe_A": jaw_a, "Backe_B": jaw_b}


# Handgelenkachse: Flansch bündig in der Lagerwange, hohle Achse im Lager des Oberarms.
# Die Kabel kommen aus dem Oberarm in die Achse und verlassen sie nach unten in den Kanal der
# Lagerwange. Der Schlitz unten bis zum Ende lässt die Achse beim Einstecken über die Kabel gleiten.
def make_wrist_axle():
    axle = y_cylinder(ax_flange_d / 2.0, pin_out, ax_cb_y, 0.0, 0.0).fuse(
        y_cylinder(ax_d / 2.0, ax_cb_y - 0.01, ax_end_y, 0.0, 0.0))
    axle = axle.cut(y_cylinder(ax_bore / 2.0, cc_y0, ax_end_y + 1.0, 0.0, 0.0))
    axle = axle.cut(xz_slot((0.0, 0.0), (0.0, -6.0), cc_r, cc_y0, ax_end_y + 1.0))
    for a in ax_screw_angles:
        dx, dz = polar(ax_screw_r, a)
        axle = axle.cut(y_countersink(dx, dz, pin_out, ax_flange_t + 1.0, 1, m2_d, m2_head_d))
    return axle.removeSplitter()


# Platzhalter, die mit dem Kopf fest verbunden sind (werden nicht gedruckt)
def make_dummies(gap=None):
    gw = g_body_w / 2.0
    x0 = jaw_a_x - g_body_l + g_shaft_off
    ext = g_tab_l / 2.0
    servo = box(x0, x0 + g_body_l, g_bottom_y, g_case_top_y, pivot_z - gw, pivot_z + gw).fuse([
        box(g_center_x - ext, g_center_x + ext, plate_y1, plate_y1 + g_tab_t, pivot_z - gw, pivot_z + gw),
        y_cylinder(g_tower_d / 2.0, g_case_top_y - 0.01, g_tower_top, jaw_a_x, pivot_z),
        y_cylinder(1.2, g_tower_top - 0.01, g_tower_top + g_spline_h, jaw_a_x, pivot_z)])
    horn = y_cylinder(gh_hub_d / 2.0, gh_y0, gh_y0 + gh_h, jaw_a_x, pivot_z).fuse(
        box(jaw_a_x - gh_arm_w / 2.0, jaw_a_x + gh_arm_w / 2.0, gh_arm_y0, gh_arm_y0 + gh_arm_t, pivot_z - gh_len, pivot_z))
    horn.rotate(App.Vector(jaw_a_x, 0, pivot_z), App.Vector(0, 1, 0), -jaw_angle(GRIP_GAP if gap is None else gap))
    x1, yh = cam_board_x0 + cam_board_w, cam_board_l / 2.0
    board = box(cam_board_x0, x1, -yh, yh, pcb_bot, pcb_top).fuse([
        box(cam_board_x0 + 4.5, cam_board_x0 + 22.5, -8.75, 16.75, pcb_top - 0.01, pcb_top + cam_top_h),
        box(cam_board_x0 + 6.0, cam_board_x0 + 21.0, -14.0, 1.0, board_bot, pcb_bot + 0.01)])
    return {
        "Greiferservo_3g7": servo,
        "Servohorn_3g7": horn,
        "ESP32_CAM": board,
        "Kamera_OV2640": camera_shape(),
        "Handgelenkscheibe": y_cylinder(horn_d / 2.0, horn_y1 - horn_t, horn_y1, 0.0, 0.0),
    }


# Ende des Oberarms als Platzhalter (Handgelenk-Servokasten mit Lagersitz und einem Stück Rohr),
# Ursprung auf der Handgelenkachse, um angle gedreht
def make_upper_arm_dummy(angle):
    w, h = wb_half, wb_h / 2.0
    end = box(-wb_front, 0.0, -w, w, -h, h).fuse([
        y_cylinder(wb_r, -w, w, 0.0, 0.0).common(box(0.0, wb_r + 1.0, -w - 1.0, w + 1.0, -h, h)),
        xz_prism([(x, zb) for x, _, _, zb in ua_end] + [(x, zt) for x, _, zt, _ in reversed(ua_end)],
                 -w, w).common(
            xy_prism([(x, -hw) for x, hw, _, _ in ua_end] + [(x, hw) for x, hw, _, _ in reversed(ua_end)],
                     -h - 1.0, 20.0))])
    end = end.cut(y_cylinder(wl_od / 2.0, -w - 1.0, -w + wl_w, 0.0, 0.0))
    end.rotate(App.Vector(0, 0, 0), App.Vector(0, 1, 0), angle)
    return end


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


# Kabelweg im Kopf als Platzhalter (2 Leitungen, 2,2 mm dick): aus der Handgelenkachse durch den
# Kanal in der Lagerwange nach unten zur ESP32-CAM. Weiter im Oberarm: make_cable() in upper_arm.py
def make_cable():
    ym = (cc_y0 + cc_y1) / 2.0
    return make_tube([(0.0, ax_end_y - 0.3, 0.0), (0.0, ym, 0.0), (0.0, ym, ceil_z - 1.5)], 1.1)


def show(shape, name, color, transparency=0):
    obj = Part.show(shape, name)
    obj.ViewObject.ShapeColor = color
    obj.ViewObject.Transparency = transparency
    return obj


show(make_head(), "Greiferkopf", (0.2, 0.2, 0.2), 50)
show(make_insert(), "Greifereinsatz", (0.4, 0.4, 0.4))
for part_name, part_shape in make_jaws().items():
    show(part_shape, part_name, (0.25, 0.25, 0.25))
show(make_wrist_axle(), "Handgelenkachse", (0.35, 0.35, 0.35))

if SHOW_DUMMIES:
    for part_name, part_shape in make_dummies().items():
        show(part_shape, part_name, (0.8, 0.5, 0.1), 70)
    show(make_upper_arm_dummy(WRIST_ANGLE), "Oberarm", (0.8, 0.5, 0.1), 70)
    show(make_cable(), "Kabel", (0.85, 0.1, 0.1))

Gui.activeDocument().activeView().viewIsometric()
Gui.SendMsgToActiveView("ViewFit")
