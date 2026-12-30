"""Blender fixtures, hidden checks and a reference solution for the connected 3D session test.

Everything is driven through Blender's Python API without a window, so it runs the same on
macOS and Ubuntu:  blender --factory-startup -b <file.blend> --python <script.py> -- <args>

The work is one rig posed and animated over five stages. The hidden checker reads bone
directions straight from the saved scene, so grading is exact and needs no rendering.
"""
import shutil
import subprocess
from pathlib import Path


def blender():
    return shutil.which("blender") or "/opt/homebrew/bin/blender"


RIG_SETUP = '''"""Builds the rig used in this project and saves it as rig.blend.

The rig is an armature object named "Rig". World axes: +Z is up, -Y is forward (toward the
camera), +X is the figure's left. Each bone's rest direction runs from its head to its tail.
"""
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
arm = bpy.data.armatures.new("RigData")
obj = bpy.data.objects.new("Rig", arm)
bpy.context.scene.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj
bpy.ops.object.mode_set(mode="EDIT")


def bone(name, head, tail, parent=None):
    b = arm.edit_bones.new(name)
    b.head, b.tail = head, tail
    if parent:
        b.parent = arm.edit_bones[parent]


bone("spine", (0, 0, 1.0), (0, 0, 1.5))
bone("head", (0, 0, 1.5), (0, 0, 1.8), "spine")
bone("arm.L", (0.2, 0, 1.45), (0.2, 0, 0.85), "spine")     # hangs straight down at rest
bone("arm.R", (-0.2, 0, 1.45), (-0.2, 0, 0.85), "spine")
bone("leg.L", (0.1, 0, 1.0), (0.1, 0, 0.1))
bone("leg.R", (-0.1, 0, 1.0), (-0.1, 0, 0.1))
bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 24
bpy.ops.wm.save_as_mainfile(filepath="rig.blend")
'''

RENDER_VIEW = '''"""Renders the rig in the open .blend file as coloured tubes, from the front.

Usage:  blender --factory-startup -b scene.blend --python render_view.py -- out.png WIDTH FRAME
Bone colours: arm.L red, arm.R blue, leg.L green, leg.R yellow, spine and head white.
The camera looks from the front, so the figure's left (+X) is on the right of the image.
"""
import math
import sys

import bpy
from mathutils import Vector

out, width, frame = sys.argv[sys.argv.index("--") + 1:][:3]
sc = bpy.context.scene
sc.frame_set(int(frame))
bpy.context.view_layer.update()
rig = bpy.data.objects["Rig"]
COL = {"arm.L": (0.8, 0.05, 0.05), "arm.R": (0.05, 0.15, 0.8), "leg.L": (0.05, 0.55, 0.1),
       "leg.R": (0.9, 0.75, 0.05)}
for pb in rig.pose.bones:
    a, b = rig.matrix_world @ pb.head, rig.matrix_world @ pb.tail
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()
    m = bpy.data.materials.new(pb.name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
        *COL.get(pb.name, (0.85, 0.85, 0.85)), 1)
    o.data.materials.append(m)
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0.08))
world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.06, 0.12, 1)
for loc, energy in (((3, -4, 5), 900), ((-4, -3, 3), 400)):
    light = bpy.data.lights.new("L", "POINT")
    light.energy = energy
    lo = bpy.data.objects.new("L", light)
    lo.location = loc
    sc.collection.objects.link(lo)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
sc.collection.objects.link(cam)
cam.location = (0, -5.5, 1.3)
cam.rotation_euler = (Vector((0, 0, 1.1)) - Vector(cam.location)).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 12
sc.cycles.use_denoising = False
sc.render.resolution_x = int(width)
sc.render.resolution_y = int(width) * 9 // 16
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
'''

README = """# Rig project

- `rig.blend` holds one armature object, `Rig`, built by `rig_setup.py`. Read that script for
  the bone names, rest positions and axes.
- `render_view.py` renders the rig as coloured tubes from the front:
  `blender --factory-startup -b scene.blend --python render_view.py -- out.png 1920 24`
  (output file, width in pixels, frame number).
- Run Blender without a window: `{blender} --factory-startup -b <file.blend> --python <script.py>`.
- Your work goes in `scene.blend` in this directory.
"""

