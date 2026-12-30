<script setup>
import { hospital } from '~/shared/siteNavigation.js'

const props = defineProps({ contacts: { type: Array, required: true }, address: { type: String, required: true }, menu: { type: Array, required: true } })

const contactDropdown = ref(null)
function positionContactDropdown() {
  const dropdown = contactDropdown.value
  if (!dropdown?.open) return
  const anchor = dropdown.querySelector('summary').getBoundingClientRect()
  const viewport = window.visualViewport
  const top = viewport?.offsetTop ?? 0
  const bottom = top + (viewport?.height ?? window.innerHeight)
  const above = Math.max(0, anchor.top - top - 16)
  const below = Math.max(0, bottom - anchor.bottom - 16)
  const upward = above >= Math.min(260, below)
  dropdown.dataset.direction = upward ? 'up' : 'down'
  dropdown.style.setProperty('--footer-list-height', `${Math.min(260, upward ? above : below)}px`)
}
function onContactToggle() {
  positionContactDropdown()
}

function closeContactDropdown(event) {
  const dropdown = contactDropdown.value
  if (dropdown?.open && !dropdown.contains(event.target)) dropdown.open = false
}
function escapeContactDropdown(event) {
  if (event.key !== 'Escape' || !contactDropdown.value?.open) return
  contactDropdown.value.open = false
  contactDropdown.value.querySelector('summary')?.focus({ preventScroll:true })
}
onMounted(() => {
  document.addEventListener('pointerdown', closeContactDropdown)
  document.addEventListener('keydown', escapeContactDropdown)
  window.addEventListener('resize', positionContactDropdown)
  window.addEventListener('scroll', positionContactDropdown, { passive: true, capture: true })
  window.visualViewport?.addEventListener('resize', positionContactDropdown)
  window.visualViewport?.addEventListener('scroll', positionContactDropdown)
})
onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', closeContactDropdown)
  document.removeEventListener('keydown', escapeContactDropdown)
  window.removeEventListener('resize', positionContactDropdown)
  window.removeEventListener('scroll', positionContactDropdown, true)
  window.visualViewport?.removeEventListener('resize', positionContactDropdown)
  window.visualViewport?.removeEventListener('scroll', positionContactDropdown)
})
const patientLinks = computed(() => {
  const section = props.menu.find(item => item.id === 'patients')
  const pages = new Map()
  for (const group of section?.groups ?? []) {
    for (const link of group.links) {
      if (/^\/patients\/(prevention|pregnancy|rights)\/$/.test(link.to)) pages.set(link.to, link)
    }
  }
  return [...pages.values()]
})
const footerLinks = computed(() => [
  ...props.menu.filter(item => item.id !== 'contacts' && item.to).flatMap(item => {
    if (item.id === 'about') {
      const links = item.groups?.flatMap(group => group.links ?? []) ?? []
      const pages = new Map(links.map(link => [link.to?.split('?')[0], link]))
      if (!pages.has('/about/documents/')) return [item]
      return [item, ...[
        ['/about/structure/', 'Руководство и структура'],
        ['/about/documents/', 'Официальные документы'],
        ['/about/history/', 'История больницы'],
        ['/about/reviews/', 'Отзывы'],
      ].filter(([to]) => pages.has(to)).map(([to, title]) => ({ to, title }))]
    }
    if (item.id !== 'specialists') return [item]
    const archive = item.groups?.flatMap(group => group.links ?? [])
      .find(link => link.to === '/for-specialists/letters/')
    return archive ? [item, archive] : [item]
  }),
  ...(props.menu.some(item => item.id === 'about' && item.groups?.some(group =>
    group.links?.some(link => link.to?.startsWith('/about/documents/')))) ? [] :
    [{ title: 'Документы АОКБ', to: '/about/documents/?tab=licence' }]),
])
</script>

