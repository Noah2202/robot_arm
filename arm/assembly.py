import ast
import os
import traceback

import FreeCAD as App
import FreeCADGui as Gui
import Part

# Zusammenbau: Sockel (base.py), Drehteller (rotating_base.py), Unterarm (lower_arm.py), Oberarm
# (upper_arm.py) und Greiferkopf (gripper.py) in einem Dokument. Die Teile kommen direkt aus den
# Skripten, Änderungen dort sind hier sofort drin.
# Der rote Platzhalter "Kabel" zeigt den Kabelweg vom Sockel bis in den Greiferkopf: Er liegt
# überall innen und ist von außen nicht zu sehen (mit SECTION = True im Schnitt sichtbar).
# Davor steht das Schachbrett mit Figuren in Grundstellung. Die Animation klappt den Arm aus der
# Parkstellung (ganz eingeklappt, flach auf dem Sockel) in die Scanstellung (die Kamera im Greiferkopf
# schaut wie ein Auge schräg von vorn aufs Brett) und zurück.
#
# In FreeCAD: Makro -> Makros... -> Ordner robot_arm/arm wählen -> assembly.py -> Ausführen.
# Oder Datei öffnen und im Editor auf den grünen Pfeil "Makro ausführen" (Strg+F6) klicken:
# Nur Öffnen zeigt den Text an, führt aber nichts aus.
# Was das Skript tut und eventuelle Fehler stehen im Ausgabefenster (Ansicht -> Paneele ->
# Ausgabefenster); bei einem Fehler erscheint zusätzlich ein Hinweisfenster.

# Animation: "einklappen" = von der Parkstellung zur Scanstellung und zurück (siehe unten),
# "drehen" = Drehteller von -90 bis +90 Grad, dabei klappt der Arm zwischen Park- und
# Scanhöhe auf und zu
ANIMATE = True
ANIMATION = "einklappen"
YAW_RANGE = 90.0              # Ritzel 28 : Zahnkranz 42 am 270-Grad-Servo (base.py)
YAW_STEP = 1.5                # Grad pro Bild
FRAME_MS = 30
# Unterarm mit Schulterservo hebt und senkt sich dabei (Grad, 0 = waagerecht nach vorn),
# der Oberarm klappt gleichzeitig aus (Ellbogen: 0 = gestreckt, negativ = nach unten eingeklappt)
# Ellbogen und Handgelenk folgen dabei der Schulter zwischen Park- und Scanstellung (fold_for)
PITCH_MIN = 90.0              # Drehen nur aufgerichtet: Unterarm senkrecht bis Scanhöhe
PITCH_MAX = 120.0
PITCH_STEP = 1.0
# Das Handgelenk hält den Greiferkopf waagerecht (Handgelenk = -(Schulter + Ellbogen)), begrenzt
# auf den Bereich, in dem der Handgelenk-Servokasten nicht an den Kopf stößt (siehe gripper.py)
WRIST_MIN = -15.0
WRIST_MAX = 185.0
# Öffnung der Greifbacken in mm: in Park- und Scanstellung geschlossen (offen sähe die Kamera sie)
GRIP_GAP = 2.0

# Stellungen als (Drehteller, Schulter, Ellbogen, Handgelenk) in Grad.
# Scanstellung: Der Unterarm lehnt 27 Grad nach hinten, der Oberarm zeigt schräg nach vorn unten,
# der Kopf ist 16 Grad nach oben geneigt. Die Kamera steht dann knapp vor dem Sockel etwa 30 cm
# über dem Brett und schaut 31 Grad schräg nach vorn: das ganze Spielfeld samt hohen Figuren ist
# im Bild, aber nur mit einem 120-Grad-Weitwinkelobjektiv (etwa 13 Grad Rand). Das normale
# Objektiv (etwa 52 x 40 Grad) reicht dafür nicht. Das Handgelenk steht auf 12 Grad, damit es
# mit der Parkstellung (180 Grad) im Bereich des MG90S bleibt (168 Grad).
# Der Drehteller steht leicht schräg, weil die Kamera 12,5 mm neben der Armmitte sitzt.
SCAN_POSE = (-2.0, 117.0, -113.0, 12.0)
# Parkstellung zum Mitnehmen: ganz eingeklappt, der Unterarm liegt nach hinten flach auf dem Sockel
# (Schulter 180 Grad), der Oberarm in seinem U, der Greiferkopf schaut oben aus dem U heraus.
# Alles bleibt über dem Sockel, nichts hängt über dem Brett.
PARK_POSE = (0.0, 180.0, -180.0, 180.0)
FOLD_SECONDS = 3.0            # Aus- bzw. Einklappen
HOLD_SECONDS = 1.0            # Pause in Park- und Scanstellung