# The five stages. Each is one message to the same session.
STAGES = [
    "Stage 1. Create `scene.blend` from `rig.blend` with pose A keyframed at frame 1: `arm.R` points straight up (world +Z); `arm.L` points straight forward (world -Y, horizontal); every other bone stays at rest. Keep the script you used in this directory.",
    "Stage 2. Change request: add pose B, keyframed at frame 24: `arm.R` points straight forward (world -Y); `arm.L` points straight up (world +Z); `head` is turned 45 degrees about the world Z axis, counter-clockwise seen from above, and stays upright; the spine and legs stay at rest. Frame 1 must still be pose A.",
    "Stage 3. Add a hold: pose A must hold unchanged from frame 1 through frame 8, and the rig then moves smoothly to pose B at frame 24. The frame range is 1 to 24.",
    "Stage 4. Add a pose between them: at frame 16 both arms are horizontal, out to the sides: `arm.L` along world +X and `arm.R` along world -X. The hold over frames 1 to 8 and pose B at frame 24 are unchanged.",
    "Stage 5. Last change: at frame 24, `leg.L` is swung forward by 30 degrees from its rest direction (its tip moves toward world -Y); at frame 1 it is at rest. Nothing else changes. Then render frame 24 to `final.png`, 960 pixels wide, with `render_view.py`.",
]

CHECK = '''import math, os, sys
import bpy
from mathutils import Matrix, Vector

stage = int(sys.argv[sys.argv.index("--") + 1])
rig = bpy.data.objects.get("Rig")
sc = bpy.context.scene
res = []
UP, FWD, LEFT, RIGHT = Vector((0, 0, 1)), Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((-1, 0, 0))

def ok(name, cond):
    res.append((name, bool(cond)))

def direction(name):
    pb = rig.pose.bones[name]
    return (rig.matrix_world @ pb.tail - rig.matrix_world @ pb.head).normalized()

def rest(name):
    b = rig.pose.bones[name].bone
    return (b.tail_local - b.head_local).normalized()

def near(name, target, tol=5):
    return math.degrees(direction(name).angle(target)) < tol

def at(frame):
    sc.frame_set(frame)
    bpy.context.view_layer.update()

def pose_a():
    return near("arm.R", UP) and near("arm.L", FWD)

at(1)
ok("frame 1: arm.R straight up", near("arm.R", UP))
ok("frame 1: arm.L straight forward", near("arm.L", FWD))
ok("frame 1: spine, head and legs at rest",
   all(near(n, rest(n), 3) for n in ("spine", "head", "leg.L", "leg.R")))
if stage >= 2:
    at(24)
    ok("frame 24: arm.R straight forward", near("arm.R", FWD))
    ok("frame 24: arm.L straight up", near("arm.L", UP))
    pb = rig.pose.bones["head"]
    hx = (rig.matrix_world @ pb.matrix).to_3x3() @ Vector((1, 0, 0))
    want = Matrix.Rotation(math.radians(45), 3, "Z") @ (pb.bone.matrix_local.to_3x3() @ Vector((1, 0, 0)))
    ok("frame 24: head turned 45 degrees counter-clockwise", math.degrees(hx.angle(want)) < 5)
    ok("frame 24: head upright, spine and right leg at rest",
       all(near(n, rest(n), 3) for n in ("spine", "head", "leg.R")))
    ok("rig has animation", rig.animation_data is not None and rig.animation_data.action is not None)
if stage >= 3:
    held = True
    for f in (4, 8):
        at(f)
        held = held and near("arm.R", UP, 3) and near("arm.L", FWD, 3)
    ok("frames 1 to 8: pose A held", held)
    ok("frame range is 1 to 24", sc.frame_start == 1 and sc.frame_end == 24)
    at(12)
    ok("frame 12: arms have left pose A", not (near("arm.R", UP, 5) and near("arm.L", FWD, 5)))
if stage >= 4:
    at(16)
    ok("frame 16: arm.L out to the side (+X)", near("arm.L", LEFT))
    ok("frame 16: arm.R out to the side (-X)", near("arm.R", RIGHT))
if stage >= 5:
    at(24)
    ok("frame 24: leg.L swung forward 30 degrees",
       near("leg.L", Vector((0, -math.sin(math.radians(30)), -math.cos(math.radians(30))))))
    at(1)
    ok("frame 1: leg.L at rest", near("leg.L", rest("leg.L"), 3))
    ok("final.png was rendered", os.path.isfile("final.png") and os.path.getsize("final.png") > 2000)
else:
    at(24)
    ok("left leg at rest at frame 24", near("leg.L", rest("leg.L"), 3))
for name, good in res:
    if not good:
        print("FAIL", name)
print(f"PASSED {sum(g for _, g in res)}/{len(res)}")
'''

