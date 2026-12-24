// The words of the home page. Both languages have the same keys.

const en = {
  lang: 'en', path: '/', other: { href: '/uk/', label: 'Українською', lang: 'uk' },
  title: 'Vikno: a quiet desk display for your day',
  description: 'A quiet desk display for people who work on their own schedule and use AI all day: the day, a good moment for a walk, and AI limits.',
  nav: { install: 'Install', screen: 'Reading the screen', privacy: 'Privacy', label: 'Main' },
  h1: 'See the gaps in your day',
  lead: 'A small desk clock for people who work on their own schedule and use AI all day. It shows how full your day is, when to get outside, and how much of your AI limits you have used.',
  who: {
    h: 'Made for people who run their own day',
    p: 'Nobody tells you when to take a break, or when your AI limits reset. Vikno answers three questions at a glance.',
    list: [['#day', 'How full is my day?', 'Busy and free time from your calendars.'], ['#walk', 'When can I get out?', 'A gap that is long enough for a walk or a break, in good weather.'], ['#ai', 'How much AI have I used?', 'Your Claude, Codex or Antigravity limits, and when they reset.']],
  },
  install: 'Install Vikno', read: 'How to read it',
  need: 'Free firmware for the GeekMagic SmallTV (ESP8266).',
  scene: { day: 'Midday', evening: 'Evening', label: 'Time of day', alt: 'A small desk clock on a windowsill, showing the time, the weather, the day’s calendar and AI usage' },
  strip: {
    h: 'Your whole day in one strip',
    p: 'It runs from 06:00 to midnight, and the white line is now. In the evening it switches to tomorrow.',
    walk: ['Time for a walk', '45 minutes before the next event'],
    busy: ['Busy', 'Events from your calendars'], maybe: ['Tentative', 'Or marked as free'], free: ['Open', 'Nothing planned'],
    alt: 'An example day. Busy 9 to 10, 11 to 12 and 15 to 16:30. Tentative 13 to 14 and 19 to 20:30. It is 12:10, with 45 minutes for a walk.',
  },
  walk: {
    h: 'It notices good walking weather',
    p: 'Vikno compares the forecast and the daylight with your calendar. When they leave a gap of at least 20 minutes, it shows a walking figure and how long you have, with five minutes left to get back.',
    p2: 'When there is no time for a walk, it can tell you how long the sun or the dry weather lasts, or when the rain starts or stops.',
  },
  calm: { h: 'One screen that stays put', p: 'No pages to flip, no blinking and no alerts. It updates once a minute, and dims at night if you like.' },
  ai: {
    h: 'Your AI limits at a glance',
    p: 'When you work with AI chats all day, running out in the middle of a task hurts. Vikno shows how much of each limit you have used and when it resets, so you can pace yourself.',
    rows: ['5-hour limit', 'Weekly limit'], alt: 'An example account. 42% of the 5-hour limit is used, and it resets in 2 hours 15 minutes. 61% of the weekly limit is used, which is ahead of pace, and it resets in 3 days 14 hours.',
    used: ['Used', 'Your share of the limit so far'], fast: ['Ahead of pace', 'You are using it faster than time is passing'], reset: ['Time to reset', 'When the limit starts again'],
    layouts: 'Show up to three accounts, or none',
    list: [['calm', 'No accounts', 'The screen with the time, weather and calendar only'], ['day', 'Two accounts', 'The screen with two AI accounts'], ['three', 'Three accounts', 'The screen with three AI accounts']],
    more: 'Set up accounts',
  },
  photo: 'The real clock running Vikno: a small black cube with the time, weather, calendar strip and two AI accounts',
  privacy: {
    h: 'Your calendar stays on your computer',
    p: 'Vikno has no account, no server of its own and no tracking.',
    a: ['Stays on your computer', ['Event titles', 'Attendees', 'Private calendar links']],
    b: ['Goes to the clock', ['Busy and free times', 'A hint about going outside', 'AI usage in percent', 'Reset times']],
    note: 'Your location goes to Open-Meteo for the weather.', more: 'Everything that is sent, and where',
  },
  steps: {
    h: 'Set it up in three steps',
    list: [['Put Vikno on the clock', 'Upload one file on the clock’s own update page. It replaces the original firmware.'], ['Connect it to Wi-Fi', 'Choose your network on your phone, then search for your city.'], ['Add your calendar', 'Optional, on Windows. A small app finds the clock and starts with your computer.']],
    note: 'Without a computer, the clock still shows the time and the weather. The ESP32 models do not work with Vikno.',
    cta: 'Open the install guide',
  },
  foot: {
    name: 'Vikno is Ukrainian for “window”, and for a free gap between meetings.',
    license: 'Free for noncommercial use. Built on smalltv-mod by giovi321. Not affiliated with GeekMagic, Anthropic, OpenAI or Google.',
    credits: 'Credits and license', building: 'Building from source', settings: 'Settings',
  },
};

