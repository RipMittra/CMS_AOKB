<script setup>
const noticeVersion = 'v1'
const dismissed = useCookie('aokb_cookie_notice', {
  path: '/',
  maxAge: 180 * 24 * 60 * 60,
  sameSite: 'lax',
  secure: import.meta.client && window.location.protocol === 'https:',
})
</script>

<template>
  <aside v-if="dismissed !== noticeVersion" class="cookie-notice" aria-label="Использование файлов cookie">
    <p>
      Мы используем файлы cookie для работы сайта. Подробнее об этом читайте в
      <NuxtLink to="/policy/">политике обработки персональных данных</NuxtLink>.
      Отключить cookie можно в настройках браузера.
    </p>
    <button type="button" @click="dismissed = noticeVersion">Понятно</button>
  </aside>
</template>

<style scoped>
.cookie-notice {
  --gap: clamp(12px, 2vw, 24px);
  position: fixed;
  z-index: 100;
  left: var(--gap);
  bottom: calc(var(--gap) + env(safe-area-inset-bottom, 0px));
  box-sizing: border-box;
  width: min(440px, 100vw - 2 * var(--gap));
  max-height: 75dvh;
  overflow: auto;
  padding: clamp(18px, 4vw, 26px);
  border: 1px solid var(--border-color);
  border-radius: 16px;
  background: var(--brand-white);
  color: var(--text-main);
  box-shadow: 0 6px 26px rgb(37 45 55 / 18%);
  font: 400 16px/1.5 var(--font-sans, 'Montserrat', Arial, sans-serif);
}
.cookie-notice p { margin: 0 0 18px; }
.cookie-notice a {
  color: inherit;
  text-decoration: underline;
  text-underline-offset: 3px;
}
.cookie-notice a:hover { text-decoration-color: var(--brand-orange-dark); }
.cookie-notice button {
  width: 100%;
  padding: 12px;
  border-radius: 8px;
  background: var(--brand-orange);
  color: var(--brand-graphite-dark);
  font: inherit;
  font-weight: 700;
  cursor: pointer;
}
.cookie-notice button:hover { box-shadow: inset 0 0 0 2px var(--brand-orange-dark); }
.accessible-mode .cookie-notice { font-size: 20px; }
</style>
