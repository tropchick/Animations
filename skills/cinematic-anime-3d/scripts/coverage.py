"""Fixed-light camera coverage from a disposable Blender session."""
import argparse
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector


def coverage(scene, target, height, front, count, output, frame, size):
    scene.frame_set(frame)
    lens, sensor = 80, 36
    distance = lens * height / sensor
    data = bpy.data.cameras.new('Review')
    data.lens = lens
    data.sensor_fit = 'HORIZONTAL'
    data.sensor_width = sensor
    data.clip_start = distance / 100
    data.clip_end = max(distance*20, 100)
    camera = bpy.data.objects.new('Review', data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    render = scene.render
    render.resolution_x = render.resolution_y = size
    render.resolution_percentage = 100
    render.pixel_aspect_x = render.pixel_aspect_y = 1
    render.use_border = False
    render.use_sequencer = render.use_compositing = False
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGBA'
    render.use_file_extension = True
    output.mkdir(parents=True, exist_ok=False)
    for i in range(count):
        theta = math.radians(front + 360*i/count)
        offset = Vector((math.sin(theta), -math.cos(theta), 0)) * distance
        camera.location = Vector(target) + offset
        camera.rotation_euler = (-offset).to_track_quat('-Z', 'Y').to_euler()
        render.filepath = str(output / f'view-{i:04d}.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--target', type=float, nargs=3, required=True)
    parser.add_argument('--height', type=float, required=True)
    parser.add_argument('--front', type=float, default=0)
    parser.add_argument('--count', type=int, default=8)
    parser.add_argument('--size', type=int, default=512)
    parser.add_argument('--frame', type=int, default=bpy.context.scene.frame_start)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if args.count < 1 or args.height <= 0 or args.size < 4:
        parser.error('Invalid count, height or resolution')
    coverage(bpy.context.scene, args.target, args.height, args.front,
             args.count, args.output.resolve(), args.frame, args.size)
