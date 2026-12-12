# Вторая смена · пробы персонажей 01

[Библия](docs/README.md) · [Статус и дефекты](docs/progress.md) · [Новый навык](../skills/cinematic-anime-3d/SKILL.md) · [Разбор внешних инструментов](vendor/README.md)

![Ракурсы героя](review/sheet.png)

[Поворот головы](review/motion.mp4) · [Круговой обзор](review/spin.mp4) · [Все кадры](review)

![Ночная проба](review/night.png)
![Поза отражения](review/reflection.png)
![Эскизы гостей](review/cast.png)

## Открытие

Открыть hero.blend в Blender 4.3.2, камера NumPad 0, кадры 1–48. В Outliner найти Shift | Performer и перейти в Pose Mode. Стороны .L и .R анатомические. Для взгляда выбрать пару Gaze, менять локальное вращение X и Z. На меше Shift в Object Data Properties есть 34 формы поверх Basis. Моргание с ключами на кадрах 10–16. Для работы над новой сценой сделать копию действия. В reflection.blend отдельно выставлен жест, без стекла. Coach, Arc и Wedge — обрезанные по плечам эскизы с независимыми файлами.

## Сборка из second-shift

Модели автономны, без сетевых обращений. Повторная сборка перезаписывает соответствующие файлы. Сохранить ручные правки в отдельных копиях. Для очистки шума нужен Python 3 с NumPy и Pillow, а также oidnDenoise 2.5.1 из [Open Image Denoise](https://github.com/RenderKit/oidn/releases/tag/v2.5.1) в PATH. Проверенный Linux x86_64 tar.gz имеет SHA256 743c3e2aff8c220d5d70fe6cb970fb3d36f2702d2693c61d1d148e404cf37cd6. Для MP4 нужен FFmpeg с libx264.

```bash
mkdir -p review
blender -b --factory-startup --python-exit-code 1 -P src/test_rig.py
ALL=1 blender -b --python-exit-code 1 -P src/hero.py
blender -b hero.blend --python-exit-code 1 -P src/reflection.py
for k in 0 1 2; do CAST=$k blender -b -P src/hero.py; done
SPP=12 blender -b hero.blend -P src/review.py -- head body moods check
SPP=32 blender -b hero.blend -P src/review.py -- night
python src/denoise.py review/{front,profile,three,detail,full,back,hand-1,hand1,smile,alarm,frown,blink,turn,night,reflection,Coach,Arc,Wedge}.png
bash src/movies.sh
blender -b --disable-autoexec hero.blend --python-exit-code 1 -P ../skills/cinematic-anime-3d/scripts/audit.py -- /tmp/audit.json --frames 1 12 20 48
```

Сборные листы sheet и cast сделаны утилитой montage из отдельных PNG. В Git храним сжатые сцены (до 5 МиБ каждая), исходные данные, сценарии и превью. Промежуточные последовательности кадров остаются во временных каталогах.

## Источники и права

В assets включены только данные [MakeHuman](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data) по [CC0](assets/LICENSE.ASSETS.md). Авторы указаны в заголовках файлов. Это базовая сетка HM08, три макроформы, формы лица, описание суставов и веса. Исходный код MakeHuman не используется. Изменены пропорции нижней челюсти, созданы материалы, процедурная окраска, отдельные глаза, одежда, пряди, скелет на основе суставов, привязки и анимация. Лицензии сторонних навыков указаны отдельно в vendor.
