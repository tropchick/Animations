---
name: blender-interchange-qa
description: "Сверка скелета и мимики после экспорта"
license: MIT
---

# Сверка скелета и мимики после экспорта

Импортируй GLB в пустую сессию. Сравни масштаб в метрах, кости, число ненулевых влияний, названия ключей и длительность клипа. Сопоставь исходник и импорт в одной позе, на сгибе локтя и в момент смыкания век. Для проверки между разными FPS сверяй время в секундах. Сохрани парные изображения и отметь различия материалов.

## Выдержка из blender-interchange-qa

A rig with swapped bone weights can pass a rest-pose check. Include a pose in which the joint bends and any frame with an active facial expression. Use a single take with aligned start times. For a short clip, sample every frame.

| Symptom | Next check |
|---|---|
| All axes differ by 100× | Compare source unit scale with exporter unit metadata and importer settings before applying any scale. |
| X and Y swap or height becomes depth | Check forward/up conversion and the reference frame. |
| Extra or missing geometry | Compare the explicit source list, export children, hidden LODs, collection visibility, modifiers and instances. |
| Rest pose passes, motion drifts | Check clip selection, frame rate, key offsets, root transforms and deform weights at the worst frame. |
| Missing skin or morph | Inspect deform groups and the Armature modifier. Check whether applying other modifiers discarded shape keys. |
| Correct Blender re-import, wrong engine result | Reproduce in the target importer and check its version, compression support, material conventions and retargeting. |

Report the checked file, counts, tolerance, actual dimensions, failed requirements and which importer was used. When only Blender was tested, leave engine acceptance open.

Источник и изменения зафиксированы в [обзоре](../../README.md). [Лицензия](../LICENSE).
