"""Procedural Blender 4.3+ scene for the Painted Story 3D skill."""

import argparse
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector


FPS = 30
END_FRAME = 180
CONTACT = 103


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--frames", type=int, nargs="+", default=(37, 103, 161))
    parser.add_argument("--animation", action="store_true", help="Render every frame as PNG")
    parser.add_argument("--save-blend", action="store_true")
    parser.add_argument("--scale", type=int, default=65, choices=range(20, 101), metavar="20–100")
    parser.add_argument("--samples", type=int, default=12)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    if args.samples < 1:
        parser.error("--samples must be positive")
    if any(not 1 <= frame <= END_FRAME for frame in args.frames):
        parser.error(f"--frames must be within 1–{END_FRAME}")
    return args


def linear(rgb_hex):
    srgb = [int(rgb_hex[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb)


def paint(name, low, high, roughness=0.76, bump=0.045):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*linear(high), 1)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = roughness
    coordinates = nodes.new("ShaderNodeTexCoord")
    grain = nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 10
    grain.inputs["Detail"].default_value = 3
    links.new(coordinates.outputs["Object"], grain.inputs["Vector"])
    colors = nodes.new("ShaderNodeValToRGB")
    colors.color_ramp.elements[0].position = 0.2
    colors.color_ramp.elements[0].color = (*linear(low), 1)
    colors.color_ramp.elements[1].position = 0.8
    colors.color_ramp.elements[1].color = (*linear(high), 1)
    links.new(grain.outputs["Fac"], colors.inputs["Fac"])
    links.new(colors.outputs["Color"], shader.inputs["Base Color"])
    if bump:
        micro = nodes.new("ShaderNodeTexNoise")
        micro.inputs["Scale"].default_value = 95
        links.new(coordinates.outputs["Object"], micro.inputs["Vector"])
        relief = nodes.new("ShaderNodeBump")
        relief.inputs["Strength"].default_value = bump
        relief.inputs["Distance"].default_value = 0.025
        links.new(micro.outputs["Fac"], relief.inputs["Height"])
        links.new(relief.outputs["Normal"], shader.inputs["Normal"])
    return material


def palette():
    return {
        "concrete": paint("Wet slate", "243440", "536974", 0.35),
        "puddle": paint("Puddled slate", "2F4856", "4F7484", 0.23, 0),
        "wall": paint("Depôt wall", "364B53", "667879"),
        "steel": paint("Painted steel", "15323C", "38606A", 0.54),
        "rail": paint("Brushed rail", "2E3A4B", "83929B", 0.37),
        "cream": paint("Ivory lacquer", "9C8870", "C0A985"),
        "red": paint("Oxblood lacquer", "723D39", "AD644C"),
        "glass": paint("Cloudy coach glass", "396073", "6A9CAC", 0.3, 0),
        "coat": paint("Moss canvas", "344432", "788252"),
        "seam": paint("Raised canvas edge", "59633D", "93955D"),
        "skin": paint("Painted skin tones", "C08574", "E0A583", 0.7, 0.012),
        "nose": paint("Warm face accent", "AC675B", "DE9275"),
        "scarf": paint("Rust knitted scarf", "843B38", "C45E43"),
        "hat": paint("Indigo knit", "293450", "4D6189"),
        "dark": paint("Blue charcoal", "171D29", "363E52"),
        "trousers": paint("Charcoal twill", "262F3F", "4B5968"),
        "lens": paint("Amber glass", "AF4E21", "EFAD42", 0.31, 0),
        "lens-ring": paint("Amber lens ribs", "DD7B36", "F4C367", 0.42, 0),
        "rain": paint("Rain glints", "607887", "859EAC", 0.5, 0),
    }


def finish(obj, name, material, smooth=False):
    obj.name = name
    obj.data.materials.append(material)
    if smooth:
        for face in obj.data.polygons:
            face.use_smooth = True
    return obj


def box(name, at, size, material, radius=0.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    obj = bpy.context.object
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if radius:
        bevel = obj.modifiers.new("Soft tool edge", "BEVEL")
        bevel.width = radius
        bevel.segments = 2
        normals = obj.modifiers.new("Weighted face normals", "WEIGHTED_NORMAL")
        normals.keep_sharp = True
    return finish(obj, name, material)


def ellipsoid(name, at, size, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, location=at)
    obj = bpy.context.object
    obj.scale = size
    return finish(obj, name, material, smooth=True)


def cylinder(name, at, radius, depth, material, facing_front=True):
    rotation = (math.pi / 2, 0, 0) if facing_front else (0, 0, 0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=depth, location=at, rotation=rotation)
    obj = bpy.context.object
    bevel = obj.modifiers.new("Rounded rim", "BEVEL")
    bevel.width = min(0.013, depth / 3)
    bevel.segments = 2
    obj.modifiers.new("Weighted face normals", "WEIGHTED_NORMAL")
    return finish(obj, name, material)


def stroke(name, points, radius, material):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 2
    segment = data.splines.new("POLY")
    segment.points.add(len(points) - 1)
    for point, position in zip(segment.points, points):
        point.co = (*position, 1)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(material)
    return obj


def group(name, at=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location = at
    return obj


def attach(obj, parent):
    obj.parent = parent
    return obj


def move(obj, frame, location):
    obj.location = location
    obj.keyframe_insert("location", frame=frame)


def segment_pose(obj, start, end, thickness, frame):
    start, end = Vector(start), Vector(end)
    axis = end - start
    move(obj, frame, (start + end) / 2)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = axis.to_track_quat("Z", "Y")
    obj.keyframe_insert("rotation_quaternion", frame=frame)
    obj.scale = (*thickness, axis.length / 2 + 0.058)
    obj.keyframe_insert("scale", frame=frame)


def depot(p):
    box("Slate floor", (0, 2, -0.13), (28, 19, 0.25), p["concrete"])
    box("Rear wall", (0, 6.1, 2), (38, 0.4, 4.3), p["wall"])
    box("Brick course below windows", (0, 5.86, 0.71), (38, 0.22, 1.4), p["steel"])
    for x in (-14.7, -10.9, -7.1, -3.2, 0.5, 4.3, 8.1):
        box("Roof support", (x, 5.55, 2.1), (0.32, 0.42, 4.2), p["steel"])
        box("Tall frosted window", (x - 1.1, 5.83, 2.72), (1.72, 0.14, 1.83), p["glass"])
        box("Window divider", (x - 1.1, 5.74, 2.72), (0.07, 0.07, 1.84), p["steel"], 0.008)
    for z in (2.18, 3.14, 3.98):
        box("Long roof fascia", (0, 5.49, z), (38, 0.35, 0.12), p["steel"])
    for y in (2.03, 3.52):
        box("Wet rail", (0, y, 0.03), (21, 0.082, 0.06), p["rail"], 0.01)
    box("Old tram body", (-2.35, 3.02, 1.42), (6.70, 1.58, 1.90), p["cream"], 0.19)
    box("Tram skirt", (-2.35, 3.02, 0.79), (6.73, 1.61, 0.52), p["red"], 0.115)
    box("Shallow tram roof", (-2.35, 3.02, 2.42), (6.80, 1.69, 0.25), p["steel"], 0.09)
    for index in range(6):
        x = -4.98 + index * 0.98
        box("Black coach window seal", (x, 2.20, 1.72), (0.86, 0.08, 0.67), p["dark"], 0.06)
        box("Frost-blue coach window", (x, 2.145, 1.73), (0.75, 0.04, 0.55), p["glass"], 0.045)
        box("Coach mullion", (x + 0.07, 2.12, 1.73), (0.033, 0.025, 0.52), p["steel"], 0.005)
    for x in (-4.65, -0.08):
        cylinder("Wheel", (x, 2.32, 0.33), 0.31, 0.32, p["dark"])
    for x, y in ((-3.1, -0.8), (-1.6, 0.7), (0.42, -0.4), (2.8, 1.3), (3.4, -0.8)):
        puddle = ellipsoid("Still puddle", (x, y, -0.005), (1.10, 0.44, 0.01), p["puddle"])
        puddle.rotation_euler.z = x * 0.23
    box("Signal post", (0.94, 0.32, 1.03), (0.33, 0.27, 2.04), p["steel"], 0.043)
    box("Signal base", (0.94, 0.32, 0.12), (0.55, 0.5, 0.24), p["steel"], 0.035)
    box("Signal housing", (0.94, 0.10, 1.69), (0.63, 0.43, 0.65), p["steel"], 0.073)
    cylinder("Open socket", (0.94, -0.135, 1.69), 0.235, 0.072, p["dark"])
    cylinder("Socket center", (0.94, -0.176, 1.69), 0.103, 0.015, p["red"])
    for x in (0.701, 1.179):
        for z in (1.466, 1.914):
            cylinder("Brass fixing", (x, -0.13, z), 0.025, 0.025, p["cream"])


def rain(material):
    rng = random.Random(211)
    data = bpy.data.curves.new("Rain behind the work area", "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = 0.0032
    data.bevel_resolution = 0
    for layer in range(4):
        for _ in range(90):
            x = rng.uniform(-7, 8)
            y = rng.uniform(0.9, 4.75)
            z = rng.uniform(0, 4) + layer * 4
            length = rng.uniform(0.060, 0.136)
            spline = data.splines.new("POLY")
            spline.points.add(1)
            spline.points[0].co = (x, y, z, 1)
            spline.points[1].co = (x - 0.023, y, z - length, 1)
    obj = bpy.data.objects.new(data.name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(material)
    obj.driver_add("location", 0).driver.expression = "-0.012 * (frame - 1)"
    obj.driver_add("location", 2).driver.expression = "-0.065 * (frame - 1)"


def performer(p):
    for x, y in ((-0.98, 0.08), (-0.57, -0.14)):
        box("Boot", (x, y - 0.068, 0.12), (0.28, 0.43, 0.23), p["dark"], 0.076)
        box("Pale work sole", (x, y - 0.071, 0.045), (0.29, 0.44, 0.081), p["cream"], 0.028)
        box("Trouser leg", (x, y + 0.03, 0.46), (0.25, 0.30, 0.74), p["trousers"], 0.098)
    body = group("Coat pivot", (-0.79, 0.01, 0.84))
    coat = attach(box("Broad canvas body", (0, 0, 0.32), (0.67, 0.45, 0.72), p["coat"], 0.145), body)
    coat.rotation_euler.y = 0.03
    attach(box("Coat lower hem", (0, -0.024, 0.063), (0.63, 0.44, 0.12), p["seam"], 0.052), body)
    attach(box("Off-center placket", (0.04, -0.228, 0.33), (0.034, 0.025, 0.46), p["seam"], 0.009), body)
    for sign in (-1, 1):
        pocket = attach(box("Canvas patch pocket", (sign * 0.17, -0.231, 0.24), (0.19, 0.043, 0.15), p["seam"], 0.024), body)
        pocket.rotation_euler.y = sign * 0.16
    attach(ellipsoid("Rust scarf", (0.03, -0.005, 0.67), (0.249, 0.22, 0.128), p["scarf"]), body)
    attach(box("Scarf tail", (0.15, -0.224, 0.57), (0.11, 0.059, 0.224), p["scarf"], 0.035), body)
    head = attach(group("Look pivot", (0.046, -0.045, 0.91)), body)
    attach(ellipsoid("Face", (0, 0, 0), (0.228, 0.206, 0.269), p["skin"]), head)
    attach(ellipsoid("Nose", (0.015, -0.196, -0.006), (0.059, 0.067, 0.055), p["nose"]), head)
    for side in (-1, 1):
        attach(ellipsoid("Ear", (side * 0.208, -0.007, -0.017), (0.056, 0.035, 0.07), p["nose"]), head)
        attach(ellipsoid("Eye white", (side * 0.092, -0.174, 0.036), (0.055, 0.028, 0.031), p["cream"]), head)
        attach(ellipsoid("Pupil", (side * 0.092 + 0.017, -0.200, 0.036), (0.020, 0.013, 0.023), p["dark"]), head)
        attach(stroke("Bent eyebrow", [(side * 0.156, -0.168, 0.081), (side * 0.102, -0.192, 0.094), (side * 0.061, -0.194, 0.085)], 0.0105, p["dark"]), head)
    attach(stroke("Held smile", [(-0.049, -0.180, -0.104), (0.009, -0.191, -0.110), (0.063, -0.175, -0.096)], 0.009, p["scarf"]), head)
    attach(ellipsoid("Graphic knit cap", (-0.02, 0.016, 0.172), (0.246, 0.216, 0.163), p["hat"]), head)
    attach(ellipsoid("Rolled cap edge", (-0.012, 0.007, 0.128), (0.246, 0.218, 0.063), p["dark"]), head)
    for frame, angle in ((1, 0.18), (30, 0.28), (62, 0.42), (101, 0.49), (112, 0.33), (133, 0.22), (158, 0.08), (180, 0.16)):
        head.rotation_euler = (0.3 - angle * 0.45, angle * 0.17, angle)
        head.keyframe_insert("rotation_euler", frame=frame)

    upper = ellipsoid("Working upper sleeve", (0, 0, 0), (1, 1, 1), p["coat"])
    lower = ellipsoid("Working forearm", (0, 0, 0), (1, 1, 1), p["coat"])
    cuff = ellipsoid("Working cuff", (0, 0, 0), (0.092, 0.081, 0.092), p["seam"])
    hand = group("Working hand")
    attach(ellipsoid("Palm", (0, 0, 0), (0.103, 0.070, 0.111), p["skin"]), hand)
    for z in (-0.055, -0.019, 0.017):
        finger = attach(ellipsoid("Wrapped finger", (0.067, -0.048, z), (0.069, 0.041, 0.025), p["skin"]), hand)
        finger.rotation_euler.y = -0.19
    attach(ellipsoid("Thumb", (0.022, -0.059, 0.071), (0.045, 0.040, 0.062), p["skin"]), hand)

    free = ellipsoid("Relaxed sleeve", (-1.159, 0.014, 1.118), (0.139, 0.145, 0.328), p["coat"])
    free.rotation_euler.y = 0.17
    ellipsoid("Free mitten-shaped hand", (-1.20, -0.016, 0.88), (0.082, 0.060, 0.119), p["skin"])
    return body, upper, lower, cuff, hand


def practicals(p):
    lens = group("Removable lens assembly")
    attach(cylinder("Carrier collar", (0, 0.041, 0), 0.210, 0.105, p["rail"]), lens)
    attach(cylinder("Amber lens disc", (0, -0.028, 0), 0.184, 0.052, p["lens"]), lens)
    attach(cylinder("Amber inner lens", (0, -0.056, 0), 0.150, 0.016, p["lens-ring"]), lens)
    for index in range(-4, 5):
        z = index * 0.026
        width = 2 * math.sqrt(0.151**2 - z**2) - 0.009
        box_rib = box("Lens rib", (0, -0.069, z), (width, 0.011, 0.009), p["lens"], 0.004)
        attach(box_rib, lens)
    for material, intensity in ((p["lens"], 1.35), (p["lens-ring"], 2.4)):
        shader = material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Emission Color"].default_value = (*linear("FF961D"), 1)
        emission = shader.inputs["Emission Strength"]
        for frame, value in ((1, 0), (CONTACT, 0), (CONTACT + 5, intensity), (CONTACT + 10, intensity * 0.88), (180, intensity * 0.88)):
            emission.default_value = value
            emission.keyframe_insert("default_value", frame=frame)
    response = lamp("Amber spill", "POINT", (0.91, -0.47, 1.66), "FFAD57", 0)
    response.data.shadow_soft_size = 0.54
    for frame, energy in ((1, 0), (CONTACT, 0), (CONTACT + 5, 75), (CONTACT + 13, 58), (180, 58)):
        response.data.energy = energy
        response.data.keyframe_insert("energy", frame=frame)
    return lens


def animate_repair(figure, lens):
    body, upper, lower, cuff, hand = figure
    fitted = (0.94, -0.248, 1.69)
    poses = (
        (1, (-0.26, -0.37, 1.28), 0.00),
        (26, (-0.22, -0.40, 1.29), -0.025),
        (42, (-0.05, -0.43, 1.39), 0.085),
        (64, (0.29, -0.44, 1.50), 0.20),
        (79, (0.60, -0.44, 1.62), 0.29),
        (94, (0.89, -0.41, 1.68), 0.32),
        (CONTACT, fitted, 0.35),
        (112, fitted, 0.34),
        (121, fitted, 0.29),
        (137, fitted, 0.055),
        (156, fitted, -0.02),
        (180, fitted, 0.015),
    )
    for frame, position, lean in poses:
        move(lens, frame, position)
        x, y, z = position
        if frame <= 112:
            hand_at = (x - 0.169, y - 0.024, z - 0.082)
        elif frame == 121:
            hand_at = (x - 0.235, y - 0.082, z - 0.120)
        else:
            hand_at = (-0.26 + lean, -0.23, 0.99 + lean * 0.55)
        shoulder = (-0.50 + lean, -0.035, 1.38)
        elbow = ((shoulder[0] + hand_at[0]) / 2 + 0.027, -0.115, min(shoulder[2], hand_at[2]) - 0.19)
        segment_pose(upper, shoulder, elbow, (0.135, 0.144), frame)
        segment_pose(lower, elbow, hand_at, (0.110, 0.103), frame)
        move(cuff, frame, Vector(hand_at).lerp(elbow, 0.15))
        move(hand, frame, hand_at)
        move(body, frame, (-0.79 + lean * 0.83, 0.01, 0.84 - lean * 0.06))
        body.rotation_euler.y = lean * 0.34
        body.keyframe_insert("rotation_euler", frame=frame)


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def lamp(name, kind, at, color, energy, aim_at=None, size=6):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = linear(color)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = at
    if kind == "AREA":
        data.shape = "DISK"
        data.size = size
    if aim_at is not None:
        aim(obj, aim_at)
    return obj


def camera(scene, name, start, at, target, focal_length):
    data = bpy.data.cameras.new(name)
    data.lens = focal_length
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = at
    aim(obj, target)
    scene.timeline_markers.new(name, frame=start).camera = obj
    return obj


def build(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = END_FRAME
    scene.render.fps = FPS
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = args.samples
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = args.scale
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.world = bpy.data.worlds.new("Cool early evening")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (*linear("849BB6"), 1)
    background.inputs["Strength"].default_value = 0.38

    colors = palette()
    depot(colors)
    rain(colors["rain"])
    animate_repair(performer(colors), practicals(colors))
    lamp("Soft cold skylight", "AREA", (1, -2, 6), "B5D9FA", 880, (0, 0, 0), size=7.0)
    lamp("Cool rain rim", "AREA", (-1, 4, 5), "98CFF2", 2000, (0, 0.7, 1), size=5.0)
    lamp("Muted warm face fill", "AREA", (-3.1, -3.1, 3.3), "FFC491", 290, (-0.5, 0, 1.3), size=3.0)
    lamp("Tram platform light", "AREA", (-4.7, 1.2, 3.8), "FFD094", 260, (-3, 3, 0.5), size=2.2)

    scene.camera = camera(scene, "01  Medium · Read the task", 1, (0.18, -5.3, 2.22), (-0.09, 0, 1.27), 57)
    camera(scene, "02  Insert · Lens seats", 76, (1.21, -2.95, 2.16), (0.66, -0.16, 1.64), 100)
    camera(scene, "03  Wide · The signal holds", 124, (2.16, -8.1, 2.9), (-1.02, 0.7, 1.41), 34)
    return scene


def main():
    args = arguments()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    scene = build(args)
    scene.render.filepath = str(args.output / "signal-")
    if args.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(args.output / "signal.blend"))
    if args.animation:
        bpy.ops.render.render(animation=True)
    else:
        for frame in args.frames:
            scene.frame_set(frame)
            scene.render.filepath = str(args.output / f"signal-{frame:04d}.png")
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
