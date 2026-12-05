// @ts-check
import { readFileSync } from 'node:fs';
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

const manifest = JSON.parse(
  readFileSync(new URL('./src/data/stdlib.json', import.meta.url), 'utf8'),
);

/** TextMate grammar for `.pra`, shared with the VS Code extension. */
const primaGrammar = {
  ...JSON.parse(
    readFileSync(new URL('./src/lib/prima.tmLanguage.json', import.meta.url), 'utf8'),
  ),
  // Shiki keys languages by this field; the VS Code grammar uses a display name.
  name: 'prima',
};

const BASE = '/prima-docs';
const SITE = 'https://tickpoints.github.io';
const siteUrl = `${SITE}${BASE}/`;

/**
 * Sidebar generated from the stdlib manifest, so the navigation can never list a
 * module the generator did not produce (or miss one it did).
 * @param {string} dir
 * @param {{ slug: string, title: string }[]} entries
 * @param {string} indexLabel
 */
const group = (dir, entries, indexLabel) => ({
  items: [
    { label: indexLabel, slug: dir },
    ...entries.map((entry) => ({ label: entry.title, slug: `${dir}/${entry.slug}` })),
  ],
});

export default defineConfig({
  site: SITE,
  base: BASE,
  trailingSlash: 'always',
  integrations: [
    starlight({
      title: 'Prima Standard Library',
      description:
        'Auto-generated reference for the Prima standard library: importable modules and builtin value classes, rendered from the toolchain itself.',
      logo: {
        src: './src/assets/prima.svg',
        alt: 'Prima',
      },
      favicon: '/favicon.svg',
      customCss: [
        '@fontsource/ibm-plex-sans/400.css',
        '@fontsource/ibm-plex-sans/500.css',
        '@fontsource/ibm-plex-sans/600.css',
        '@fontsource/ibm-plex-sans/700.css',
        '@fontsource-variable/jetbrains-mono/index.css',
        './src/styles/custom.css',
      ],
      social: [
        {
          icon: 'github',
          label: 'Prima on GitHub',
          href: 'https://github.com/TickPoints/prima-language',
        },
      ],
      editLink: {},
      lastUpdated: false,
      tableOfContents: { minHeadingLevel: 2, maxHeadingLevel: 2 },
      pagefind: true,
      disable404Route: true,
      components: {
        Footer: './src/components/Footer.astro',
        EditLink: './src/components/EditLink.astro',
      },
      expressiveCode: {
        themes: ['vitesse-dark', 'vitesse-light'],
        useStarlightUiThemeColors: true,
        shiki: {
          langs: [primaGrammar],
          langAlias: { pra: 'prima' },
        },
      },
      head: [
        { tag: 'meta', attrs: { property: 'og:image', content: `${siteUrl}og.png` } },
        { tag: 'meta', attrs: { property: 'og:image:width', content: '1200' } },
        { tag: 'meta', attrs: { property: 'og:image:height', content: '630' } },
        { tag: 'meta', attrs: { name: 'theme-color', content: '#070d12', media: '(prefers-color-scheme: dark)' } },
        { tag: 'meta', attrs: { name: 'theme-color', content: '#f7fbfa', media: '(prefers-color-scheme: light)' } },
      ],
      sidebar: [
        { label: 'Standard Library', ...group('stdlib', manifest.modules, 'All modules') },
        { label: 'Builtin Classes', ...group('classes', manifest.classes, 'All classes') },
      ],
    }),
  ],
});
