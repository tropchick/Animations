---
name: blender-simulation
description: "Проверка кэша ткани и столкновений"
license: MIT
---

# Проверка кэша ткани и столкновений

Для Blender 4.3 используй Cloth на рабочей копии. Закрепи фартук у пояса и лямок через группу вершин, поставь деформацию опоры до симуляции. Проверь начальное проникновение слоёв и движение на редкой сетке. Меняй один параметр за раз, фиксируя шаг времени. Выполни Bake в отдельный каталог для каждого варианта. Прогон таймлайна сам по себе не подтверждает сохранность кэша.

## Выдержка из blender-simulation

Establish the frame rate, scale, gravity direction, collision thickness and intended delivery. Check the starting geometry before solver tuning. Intersections, zero-area faces and rapidly moving thin colliders often dominate the result.

| Need | Approach |
|---|---|
| Falling rigid props | Rigid Body with simple moving colliders, then transform keys for export |
| A flag, fabric or drape | Classic Cloth with a pin group, collision surfaces and optional self-collision |

- For tunneling, compare travel per substep with wall thickness. Improve proxy thickness or increase substeps. For jitter, check collision margins, interpenetration, solver iterations and scale.

After a change to topology, simulation inputs, frame rate or range, rebuild the affected cache. Reopen a copy in a fresh process, jump directly to a middle frame and compare it with sequential playback. Report the cache location, actual baked interval and whether random-access playback was verified.

Источник и изменения зафиксированы в [обзоре](../../README.md). [Лицензия](../LICENSE).
