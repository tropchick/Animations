---
name: blender-character-rigging
description: "Проверка скелета и весов на контрольных позах"
license: MIT
---

# Проверка скелета и весов на контрольных позах

Сохрани копию сцены и отдельный Action для теста по таблице ниже. Сравни центры вращения локтей, коленей и основания большого пальца спереди и сбоку. Выбери позу удержания пакета и затем разожми пальцы по очереди. Отметь кости, которых нет, и непроверенные движения. Проверь сумму деформирующих весов и вершины без влияний на каждом слое одежды.

## Выдержка из blender-character-rigging

Identify the working skeleton, deform skeleton, rest pose and target profile. Reuse an existing rig when the job is weight repair or animation. Generating a new skeleton changes how meshes, constraints and actions refer to bones.

| Pose | Inspect | Typical correction |
|---|---|---|
| 1, rest | Double transforms or detached clothing | Check parent inverse, scale and Armature modifier order |
| 10, arms raised | Shoulder collapse, moving chest | Spread clavicle and upper-arm influence across support loops |
| 20, elbows bent | Creasing, forearm twist | Adjust outer bend falloff, twist distribution or a corrective |
| 30 and 40, knee lift and crouch | Pinched knee, hip volume, feet | Move the pivot and refine the thigh-to-pelvis transition |
| 50, torso and head turn | Neck shear and sliding accessories | Check spine roll and rigid attachment weights |

- Drive correctives from local joint rotation where needed. Verify zero influence at rest, full influence at the extreme and interpolation between. Recreate drivers in the destination or bake supported channels.

Источник и изменения зафиксированы в [обзоре](../../README.md). [Лицензия](../LICENSE).
