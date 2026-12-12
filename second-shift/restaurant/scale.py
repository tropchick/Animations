"""Append the actor only in the temporary render session, looking east."""
from math import pi
import bpy
from pathlib import Path


def add_standin():
    source = Path(__file__).resolve().parents[1] / 'hero.blend'
    group = bpy.data.collections.new('QA · Scale only')
    bpy.context.scene.collection.children.link(group)
    mark = bpy.data.objects.new('Window · blocking', None)
    group.objects.link(mark)
    mark.location = (5.095, 1.5, .017)
    mark.rotation_euler.z = pi / 2
    with bpy.data.libraries.load(str(source), link=False) as (src, dst):
        dst.objects = [name for name in src.objects if not name.startswith(('Softbox', 'Camera'))]
    for obj in dst.objects:
        if obj is None or obj.type in {'LIGHT', 'CAMERA'}:
            continue
        group.objects.link(obj)
        if not obj.parent:
            obj.parent = mark
        for data in (obj, getattr(obj.data, 'shape_keys', None)):
            if data and data.animation_data:
                data.animation_data.action = None
    # Small bounced sources from glass and ceiling, confined to this still.
    import kit
    for name, pos, target, power, color, size in [
        ('Glass return', (5.51, 1.18, 1.91), (5, 1.5, 1.61), 12, '#aedaff', .42),
        ('Rim', (5.11, 2.19, 2.18), (5, 1.5, 1.54), 14, '#ffb55f', .38)
    ]:
        light = kit.area(name, pos, target, power, color, size)
        light.visible_glossy = False
