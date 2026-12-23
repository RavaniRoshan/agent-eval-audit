import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://ravaniroshan.github.io',
  base: '/agent-eval-audit/',
  trailingSlash: 'ignore',
  build: {
    format: 'directory',
  },
});
