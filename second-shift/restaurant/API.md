# Построение сцены в Blender

Функции из `kit.py` работают в метрах. Цвета задаются в sRGB для HEX и в линейном RGB для кортежей. Геометрия создаётся без родителя в активной коллекции. Углы указаны в радианах.

```python
from kit import *
mat(name, color, rough=.5, metal=0, emit=0, bump=0, scale=100) # color HEX string sRGB e.g. '#e0ab25' OR tuple LINEAR; emit strength day constant, bump relief m. Returns bpy material
box(name, loc, size, material, bevel=0, rot=(0,0,0)) # XYZ dimensions m, XYZ Euler radians
cyl(name, loc, radius, depth, material, bevel=0, rot=(0,0,0), n=32) # axis Z
ball(name, loc, radii, material, n=20) # radii tuple
line(name, points, radius, material, cyclic=False) # POLY
mesh(name, verts, faces, material, smooth=False, bevel=0)
label(name, text, loc, size, material, rot=(pi/2,0,0), align='CENTER') # faces -Y, font DejaVu Sans Bold
area(name, loc, target, power, color, size, height=None) # W, linear tuple or hex
collection(name) # change active kit collection, optional. Use unique English names prefixed with module.
night(socket,day_value,night_value) # keyframe socket.default_value frame 1 / 2. use for emission. Scene set to day(1) & night(2). For lamps: switch(obj.data,'energy',day_value,night_value)
```
