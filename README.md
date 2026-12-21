# CastScreen

Простая Windows-программа, чтобы показывать экран Android на ПК и управлять телефоном
мышью и клавиатурой. Работает по USB и Wi‑Fi. **Без водяного знака** (в отличие от
бесплатной версии DouWan).

Внутри используется свободная утилита [scrcpy](https://github.com/Genymobile/scrcpy)
и `adb`. Ничего additional installing не требуется — готовую папку можно просто скопировать
на другой ПК.

## Возможности

- Зеркало экрана Android + управление (тапы, свайпы, ввод текста, хоткеи)
- USB и Wi‑Fi подключение
- Настройки разрешения, FPS, битрейта, звука
- Вкладки Devices / Graphics / Settings / Update, 3 языка, 5 цветовых тем
- Кнопка BLUR ON/OFF для демонстрации (размытие экрана телефона)
- Сворачивание в системный трей (кнопка «×» скрывает окно, не закрывая программу)
- Подсказка и быстрое отключение управления при ошибке `INJECT_EVENTS` (например, в играх)
- Кнопка «Проверить обновления» — скачивает новый релиз с GitHub и перезапускается

## Быстрый старт

1. Скачай `CastScreen-v1.5.zip` из раздела [Releases](../../releases).
2. Распакуй в любую папку и запусти `CastScreen.exe`.
3. На телефоне включи «Режим разработчика» и «Отладку по USB», подключи кабелем,
   подтверди запрос «Разрешить отладку».
4. В программе нажми «Обновить» → выбери устройство → «Начать показ».

Подробная инструкция лежит в `README.txt` внутри архива.

## Сборка из исходников

Нужен Python 3.12+:

```bat
pip install pyinstaller pystray pillow
python make_icon.py
python -m PyInstaller --noconfirm --onedir --windowed --name CastScreen --clean ^
  --hidden-import=pystray --hidden-import=PIL --hidden-import=PIL.Image app.py
```

Затем скопируй папку `vendor` (scrcpy + platform-tools), `castscreen.ico`,
`README.txt` и `update_config.json` в `dist\CastScreen`.

## Обновления

Файл `update_config.json` рядом с exe:

```json
{ "owner": "ВЛАДЕЛЕЦ", "repo": "CastScreen" }
```

Кнопка «Проверить обновления» обращается к
`https://api.github.com/repos/<owner>/<repo>/releases/latest` и скачивает ZIP-ассет.

## Лицензия

Оболочка CastScreen — MIT. scrcpy и adb распространяются под лицензией Apache-2.0.
