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
      description: 'A quiet desk display for people who manage their own time: the day, the weather, AI usage and a good moment for a walk.',
      logo: { src: './vikno/public/favicon.svg' },
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/ctalebap/vikno' }],
      editLink: { baseUrl: 'https://github.com/ctalebap/vikno/edit/main/docs/' },
      sidebar: [
        { label: 'Home', link: '/' },
        { label: 'Install', link: '/install/' },
        { label: 'Reading the screen', link: '/screen/' },
        { label: 'Settings', link: '/settings/' },
        { label: 'AI accounts', link: '/accounts/' },
        { label: 'Privacy', link: '/privacy/' },
        { label: 'Building from source', link: '/building/' },
        { label: 'Credits and license', link: '/credits/' },
      ],
    }),
  ],
});