# Schachbrett vor dem Sockel mit Figuren in Grundstellung. Maße noch am eigenen Brett nachmessen:
# Außenmaß mit Rand, Feldgröße und Dicke
SHOW_BOARD = True
BOARD_SIZE = 370.0
SQUARE_SIZE = 40.0
BOARD_THICKNESS = 21.0
BOARD_GAP = 50.0              # Brettkante vor dem Sockel: Der Arm greift nicht näher als 8,5 cm an die
                              # Schulterachse (Unterarm 290 - Oberarm 205), weiter weg als 49,5 cm aber
                              # auch nicht: so liegen Reihe 1 und die fernen Ecken im Bereich
# Figuren stark vereinfacht, Größe wie ein Satz für 40-mm-Felder: (Höhe, Fußdurchmesser)
PIECE_SIZES = {"K": (80.0, 32.0), "D": (70.0, 30.0), "L": (60.0, 27.0), "S": (54.0, 27.0),
               "T": (46.0, 27.0), "B": (42.0, 24.0)}

# Schnitt durch die Drehachse: zeigt, wie Lager, Nabe und Lagerdeckel ineinandergreifen und wie
# die Kabel durch Teller, Lagerwange und Achskappe in den Unterarm laufen. Der Arm steht dabei
# waagerecht. Mit Schnitt wird nicht animiert.
SECTION = False

# Explosionsansicht: Teile in Montagereihenfolge auseinandergezogen (mm, 0 = zusammengebaut)
EXPLODE = 0.0

# Lager, Servos, ESP32-CAM, Kamera und Kabel als Platzhalter
SHOW_DUMMIES = True

# Ordner mit den Bauteil-Skripten (base.py bis gripper.py). Wird er dort nicht gefunden, sucht das
# Skript im eigenen Ordner, im aktuellen Ordner und im Makro-Ordner von FreeCAD
ARM_DIR = os.path.expanduser("~/Projekte/robot_arm/arm")
PART_SCRIPTS = ("base.py", "rotating_base.py", "lower_arm.py", "upper_arm.py", "gripper.py")


def say(text):
    App.Console.PrintMessage("[Zusammenbau] " + text + "\n")
    if App.GuiUp:
        Gui.updateGui()


def find_arm_dir():
    candidates = [ARM_DIR]
    try:
        candidates.append(os.path.dirname(os.path.abspath(__file__)))
    except NameError:
        pass
    candidates += [os.getcwd(), App.getUserMacroDir(True)]
    for folder in candidates:
        if folder and all(os.path.exists(os.path.join(folder, name)) for name in PART_SCRIPTS):
            return folder
    raise RuntimeError("{} nicht gefunden (gesucht in: {}). "
                       "ARM_DIR oben im Skript auf den Ordner setzen.".format(
                           ", ".join(PART_SCRIPTS), ", ".join(c for c in candidates if c)))


# Rechnungen mit math (z.B. math.degrees) sind in den Maßen erlaubt, andere Aufrufe nicht
def is_math_call(node):
    f = node.func
    return isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "math"


# Lädt Maße und Funktionen aus einem Bauteil-Skript, ohne dessen eigene Ansicht zu bauen:
# übernommen werden nur Importe, Funktionen und einfache Maße (Zuweisungen ohne Funktionsaufruf).
def load_part_script(folder, name):
    path = os.path.join(folder, name)
    tree = ast.parse(open(path, encoding="utf-8").read())
    keep = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)):
            keep.append(node)
        elif isinstance(node, ast.Assign) and all(isinstance(t, ast.Name) for t in node.targets) \
                and all(is_math_call(n) for n in ast.walk(node.value) if isinstance(n, ast.Call)):
            keep.append(node)
    namespace = {"__name__": "bauteil"}
    exec(compile(ast.Module(body=keep, type_ignores=[]), path, "exec"), namespace)
    return namespace


# Lage der Teile im Sockel-Koordinatensystem (Bodenplatte liegt im Ursprung).
# Werden in main() aus den Bauteil-Skripten gesetzt.
axis = App.Vector()
width = depth = height = 0.0
shoulder_z = 0.0              # Schulterachse über der Lagerplatte (aus rotating_base.py)
pinion_axis = App.Vector()    # Welle des Drehservos mit dem Ritzel (aus base.py)
gear_ratio = 1.0              # Zahnkranz : Ritzel
arm_len = 0.0                 # Schulterachse bis Ellbogenachse (aus lower_arm.py)
ua_len = 0.0                  # Ellbogenachse bis Handgelenkachse (aus upper_arm.py)
doc = None
objects = []


