"""The app's texts in the language of the clock, English or Ukrainian."""

UKRAINIAN = {
    "5h": "5 год",
    "7d": "7 дн",
    "{window} {used}% used": "{window}: {used}%",
    " (resets in {time})": " (оновлення через {time})",
    "{n}d": "{n} д",
    "{n}h": "{n} год",
    "{n}m": "{n} хв",
    "now": "мить",
    "Waiting for data": "очікування даних",
    "Last reading": "останні дані",
    "Usage unavailable": "дані недоступні",
    "Clock unreachable": "годинник недоступний",
    "Tray bars": "Смужки на значку",
    "Five-hour": "5-годинний ліміт",
    "Weekly": "Тижневий ліміт",
    "Higher usage": "Той, що використано більше",
    "Edit calendars": "Редагувати календарі",
    "Refresh all": "Оновити все",
    "Open clock settings": "Відкрити налаштування годинника",
    "Start with Windows": "Запускати разом із Windows",
    "Quit": "Вийти",
    "Day planner starting": "Запуск календаря",
    "Calendars: {n}": "Календарі: {n}",
    "No calendars": "Немає календарів",
    "events not readable: {n}": "непрочитаних подій: {n}",
    "Calendars: last good copy": "Календарі: остання вдала копія",
    "Check calendar links": "Перевірте посилання на календарі",
    "Forecast ready": "Прогноз готовий",
    "Forecast unavailable": "Прогноз недоступний",
    "Remove the clock's password once, so this app can read its location":
        "Один раз видаліть пароль годинника, щоб застосунок прочитав розташування",
    "Check clock settings or firmware": "Перевірте налаштування або прошивку годинника",
    "# One private HTTPS or webcal iCalendar link per line.":
        "# Приватні посилання iCalendar (HTTPS або webcal), по одному в рядку.",
    "# Optional: put your attendee address before the link, separated by a space.":
        "# За бажання вкажіть перед посиланням свою адресу учасника через пробіл.",
}
_current = "en"


def use(code):
    """Switch to a language of the clock. Any other code changes nothing."""
    global _current
    if code in ("en", "uk"):
        _current = code


def tr(text, **values):
    if _current == "uk":
        text = UKRAINIAN[text]
    return text.format(**values) if values else text
