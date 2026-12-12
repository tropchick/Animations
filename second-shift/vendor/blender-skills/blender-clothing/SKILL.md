---
name: blender-clothing
description: "Проверка поло и фартука на деформациях"
license: MIT
---

# Проверка поло и фартука на деформациях

Определи порядок слоёв на нейтральной позе. Сравни группы весов ткани и тела по ближайшей поверхности. Проверь воротник при повороте головы, подмышку при подъёме руки, пояс и складки в наклоне за пакетом. При обнаружении дефекта запиши объект, кадр и участок. После исправления проверь по два соседних кадра с каждой стороны и задний ракурс.

## Выдержка из blender-clothing

Start with the unposed body and check the bind, scene scale and intended layer order. A shell extracted from the body suits a fitted garment. A coat, skirt or oversized sleeve needs a different silhouette, gravity folds and room to move. For loose garments use sewn panels or draping, then retopologize the result.

| Observation | Revision |
|---|---|
| Pokes through even at rest | Inspect flipped normals and local shell offset. Correct the pattern before smoothing weights. |
| Only fails when bending | Compare deformation weights with the body on both sides of the joint. Check modifiers and bind transforms. |
| Fails only on a body shape | Check the matching garment key, value and active driver. |
| Layers slide against one another | Use a shared deformation reference. Check adjacent layers as well as skin. |

Источник и изменения зафиксированы в [обзоре](../../README.md). [Лицензия](../LICENSE).