def turntable_placement(yaw, lift=0.0):
    return App.Placement(axis + App.Vector(0, 0, lift), App.Rotation(App.Vector(0, 0, 1), yaw))


# Unterarm (Ursprung auf der Schulterachse): erst um die Schulterachse (y) schwenken,
# dann mit dem Drehteller drehen
def lower_arm_placement(yaw, pitch, lift=0.0):
    to_axis = App.Placement(App.Vector(0, 0, shoulder_z), App.Rotation())
    swing = App.Placement(App.Vector(), App.Rotation(App.Vector(0, 1, 0), -pitch))
    return turntable_placement(yaw, lift).multiply(to_axis).multiply(swing)


# Oberarm (Ursprung auf der Ellbogenachse): um den Ellbogen drehen, dann an den Unterarm setzen
def upper_arm_placement(yaw, pitch, elbow, lift=0.0):
    at_elbow = App.Placement(App.Vector(arm_len, 0, 0), App.Rotation(App.Vector(0, 1, 0), -elbow))
    return lower_arm_placement(yaw, pitch, lift).multiply(at_elbow)


# Greiferkopf (Ursprung auf der Handgelenkachse): um das Handgelenk drehen, dann an den Oberarm setzen.
# Ohne Handgelenkwinkel bleibt der Kopf waagerecht
def head_placement(yaw, pitch, elbow, wrist=None, lift=0.0):
    if wrist is None:
        wrist = wrist_for(pitch, elbow)
    at_wrist = App.Placement(App.Vector(ua_len, 0, 0), App.Rotation(App.Vector(0, 1, 0), -wrist))
    return upper_arm_placement(yaw, pitch, elbow, lift).multiply(at_wrist)


# Handgelenk so, dass der Kopf waagerecht bleibt, im erlaubten Bereich
def wrist_for(pitch, elbow):
    return max(WRIST_MIN, min(WRIST_MAX, -(pitch + elbow)))


# Ellbogen und Handgelenk folgen der Schulter: bei der Schulter der Parkstellung eingeklappt, bei
# der Schulter der Scanstellung ausgeklappt, dazwischen anteilig. Gibt (Ellbogen, Handgelenk) zurück
def fold_for(pitch):
    p0, p1 = PARK_POSE[1], SCAN_POSE[1]
    t = max(0.0, min(1.0, (pitch - p0) / (p1 - p0)))
    return tuple(a + (b - a) * t for a, b in zip(PARK_POSE[2:], SCAN_POSE[2:]))


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


# Ablauf der Einklapp-Animation, t in Sekunden (wiederholt sich): Park -> ausklappen -> Scan ->
# einklappen. Alle vier Gelenke bewegen sich gleichzeitig, der Kopf bleibt dabei hoch über den Figuren.
# Gibt (Drehteller, Schulter, Ellbogen, Handgelenk) zurück
def fold_cycle(t):
    park, scan = PARK_POSE, SCAN_POSE
    steps = [(HOLD_SECONDS, park, park), (FOLD_SECONDS, park, scan),
             (HOLD_SECONDS, scan, scan), (FOLD_SECONDS, scan, park)]
    t %= sum(d for d, a, b in steps)
    for d, a, b in steps:
        if t < d:
            k = smooth(t / d)
            return tuple(x + (y - x) * k for x, y in zip(a, b))
        t -= d
    return park


# Brett vor dem Sockel, mittig zur Drehachse. Linie a liegt vom Arm aus gesehen links (+y), Reihe 1
# am Sockel. Gibt (Platte, dunkle Felder) zurück
def board_origin():
    return width + BOARD_GAP, axis.y - BOARD_SIZE / 2.0, (BOARD_SIZE - 8 * SQUARE_SIZE) / 2.0


def square_center(rank, file):
    x0, y0, margin = board_origin()
    return x0 + margin + (rank + 0.5) * SQUARE_SIZE, axis.y + (3.5 - file) * SQUARE_SIZE


