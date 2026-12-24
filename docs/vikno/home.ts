// The words of the home page. Both languages have the same keys.

const en = {
  // The Windows app's menu (tools/language.py) and the screen's units.
  menu: {
    accounts: ['Claude: 5h 42% used (resets in 2h 15m) | 7d 61% used (resets in 3d 14h)', 'Codex: 5h 71% used (resets in 2h 40m) | 7d 34% used (resets in 2d 23h)'],
    bars: 'Tray bars', calendars: 'Calendars: 2 · Forecast ready', edit: 'Edit calendars', refresh: 'Refresh all', settings: 'Open clock settings', start: 'Start with Windows', quit: 'Quit',
  },
  units: ['5h', '2h15m', '7d', '3d14h', '2h', '35m'],
  lang: 'en', path: '/', other: { href: '/uk/', label: 'Українською', lang: 'uk' },
  title: 'Vikno: a desk display that finds time to step outside',
  description: 'A quiet desk display for people who decide when to take their own breaks. It checks your calendar, weather and daylight, and can show when your AI limits reset.',
  nav: { app: 'Windows app', install: 'Install', screen: 'Reading the screen', privacy: 'Privacy', label: 'Main' },
  h1: 'See the gaps in your day',
  lead: [
    'Vikno checks your calendar, weather and daylight to show when you have time to step outside. It can also show when your Claude Code and Codex limits reset.',
    'A Windows app sends updates over Wi-Fi to a compatible GeekMagic SmallTV on your desk.',
  ],
  who: {
    h: 'For people who decide their own breaks',
    p: 'When you work at a desk and plan your own time, nobody tells you to get up and go out. Vikno answers three questions at a glance.',
    list: [['#walk', 'When can I get out?', 'A gap that is long enough for a walk, in good weather and daylight.'], ['#day', 'How full is my day?', 'Busy and free time from your calendars.'], ['#ai', 'When do my AI limits reset?', 'Optional, for Claude, Codex or Antigravity. Vikno works without any AI account.']],
  },
  see: 'See it in action', check: 'Check compatibility',
  need: 'The software is free. You need a Windows PC and the ESP8266 version of the clock.',
  scene: {
    day: 'Midday', evening: 'Evening', label: 'Time of day', alt: 'A small desk clock on a windowsill, showing the time, the weather, the day’s calendar and AI usage',
    says: { day: ['45 minutes for a walk', 'It is dry and light, and nothing busy is in the way.'], evening: ['Today is done, here is tomorrow', 'After your last event, the strip shows the next day.'] },
  },
  how: {
    h: 'The Windows app works it out, the clock shows it',
    p: 'The app sits quietly by the taskbar clock. Every minute it sends the result to your desk over your own Wi-Fi.',
    pc: 'On your computer', desk: 'On your desk', send: 'Every minute', alt: 'The Vikno clock',
    does: [
      ['Merges your calendars', 'Google Calendar or any other calendar with an iCalendar link. Work and personal ones become one strip.'],
      ['Finds time to go out', 'It checks rain, wind, temperature and daylight against your next busy event.'],
      ['Reads your AI limits', 'Claude Code and Codex on your computer report them. Antigravity is experimental.'],
      ['Has the details', 'The icon shows your usage too. Click it with the right button for exact numbers.'],
    ],
    without: 'Without the app, the clock shows only the time and the weather.', more: 'More about the Windows app',
  },
  uses: {
    h: 'What you do with it',
    list: [
      ['14:20', 'full', 'Turn a limit into a lunch break', 'The 5-hour limit is almost used up and resets in 40 minutes. Good time to eat.'],
      ['16:00', 'rain', 'Go before the rain', 'An umbrella and a countdown: leave now, or stay in.'],
    ],
  },
  strip: {
    h: 'Your whole day in one strip',
    p: 'It runs from 06:00 to midnight, and the white line is now. In the evening it switches to tomorrow.',
    walk: ['Time for a walk', '45 minutes, by your calendar and the weather'],
    busy: ['Busy', 'Events from your calendars'], maybe: ['Tentative', 'Or marked as free'], free: ['Open', 'Nothing planned'],
    alt: 'An example day. Busy 9 to 10, 11 to 12 and 15 to 16:30. Tentative 13 to 14 and 19 to 20:30. It is 12:10, with 45 minutes for a walk.',
  },
  walk: {
    h: 'It finds you time for a walk',
    p: 'Vikno compares the forecast and the daylight with your calendar. When they leave a gap of at least 20 minutes, it shows a walking figure and how long you have, with five minutes left to get back.',
    no: ['When there is no time for a walk', 'It can tell you how long the sun or the dry weather lasts, or when the rain starts or stops.'],
  },
  ai: {
    h: 'Your AI limits at a glance',
    p: 'When you work with AI chats all day, running out in the middle of a task hurts. Vikno shows how much of each limit you have used and when it resets, so you can pace yourself.',
    rows: ['5-hour limit', 'Weekly limit'], alt: 'An example account. 42% of the 5-hour limit is used, and it resets in 2 hours 15 minutes. 61% of the weekly limit is used, which is ahead of pace, and it resets in 3 days 14 hours.',
    used: ['Used', 'Your share of the limit so far'], fast: ['Ahead of pace', 'You are using it faster than time is passing'], reset: ['Time to reset', 'When the limit starts again'],
    layouts: 'Show up to three accounts, or none',
    list: [['calm', 'No accounts', 'The screen with the time, weather and calendar only'], ['day', 'Two accounts', 'The screen with two AI accounts'], ['three', 'Three accounts', 'The screen with three AI accounts']],
    more: 'Set up accounts',
  },
  photo: { alt: 'The real clock running Vikno: a small black cube with the time, weather, calendar strip and two AI accounts', text: 'The real clock, 45 mm wide. One screen: no pages to flip, no blinking and no alerts.' },
  privacy: {
    h: 'Your calendar stays on your computer',
    p: 'Vikno has no account, no server of its own and no tracking.',
    a: ['Stays on your computer', ['Event titles', 'Attendees', 'Private calendar links']],
    b: ['Goes to the clock', ['Busy and free times', 'A hint about going outside', 'AI usage in percent', 'Reset times']],
    note: 'Your location goes to Open-Meteo for the weather.', more: 'Everything that is sent, and where',
  },
  device: {
    h: 'The clock you need',
    p: 'Vikno runs on the GeekMagic SmallTV with an ESP8266 chip. Look-alikes with an ESP32 do not work.',
    spec: [['Chip', 'ESP8266'], ['Memory', '4 MB flash'], ['Screen', '1.54″, 240 × 240, ST7789'], ['Wi-Fi', '2.4 GHz'], ['Size', '45 × 35 × 40 mm, USB-C']],
    buy: 'SmallTV Ultra on GeekMagic’s site', more: 'How to check a model',
    notes: [
      ['I earn nothing from this link', 'It is not an affiliate link, and Vikno is not connected with GeekMagic.'],
      ['The hardware may change', 'The same name and pictures can hide another chip, and Vikno would not work on it. Compare the list before you buy.'],
      ['What was tested', 'Vikno was tested on the older plain SmallTV. The Ultra is listed with the same hardware, but Vikno has not been tried on it yet.'],
    ],
  },
  steps: {
    h: 'Set it up in three steps',
    list: [['Put Vikno on the clock', 'Upload one file on the clock’s own update page. It replaces the original firmware.'], ['Connect it to Wi-Fi', 'Choose your network on your phone, then search for your city.'], ['Add the Windows app', 'It finds the clock and asks which AI accounts to show. Then you paste in your calendar links.']],
    note: 'An AI agent such as Claude Code or Codex can do most of this for you; the guide has the text to give it. The app needs Windows and Python 3.11 or newer; the guide shows how to add Python. The ESP32 models do not work with Vikno.',
    cta: 'Open the install guide',
  },
  foot: {
    name: 'Vikno is Ukrainian for “window”, and for a free gap between meetings.',
    license: 'Free for noncommercial use. Built on smalltv-mod by giovi321. Not affiliated with GeekMagic, Anthropic, OpenAI or Google.',
    credits: 'Credits and license', building: 'Building from source', settings: 'Settings',
  },
};