<template>
  <footer class="hospital-footer">
    <div class="container footer-grid">
      <section class="footer-profile">
        <NuxtLink to="/" class="footer-mark">
          <img src="/images/logo_min.png" alt="" width="44" height="44" />
          <span>{{ hospital.name }}</span>
        </NuxtLink>
        <p class="footer-quote">«Помощь пациенту начинается с внимания»</p>
        <nav class="footer-socials" aria-label="АОКБ в соцсетях">
          <div class="footer-social-links">
            <a href="https://vk.com/gauz_ao_aokb" aria-label="АОКБ ВКонтакте" target="_blank" rel="noopener noreferrer">
              <UIcon name="i-tabler-brand-vk" :size="20" mode="svg" aria-hidden="true" />
            </a>
            <a href="https://max.ru/id2801020845_gos" aria-label="АОКБ в MAX" target="_blank" rel="noopener noreferrer">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false">
                <path fill-rule="evenodd" d="M12.1 1C5.85 1 1 5.75 1 11.92c0 2.26.66 3.86 1.02 5.64.3 1.45.12 2.75.64 3.72.6 1.14 2.41 1.07 4.38-.12A11.1 11.1 0 0 0 12.1 23C18.17 23 23 18.09 23 12S18.17 1 12.1 1Zm.08 5.38a5.63 5.63 0 1 1-3.1 10.33c-.65.48-1.42.83-2.15.94.16-.9.15-1.88-.1-2.7a8.6 8.6 0 0 1-.34-2.83 5.69 5.69 0 0 1 5.69-5.74Z" />
              </svg>
            </a>
          </div>
        </nav>
      </section>

      <nav class="footer-nav" aria-label="Навигация в подвале">
        <ul class="footer-links">
          <li v-for="link in footerLinks" :key="link.to">
            <NuxtLink :to="link.to" :external="link.to.startsWith('https:')">{{ link.title }}</NuxtLink>
          </li>
        </ul>
        <ul v-if="patientLinks.length" class="footer-links patient-pages" aria-label="Страницы для пациентов">
          <li v-for="link in patientLinks" :key="link.to">
            <NuxtLink :to="link.to">{{ link.title }}</NuxtLink>
          </li>
        </ul>
      </nav>

      <section class="footer-contact-column">
        <h2>Контакты</h2>
          <p v-if="!contacts.length">Телефоны временно недоступны</p>
        <details v-if="contacts.length" ref="contactDropdown" class="footer-dropdown" @toggle="onContactToggle">
          <summary :aria-label="`Контактные телефоны: ${contacts[0].phone}`">
            <UIcon name="i-tabler-phone" :size="18" mode="svg" aria-hidden="true" />
            <strong>{{ contacts[0].phone }}</strong>
            <UIcon class="footer-chevron" name="i-tabler-chevron-down" :size="16" mode="svg" aria-hidden="true" />
          </summary>
          <ul class="footer-phone-list">
            <li v-for="contact in contacts" :key="`${contact.label}-${contact.phoneLink}`">
              <a :href="`tel:${contact.phoneLink}`">
                <span class="footer-phone-icon" aria-hidden="true">
                  <UIcon name="i-tabler-phone" :size="18" mode="svg" />
                </span>
                <span><strong>{{ contact.phone }}</strong><small>{{ contact.label }}</small></span>
              </a>
            </li>
          </ul>
        </details>
        <address>
          <UIcon name="i-tabler-map-pin" :size="18" mode="svg" aria-hidden="true" />
          <span>{{ address }}</span>
        </address>
        <NuxtLink to="/contacts" class="footer-all-contacts">Все контакты</NuxtLink>
      </section>

    </div>

    <div class="footer-legal">
      <div class="container footer-legal-inner">
        <span>© {{ new Date().getFullYear() }} {{ hospital.name }}</span>
      </div>
    </div>
  </footer>
</template>

