---
name: blender-compositing
description: "Сравнение композита, отражений и цветовых преобразований"
license: MIT
---

# Сравнение композита, отражений и цветовых преобразований

В Blender 4.3 проверь путь Render Layers → Composite и отдельно Viewer. Сохрани исходный EXR. Отдели маску стекла от самостоятельного прохода двойника. Проверь перекрытия у края пальца, блики и альфа-канал. Отключай по одному узлу и сравнивай один кадр. Применяй преобразование для дисплея один раз при выпуске копии. Сверь повторный рендер после открытия сцены.

## Выдержка из blender-compositing

Start with the intended deliverable. A graded still, a transparent layer and a multilayer EXR for another compositor need different outputs. Preserve a scene-linear master when the grade will be revised. Use `blender-rendering` for sampling, view transforms and encoding.

Inspect a before/after pair at matched exposure and display transform. Check corners, dark edges, clipped highlights and alpha. For animation, compare a dim frame, a peak highlight and the frames on either side of a cut. Restore or bypass the named effect to isolate artifacts.

For EXR handoff, enable only the requested passes on the correct view layer. Inspect the written channel list and sample values. Keep depth, normals and masks as data. A display transform baked into a plate and then applied again to the final image changes the match. A beauty PNG alone cannot verify the other passes.

Источник и изменения зафиксированы в [обзоре](../../README.md). [Лицензия](../LICENSE).
