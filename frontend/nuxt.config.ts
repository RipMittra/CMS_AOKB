import tailwindcss from '@tailwindcss/vite'

export default defineNuxtConfig({
  runtimeConfig: { djangoApiOrigin: process.env.DJANGO_API_ORIGIN || 'http://127.0.0.1:8000', public: { mapTileUrl: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png' } },
  modules: [
    '@pinia/nuxt',
    '@nuxt/ui'
  ],

  // Montserrat is served from public/fonts via global.css.
  // Avoid initializing external font providers during startup.
  ui: { fonts: false },

  icon: {
    clientBundle: {
      icons: [
        'tabler:address-book',
        'tabler:adjustments',
        'tabler:align-left',
        'tabler:apps',
        'tabler:arrow-back-up',
        'tabler:arrow-down',
        'tabler:arrow-forward-up',
        'tabler:arrow-up',
        'tabler:books',
        'tabler:box',
        'tabler:building',
        'tabler:building-hospital',
        'tabler:chart-bar',
        'tabler:columns-2',
        'tabler:columns-3',
        'tabler:copy',
        'tabler:device-desktop',
        'tabler:device-floppy',
        'tabler:device-mobile',
        'tabler:device-tablet',
        'tabler:dots',
        'tabler:eye',
        'tabler:eye-off',
        'tabler:folder-symlink',
        'tabler:folders',
        'tabler:grip-vertical',
        'tabler:heading',
        'tabler:id',
        'tabler:info-circle',
        'tabler:layout-navbar',
        'tabler:layout-rows',
        'tabler:link',
        'tabler:list',
        'tabler:lock',
        'tabler:lock-open',
        'tabler:maximize',
        'tabler:minimize',
        'tabler:navigation',
        'tabler:news',
        'tabler:pencil',
        'tabler:photo',
        'tabler:photo-plus',
        'tabler:plus',
        'tabler:separator',
        'tabler:sitemap',
        'tabler:slideshow',
        'tabler:table',
        'tabler:trash',
        'tabler:arrow-right',
        'tabler:arrow-left',
        'tabler:heartbeat',
        'tabler:award',
        'tabler:bed',
        'tabler:brand-telegram',
        'tabler:brand-vk',
        'tabler:calendar-check',
        'tabler:brand-vk',
        'tabler:brand-telegram',
        'tabler:layout-grid',
        'tabler:book',
        'tabler:chevron-down',
        'tabler:chevron-left',
        'tabler:chevron-right',
        'tabler:chevron-up',
        'tabler:cut',
        'tabler:external-link',
        'tabler:eyeglass',
        'tabler:mail',
        'tabler:map-pin',
        'tabler:menu-2',
        'tabler:phone',
        'tabler:player-pause',
        'tabler:player-play',
        'tabler:route',
        'tabler:stethoscope',
        'tabler:user',
        'tabler:users',
        'tabler:x',
      ],
    },
  },

  compatibilityDate: '2025-07-01',

  // Same-origin requests preserve Django session/CSRF cookies. Override this
  // build-time address for a container or a remote development backend.
  routeRules: {
    '/home': { redirect: { to: '/', statusCode: 301 } },
    '/home/': { redirect: { to: '/', statusCode: 301 } },
    '/contact': { redirect: { to: '/contacts/', statusCode: 301 } },
    '/contact/': { redirect: { to: '/contacts/', statusCode: 301 } },
    '/media/**': { proxy: `${(process.env.DJANGO_API_ORIGIN || 'http://127.0.0.1:8000').replace(/\/$/, '')}/media/**` },
    '/api/**': { proxy: `${(process.env.DJANGO_API_ORIGIN || 'http://127.0.0.1:8000').replace(/\/$/, '')}/api/**` },
  },

  devtools: {
    enabled: true,
  },

  css: [
    '~/assets/css/main.css',
    '~/assets/css/styles/global.css',
    '~/assets/css/styles/site.css',
    '~/assets/css/styles/site-theme.css',
    '~/assets/css/styles/editorial.css',
    '~/assets/css/styles/editor-brand.css'
  ],

  vite: {
    plugins: [tailwindcss()],

    optimizeDeps: {
      include: [
      '@vue/devtools-core',
      '@nuxt/ui > prosemirror-state',
      '@nuxt/ui > prosemirror-transform',
      '@nuxt/ui > prosemirror-model',
      '@nuxt/ui > prosemirror-view',
      '@nuxt/ui > prosemirror-gapcursor',
    ],
    },
  },
})

