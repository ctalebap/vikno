// The words of the home page. Both languages have the same keys.
// Photos of a real clock: put the files in public/images/ and list them here.
export const photos: { file: string; width: number; height: number; alt: { en: string; uk: string } }[] = [];

const en = {
  lang: 'en', path: '/', other: { href: '/uk/', label: 'Українською', lang: 'uk' },
  title: 'Vikno: a quiet desk display for your day',
  description: 'A quiet desk display for people who manage their own time: the day, the weather, AI usage and a good moment for a walk.',
  nav: { install: 'Install', screen: 'Reading the screen', privacy: 'Privacy', label: 'Main' },
  h1: 'See the gaps in your day',
  lead: 'Vikno turns a small desk clock into a quiet view of your day: how it is filling up, what the weather is doing, and when there is time for a walk.',
  install: 'Install Vikno', read: 'How to read it',
  need: 'Free firmware for the GeekMagic SmallTV (ESP8266).',
  scene: { day: 'Midday', evening: 'Evening', label: 'Time of day', alt: 'A small desk clock on a windowsill, showing the time, the weather, the day’s calendar and AI usage' },
  strip: {
    h: 'Your whole day in one strip',
    p: 'It runs from 06:00 to midnight, and the white line is now. In the evening it switches to tomorrow.',
    gap: '45 min for a walk', now: 'Now',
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
    h: 'AI usage, only if you want it',
    p: 'Show how much of your Claude, Codex or Antigravity limits you have used and when they reset. The layout adapts to what you choose.',
    list: [['calm', 'No accounts', 'The screen with the time, weather and calendar only'], ['day', 'Two accounts', 'The screen with two AI accounts'], ['three', 'Three accounts', 'The screen with three AI accounts']],
    more: 'Set up accounts',
  },
  photos: 'On a real desk',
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
  description: 'Спокійний настільний екран для тих, хто сам планує свій час: день, погода, ліміти ШІ та слушна мить для прогулянки.',
  nav: { install: 'Встановлення', screen: 'Що на екрані', privacy: 'Приватність', label: 'Головне меню' },
  h1: 'Знайдіть вікно у своєму дні',
  lead: 'Vikno перетворює маленький настільний годинник на спокійний огляд дня: скільки часу вже зайнято, яка погода і коли можна вийти на прогулянку.',
  install: 'Встановити Vikno', read: 'Що на екрані',
  need: 'Безкоштовна прошивка для GeekMagic SmallTV (ESP8266).',
  scene: { day: 'Опівдні', evening: 'Увечері', label: 'Час доби', alt: 'Маленький годинник на підвіконні показує час, погоду, календар на день і використання ШІ' },
  strip: {
    h: 'Увесь день на одній смужці',
    p: 'Вона починається о 06:00 і закінчується опівночі, а біла лінія показує поточний час. Увечері на ній з’являється завтрашній день.',
    gap: '45 хв на прогулянку', now: 'Зараз',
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
    h: 'Ліміти ШІ, якщо вони вам потрібні',
    p: 'Дивіться, скільки лімітів Claude, Codex чи Antigravity вже використано і коли вони оновляться. Екран підлаштовується під ваш вибір.',
    list: [['calm', 'Без акаунтів', 'Екран лише з часом, погодою і календарем'], ['day', 'Два акаунти', 'Екран із двома акаунтами ШІ'], ['three', 'Три акаунти', 'Екран із трьома акаунтами ШІ']],
    more: 'Налаштувати акаунти',
  },
  photos: 'На справжньому столі',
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
