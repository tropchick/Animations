---
name: blender-stylized-npr
description: "Проверка стилизации лица в движении"
license: MIT
---

# Проверка стилизации лица в движении

Для этого проекта оставь физические материалы и плавные тени. Сделай две версии одного поворота головы с неизменной экспозицией. Во второй версии смягчи переход на щеке и проверь контровой свет на тёмных волосах. Оцени, сохраняются ли форма носа и толщина век. Откати правку, если блик скачет при повороте. Контуры и ступенчатый свет требуют отдельной художественной пробы.

## Выдержка из blender-stylized-npr

For a face with noisy bands, test custom normals transferred from a smooth proxy on a masked copy. Inspect eyelids, lips and the neck while turning the head. For manually drawn strokes, access `bpy.data.grease_pencils`, create a layer and frame, and call `drawing.add_strokes([point_count])` before setting point positions and radii.

Render a front view, three-quarter angle and motion sample at output size. Check highlights, outline breaks, unintended inner lines and silhouette contrast.

Источник и изменения зафиксированы в [обзоре](../../README.md). [Лицензия](../LICENSE).
