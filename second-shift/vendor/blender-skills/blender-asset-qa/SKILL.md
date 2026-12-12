---
name: blender-asset-qa
description: "Диагностика дефектов модели по ракурсам"
license: MIT
---

# Диагностика дефектов модели по ракурсам

На копии сними одинаковые ракурсы с материалами, сеткой и плоским светом. Отдельно проверь зазоры век, пальцев, козырька и волос. Сравни исходную сетку с результатом стека модификаторов. Для каждого дефекта укажи кадр, скриншот до и после и оставшийся риск. Сравнивай пересечения с учётом умышленных контактов и скрытых участков.

## Выдержка из blender-asset-qa

Inspect one coherent asset at a time. Include parts whose contacts matter. Exclude unused high-poly sources, cages, cutters and alternate LODs. A book and its cover can be checked together. A row of unrelated props will produce meaningless separation reports.

| Finding | What to check before editing |
|---|---|
| `zfighting` | Locate same-facing overlapping planes. Remove duplicates, change the panel construction or give a decal deliberate clearance. |
| `back_to_back` | Opposite faces can be a valid contact. Delete only hidden surfaces whose removal will not open a required closed shell. |
| `floating` or `enclosed` | Check intended attachment, origin, parent and gap. Inspect the reported center and part from several angles. Separate eyes, buttons or internal parts can be valid. |
| `inside_out_islands` or `inconsistent_normals_edges` | Inspect winding, face orientation and internal walls. Correct the affected region and recheck tangents. |
| Boundary, non-manifold or wire edges | Distinguish an intentional open sheet from a hole or duplicate interior face. Inspect caps before filling. |
| Duplicate vertices, loose geometry or zero area | Find the smallest intentional gap before choosing a merge distance. Preserve authored seams, split normals and morphs. |
| Unapplied or negative scale | Check parent and armature transforms before baking. Mirrored transforms can change winding downstream. |
| Zero-area, missing or overlapping UVs | Check the active layer and whether the set is unique, tiled, mirrored or a lightmap. See `blender-retopology-uv`. |
| Empty material slot or missing image | Check face assignments, packed images and library-relative paths. Verify scalar maps and normal data are Non-Color. |
| Unweighted vertices or excessive influences | Inspect deform groups and the Armature modifier with `rig_check`. Confirm weights in extreme poses. |

Report concrete defects by object, measured size or triangle count, supported exceptions and residual uncertainty. If repair was requested, rerun on the **saved** result. For exported files use `blender-interchange-qa` as well.

Источник и изменения зафиксированы в [обзоре](../../README.md). [Лицензия](../LICENSE).