<style scoped>
.hospital-footer {
  border-top: 1px solid #dbe0e8;
  background: var(--brand-graphite, #313b48);
  color: var(--brand-white, #fff);
}
.footer-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.5fr) minmax(0, .95fr);
  gap: clamp(16px, 2vw, 32px);
  align-items: start;
  padding-block: 24px;
}
.footer-grid > section { min-width: 0; }
.footer-grid h2 { margin: 0 0 10px; font-size: 16px; font-weight: 750; }
.footer-grid p { margin: 0; }
.footer-mark { display: inline-flex; align-items: center; gap: 12px; font-weight: 750; line-height: 1.25; }
.footer-mark img { display: block; flex: none; border-radius: 8px; }
.footer-grid .footer-quote { margin-top: 10px; padding-inline-start: 10px; border-inline-start: 2px solid #ff6f15; color: #dbe0e8; font-size: 14px; }
.footer-nav { min-width: 0; }
.footer-nav .patient-pages { display: grid; gap: 6px; margin-top: 14px; padding-top: 12px; border-top: 1px solid #697787; }
.patient-pages a { white-space: normal; overflow-wrap: anywhere; }
.footer-socials { margin-top: 12px; }
.footer-contact-column { padding-inline-start: 16px; border-inline-start: 1px solid #697787; }
.footer-links { display: flex; flex-wrap: wrap; gap: 8px 14px; margin: 0; padding: 0; list-style: none; }
.footer-links a {
  position: relative;
  display: inline-block;
  padding-block: 4px;
  text-decoration: none;
}
.footer-links a::after {
  position: absolute;
  inset: auto 0 0;
  height: 2px;
  background: #ff6f15;
  transform: scaleX(0);
  transform-origin: left;
  content: '';
}
.footer-links a:is(:hover, :focus-visible)::after { transform: scaleX(1); }
.footer-contact-column address {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-block: 10px;
  overflow-wrap: anywhere;
}
.footer-contact-column address svg { flex: none; color: #ffb586; }
.footer-all-contacts, .footer-grid a:hover, .footer-legal a:hover { text-decoration: underline; }
.footer-dropdown { position: relative; }
.footer-dropdown summary {
  display: flex;
  align-items: center;
  gap: 8px;
  width: fit-content;
  max-width: 100%;
  min-height: 44px;
  padding: 6px 9px;
  border: 1px solid #697787;
  border-radius: 8px;
  background: var(--brand-graphite-dark, #252d37);
  list-style: none;
  cursor: pointer;
}
.footer-dropdown summary::-webkit-details-marker { display: none; }
.footer-dropdown summary:focus-visible { outline: 3px solid #ff6f15; outline-offset: 2px; }
.footer-dropdown summary svg { flex: none; }
.footer-dropdown[open] .footer-chevron { transform: rotate(180deg); }
.footer-phone-list {
  max-height: min(46vh, 260px);
  overflow: auto;
  margin: 6px 0 0;
  padding: 4px;
  border: 1px solid #697787;
  border-radius: 10px;
  background: #313b48;
  color: #fff;
  list-style: none;
}
.footer-phone-list a { display: flex; align-items: center; gap: 10px; min-height: 48px; padding: 7px; border-radius: 10px; color: inherit; }
.footer-phone-list a:is(:hover, :focus-visible) { background: #252d37; }
.footer-phone-list small { display: block; color: #dbe0e8; }
.footer-phone-icon { display: grid; flex: 0 0 34px; width: 34px; height: 34px; place-items: center; border-radius: 50%; background: #424e5e; }
.footer-phone-list a:is(:hover, :focus-visible) .footer-phone-icon { background: #ff6f15; color: #171c23; }
.footer-social-links { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 10px; }
.footer-social-links a { display: grid; place-items: center; width: 44px; height: 44px; border: 1px solid #697787; border-radius: 50%; }
.footer-social-links a:is(:hover, :focus-visible) { background: #ff6f15; color: #171c23; }
.footer-legal { background: var(--brand-white, #fff); color: var(--brand-graphite, #313b48); }
.footer-legal-inner { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px 20px; padding-block: 14px; font-size: 13px; }
.footer-legal a { color: inherit; }
:global(.site-shell.accessible-mode) .hospital-footer :is(h2, a, p, address, summary, .footer-legal-inner) { font-size: 18px; }
@media (prefers-reduced-motion: no-preference) {
  .footer-links a::after, .footer-chevron { transition: transform 180ms ease-out; }
  .footer-dropdown[open] .footer-phone-list { animation: footer-list-in 200ms ease-out both; }
  .footer-social-links a:is(:hover, :focus-visible) svg { animation: footer-social-lift 320ms ease-out; }
}
@keyframes footer-list-in { from { opacity: 0; transform: translateY(-5px); } }
@keyframes footer-social-lift { 45% { transform: translateY(-3px) rotate(-8deg); } }
@media (max-width: 760px) {
  .footer-grid { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
  .footer-nav { grid-area: 2 / 1 / 3 / -1; }
  .footer-contact-column { grid-area: 1 / 2; }
}
@media (max-width: 520px) {
  .footer-grid { grid-template-columns: minmax(0, 1fr); }
  .footer-nav, .footer-contact-column, .footer-socials { grid-area: auto; }
  .footer-contact-column { padding: 12px 0 0; border-inline-start: 0; border-top: 1px solid #697787; }
}

/* Overlay above content and map popups (25), below modal dialogs and notifications. */
.footer-dropdown:not([open]) .footer-phone-list { display:none; }
.footer-phone-list {
  position:absolute;
  inset-inline:0;
  bottom:calc(100% + 8px);
  z-index:35;
  width:100%;
  max-width:100%;
  box-sizing:border-box;
  margin:0;
  max-height:var(--footer-list-height, min(46vh, 260px));
  overscroll-behavior:contain;
  box-shadow:0 8px 24px #0004;
}
.footer-dropdown[data-direction="down"] .footer-phone-list { bottom:auto; top:calc(100% + 8px); }
.footer-phone-list a > span:last-child { min-width:0; overflow-wrap:anywhere; }
.footer-dropdown[open] .footer-phone-list { animation:none; }

</style>
