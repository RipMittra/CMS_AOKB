<script setup>
import { useTransportErrorSource } from "~/composables/useNotifications.js"
import { ref, onMounted, defineAsyncComponent, provide, computed } from 'vue'
import { apiRequest } from '../../api/index.js'
const Editor = defineAsyncComponent(() => import('../builder/PageBuilderView.vue'))
const ServiceEditor = defineAsyncComponent(() => import('./directories/services/ServiceDirectoryEditor.vue'))
const PriceEditor = defineAsyncComponent(() => import('./directories/services/ServicePricesEditor.vue'))
const NsiDirectory = defineAsyncComponent(() => import('./directories/nsi/NsiDirectoryEditor.vue'))
const nsiLoaded = ref(false), nsiBusy = ref(false)
const PageCatalogMembership = defineAsyncComponent(() => import('./directories/medical/PageCatalogMembership.vue'))
const centerMembership=ref(null), departmentMembership=ref(null)
const ServiceCatalogPublisher = defineAsyncComponent(() => import('./directories/services/ServiceCatalogPublisher.vue'))
function editPageContent(id) { window.location.assign('/builder?editPage='+encodeURIComponent(id)) }

const Employees = defineAsyncComponent(() => import('./directories/employees/EmployeeDirectoryView.vue'))
const Reviews = defineAsyncComponent(() => import('./directories/reviews/ReviewsDirectory.vue'))
const News = defineAsyncComponent(() => import('./directories/news/NewsDirectoryView.vue'))
const Contacts = defineAsyncComponent(() => import('./directories/contacts/ContactDirectoryView.vue'))
const MedicalDirectory = defineAsyncComponent(() => import('./directories/medical/MedicalDirectoryView.vue'))
const NavigationEditor = defineAsyncComponent(() => import('./navigation/NavigationEditor.vue'))
const navigationEditor = ref(null), navigationLoaded = ref(false)
const medicalDirectory = ref(null), medicalDirectoryLoaded = ref(false)
const contacts = ref(null), contactsLoaded = ref(false)
const news = ref(null), newsLoaded = ref(false)
const serviceEditor=ref(null),directoryLoaded=ref(false),priceLoaded=ref(false)
const servicesView=ref('catalog')
const activeSection=ref('pages'),priceBlocked=ref(false)
const sidebarOpen = ref(true)
const employees = ref(null), employeesLoaded = ref(false)
function openEmployees() {
  employeesLoaded.value = true
  activeSection.value = 'employees'
}
function openServiceDirectory(){
  if(!['Editor','Administrator'].includes(account.value?.role)){error.value='Справочник услуг доступен редактору и администратору.';return}
  directoryLoaded.value=true;activeSection.value='services'
}
function openPrices(){priceLoaded.value=true;activeSection.value='prices'}
provide('openServicesDirectory',openServiceDirectory)
provide('canManageServices',computed(()=>['Editor','Administrator'].includes(account.value?.role)))
const account = ref(null), ready = ref(false), error = ref(''), username = ref(''), password = ref(''), busy = ref(false)
useTransportErrorSource(error)
async function session() {
  const me = await apiRequest('/auth/me/')
  if (!['Author','Editor','Administrator'].includes(me.role)) throw new Error('Для пользователя не назначена роль CMS.')
  const old = localStorage.getItem('aokb-cms-user')
  if (old !== String(me.id)) {
    localStorage.setItem('aokb-cms-user',String(me.id))
    location.reload()
    return
  }
  account.value = me
}
onMounted(async () => {
  if (window.matchMedia('(max-width:760px)').matches) sidebarOpen.value = false
  try { await session() } catch {} finally { ready.value = true }
})
async function login() {
  busy.value = true; error.value = ''
  try { await apiRequest('/auth/login/',{method:'POST',body:JSON.stringify({username:username.value,password:password.value})}); await session() }
  catch (e) { error.value = e.message }
  finally { password.value = ''; busy.value = false }
}
async function logout() {
  if (navigationEditor.value?.hasUnsaved()) { activeSection.value='navigation'; error.value='Сначала сохраните изменения в меню.'; return }
  if ([centerMembership.value,departmentMembership.value].some(x=>x?.hasUnsaved())) { error.value='Сначала сохраните или отмените правки состава.';return }
  if (medicalDirectory.value?.hasUnsaved()) { activeSection.value='medical-directory'; error.value='Сначала сохраните или отмените правки в справочнике.'; return }
  if (contacts.value?.hasUnsaved()) { activeSection.value='contacts'; error.value='Сначала сохраните изменения в контактах.'; return }
  if (news.value?.hasUnsaved()) { activeSection.value='news'; error.value='Сначала сохраните изменения в новостях.'; return }
  if(employees.value?.hasUnsaved()){openEmployees();error.value='Сначала сохраните или закройте профиль сотрудника.';return}
  if(nsiBusy.value){activeSection.value='nsi';error.value='Дождитесь завершения операции НСИ.';return}
  if(priceBlocked.value){openPrices();error.value='Сначала завершите операцию с прейскурантом.';return}
  if(serviceEditor.value?.hasUnsaved()){error.value='Сначала сохраните или явно отмените изменения в справочнике услуг.';openServiceDirectory();return}
  busy.value = true
  try {
    const { usePageBuilderStore } = await import('../../stores/pageBuilder.js')
    if (await usePageBuilderStore().saveLocalDraft() !== true) throw new Error('Не удалось сохранить локальные правки. Экспортируйте страницу перед выходом.')
    await apiRequest('/auth/logout/',{method:'POST'}); location.reload()
  } catch(e) { error.value=e.message; busy.value=false }
}
</script>
<template>
  <p v-if="!ready" role="status">Проверка доступа к CMS…</p>
  <template v-else-if="account">
    <div class="cms-shell" :class="{ 'cms-shell--directories': !['pages', 'navigation'].includes(activeSection), 'cms-shell--compact': !sidebarOpen, 'cms-shell--navigation': activeSection === 'navigation' }">
      <aside class="cms-sidebar" aria-label="Разделы CMS">
        <div class="cms-brand">
          <div v-if="sidebarOpen"><strong>АОКБ</strong><span>Управление сайтом</span></div>
          <button class="cms-menu-toggle" type="button" :aria-expanded="sidebarOpen" aria-controls="cms-navigation" :aria-label="sidebarOpen ? 'Свернуть меню' : 'Показать меню'" :title="sidebarOpen ? 'Свернуть меню' : 'Показать меню'" @click="sidebarOpen = !sidebarOpen">
            <UIcon :name="sidebarOpen ? 'i-tabler-layout-sidebar-left-collapse' : 'i-tabler-layout-sidebar-left-expand'" :size="22" mode="svg" aria-hidden="true" />
          </button>
        </div>
        <nav id="cms-navigation" v-show="sidebarOpen" aria-label="Основное меню">
          <button type="button" :class="{ 'cms-nav-current': activeSection==='pages' }" :aria-current="activeSection==='pages'?'page':undefined" @click="activeSection='pages'"><UIcon name="i-tabler-files" aria-hidden="true" />Страницы сайта</button>
          <template v-if="['Editor','Administrator'].includes(account.role)">
            <button type="button" :aria-current="activeSection==='navigation'?'page':undefined" :class="{ 'cms-nav-current': activeSection==='navigation' }" @click="navigationLoaded=true;activeSection='navigation'"><UIcon name="i-tabler-sitemap" aria-hidden="true" />Навигация сайта</button>
            <button type="button" :class="{ 'cms-nav-current': ['services','nsi'].includes(activeSection) }" :aria-current="['services','nsi'].includes(activeSection)?'page':undefined" @click="openServiceDirectory"><UIcon name="i-tabler-heart-handshake" aria-hidden="true" />Услуги</button>
            <button type="button" :class="{ 'cms-nav-current': activeSection==='prices' }" :aria-current="activeSection==='prices'?'page':undefined" @click="openPrices"><UIcon name="i-tabler-receipt" aria-hidden="true" />Прейскурант</button>

            <button type="button" :class="{ 'cms-nav-current': activeSection==='reviews' }" @click="activeSection='reviews'"><UIcon name="i-tabler-message" aria-hidden="true" />Отзывы</button>
            <button type="button" :class="{ 'cms-nav-current': activeSection==='news' }" :aria-current="activeSection==='news'?'page':undefined" @click="newsLoaded=true;activeSection='news'"><UIcon name="i-tabler-news" aria-hidden="true" />Новости</button>
            <button type="button" :class="{ 'cms-nav-current': activeSection==='contacts' }" :aria-current="activeSection==='contacts'?'page':undefined" @click="contactsLoaded=true;activeSection='contacts'"><UIcon name="i-tabler-address-book" aria-hidden="true" />Контакты</button>
          </template>
          <button type="button" :class="{ 'cms-nav-current': activeSection==='employees' }" :aria-current="activeSection==='employees'?'page':undefined" @click="openEmployees"><UIcon name="i-tabler-users" aria-hidden="true" />Сотрудники</button>
          <button v-if="['Editor','Administrator'].includes(account.role)" type="button" :class="{ 'cms-nav-current': activeSection==='medical-directory' }" :aria-current="activeSection==='medical-directory'?'page':undefined" @click="medicalDirectoryLoaded=true;activeSection='medical-directory'"><UIcon name="i-tabler-building-hospital" aria-hidden="true" />Центры и отделения</button>
        </nav>
        <div class="cms-account">
          <div class="cms-profile" :title="account.username">
            <UIcon name="i-tabler-user-circle" :size="28" mode="svg" aria-hidden="true" />
            <div v-if="sidebarOpen" class="cms-profile-text"><strong>{{ account.username }}</strong><span>{{ account.role }}</span></div>
          </div>
          <button type="button" :disabled="busy" aria-label="Выйти из CMS" title="Выйти из CMS" @click="logout">
            <UIcon name="i-tabler-logout" :size="20" mode="svg" aria-hidden="true" /><span v-if="sidebarOpen">Выйти</span>
          </button>
        </div>
      </aside>
      <div class="cms-content">
        <p v-if="error" class="cms-account-error cms-context-error" role="alert">{{ error }}</p>
    <div v-show="activeSection==='pages'" class="cms-pages-area" :class="{ 'cms-pages-area--active': activeSection === 'pages' }"><slot><Editor /></slot></div>
        <section v-if="directoryLoaded" v-show="activeSection==='services'">
          <h1>Услуги</h1><p>Добавляйте услуги вручную или из НСИ. Цена необязательна: её можно указать вручную или выбрать из Excel прейскуранта.</p>
          <div class="services-shortcuts"><button @click="nsiLoaded=true;activeSection='nsi'"><UIcon name="i-tabler-book" aria-hidden="true" /> Справочник НСИ</button><button @click="openPrices"><UIcon name="i-tabler-receipt" aria-hidden="true" /> Редакции прейскуранта</button></div>
          <nav class="services-views" aria-label="Рабочие разделы услуг">
            <button type="button" :aria-current="servicesView==='catalog'?'page':undefined" @click="servicesView='catalog'"><UIcon name="i-tabler-list" aria-hidden="true" /> Полный список</button>
            <button type="button" :aria-current="servicesView==='departments'?'page':undefined" @click="servicesView='departments'"><UIcon name="i-tabler-building" aria-hidden="true" /> Подразделения</button>
            <button type="button" :aria-current="servicesView==='cards'?'page':undefined" @click="servicesView='cards'"><UIcon name="i-tabler-cards" aria-hidden="true" /> Отдельные карточки</button>
          </nav>
          <div v-show="servicesView==='catalog'"><ServiceCatalogPublisher /></div>
          <div v-show="servicesView==='departments'"><PageCatalogMembership section="services" ref="departmentMembership" @edit-page="editPageContent" /></div>
          <div v-show="servicesView==='cards'"><ServiceEditor ref="serviceEditor" @close="activeSection='pages'" /></div>
        </section>
        <Employees v-if="employeesLoaded" v-show="activeSection==='employees'" ref="employees" :can-edit="['Editor','Administrator'].includes(account.role)" />
        <Reviews v-if="activeSection==='reviews'" />
        <News v-if="newsLoaded" v-show="activeSection==='news'" ref="news" />
        <Contacts v-if="contactsLoaded" v-show="activeSection==='contacts'" ref="contacts" />
        <section v-if="medicalDirectoryLoaded" v-show="activeSection==='medical-directory'">
          <PageCatalogMembership section="centers" ref="centerMembership" @edit-page="editPageContent" />
          <details class="shared-directory"><summary><UIcon name="i-tabler-building-hospital" aria-hidden="true" /> Общий справочник центров и отделений</summary><p>Общие записи существуют отдельно от списков страниц. Изменение общей записи не заменяет содержимое страницы автоматически.</p><MedicalDirectory ref="medicalDirectory" /></details>
        </section>
        <NavigationEditor v-if="navigationLoaded" v-show="activeSection==='navigation'" ref="navigationEditor" />
        <section v-if="nsiLoaded" v-show="activeSection==='nsi'" class="cms-nsi"><button @click="openServiceDirectory"><UIcon name="i-tabler-arrow-left" aria-hidden="true" /> К сопоставлению услуг</button><NsiDirectory :can-manage="account.role==='Administrator'" @busy="nsiBusy=$event" /></section>
        <section v-if="priceLoaded" v-show="activeSection==='prices'" class="cms-prices">
          <div class="price-intro"><p>При наличии Excel загрузите его позиции для выбора цены в услуге. Без Excel цену можно указать вручную. PDF размещается на странице «Услуги» в блоке документов.</p><button @click="openServiceDirectory"><UIcon name="i-tabler-arrow-left" aria-hidden="true" /> К услугам</button></div>
          <PriceEditor management :model-value="[]" :variants="[]" @blocked="priceBlocked=$event" />
        </section>
      </div>
    </div>
  </template>
  <form v-else class="cms-login" @submit.prevent="login">
    <h1>Вход в CMS</h1>
    <label>Логин <input v-model="username" autocomplete="username" required /></label>
    <label>Пароль <input v-model="password" type="password" autocomplete="current-password" required /></label>
    <button :disabled="busy">{{ busy ? 'Вход…' : 'Войти' }}</button>
    <p v-if="error" role="alert" class="cms-context-error">{{ error }}</p>
    <p>Используйте учётную запись сайта. Учётная запись PostgreSQL для входа не подходит.</p>
  </form>