const uk: typeof en = {
  lang: 'uk', path: '/uk/', other: { href: '/', label: 'English', lang: 'en' },
  title: 'Vikno: спокійний настільний екран для вашого дня',
  description: 'Спокійний настільний екран для тих, хто сам планує свій час і весь день працює зі ШІ: день, слушна мить для прогулянки та ліміти ШІ.',
  nav: { install: 'Встановлення', screen: 'Що на екрані', privacy: 'Приватність', label: 'Головне меню' },
  h1: 'Знайдіть вікно у своєму дні',
  lead: 'Маленький настільний годинник для тих, хто сам планує свій час і весь день працює зі ШІ. Він показує, наскільки заповнений день, коли вийти надвір і скільки лімітів ШІ вже використано.',
  who: {
    h: 'Для тих, хто сам керує своїм днем',
    p: 'Ніхто не підкаже вам, коли зробити перерву чи коли оновляться ліміти ШІ. Vikno одразу відповідає на три запитання.',
    list: [['#day', 'Наскільки заповнений мій день?', 'Зайнятий і вільний час із ваших календарів.'], ['#walk', 'Коли можна вийти надвір?', 'Вікно, якого вистачить на прогулянку чи перерву, за гарної погоди.'], ['#ai', 'Скільки лімітів ШІ вже використано?', 'Ліміти Claude, Codex чи Antigravity і час, коли вони оновляться.']],
  },
  install: 'Встановити Vikno', read: 'Що на екрані',
  need: 'Безкоштовна прошивка для GeekMagic SmallTV (ESP8266).',
  scene: { day: 'Опівдні', evening: 'Увечері', label: 'Час доби', alt: 'Маленький годинник на підвіконні показує час, погоду, календар на день і використання ШІ' },
  strip: {
    h: 'Увесь день на одній смужці',
    p: 'Вона починається о 06:00 і закінчується опівночі, а біла лінія показує поточний час. Увечері на ній з’являється завтрашній день.',
    walk: ['Час на прогулянку', '45 хвилин до наступної події'],
    busy: ['Зайнято', 'Події з ваших календарів'], maybe: ['Під питанням', 'Або позначено як вільний час'], free: ['Вільно', 'Нічого не заплановано'],
    alt: 'Приклад дня. Зайнято з 9 до 10, з 11 до 12 та з 15 до 16:30. Під питанням з 13 до 14 і з 19 до 20:30. Зараз 12:10, на прогулянку є 45 хвилин.',
  },
  walk: {
    h: 'Підкаже, коли варто пройтися',
    p: 'Vikno зіставляє прогноз погоди й світловий день із вашим календарем. Якщо є щонайменше 20 вільних хвилин, на екрані з’являється пішохід і тривалість прогулянки, а ще п’ять хвилин лишається на повернення.',
    p2: 'Коли часу на прогулянку немає, Vikno може показати, скільки ще буде сонячно чи сухо або коли почнеться чи скінчиться дощ.',
  },
  calm: { h: 'Один екран, який не відволікає', p: 'Нічого не гортається, не блимає і не сповіщає. Дані оновлюються раз на хвилину, а вночі екран може тьмяніти.' },
  ai: {
    h: 'Ліміти ШІ завжди на видноті',
    p: 'Коли ви весь день працюєте в чатах зі ШІ, прикро вичерпати ліміт посеред завдання. Vikno показує, скільки кожного ліміту вже використано і коли він оновиться, тож ви можете розподілити сили.',
    rows: ['5-годинний ліміт', 'Тижневий ліміт'], alt: 'Приклад акаунта. Використано 42% 5-годинного ліміту, він оновиться за 2 години 15 хвилин. Використано 61% тижневого ліміту, це випереджає темп, він оновиться за 3 дні 14 годин.',
    used: ['Використано', 'Ваша частка ліміту на цей момент'], fast: ['Випередження темпу', 'Ліміт витрачається швидше, ніж минає час'], reset: ['Час до оновлення', 'Коли ліміт почнеться заново'],
    layouts: 'До трьох акаунтів або жодного',
    list: [['calm', 'Без акаунтів', 'Екран лише з часом, погодою і календарем'], ['day', 'Два акаунти', 'Екран із двома акаунтами ШІ'], ['three', 'Три акаунти', 'Екран із трьома акаунтами ШІ']],
    more: 'Налаштувати акаунти',
  },
  photo: 'Справжній годинник із Vikno: маленький чорний куб, на екрані час, погода, смужка календаря і два акаунти ШІ',
  privacy: {
    h: 'Ваш календар лишається на комп’ютері',
    p: 'Vikno не має ні облікових записів, ні власного сервера, ні стеження.',
    a: ['Лишається на комп’ютері', ['Назви подій', 'Учасники', 'Приватні посилання на календарі']],
    b: ['Передається на годинник', ['Зайнятий і вільний час', 'Підказка, чи варто вийти надвір', 'Використання ШІ у відсотках', 'Час оновлення лімітів']],
    note: 'Ваше розташування передається сервісу Open-Meteo, щоб отримати погоду.', more: 'Що саме і куди передається',
  },
  steps: {
    h: 'Три кроки до запуску',
    list: [['Встановіть Vikno на годинник', 'Завантажте один файл на сторінці оновлення годинника. Він замінить оригінальну прошивку.'], ['Під’єднайте його до Wi-Fi', 'Виберіть мережу на телефоні, а потім знайдіть своє місто.'], ['Додайте календар', 'За бажанням, для Windows. Невеликий застосунок сам знайде годинник і запускатиметься разом із комп’ютером.']],
    note: 'Без комп’ютера годинник однаково показує час і погоду. Моделі на ESP32 із Vikno не працюють.',
    cta: 'Відкрити інструкцію',
  },
  foot: {
    name: '«Вікно» — це ще й вільний час між зустрічами.',
    license: 'Безкоштовно для некомерційного використання. Створено на основі smalltv-mod від giovi321. Проєкт не пов’язаний із GeekMagic, Anthropic, OpenAI чи Google.',
    credits: 'Подяки та ліцензія', building: 'Збирання з коду', settings: 'Налаштування',
  },
};

export const words = { en, uk };