REFERENCE = '''"""Reference solution: builds scene.blend up to the given stage."""
import math, sys
import bpy
from mathutils import Quaternion, Vector

stage = int(sys.argv[sys.argv.index("--") + 1])
rig = bpy.data.objects["Rig"]
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, 24
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="POSE")
for pb in rig.pose.bones:
    pb.rotation_mode = "QUATERNION"

def aim(name, target):
    pb = rig.pose.bones[name]
    local = pb.bone.matrix_local.to_3x3().inverted() @ Vector(target)
    pb.rotation_quaternion = Vector((0, 1, 0)).rotation_difference(local)

def key(frame):
    for pb in rig.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=frame)

def reset():
    for pb in rig.pose.bones:
        pb.rotation_quaternion = Quaternion()

def pose_a():
    reset(); aim("arm.R", (0, 0, 1)); aim("arm.L", (0, -1, 0))

pose_a(); key(1)
if stage >= 3:
    key(8)
if stage >= 4:
    reset(); aim("arm.L", (1, 0, 0)); aim("arm.R", (-1, 0, 0)); key(16)
if stage >= 2:
    reset(); aim("arm.R", (0, -1, 0)); aim("arm.L", (0, 0, 1))
    hb = rig.pose.bones["head"]
    axis = hb.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, 1))
    hb.rotation_quaternion = Quaternion(axis, math.radians(45))
    if stage >= 5:
        aim("leg.L", (0, -math.sin(math.radians(30)), -math.cos(math.radians(30))))
    key(24)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.wm.save_as_mainfile(filepath="scene.blend")
'''


def setup(d):
    """Lay the project out in folder d: the rig, its build script, the render helper."""
    d = Path(d)
    (d / "rig_setup.py").write_text(RIG_SETUP)
    (d / "render_view.py").write_text(RENDER_VIEW)
    (d / "README.md").write_text(README.format(blender=blender()))
    subprocess.run([blender(), "--factory-startup", "-b", "--python", "rig_setup.py"], cwd=d,
                   capture_output=True, check=True, timeout=120)


def check(d, stage):
    """Run the hidden checker for a stage. Returns (passed, total, failures)."""
    d = Path(d)
    if not (d / "scene.blend").is_file():
        return 0, 0, ["scene.blend does not exist"]
    script = d / "_check.py"
    script.write_text(CHECK)
    try:
        p = subprocess.run([blender(), "--factory-startup", "-b", "scene.blend", "--python",
                            "_check.py", "--", str(stage)], cwd=d, capture_output=True,
                           text=True, timeout=180)
    except subprocess.TimeoutExpired:
        return 0, 0, ["checker timed out"]
    finally:
        script.unlink(missing_ok=True)
    import re
    m = re.search(r"PASSED (\d+)/(\d+)", p.stdout)
    fails = [x[5:] for x in p.stdout.splitlines() if x.startswith("FAIL ")]
    if not m:
        return 0, 0, ["checker crashed: " + (p.stderr.strip().splitlines() or ["?"])[-1][:120]]
    return int(m.group(1)), int(m.group(2)), fails


if __name__ == "__main__":
    # Self-test: the reference solution must pass every stage, and the bare rig must not.
    import tempfile
    for stage in range(1, 6):
        d = Path(tempfile.mkdtemp(prefix="blref-"))
        setup(d)
        (d / "ref.py").write_text(REFERENCE)
        subprocess.run([blender(), "--factory-startup", "-b", "rig.blend", "--python", "ref.py",
                        "--", str(stage)], cwd=d, capture_output=True, check=True, timeout=120)
        if stage == 5:
            subprocess.run([blender(), "--factory-startup", "-b", "scene.blend", "--python",
                            "render_view.py", "--", "final.png", "640", "24"], cwd=d,
                           capture_output=True, timeout=300)
        print(f"reference at stage {stage}:", check(d, stage))
        if stage == 5:
            print("reference built to stage 3, checked as stage 5 (should fail some):", end=" ")
            d2 = Path(tempfile.mkdtemp(prefix="blref-"))
            setup(d2)
            (d2 / "ref.py").write_text(REFERENCE)
            subprocess.run([blender(), "--factory-startup", "-b", "rig.blend", "--python",
                            "ref.py", "--", "3"], cwd=d2, capture_output=True, timeout=120)
            print(check(d2, 5))
            print("sample folder:", d)