</template>
<style scoped>
.cms-shell { display:grid;grid-template-columns:248px minmax(0,1fr);min-height:100dvh;font-family:var(--font-sans, Montserrat, Arial, sans-serif);font-size:14px;line-height:1.45;background:var(--editor-canvas);--aokb-ink:var(--editor-ink);--aokb-accent:var(--editor-accent);--aokb-line:var(--editor-border);--aokb-muted:var(--editor-ink-soft);--aokb-soft:var(--editor-canvas);--aokb-control-border:var(--editor-border);--aokb-field-radius:var(--editor-radius-sm);--aokb-card-radius:var(--editor-radius-md);--aokb-accent-soft:var(--editor-selected) }
.cms-shell--directories .cms-content > section { min-width:0;font-size:14px;line-height:1.45 }
.cms-shell--directories .cms-content > section > h1 { margin:24px 24px 8px;font-size:26px;font-weight:700;line-height:1.25 }
.cms-shell--directories .cms-content > section > p { max-width:76ch;margin:0 24px 12px;color:var(--editor-ink-soft) }
.cms-shell--directories .cms-content > section > button { display:inline-flex;align-items:center;gap:6px;margin:0 0 8px 24px;min-height:36px;font-size:14px }
.cms-shell--directories .cms-content > section :deep(h2) { font-size:20px;line-height:1.3 }
.cms-shell--directories .cms-content > section :deep(h3) { font-size:16px;line-height:1.35 }
.cms-shell--directories .cms-content > section :deep(p) { line-height:1.45 }
.cms-shell--directories .cms-content > section :deep(button),.cms-shell--directories .cms-content > section :deep(input),.cms-shell--directories .cms-content > section :deep(select),.cms-shell--directories .cms-content > section :deep(textarea) { font-size:14px }
.cms-shell--directories :deep(.editor-button) { display:inline-flex;align-items:center;justify-content:center;gap:4px;min-height:36px;padding:8px 12px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm);background:var(--editor-surface);color:var(--editor-ink);font:inherit;font-size:14px;font-weight:600;line-height:1.35;cursor:pointer }
.cms-shell--directories :deep(.editor-button:hover:not(:disabled)) { background:var(--editor-canvas) }
.cms-shell--directories :deep(.editor-button--primary) { background:var(--editor-accent);border-color:var(--editor-accent);color:#252d37 }
.cms-shell--directories :deep(.editor-button--primary:hover:not(:disabled)) { background:#ff984f }
.cms-shell--directories :deep(.editor-button:disabled) { opacity:.5;cursor:not-allowed }
.cms-shell--directories :deep(.editor-button:focus-visible) { outline:2px solid var(--editor-focus);outline-offset:2px }
.services-views { display:flex;flex-wrap:wrap;gap:8px;padding:12px 24px;border-bottom:1px solid var(--editor-border) }
.services-shortcuts{display:flex;flex-wrap:wrap;gap:8px;margin:0 24px 4px}.services-shortcuts button{display:inline-flex;align-items:center;gap:6px;min-height:36px;font-size:14px}
.services-views button { display:inline-flex;align-items:center;gap:7px;padding:9px 14px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm);background:var(--editor-surface);color:var(--editor-ink);font:inherit;cursor:pointer }
.services-views button[aria-current] { background:var(--editor-selected);border-color:var(--editor-selected-border);font-weight:700 }
.cms-shell--compact { grid-template-columns:72px minmax(0,1fr) }
.cms-content { min-width:0;background:var(--editor-surface) }
.cms-sidebar { position:sticky;top:0;align-self:start;height:100dvh;overflow:hidden;display:flex;flex-direction:column;gap:24px;padding:24px 12px 16px;background:var(--editor-ink);color:var(--brand-white) }
.cms-brand { display:flex;align-items:center;justify-content:space-between;gap:8px;flex-shrink:0 }
.cms-brand>div {display:grid;gap:4px;min-width:0}
.cms-brand strong { font-size:26px;font-weight:700;color:var(--brand-white) }
.cms-brand span { font-size:13px }
.cms-sidebar nav { display:grid;gap:6px;overflow-y:auto;min-height:0 }
.cms-sidebar nav button,.cms-nav-current { display:flex;align-items:center;justify-content:flex-start;gap:10px;min-height:42px;padding:8px 12px;font-size:14px;text-align:left;border:0;border-left:3px solid transparent;border-radius:var(--editor-radius-sm) }
.cms-sidebar nav button :deep(svg){flex:none;width:18px;height:18px}
.shared-directory{margin:0 24px 24px;padding:12px;border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm)}
.shared-directory > summary{display:flex;align-items:center;gap:7px;cursor:pointer;font-weight:600}.shared-directory > p{max-width:76ch;color:var(--editor-ink-soft)}
.cms-nav-current { background:var(--editor-canvas);color:var(--editor-ink);border-left-color:var(--editor-accent);font-weight:600 }
.cms-sidebar nav button:disabled { background:transparent;color:var(--brand-gray);cursor:default }
.cms-sidebar nav button span { font-size:10px;color:var(--brand-gray);font-weight:400 }
.cms-sidebar .cms-menu-toggle {display:flex;align-items:center;justify-content:center;flex-shrink:0;width:40px;height:40px;padding:8px;background:transparent;color:inherit}
.cms-sidebar button:focus-visible {outline:2px solid var(--editor-accent);outline-offset:2px}
@media(max-width:760px) { .cms-shell:not(.cms-shell--compact) {grid-template-columns:minmax(0,1fr)}.cms-shell:not(.cms-shell--compact) .cms-sidebar {position:static;height:auto;gap:16px}.cms-sidebar nav {grid-template-columns:repeat(auto-fit,minmax(170px,1fr))} }
.cms-account,.cms-login { font-family:var(--font-sans, Montserrat, Arial, sans-serif) }
.cms-login { display:grid;gap:18px;max-width:430px;margin:60px auto;padding:24px;color:var(--editor-ink);border:1px solid var(--editor-border);border-top:3px solid var(--editor-accent);border-radius:var(--editor-radius-lg) }
.cms-login label {display:grid;gap:6px}
input,button {border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm);padding:8px 14px;font:inherit}
button {cursor:pointer;background:var(--editor-surface);color:var(--editor-ink)}
button:hover {border-color:var(--editor-accent)}
.cms-login button {background:var(--editor-accent);color:var(--brand-graphite-dark);font-weight:600}
.cms-account {display:grid;gap:12px;margin-top:auto;padding-top:16px;border-top:1px solid var(--editor-ink-soft);flex-shrink:0}
.cms-profile {display:flex;align-items:center;gap:10px;min-width:0}
.cms-profile>span {flex-shrink:0}
.cms-profile-text {display:grid;min-width:0;gap:2px}
.cms-profile-text strong {overflow-wrap:anywhere;font-size:14px}
.cms-profile-text span {font-size:12px;color:var(--brand-gray)}
.cms-account button {display:flex;align-items:center;justify-content:center;gap:8px;background:transparent;color:inherit}
.cms-account button:disabled {opacity:.5;cursor:default}
.cms-shell--compact .cms-profile {justify-content:center}
.cms-account-error {margin:16px;padding:12px;border:1px solid var(--editor-danger);border-radius:var(--editor-radius-sm);color:var(--editor-danger)}
.cms-prices {padding:24px;max-width:1280px;min-width:0}.price-intro{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:20px}.price-intro p{max-width:76ch;margin:0;color:var(--editor-ink-soft)}.price-intro button{display:inline-flex;align-items:center;gap:6px;min-height:36px;flex:none}
.cms-shell--directories .cms-content > .cms-nsi > button{margin:16px 24px 0}