def make_board():
    x0, y0, margin = board_origin()
    plate = Part.makeBox(BOARD_SIZE, BOARD_SIZE, BOARD_THICKNESS, App.Vector(x0, y0, 0))
    h = SQUARE_SIZE / 2.0
    dark = []
    for rank in range(8):
        for file in range(8):
            if (rank + file) % 2 == 0:
                x, y = square_center(rank, file)
                dark.append(Part.makeBox(SQUARE_SIZE, SQUARE_SIZE, 0.5, App.Vector(x - h, y - h, BOARD_THICKNESS)))
    return plate, dark[0].fuse(dark[1:])


def make_piece(kind, x, y):
    height, d = PIECE_SIZES[kind]
    r, z = d / 2.0, BOARD_THICKNESS
    shapes = [Part.makeCylinder(r, 0.12 * height, App.Vector(x, y, z)),
              Part.makeCone(0.8 * r, 0.4 * r, 0.7 * height, App.Vector(x, y, z + 0.1 * height))]
    if kind == "T":
        shapes.append(Part.makeCylinder(0.75 * r, 0.22 * height, App.Vector(x, y, z + 0.78 * height)))
    elif kind == "S":
        shapes.append(Part.makeBox(0.6 * r, 1.4 * r, 0.3 * height, App.Vector(x - 0.3 * r, y - 0.9 * r, z + 0.7 * height)))
    else:
        rs = 0.45 * r if kind == "B" else 0.55 * r
        top = z + height - rs - (6.0 if kind == "K" else 0.0)
        shapes.append(Part.makeSphere(rs, App.Vector(x, y, top)))
        if kind == "K":
            shapes.append(Part.makeBox(3.0, 3.0, 8.0, App.Vector(x - 1.5, y - 1.5, top + rs - 2.0)))
    return shapes


# Figuren in Grundstellung: Weiß auf Reihe 1 und 2 (am Sockel), Schwarz auf 7 und 8
def make_pieces():
    back = "TSLDKLST"
    sides = {}
    for name, rows in (("Figuren_weiss", ((0, back), (1, "B" * 8))), ("Figuren_schwarz", ((7, back), (6, "B" * 8)))):
        shapes = []
        for rank, kinds in rows:
            for file, kind in enumerate(kinds):
                shapes += make_piece(kind, *square_center(rank, file))
        sides[name] = shapes[0].fuse(shapes[1:])
    return sides


def placement_for(kind, yaw, lift, pitch, elbow, wrist=None):
    if kind == "base":
        return App.Placement(App.Vector(0, 0, lift), App.Rotation())
    if kind == "housing":
        # Gehäuse ist kopfüber gebaut: um die x-Achse auf die Bodenplatte drehen
        return App.Placement(App.Vector(0, depth, height + lift), App.Rotation(App.Vector(1, 0, 0), 180))
    if kind == "fixed_top":
        return turntable_placement(0.0, lift)
    if kind == "pinion":
        # Das Ritzel dreht sich gegenläufig und um die Übersetzung schneller als der Teller
        turn = App.Rotation(App.Vector(0, 0, 1), -yaw * gear_ratio)
        return App.Placement(App.Vector(0, 0, lift), App.Rotation()).multiply(
            App.Placement(pinion_axis, turn)).multiply(App.Placement(App.Vector(-pinion_axis.x, -pinion_axis.y, 0), App.Rotation()))
    if kind == "lower_arm":
        return lower_arm_placement(yaw, pitch, lift)
    if kind == "upper_arm":
        return upper_arm_placement(yaw, pitch, elbow, lift)
    if kind == "head":
        return head_placement(yaw, pitch, elbow, wrist, lift)
    return turntable_placement(yaw, lift)


# Schnitt quer zum Arm durch die Drehachse: die Hälfte zum Brett hin (x > Drehachse) fällt weg,
# man sieht beide Gabelwangen, Horn, Schulterservo, Lager, Nabe, Lagerdeckel und den Kabelweg im Schnitt
def section(shape, pl):
    placed = shape.copy()
    placed.transformShape(pl.toMatrix())
    keep = Part.makeBox(axis.x + 200, depth + 400, height + 400, App.Vector(-200, -200, -200))
    return placed.common(keep)


