---
name: blender-facial-shapekeys
description: "Моргание, мимика и подготовка визем"
license: MIT
---

# Моргание, мимика и подготовка визем

Сними лицо в нейтральном положении. На копии выставь каждый ключ отдельно в 0, 0.5 и 1. Сравни координаты с Basis, отметь смещение за пределами целевой области. Проверь сочетания сомкнутых век со взглядом вверх и улыбки с открытым ртом. Перемести контроллер челюсти и сверяй нижние зубы в профиль. Сохрани кадры контакта губ для М, Б и П. Пустой канал не засчитывай.

## Выдержка из blender-facial-shapekeys

First determine the facial control contract. Use a shape set for tracked expressions or lip sync, bones for rotations such as jaw and gaze, or a hybrid when the destination supports both. Confirm the neutral pose and left/right convention. Preserve vertex count and order once the keys exist.

- Confirm Basis, vertex correspondence and the intended neutral expression from front and profile views. Keep separate eyes, teeth and tongue aligned with the jaw and eye controls. Avoid duplicating jaw motion in both a bone and a morph.
- Work on one expression at a time with the rest neutral. `shape_key_add(from_mix=False)` starts from the reference shape. `from_mix=True` captures the current combination. Set new values explicitly, especially when authoring through bpy.
- A blink should follow the eyeball surface and close at the lid margin. Test gaze extremes. For lip closure check contact in profile and the corners at a moderate jaw opening.

Источник и изменения зафиксированы в [обзоре](../../README.md). [Лицензия](../LICENSE).