/* Only the page editor and navigation editor own a viewport. Directory and preview pages scroll normally. */
:global(html:has(.cms-shell--navigation)),
:global(html:has(.cms-pages-area--active .builder-page.is-editing)) { overflow:hidden; }
.cms-shell--navigation,
.cms-shell:has(.cms-pages-area--active .builder-page.is-editing) {
  height:100dvh; min-height:0; overflow:hidden; grid-template-rows:minmax(0,1fr);
}
.cms-shell--navigation .cms-content,
.cms-shell:has(.cms-pages-area--active .builder-page.is-editing) .cms-content {
  display:flex; flex-direction:column; min-height:0; overflow:hidden;
}
.cms-shell--navigation .cms-content > *,
.cms-shell:has(.cms-pages-area--active .builder-page.is-editing) .cms-content > * { min-height:0; }
.cms-shell--navigation .cms-content > :deep(.navigation-editor),
.cms-shell:has(.cms-pages-area--active .builder-page.is-editing) .cms-pages-area--active { flex:1 1 0; min-height:0; overflow:hidden; }
.cms-account-error { flex:none; }
@media(max-width:760px) {
  .cms-shell--compact { grid-template-columns:minmax(0,1fr) }
  .cms-shell--compact .cms-sidebar { position:static;height:auto;padding:8px 12px;gap:8px }
  .cms-shell--compact .cms-brand { justify-content:flex-end }
  .cms-shell--compact .cms-account { display:none }
  .services-views { padding:8px 12px }
  .services-views button { flex:1 1 150px }
  .services-shortcuts { margin:0 12px 4px }
  .services-shortcuts button { flex:1 1 180px;justify-content:center }
  .cms-prices { padding:16px }
  .cms-shell--navigation:not(.cms-shell--compact),
  .cms-shell:not(.cms-shell--compact):has(.cms-pages-area--active .builder-page.is-editing) { grid-template-rows:auto minmax(0,1fr); }
  .cms-shell--navigation:not(.cms-shell--compact) .cms-sidebar,
  .cms-shell:not(.cms-shell--compact):has(.cms-pages-area--active .builder-page.is-editing) .cms-sidebar { max-height:34dvh; overflow:auto; }
}

.cms-content :deep(:is(.news-directory,.contact-directory-editor,.employee-directory,.reviews-admin) > h1),
.cms-content :deep(.navigation-editor > .top h1),
.cms-content :deep(.price-workspace > header h2),
.cms-content :deep(.membership > fieldset > h2) { margin:0 0 8px;font-size:26px;font-weight:700;line-height:1.25 }
.cms-content :deep(.cms-action-bar) { position:sticky;top:0;z-index:3;display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:8px 0;margin-bottom:16px;border-bottom:1px solid var(--editor-border);background:var(--editor-surface, white) }
.cms-content :deep(.cms-action-bar .editor-button) { margin:0 }
</style>
