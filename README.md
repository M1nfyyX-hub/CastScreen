<p align="center">
  <img src="icon.png" alt="CastScreen" width="160">
</p>

# CastScreen 2.0

Одне вікно Windows для **дзеркаління екрана Android та iPhone** — без водяного знака
(на відміну від безкоштовного DouWan). Android — повне керування з ПК, iOS — показ
екрана через AirPlay.

## Можливості

- **Android**: дзеркало + керування (ЛКМ — тап, перетягування — свайп, колесо — прокрутка),
  USB та Wi-Fi, роздільна здатність / FPS / бітрейт / звук, «поверх усіх вікон»,
  показ дотиків, блюр екрана (демо-режим, тільки під час трансляції).
- **iPhone (iOS)**: дзеркало екрана через вбудований AirPlay-ресівер
  ([iphone-mirror-windows](https://github.com/0xCodez/iphone-mirror-windows), GPL-3.0) —
  без водяного знака, зі звуком. Центр керування → «Підключення до екрана» → CastScreen.
  Обмеження Apple: керування мишею для iPhone неможливе, DRM-відео показуються чорним.
- **Wi-Fi без введення IP**: сторінка «Підключення» → «ЗНАЙТИ ПО WI-FI»
  (авто-скан `adb mdns services` + автовмикання `tcpip 5555`).
- **CAST — транслювання вбудованою функцією Android**: спосіб підключення **CAST**
  на сторінках «Пристрої» і «Підключення» (Miracast, без кабелю і без ADB) —
  «НАЛАШТУВАННЯ ПК» відкриває «Проєктування на цей ПК», «ПРИЙМАЧ» запускає
  вбудований приймач бездротового дисплея Windows; далі на телефоні:
  Налаштування → Транслювати → назва цього ПК.
- **Окрема сторінка на кожен пункт меню**: Пристрої, Оновлення, Графіка,
  Керування, Звук, Підключення, Мова, Тема.
- **Дизайн**: «скло» (напівпрозорий iOS-стиль) або «матовий» — сторінка «Тема».
- **ANDROID | IOS** — перемикач у шапці вікна.
- **Лише одне вікно**: повторний запуск просто виводить на передній план уже
  відкриту програму.
- 3 мови: українська, русский, English; підказки (tooltip) на кожному елементі.
- Оновлення — вручну з GitHub (без авто-завантаження).

## Встановлення

1. Завантаж `CastScreen-v2.0.zip` з [Releases](../../releases).
2. Розпакуй у будь-яку папку і запусти `CastScreen.exe` (потрібна вся папка: `vendor/`
   містить scrcpy та adb).
3. Android: увімкни «Режим розробника» + «Отладку по USB», підключи кабель і підтверди дозвіл.
4. iPhone: та сама Wi-Fi мережа, що й ПК; перший запуск попросить доступ брандмауера
   для приватних мереж — дозволь.

## Збірка з джерел

Потрібен Python 3.12+:

```bat
pip install pyinstaller pystray pillow zeroconf cryptography av numpy sounddevice
python make_icon.py
python -m PyInstaller --noconfirm --onedir --windowed --name CastScreen --clean ^
  --hidden-import=pystray --hidden-import=PIL --hidden-import=PIL.Image ^
  --hidden-import=iphone_mirror --hidden-import=iphone_mirror.airplay ^
  --hidden-import=zeroconf --hidden-import=av --hidden-import=cryptography ^
  --hidden-import=numpy --hidden-import=sounddevice app.py
```

Потім скопіюй `vendor` (scrcpy + platform-tools), `castscreen.ico`, `README.txt`
і `update_config.json` у `dist\CastScreen`.

## Автооновлення

Файл `update_config.json` біля exe:

```json
{ "owner": "M1nfyyX-hub", "repo": "CastScreen" }
```

Програма перевіряє останній реліз через GitHub API і пропонує завантажити ZIP.

## Ліцензія

CastScreen — **GPL-3.0** (у v2.0 додано вбудований код
[0xCodez/iphone-mirror-windows](https://github.com/0xCodez/iphone-mirror-windows),
тому ліцензію змінено з MIT на GPL-3.0; текст ліцензії — у файлі `LICENSE`).
scrcpy та adb — Apache-2.0 / відповідні ліцензії їх авторів.
