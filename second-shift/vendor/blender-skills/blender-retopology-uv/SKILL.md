---
name: blender-retopology-uv
description: "Петли лица и UV при подготовке к мимике"
license: MIT
---

# Петли лица и UV при подготовке к мимике

Проверь сетку до создания мимических ключей. Зафиксируй порядок вершин. Назначь тестовую сетку с цифрами, проверь растяжение на веках и губах при моргании и улыбке. Запиши плотность в пикселях на метр для лица и рук. Для квадратной текстуры умножь разрешение по стороне на квадратный корень отношения площади UV к площади поверхности в м². Проверь мелкие острова отдельно.

## Выдержка из blender-retopology-uv

Choose a topology target from the final use. Preserve the high-poly source until the low mesh has passed deformation, texture and silhouette checks. A successful remesh establishes a starting surface.

Build concentric rings around the eyes and mouth. Route the cheek loop around the mouth corner. At elbows and knees, support the bending crease and allow enough loops on the stretching side. Place poles away from curvature peaks. Judge the loops in stress poses before committing to a bake.

- For hard-surface tangent-space bakes, split UVs at intentional hard shading edges. Place additional cuts on undersides and occluded sides. Inspect softer shading splits separately.

Источник и изменения зафиксированы в [обзоре](../../README.md). [Лицензия](../LICENSE).