def main():
    global axis, depth, height, width, doc, objects, shoulder_z, arm_len, ua_len, pinion_axis, gear_ratio
    folder = find_arm_dir()
    say("lade Teile aus " + folder)
    base = load_part_script(folder, "base.py")
    rot = load_part_script(folder, "rotating_base.py")
    arm = load_part_script(folder, "lower_arm.py")
    upper = load_part_script(folder, "upper_arm.py")
    grip = load_part_script(folder, "gripper.py")

    width, depth, height = base["width"], base["depth"], base["height"]
    # Die Drehachse sitzt in der Mulde vorne im Sockel auf der Lagerplatte
    axis = App.Vector(base["tc_cx"], base["tc_cy"], base["deck_h"])
    pinion_axis = App.Vector(base["ts_x"], base["ts_y"], 0)
    gear_ratio = base["gear_ring_teeth"] / base["gear_pinion_teeth"]
    shoulder_z = rot["shoulder_z"]
    arm_len = arm["arm_len"]
    ua_len = upper["ua_len"]

    # (Name, Bauteil-Funktion, fest, drehend oder bewegt, Farbe, Durchsichtigkeit, Anheben bei Explosion)
    build = [
        ("Bodenplatte", base["make_bottom_plate"], "base", (0.25, 0.25, 0.25), 0, -2.0),
        ("Gehaeuse", base["make_top_housing"], "housing", (0.2, 0.2, 0.2), 0, 0.0),
        ("Lagerplatte", base["make_deck_plate"], "base", (0.3, 0.3, 0.3), 0, 1.0),
        ("Fluegel", base["make_wing_caps"], "base", (0.2, 0.2, 0.2), 0, 2.0),
        ("Ritzel", base["make_pinion"], "pinion", (0.5, 0.5, 0.5), 0, -1.0),
        ("Lagerdeckel", rot["make_bearing_clamp"], "fixed_top", (0.5, 0.5, 0.5), 0, 2.0),
        ("Nabe", rot["make_hub"], "rotating", (0.35, 0.35, 0.35), 0, -1.0),
        ("Drehteller", rot["make_turntable"], "rotating", (0.15, 0.15, 0.15), 0, 3.0),
        ("Tellerkappe", rot["make_center_cap"], "rotating", (0.5, 0.5, 0.5), 0, 4.0),
        ("Achskappe", rot["make_axle_cap"], "rotating", (0.5, 0.5, 0.5), 0, 4.0),
        ("Servodeckel", arm["make_cover"], "lower_arm", (0.3, 0.3, 0.3), 0, 5.0),
        ("Verbinder", arm["make_joint"], "lower_arm", (0.45, 0.45, 0.45), 0, 5.0),
        ("Ellbogenachse", arm["make_elbow_axle"], "lower_arm", (0.35, 0.35, 0.35), 0, 6.0),
        ("Oberarm_Verbinder", upper["make_joint"], "upper_arm", (0.45, 0.45, 0.45), 0, 7.0),
        ("Greiferkopf", grip["make_head"], "head", (0.2, 0.2, 0.2), 0, 9.0),
        ("Greifereinsatz", grip["make_insert"], "head", (0.45, 0.45, 0.45), 0, 7.5),
        ("Handgelenkachse", grip["make_wrist_axle"], "head", (0.35, 0.35, 0.35), 0, 9.0),
    ]
    parts = []
    for name, make, kind, color, transparency, lift in build:
        say("baue " + name)
        parts.append((name, make(), kind, color, transparency, lift))
    say("baue Unterarm")
    for name, shape in arm["make_arm_parts"]().items():
        parts.append((name, shape, "lower_arm", (0.2, 0.2, 0.2), 0, 6.0))
    say("baue Oberarm")
    for name, shape in upper["make_arm_parts"]().items():
        parts.append((name, shape, "upper_arm", (0.2, 0.2, 0.2), 0, 7.5))
    for name, shape in upper["make_covers"]().items():
        parts.append((name, shape, "upper_arm", (0.3, 0.3, 0.3), 0, 7.0))
    say("baue Greifer")
    for name, shape in grip["make_jaws"](GRIP_GAP).items():
        parts.append((name, shape, "head", (0.25, 0.25, 0.25), 0, 6.5))

    if SHOW_DUMMIES:
        dummy = (0.8, 0.5, 0.1)
        cable = (0.85, 0.1, 0.1)
        for name, shape in base["make_dummies"]().items():
            parts.append((name, shape, "base", dummy, 60, -1.0))
        for name, shape in rot["make_dummies"]().items():
            # Die vereinfachten Arm-Platzhalter aus rotating_base.py ersetzt hier der echte Unterarm
            if name.startswith("Arm_"):
                continue
            kind, lift = ("fixed_top", 1.0) if name.startswith("Lager") else ("rotating", 3.0)
            parts.append((name, shape, kind, dummy, 60, lift))
        for name, shape in arm["make_dummies"]().items():
            parts.append((name, shape, "lower_arm", dummy, 60, 6.0))
        for name, shape in upper["make_dummies"]().items():
            parts.append((name, shape, "upper_arm", dummy, 60, 7.5))
        for name, shape in grip["make_dummies"](GRIP_GAP).items():
            parts.append((name, shape, "head", dummy, 60, 8.0))
        say("baue Kabelweg")
        parts.append(("Kabel_Drehteller", rot["make_cable"](), "rotating", cable, 0, 3.0))
        parts.append(("Kabel_Unterarm", arm["make_cable"](), "lower_arm", cable, 0, 6.0))
        parts.append(("Kabel_Oberarm", upper["make_cable"](), "upper_arm", cable, 0, 7.5))
        parts.append(("Kabel_Greifer", grip["make_cable"](), "head", cable, 0, 9.0))

    if SHOW_BOARD and not SECTION:
        say("baue Brett")
        plate, dark = make_board()
        parts.append(("Brett", plate, "base", (0.90, 0.82, 0.66), 0, 0.0))
        parts.append(("Felder", dark, "base", (0.42, 0.28, 0.16), 0, 0.0))
        for name, shape in make_pieces().items():
            color = (0.95, 0.95, 0.92) if name.endswith("weiss") else (0.12, 0.12, 0.13)
            parts.append((name, shape, "base", color, 0, 0.0))

    doc = App.newDocument("Zusammenbau")
    objects = []
    if SECTION:
        yaw, pitch, elbow, wrist = 0.0, 0.0, PARK_POSE[2], PARK_POSE[3]
    else:
        yaw, pitch, elbow, wrist = PARK_POSE
    for name, shape, kind, color, transparency, lift in parts:
        pl = placement_for(kind, yaw, lift * EXPLODE, pitch, elbow, wrist)
        if SECTION:
            cut = section(shape, pl)
            if not cut.Solids:
                continue
            obj = Part.show(cut, name)
        else:
            obj = Part.show(shape, name)
            obj.Placement = pl
        if App.GuiUp:
            obj.ViewObject.ShapeColor = color
            obj.ViewObject.Transparency = transparency
        objects.append((obj, kind, lift))
    doc.recompute()

    if App.GuiUp:
        if SECTION:
            Gui.activeDocument().activeView().viewRight()
        else:
            Gui.activeDocument().activeView().viewIsometric()
        Gui.SendMsgToActiveView("ViewFit")
    say("fertig: {} Teile".format(len(objects)))


