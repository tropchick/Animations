# Вторая смена

[Первые 15 секунд со звуком](opening/opening.mp4) · [Восемь планов, сцена и проверка](opening/README.md) · [Фонограмма](opening/sound.wav)

[Актёрская проба](review/motion.mp4) · [Обзор 360°](review/spin.mp4) · [Сравнение с первой сборкой](review/comparison.png) · [Все кадры](review)

[Библия](docs/README.md) · [Статус и дефекты](docs/progress.md) · [Навык](../skills/cinematic-anime-3d/SKILL.md) · [Внешние инструменты](vendor/README.md)

## Этап 3 · ресторан

[Сцена Blender](restaurant/restaurant.blend) · [Галерея и инструкция](restaurant/README.md) · [День](restaurant/proof/Lane-day.png) · [Ночь](restaurant/proof/Lane-night.png) · [Герой у окна](restaurant/proof/Mirror-night.png)

Световые состояния выбираются кадрами 1 и 2. Зал сохранён без актёров. Герой добавляется отдельно для проверки масштаба и отражения.

## Проба героя

Рабочий дизайн на согласовании. В студии проверяем кожу, волосы, ткань и актёрскую реакцию. Огни за спиной выставлены для проверки тёплого и холодного света. Собрана отдельная проба вступления.

<img src="review/cover.png" width="300" alt="Ночной портрет"> <img src="review/reflection.png" width="395" alt="Поза двойника">

![Сверху первая версия, снизу вторая](review/comparison.png)

![Ракурсы героя](review/sheet.png)

[Кадр 21 из актёрской пробы](review/night.png) · [Проверка век крупно](review/eyelids.png) · [Проверка поворота](review/turn.png) · [Эскизы гостей](review/cast.png)

## Открытие в Blender 4.3.2

Сцены автономны. После открытия включить камеру через NumPad 0. Для проверки внешности выбрать Rendered или F12. На машине без поддержки встроенного шумоподавления рендер в Blender шумнее опубликованных кадров.

| Файл | Назначение |
|---|---|
| [hero.blend](hero.blend) | Мастер с нейтральным светом, дыханием, взглядом, морганием и поворотом головы, кадры 1–48 |
| [acting.blend](acting.blend) | Световая и актёрская проба с отдельными ключами рта и бровей. Камера 9∶16, 24 кадра/с. Для просмотра нажать пробел |
| [reflection.blend](reflection.blend) | Отдельная статическая поза отражения. Для проверки контакта кисти с лицом. Стекло и совмещение двух персонажей отложены |
| Coach, Arc, Wedge | Эскизы гостей до плеч. Остаются в версии 01 |

Управление героем

- В Outliner найти **Shift | Performer** и перейти в Pose Mode. Стороны .L и .R анатомические. Для изменений сохранять копию действия.
- Общий фокус регулирует **Focus • world**. Глаза направлены локальной осью −Y на этот объект. Если меняете взгляд в конкретном кадре, поставьте ключ позиции цели.
- На меше **Shift** есть 34 формы поверх Basis. Ключи моргания стоят на кадрах 10–16. Волоски бровей и ресницы следуют за формами лица через драйверы. Не обнулять все animation_data при удалении действия.
- Для речевой пробы начать с mouth-open в диапазоне 0,1–0,35 и mouth-part-later до 0,25. Избегать одновременных экстремальных значений. Нижние зубы, дёсны и язык следуют за открытием рта. Подъём кончика языка регулирует ключ Tip lift на Mandible | Tongue. Набор визем и синхронизация по звуку ещё требуют работы.

## Воспроизведение из second-shift

Для сборки модели нужен Blender 4.3.2. Для готовых превью дополнительно нужны FFmpeg с libx264 и oidnDenoise 2.5.1 из [Open Image Denoise](https://github.com/RenderKit/oidn/releases/tag/v2.5.1) в PATH. Проверенный Linux x86_64 tar.gz имеет SHA256 743c3e2aff8c220d5d70fe6cb970fb3d36f2702d2693c61d1d148e404cf37cd6. Для контактных листов нужны ImageMagick 7 и доступный коммит 1ee0fba. Повторная сборка перезаписывает одноимённые файлы. Сохраните изменения художника в отдельных копиях.

```bash
mkdir -p review
ALL=1 blender -b --python-exit-code 1 -P src/hero.py
blender -b --disable-autoexec hero.blend --python-exit-code 1 -P src/acting.py
blender -b --disable-autoexec acting.blend --python-exit-code 1 -P src/test_take.py
WIDTH=500 SPP=14 blender -b --disable-autoexec hero.blend --python-exit-code 1 -P src/reflection.py
GUIDED=1 SPP=9 blender -b --disable-autoexec hero.blend --python-exit-code 1 -P src/review.py -- head body check eye moods
GUIDED=1 WIDTH=540 SPP=18 blender -b --disable-autoexec hero.blend --python-exit-code 1 -P src/review.py -- cover
bash src/movies.sh take spin
bash src/sheets.sh
```

Пробы запускаются от hero.blend. В src/studio.py хранятся свет и ключи актёрской пробы. Скрипт src/acting.py сохраняет их в отдельную сцену, включая ключи дистанции фокуса. В режиме GUIDED=1 src/finish.py обрабатывает линейный результат Cycles с проходами альбедо и нормалей до преобразования AgX. Не применять дополнительное шумоподавление к этим PNG. При отсутствии oidnDenoise можно убрать GUIDED для получения обычных кадров из src/review.py. Отключите GUIDED при запуске скриптов для старых бюстов.

Проверки

```bash
blender -b --factory-startup --python-exit-code 1 -P src/test_rig.py
blender -b --disable-autoexec hero.blend --python-exit-code 1 -P src/test_face.py
blender -b --disable-autoexec hero.blend --python-exit-code 1 -P ../skills/cinematic-anime-3d/scripts/audit.py -- /tmp/audit.json --frames 1 12 20 48
```

В Git храним сжатые сцены, исходные данные, сценарии и превью. Промежуточные последовательности кадров остаются во временных каталогах.

## Источники и права

В assets включены данные [MakeHuman](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data) по [CC0](assets/LICENSE.ASSETS.md). Авторы указаны в заголовках файлов. Это базовая сетка HM08, три макроформы, формы лица, описание суставов и веса. [Карта кожи и происхождение](assets/skin/README.md). Исходный код MakeHuman не используется. Изменены пропорции лица и созданы материалы, глаза, волоски, зубные дуги, язык, одежда, причёска, скелет на основе суставов, привязки и анимация. Лицензии сторонних навыков указаны отдельно в vendor.
