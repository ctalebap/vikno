import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

// The Vikno site. astro.config.mjs and src/ are upstream's documentation,
// kept unchanged so that merges stay simple.
export default defineConfig({
  site: 'https://ctalebap.github.io',
  base: '/vikno',
  srcDir: './vikno',
  publicDir: './vikno/public',
  outDir: './dist/vikno',
  integrations: [
    starlight({
      title: 'Vikno',
      description: 'A quiet desk display for people who work on their own schedule and use AI all day: the day, a good moment for a walk, and AI limits.',
      // The home pages are in vikno/pages; everything else is in content/docs.
      defaultLocale: 'root',
      locales: { root: { label: 'English', lang: 'en' }, uk: { label: 'Українська', lang: 'uk' } },
      customCss: ['./vikno/styles/docs.css'],
      logo: { src: './vikno/public/favicon.svg' },
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/ctalebap/vikno' }],
      editLink: { baseUrl: 'https://github.com/ctalebap/vikno/edit/main/docs/' },
      sidebar: [
        { label: 'Home', translations: { uk: 'Головна' }, link: '/' },
        { label: 'Which clock to buy', translations: { uk: 'Який годинник купити' }, link: '/device/' },
        { label: 'Install', translations: { uk: 'Встановлення' }, link: '/install/' },
        { label: 'Windows app', translations: { uk: 'Застосунок для Windows' }, link: '/app/' },
        { label: 'Reading the screen', translations: { uk: 'Що на екрані' }, link: '/screen/' },
        { label: 'Settings', translations: { uk: 'Налаштування' }, link: '/settings/' },
        { label: 'AI accounts', translations: { uk: 'Акаунти ШІ' }, link: '/accounts/' },
        { label: 'Privacy', translations: { uk: 'Приватність' }, link: '/privacy/' },
        { label: 'Building from source', translations: { uk: 'Збирання з коду' }, link: '/building/' },
        { label: 'Credits and license', translations: { uk: 'Подяки та ліцензія' }, link: '/credits/' },
      ],
    }),
  ],
});