# Animation bis das Dokument geschlossen wird: "einklappen" spielt fold_cycle ab, "drehen" dreht
# den Teller hin und her, schwenkt den Unterarm und klappt den Oberarm. Der Greiferkopf bleibt
# dabei waagerecht, soweit das Handgelenk reicht
class Spinner:
    def __init__(self):
        self.t = 0.0
        self.yaw = 0.0
        self.step = YAW_STEP
        self.pitch = PITCH_MIN
        self.pitch_step = PITCH_STEP
        from PySide import QtCore
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.tick)
        self.timer.start(FRAME_MS)

    def tick(self):
        if App.ActiveDocument is None or App.ActiveDocument.Name != doc.Name:
            self.timer.stop()
            return
        if ANIMATION == "einklappen":
            self.t += FRAME_MS / 1000.0
            yaw, pitch, elbow, wrist = fold_cycle(self.t)
        else:
            self.yaw += self.step
            if abs(self.yaw) >= YAW_RANGE:
                self.step = -self.step
            self.pitch += self.pitch_step
            if self.pitch >= PITCH_MAX or self.pitch <= PITCH_MIN:
                self.pitch_step = -self.pitch_step
            yaw, pitch = self.yaw, self.pitch
            elbow, wrist = fold_for(pitch)
        for obj, kind, lift in objects:
            if kind in ("rotating", "lower_arm", "upper_arm", "head"):
                obj.Placement = placement_for(kind, yaw, lift * EXPLODE, pitch, elbow, wrist)


try:
    main()
    if ANIMATE and not SECTION and App.GuiUp:
        App.spinner = Spinner()       # Referenz behalten, sonst stoppt der Timer sofort
except Exception:
    message = traceback.format_exc()
    App.Console.PrintError("[Zusammenbau] Fehler:\n" + message)
    if App.GuiUp:
        from PySide import QtGui
        QtGui.QMessageBox.critical(None, "Zusammenbau", "Fehler beim Zusammenbau:\n\n" + message)
