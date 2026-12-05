import { defineCollection } from 'astro:content';
import { docsLoader, i18nLoader } from '@astrojs/starlight/loaders';
import { docsSchema, i18nSchema } from '@astrojs/starlight/schema';

export const collections = {
  docs: defineCollection({ loader: docsLoader(), schema: docsSchema() }),
  // Declared (but intentionally empty) so Starlight's UI-translation lookup
  // never warns about a missing collection; the site is English-only.
  i18n: defineCollection({ loader: i18nLoader(), schema: i18nSchema() }),
};