const uk: typeof en = {
  menu: {
    accounts: ['Claude: 5 год: 42% (оновлення через 2 год 15 хв) | 7 дн: 61% (оновлення через 3 д 14 год)', 'Codex: 5 год: 71% (оновлення через 2 год 40 хв) | 7 дн: 34% (оновлення через 2 д 23 год)'],
    bars: 'Смужки на значку', calendars: 'Календарі: 2 · Прогноз готовий', edit: 'Редагувати календарі', refresh: 'Оновити все', settings: 'Відкрити налаштування годинника', start: 'Запускати разом із Windows', quit: 'Вийти',
  },
  units: ['5г', '2г15х', '7д', '3д14г', '2г', '35х'],
  lang: 'uk', path: '/uk/', other: { href: '/', label: 'English', lang: 'en' },
  title: 'Vikno: настільний екран, який знаходить час вийти надвір',
  description: 'Спокійний настільний екран для тих, хто сам вирішує, коли зробити перерву. Зіставляє календар, погоду й світловий день і може показати, коли оновляться ліміти ШІ.',
  nav: { app: 'Застосунок', install: 'Встановлення', screen: 'Що на екрані', privacy: 'Приватність', label: 'Головне меню' },
  h1: 'Знайдіть вікно у своєму дні',
  lead: [
    'Vikno зіставляє ваш календар, погоду й світловий день і показує, коли є час вийти надвір. А ще може показати, коли оновляться ліміти Claude Code і Codex.',
    'Застосунок для Windows надсилає дані через Wi-Fi на сумісний годинник GeekMagic SmallTV на вашому столі.',
  ],
  who: {
    h: 'Для тих, хто сам вирішує, коли перерва',
    p: 'Коли ви працюєте за столом і самі плануєте свій час, ніхто не нагадає вам встати й вийти надвір. Vikno одразу відповідає на три запитання.',
    list: [['#walk', 'Коли можна вийти надвір?', 'Вікно, якого вистачить на прогулянку, за гарної погоди й засвітла.'], ['#day', 'Наскільки заповнений мій день?', 'Зайнятий і вільний час із ваших календарів.'], ['#ai', 'Коли оновляться мої ліміти ШІ?', 'За бажанням: Claude, Codex чи Antigravity. Vikno працює і без акаунтів ШІ.']],
  },
  see: 'Подивитися, як це працює', check: 'Перевірити сумісність',
  need: 'Програма безкоштовна. Потрібні комп’ютер із Windows і версія годинника на ESP8266.',
  scene: {
    day: 'Опівдні', evening: 'Увечері', label: 'Час доби', alt: 'Маленький годинник на підвіконні показує час, погоду, календар на день і використання ШІ',
    says: { day: ['45 хвилин на прогулянку', 'Сухо, світло, і жодна справа не заважає.'], evening: ['День завершено, ось завтрашній', 'Після останньої події смужка показує наступний день.'] },
  },
  how: {
    h: 'Застосунок для Windows рахує, годинник показує',
    p: 'Застосунок тихо працює біля годинника на панелі завдань. Щохвилини він надсилає результат на ваш стіл через вашу мережу Wi-Fi.',
    pc: 'На комп’ютері', desk: 'На столі', send: 'Щохвилини', alt: 'Годинник Vikno',
    does: [
      ['Об’єднує календарі', 'Google Календар або будь-який інший із посиланням iCalendar. Робочі й особисті події стають однією смужкою.'],
      ['Знаходить час вийти', 'Зіставляє дощ, вітер, температуру й світловий день із вашою наступною справою.'],
      ['Читає ліміти ШІ', 'Їх повідомляють Claude Code і Codex на вашому комп’ютері. Antigravity — експериментально.'],
      ['Показує подробиці', 'Використання видно і на значку. Клацніть його правою кнопкою, щоб побачити точні числа.'],
    ],
    without: 'Без застосунку годинник показує лише час і погоду.', more: 'Докладніше про застосунок',
  },
  uses: {
    h: 'Як це допомагає',
    list: [
      ['14:20', 'full', 'Перетворити ліміт на обід', '5-годинний ліміт майже вичерпано, він оновиться за 40 хвилин. Саме час поїсти.'],
      ['16:00', 'rain', 'Встигнути до дощу', 'Парасолька і зворотний відлік: виходьте зараз або лишайтеся вдома.'],
    ],
  },
  strip: {
    h: 'Увесь день на одній смужці',
    p: 'Вона починається о 06:00 і закінчується опівночі, а біла лінія показує поточний час. Увечері на ній з’являється завтрашній день.',
    walk: ['Час на прогулянку', '45 хвилин, за календарем і погодою'],
    busy: ['Зайнято', 'Події з ваших календарів'], maybe: ['Під питанням', 'Або позначено як вільний час'], free: ['Вільно', 'Нічого не заплановано'],
    alt: 'Приклад дня. Зайнято з 9 до 10, з 11 до 12 та з 15 до 16:30. Під питанням з 13 до 14 і з 19 до 20:30. Зараз 12:10, на прогулянку є 45 хвилин.',
  },
  walk: {
    h: 'Знаходить час на прогулянку',
    p: 'Vikno зіставляє прогноз погоди й світловий день із вашим календарем. Якщо є щонайменше 20 вільних хвилин, на екрані з’являється пішохід і тривалість прогулянки, а ще п’ять хвилин лишається на повернення.',
    no: ['Коли часу на прогулянку немає', 'Vikno може показати, скільки ще буде сонячно чи сухо або коли почнеться чи скінчиться дощ.'],
  },
  ai: {
    h: 'Ліміти ШІ завжди на видноті',
    p: 'Коли ви весь день працюєте в чатах зі ШІ, прикро вичерпати ліміт посеред завдання. Vikno показує, скільки кожного ліміту вже використано і коли він оновиться, тож ви можете розподілити сили.',
    rows: ['5-годинний ліміт', 'Тижневий ліміт'], alt: 'Приклад акаунта. Використано 42% 5-годинного ліміту, він оновиться за 2 години 15 хвилин. Використано 61% тижневого ліміту, це випереджає темп, він оновиться за 3 дні 14 годин.',
    used: ['Використано', 'Ваша частка ліміту на цей момент'], fast: ['Випередження темпу', 'Ліміт витрачається швидше, ніж минає час'], reset: ['Час до оновлення', 'Коли ліміт почнеться заново'],
    layouts: 'До трьох акаунтів або жодного',
    list: [['calm', 'Без акаунтів', 'Екран лише з часом, погодою і календарем'], ['day', 'Два акаунти', 'Екран із двома акаунтами ШІ'], ['three', 'Три акаунти', 'Екран із трьома акаунтами ШІ']],
    more: 'Налаштувати акаунти',
  },
  photo: { alt: 'Справжній годинник із Vikno: маленький чорний куб, на екрані час, погода, смужка календаря і два акаунти ШІ', text: 'Справжній годинник, 45 мм завширшки. Один екран: нічого не гортається, не блимає і не сповіщає.' },
  privacy: {
    h: 'Ваш календар лишається на комп’ютері',
    p: 'Vikno не має ні облікових записів, ні власного сервера, ні стеження.',
    a: ['Лишається на комп’ютері', ['Назви подій', 'Учасники', 'Приватні посилання на календарі']],
    b: ['Передається на годинник', ['Зайнятий і вільний час', 'Підказка, чи варто вийти надвір', 'Використання ШІ у відсотках', 'Час оновлення лімітів']],
    note: 'Ваше розташування передається сервісу Open-Meteo, щоб отримати погоду.', more: 'Що саме і куди передається',
  },
  device: {
    h: 'Який годинник потрібен',
    p: 'Vikno працює на GeekMagic SmallTV із чипом ESP8266. Схожі моделі на ESP32 не підійдуть.',
    spec: [['Чип', 'ESP8266'], ['Пам’ять', '4 МБ флешпам’яті'], ['Екран', '1,54″, 240 × 240, ST7789'], ['Wi-Fi', '2,4 ГГц'], ['Розмір', '45 × 35 × 40 мм, USB-C']],
    buy: 'SmallTV Ultra на сайті GeekMagic', more: 'Як перевірити модель',
    notes: [
      ['Я нічого не заробляю на цьому посиланні', 'Воно не партнерське, а Vikno не пов’язаний із GeekMagic.'],
      ['Обладнання може змінитися', 'Під тією самою назвою і фото може бути інший чип, на якому Vikno не працюватиме. Звірте характеристики перед купівлею.'],
      ['Що перевірено', 'Vikno перевірено на старішому звичайному SmallTV. Для Ultra вказано таке саме обладнання, але Vikno на ньому ще не випробовували.'],
    ],
  },
  steps: {
    h: 'Три кроки до запуску',
    list: [['Встановіть Vikno на годинник', 'Завантажте один файл на сторінці оновлення годинника. Він замінить оригінальну прошивку.'], ['Під’єднайте його до Wi-Fi', 'Виберіть мережу на телефоні, а потім знайдіть своє місто.'], ['Додайте застосунок для Windows', 'Він знайде годинник і запитає, які акаунти ШІ показувати. Далі вставте посилання на свої календарі.']],
    note: 'Більшість цього може зробити ШІ-агент, наприклад Claude Code або Codex; текст для нього є в інструкції. Для застосунку потрібні Windows і Python 3.11 або новіший; як його встановити, сказано в інструкції. Моделі на ESP32 із Vikno не працюють.',
    cta: 'Відкрити інструкцію',
  },
  foot: {
    name: '«Вікно» — це ще й вільний час між зустрічами.',
    license: 'Безкоштовно для некомерційного використання. Створено на основі smalltv-mod від giovi321. Проєкт не пов’язаний із GeekMagic, Anthropic, OpenAI чи Google.',
    credits: 'Подяки та ліцензія', building: 'Збирання з коду', settings: 'Налаштування',
  },
};

export const words = { en, uk };
