<script setup>
import { ref, onMounted, defineAsyncComponent, provide, computed } from 'vue'
import { apiRequest } from '../../api/index.js'
const Editor = defineAsyncComponent(() => import('../builder/PageBuilderView.vue'))
const ServiceEditor = defineAsyncComponent(() => import('./directories/services/ServiceDirectoryEditor.vue'))
const PriceEditor = defineAsyncComponent(() => import('./directories/services/ServicePricesEditor.vue'))
const Employees = defineAsyncComponent(() => import('./directories/employees/EmployeeDirectoryView.vue'))
const News = defineAsyncComponent(() => import('./directories/news/NewsDirectoryView.vue'))
const Contacts = defineAsyncComponent(() => import('./directories/contacts/ContactDirectoryView.vue'))
const MedicalDirectory = defineAsyncComponent(() => import('./directories/medical/MedicalDirectoryView.vue'))
const NavigationEditor = defineAsyncComponent(() => import('./navigation/NavigationEditor.vue'))
const navigationEditor = ref(null), navigationLoaded = ref(false)
const medicalDirectory = ref(null), medicalDirectoryLoaded = ref(false)
const contacts = ref(null), contactsLoaded = ref(false)
const news = ref(null), newsLoaded = ref(false)
const serviceEditor=ref(null),directoryLoaded=ref(false),priceLoaded=ref(false)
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
onMounted(async () => { try { await session() } catch {} finally { ready.value = true } })
async function login() {
  busy.value = true; error.value = ''
  try { await apiRequest('/auth/login/',{method:'POST',body:JSON.stringify({username:username.value,password:password.value})}); await session() }
  catch (e) { error.value = e.message }
  finally { password.value = ''; busy.value = false }
}
async function logout() {
  if (navigationEditor.value?.hasUnsaved()) { activeSection.value='navigation'; error.value='Сначала сохраните изменения в меню.'; return }
  if (medicalDirectory.value?.hasUnsaved()) { activeSection.value='medical-directory'; error.value='Сначала сохраните или отмените правки в справочнике.'; return }
  if (contacts.value?.hasUnsaved()) { activeSection.value='contacts'; error.value='Сначала сохраните изменения в контактах.'; return }
  if (news.value?.hasUnsaved()) { activeSection.value='news'; error.value='Сначала сохраните изменения в новостях.'; return }
  if(employees.value?.hasUnsaved()){openEmployees();error.value='Сначала сохраните или закройте профиль сотрудника.';return}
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
    <div class="cms-shell" :class="{ 'cms-shell--compact': !sidebarOpen }">
      <aside v-if="sidebarOpen" class="cms-sidebar" aria-label="Разделы CMS">
        <div class="cms-brand"><strong>АОКБ</strong><span>Управление сайтом</span></div>
        <nav aria-label="Основное меню">
          <button type="button" :class="{ 'cms-nav-current': activeSection==='pages' }" :aria-current="activeSection==='pages'?'page':undefined" @click="activeSection='pages'">Страницы сайта</button>
          <template v-if="['Editor','Administrator'].includes(account.role)">
            <button type="button" :aria-current="activeSection==='navigation'?'page':undefined" :class="{ 'cms-nav-current': activeSection==='navigation' }" @click="navigationLoaded=true;activeSection='navigation'">Навигация сайта</button>
            <button type="button" :class="{ 'cms-nav-current': activeSection==='services' }" :aria-current="activeSection==='services'?'page':undefined" @click="openServiceDirectory">Услуги</button>
            <button type="button" :class="{ 'cms-nav-current': activeSection==='prices' }" :aria-current="activeSection==='prices'?'page':undefined" @click="openPrices">Прейскурант</button>
            <button type="button" :class="{ 'cms-nav-current': activeSection==='news' }" :aria-current="activeSection==='news'?'page':undefined" @click="newsLoaded=true;activeSection='news'">Новости</button>
            <button type="button" :class="{ 'cms-nav-current': activeSection==='contacts' }" :aria-current="activeSection==='contacts'?'page':undefined" @click="contactsLoaded=true;activeSection='contacts'">Контакты</button>
          </template>
          <button type="button" :class="{ 'cms-nav-current': activeSection==='employees' }" :aria-current="activeSection==='employees'?'page':undefined" @click="openEmployees">Сотрудники</button>
          <button v-if="['Editor','Administrator'].includes(account.role)" type="button" :class="{ 'cms-nav-current': activeSection==='medical-directory' }" :aria-current="activeSection==='medical-directory'?'page':undefined" @click="medicalDirectoryLoaded=true;activeSection='medical-directory'">Центры и отделения</button>
        </nav>
        <p class="cms-sidebar-note">Разделы подключаются поэтапно.</p>
      </aside>
      <div class="cms-content">
        <button class="cms-menu-toggle" type="button" :aria-expanded="sidebarOpen" @click="sidebarOpen = !sidebarOpen">{{ sidebarOpen ? 'Свернуть меню' : 'Показать меню' }}</button>
    <div class="cms-account">{{ account.username }} · {{ account.role }} <button type="button" :disabled="busy" @click="logout">Выйти</button><span role="alert">{{ error }}</span></div>
    <div v-show="activeSection==='pages'"><slot><Editor /></slot></div>
        <ServiceEditor v-if="directoryLoaded" v-show="activeSection==='services'" ref="serviceEditor" @close="activeSection='pages'" />
        <Employees v-if="employeesLoaded" v-show="activeSection==='employees'" ref="employees" :can-edit="['Editor','Administrator'].includes(account.role)" />
        <News v-if="newsLoaded" v-show="activeSection==='news'" ref="news" />
        <Contacts v-if="contactsLoaded" v-show="activeSection==='contacts'" ref="contacts" />
        <MedicalDirectory v-if="medicalDirectoryLoaded" v-show="activeSection==='medical-directory'" ref="medicalDirectory" />
        <NavigationEditor v-if="navigationLoaded" v-show="activeSection==='navigation'" ref="navigationEditor" />
        <section v-if="priceLoaded" v-show="activeSection==='prices'" class="cms-prices">
          <h1>Прейскурант</h1>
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
    <p v-if="error" role="alert">{{ error }}</p>
    <p>Используйте учётную запись сайта. Учётная запись PostgreSQL для входа не подходит.</p>
  </form>
</template>
<style scoped>
.cms-shell { display:grid;grid-template-columns:224px minmax(0,1fr);min-height:100dvh;font-family:var(--font-sans, Montserrat, Arial, sans-serif);background:var(--editor-canvas) }
.cms-shell--compact { grid-template-columns:minmax(0,1fr) }
.cms-content { min-width:0;background:var(--editor-surface) }
.cms-sidebar { position:sticky;top:0;align-self:start;height:100dvh;overflow-y:auto;display:flex;flex-direction:column;gap:28px;padding:24px 12px;background:var(--editor-ink);color:var(--brand-white) }
.cms-brand { display:grid;gap:4px;padding:0 12px }
.cms-brand strong { font-size:26px;font-weight:700;color:var(--brand-white) }
.cms-brand span { font-size:13px }
.cms-sidebar nav { display:grid;gap:6px }
.cms-sidebar nav button,.cms-nav-current { display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:46px;padding:10px 12px;font-size:14px;text-align:left;border:0;border-left:3px solid transparent;border-radius:var(--editor-radius-sm) }
.cms-nav-current { background:var(--editor-canvas);color:var(--editor-ink);border-left-color:var(--editor-accent);font-weight:600 }
.cms-sidebar nav button:disabled { background:transparent;color:var(--brand-gray);cursor:default }
.cms-sidebar nav button span { font-size:10px;color:var(--brand-gray);font-weight:400 }
.cms-sidebar-note { margin-top:auto;padding:0 12px;font-size:12px;color:var(--brand-gray) }
.cms-menu-toggle { margin:10px 20px;font-size:13px }
@media(max-width:760px) { .cms-shell {grid-template-columns:minmax(0,1fr)}.cms-sidebar {position:static;height:auto;gap:16px}.cms-sidebar-note {margin:0}.cms-sidebar nav {grid-template-columns:repeat(auto-fit,minmax(170px,1fr))} }
.cms-account,.cms-login { font-family:var(--font-sans, Montserrat, Arial, sans-serif) }
.cms-login { display:grid;gap:18px;max-width:430px;margin:60px auto;padding:24px;color:var(--editor-ink);border:1px solid var(--editor-border);border-top:3px solid var(--editor-accent);border-radius:var(--editor-radius-lg) }
.cms-login label {display:grid;gap:6px}
input,button {border:1px solid var(--editor-border);border-radius:var(--editor-radius-sm);padding:8px 14px;font:inherit}
button {cursor:pointer;background:var(--editor-surface);color:var(--editor-ink)}
button:hover {border-color:var(--editor-accent)}
.cms-login button {background:var(--editor-accent);color:var(--brand-graphite-dark);font-weight:600}
.cms-account {display:flex;flex-wrap:wrap;align-items:center;gap:12px;padding:10px 20px;background:var(--editor-ink);color:var(--brand-white)}
.cms-account button {background:transparent;color:inherit}
.cms-prices {padding:24px;max-width:900px}
</style>
