<script setup>
import { paidServicesUrl } from '~/shared/siteNavigation.js'

const props = defineProps({ contacts: { type: Array, required: true }, address: { type: String, required: true }, accessible: Boolean })
defineEmits(['toggle-accessible'])
const accessibilityLabel = computed(() => props.accessible ? 'Обычная версия' : 'Версия для слабовидящих')
const contactsMenu = ref(null)

function closeContacts(event) {
  if (event?.key === 'Escape') contactsMenu.value.querySelector('summary').focus()
  contactsMenu.value.open = false
}
</script>
<template><header class="site-header"><div class="container header-content">
  <NuxtLink to="/" class="brand" aria-label="АОКБ — главная"><div class="brand-logo">
    <img src="/images/logo.svg" alt="Амурская областная клиническая больница" width="260" height="80" />
  </div></NuxtLink>
  <div class="header-actions">
    <details ref="contactsMenu" class="header-contacts" @keydown.esc="closeContacts">
      <summary>
        <UIcon :name="contacts.length ? 'i-tabler-phone' : 'i-tabler-map-pin'" :size="18" mode="svg" aria-hidden="true" />
        {{ contacts[0]?.phone || 'Контакты' }}
        <UIcon name="i-tabler-chevron-down" :size="16" mode="svg" aria-hidden="true" />
      </summary>
      <address class="contacts-panel" aria-label="Контакты больницы">
        <p v-if="!contacts.length" role="status">Телефоны временно недоступны</p>
        <a v-for="contact in contacts" :key="`${contact.label}-${contact.phoneLink}`" :href="`tel:${contact.phoneLink}`">
          <span class="contact-badge" aria-hidden="true">
            <UIcon class="phone-glyph" name="i-tabler-phone" :size="18" mode="svg" />
          </span>
          <span><strong>{{ contact.phone }}</strong><span class="contact-label">{{ contact.label }}</span></span>
        </a>
        <NuxtLink to="/contacts" @click="closeContacts">
          <span class="contact-badge" aria-hidden="true">
            <UIcon class="pin-glyph" name="i-tabler-map-pin" :size="18" mode="svg" />
          </span>
          <span><span class="contact-label">Адрес</span>{{ address }}</span>
        </NuxtLink>
      </address>
    </details>
    <div class="accessibility-action">
      <button class="eyeglass-button" type="button" :aria-label="accessibilityLabel" :aria-pressed="accessible" @click="$emit('toggle-accessible')">
        <UIcon name="i-tabler-eyeglass" :size="24" mode="svg" aria-hidden="true" />
      </button>
      <span class="accessibility-hint" aria-hidden="true">{{ accessibilityLabel }}</span>
    </div>
    <NuxtLink :to="paidServicesUrl" external class="header-paid">Платные услуги</NuxtLink>
  </div>
</div></header></template>

<style scoped>
.header-content { min-height: 0; padding-block: 12px; }
.header-actions { display: flex; align-items: center; justify-content: flex-end; flex-wrap: wrap; gap: 8px; }
.accessibility-action { position: relative; }
.eyeglass-button, .header-paid { display: inline-flex; align-items: center; justify-content: center; min-height: 44px; border-radius: 8px; color: #222; }
.eyeglass-button { width: 44px; background: #f4f5f7; border: 1px solid #dbe0e8; cursor: pointer; }
.eyeglass-button[aria-pressed=true] { background: #fff0e5; border-color: #ff6f15; }
.header-paid { background: #ff6f15; padding-inline: 12px; font-size: 14px; font-weight: 700; }
.accessibility-hint {
  display: none; position: absolute; z-index: 31; inset-inline-end: 0; inset-block-start: 100%;
  width: max-content; max-width: 210px; padding: 9px 12px; border: 2px solid #ff6f15;
  border-radius: 8px; color: #fff; background: #313b48; font-size: 14px; font-weight: 700;
}
.accessibility-action:hover .accessibility-hint,
.accessibility-action:focus-within .accessibility-hint { display: block; }
.header-contacts { position: relative; }
.header-contacts summary {
  display: flex;
  align-items: center;
  gap: 9px;
  min-height: 44px;
  padding-inline: 8px;
  color: #313b48;
  font-weight: 700;
  list-style: none;
  cursor: pointer;
}
.header-contacts summary::-webkit-details-marker { display: none; }
.header-contacts summary:focus-visible { outline: 3px solid #ff6f15; outline-offset: 2px; }
.header-contacts details[open] summary svg:last-child { transform: rotate(180deg); }
.contacts-panel {
  position: absolute;
  inset-inline-end: 0;
  z-index: 30;
  display: grid;
  gap: 6px;
  width: min(320px, calc(100vw - 40px));
  padding: 12px;
  background: #313b48;
  border: 1px solid #647080;
  border-radius: 16px;
  box-shadow: 0 14px 32px #313b4840;
}
.contacts-panel a {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  align-items: center;
  gap: 12px;
  min-height: 56px;
  padding: 8px;
  border-radius: 12px;
  color: #fff;
  text-decoration: none;
}
.contacts-panel .contact-label { display: block; color: #dbe0e8; }
.contact-badge {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: #424e5e;
  color: #dbe0e8;
}
.contacts-panel a:is(:hover, :focus-visible) { background: #252d37; }
.contacts-panel a:is(:hover, :focus-visible) .contact-badge {
  background: #ff6f15;
  color: #222;
  box-shadow: 0 0 0 3px #252d37;
}
@media (prefers-reduced-motion: no-preference) {
  .contact-badge { transition: transform 180ms ease-out; }
  .contacts-panel a:is(:hover, :focus-visible) .contact-badge { transform: translateY(-4px); }
  .contacts-panel a:is(:hover, :focus-visible) .phone-glyph { animation: ring 420ms ease-out; }
  .contacts-panel a:is(:hover, :focus-visible) .pin-glyph { animation: mark 420ms ease-out; }
}
@keyframes ring { 25% { transform: rotate(-15deg); } 55% { transform: rotate(12deg); } }
@keyframes mark { 45% { transform: translateY(-4px); } }
@media (max-width: 600px) {
  .header-content { position: relative; }
  .header-actions { justify-content: center; }
  .header-contacts { position: static; }
  .contacts-panel { inset-inline: 50% auto; transform: translateX(-50%); }
}
</style>
