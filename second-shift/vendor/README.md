# Внешние навыки «Второй смены»

Проверка 12 декабря 2026 года. Здесь 17 сокращённых навыков для явного чтения по задаче. Выбери ссылку ниже и прочти соответствующий SKILL.md. Это локальные адаптации внутри проекта. Они не меняют общие навыки репозитория и не требуют установки в профиль агента.

## Происхождение и границы проверки

| Репозиторий и проверенная ревизия | Что включено | Права и совместимость |
|---|---|---|
| [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills/tree/ab56338e2c785a959d99fbaf31424e3dbae301fd/skills) | Выдержки из 11 одноимённых SKILL.md и локальные инструкции к Blender 4.3.2 | [MIT](blender-skills/LICENSE). Автор поддерживает автоматизацию для 5.2 LTS и 5.3. Удалены команды, требующие его runner, и инструкции для несовместимого API. |
| [jtydhr88/screenwriting-skills](https://github.com/jtydhr88/screenwriting-skills/tree/81110874ee98d4415f86efb8310e06b0e778e2d9/plugins/screenwriting/skills) | Пять русских адаптаций рабочих процедур из одноимённых навыков для серий по 2–3 минуты | [MIT](screenwriting-skills/LICENSE) с оговорками [NOTICE](screenwriting-skills/NOTICE). Не включены чужие цитаты, переводы произведений и справочные подборки. Без программных зависимостей. |
| [CloudAI-X/threejs-skills](https://github.com/CloudAI-X/threejs-skills/tree/0e181866f095b5f06d005133876e926515390d95/skills/threejs-animation) | Раздел Playing glTF Animations с добавленным импортом THREE и локальными проверками | [MIT](threejs-skills/LICENSE). Пример для three r186 и addons одной версии. Предпросмотр факультативен. |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes/tree/343639e854369240d9d1b2d4ce4421683cf323f6) | Изучены README, пакет shader-transitions, его зависимости и реестр шейдеров. Выводы ниже. | [Apache 2.0](https://github.com/heygen-com/hyperframes/blob/343639e854369240d9d1b2d4ce4421683cf323f6/LICENSE) в корне. Код, установщик, веб-ресурсы и плагины в проект не переносились. |

Проверка статическая. Сторонние скрипты не исполнялись, сборки и сетевые загрузки из примеров не запускались. Исполняемые файлы в комплект не входят. Показанный в Markdown код Three.js предполагает локальный доверенный GLB и готовую сцену. При обновлении сверить ревизию, лицензию, изменения инструкций, сетевые обращения и зависимости заново. Для сверки локального снимка выполнить из этого каталога `sha256sum -c SHA256SUMS`.

## Выбор навыка

- **База персонажа.** [Петли и UV](blender-skills/blender-retopology-uv/SKILL.md) → [скелет](blender-skills/blender-character-rigging/SKILL.md) → [мимика](blender-skills/blender-facial-shapekeys/SKILL.md).
- **Силуэт и движение.** [Волосы](blender-skills/blender-hair-grooming/SKILL.md), [одежда](blender-skills/blender-clothing/SKILL.md), [симуляция](blender-skills/blender-simulation/SKILL.md).
- **Изображение.** [Стилизация](blender-skills/blender-stylized-npr/SKILL.md), [композитинг](blender-skills/blender-compositing/SKILL.md).
- **Дополнительные проверки.** Для зазора века, срезанного козырька и пропавшего при переносе морфа нужны разные тесты. Добавлены [контроль геометрии](blender-skills/blender-asset-qa/SKILL.md), [контроль границ кадра](blender-skills/blender-camera-framing/SKILL.md), [повторный импорт](blender-skills/blender-interchange-qa/SKILL.md). [Three.js](threejs-skills/threejs-animation/SKILL.md) пригодится, если появится веб-просмотр.
- **Сценарная комната.** [Библия](screenwriting-skills/sw-series-engine-bible/SKILL.md), [структура](screenwriting-skills/sw-series-structure/SKILL.md), [биографии](screenwriting-skills/sw-character-bio/SKILL.md), [конфликт](screenwriting-skills/sw-character-conflict/SKILL.md), [диалог](screenwriting-skills/sw-dialogue/SKILL.md). Все пробы в навыках подчинены решениям из [документации сериала](../docs/README.md).

## Где применять HyperFrames

HyperFrames задаёт монтаж HTML-сцен по времени, захватывает кадры в Chromium через Puppeteer и кодирует FFmpeg. В README заявлены Node.js от 22.19 и FFmpeg. Обнаружены Node 24.22.3, Chromium и FFmpeg. CLI HyperFrames в PATH не обнаружен. Для [shader-transitions](https://github.com/heygen-com/hyperframes/tree/343639e854369240d9d1b2d4ce4421683cf323f6/packages/shader-transitions) версии 0.10.37 нужны GSAP и WebGL, в зависимостях есть html2canvas. Доступность WebGL в целевом браузере и условия конкретной версии GSAP предстоит проверить до подключения. Без WebGL переход может пройти без эффекта.

| Задача | Предлагаемая проба | Критерий |
|---|---|---|
| Смена реальности | Свести два уже отрендеренных плана через domain-warp | Линии архитектуры совпадают на концах перехода. Если нужно раскрыть скрытые поверхности, анимировать геометрию в Blender. |
| Резонанс | Проверить chromatic-split на пике, ограничить область маской в композиторе | Нет цветной каймы на коже в соседних спокойных кадрах. |
| Аномалия | Сравнить ripple-waves с локальным смещением UV в композиторе | Волна не задевает объекты перед источником. При перекрытиях нужны маски глубины. |
| Отражение | Независимый дубль скелета и отражённая камера или отдельная сцена за стеклом в Blender. В посте допустим только дополнительный блик. | Пакет остаётся в обеих руках, палец касается губ только у двойника. |

Для первой пробы взять нейтральные тестовые рендеры. Сравнить вариант без эффекта и 12 кадров перехода при 24 кадрах/с. Проверить начало, середину и конец после повторного перехода к тем же кадрам, направление альфы, цвет и число кадров после кодирования. Оставить один основной монтажный таймлайн. Если пригодится Remotion, включать в него готовую вставку без повторного пересчёта времени. Пока достаточно Blender Compositor и FFmpeg. Тест HyperFrames не проведён.
