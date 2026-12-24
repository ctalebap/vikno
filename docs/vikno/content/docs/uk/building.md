---
title: Збирання з коду
description: Як зібрати прошивку Vikno і запустити застосунок із копії проєкту.
---

Вам потрібні Windows, Python 3.11 або новіший, Node.js і
[PlatformIO](https://platformio.org/). У теці проєкту виконайте:

```powershell
python -m pip install -r tools/requirements-tray.txt
.\tools\build-dashboard.ps1
```

Скрипт оновить запаковану сторінку налаштувань, виконає перевірки й збере
`.pio/build/smalltv_dashboard/firmware.bin`. Завантажте цей файл на годинник на
вкладці **Система** або доручіть скрипту перевірити годинник, встановити прошивку і
перезапустити застосунок:

```powershell
.\tools\deploy-dashboard.ps1 -Clock smalltv.local -ExpectedHostname smalltv -CheckOnly
.\tools\deploy-dashboard.ps1 -Clock smalltv.local -ExpectedHostname smalltv
```

Спершу приберіть пароль годинника: скрипт не вміє входити з паролем.

Після змін запустіть тести Vikno. Додайте `--firmware`, щоб також зібрати й
перевірити прошивку годинника:

```powershell
python tools/test_vikno.py
```

Щоб запустити застосунок без встановлення, закрийте вже встановлений і виконайте:

```powershell
python tools/metertray.py --clock smalltv.local --claude
```

Як усе влаштовано і чому саме так, описано в
[нотатках для розробників](https://github.com/ctalebap/vikno/blob/main/docs/vikno-development.md)
(англійською).
