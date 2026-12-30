<script setup>

import {contactLayout, isContactsPage, filterContacts,contactAnchor,contactMethods,contactMethodHref,hasContactContent,contactExtraLink,publishedContactSource} from '~/shared/contactDirectory.js'
import {contactFromHash} from '~/shared/contentNavigation.js'

const props=defineProps({ settings: { type: Object, required: true }, blockId: String })
const contactsPage = inject('isContactsPage', null)
const editor = inject('siteContactsEditor', null)
const searchInput = ref(null)
function resetSearch() {
  search.value = ''
  searchInput.value?.focus()
}
const search=ref(''), searchId=useId()
const navigation=inject('pageBlockNavigation',null)
const directory=ref(null)
const preview = inject('previewEmployeeId', null) !== null && inject('medicalDirectory', null)
const published = props.settings.siteContacts ? null : preview ? useContactDraft() : usePublishedContacts()
const usesSelectedContacts = computed(() => !props.settings.siteContacts && props.settings.contactMode === 'selected')
const entries = computed(() => {
  if (!usesSelectedContacts.value) return props.settings.entries ?? []
  const ids = new Set(props.settings.selectedContactIds ?? [])
  const source = publishedContactSource(published?.data.value)?.entries ?? []
  return [...ids].map(id => source.find(entry => entry.id === id)).filter(Boolean)
})
const contacts=computed(()=>entries.value.filter(hasContactContent))
const showSearch=computed(()=>props.settings.searchable!==false && contacts.value.length>3)
const listMode = computed(() => {
  const mode = contactLayout(props.settings, contactsPage?.value ?? isContactsPage(editor?.page.value))
  return mode === 'list' || (mode === 'auto' && contacts.value.length > 3)
})
const visible=computed(()=>filterContacts(contacts.value,showSearch.value?search.value:''))
const commonGroup=computed(()=>{const groups=new Set(contacts.value.map(entry=>entry.group||''));return groups.size===1?[...groups][0]:''})
let scrollRequest=0
watch(() => [navigation?.hash.value,navigation?.enabled.value,entries.value], async () => {
  const request=++scrollRequest
  if (!navigation?.enabled.value) return
  const entry=contactFromHash(props.blockId,entries.value,navigation.hash.value)
    ?? (usesSelectedContacts.value ? contactFromHash(props.settings.sourceBlockId,entries.value,navigation.hash.value) : null)
  if (!entry) return
  search.value=''
  await nextTick()
  if (request!==scrollRequest) return
  const target=document.getElementById(contactAnchor(props.blockId,entry.id))
  if (!target || !directory.value?.contains(target) || !target.getClientRects().length) return
  target.focus({preventScroll:true})
  // `auto` inherits the site's smooth scrolling; a deep link must land immediately.
  target.scrollIntoView({block:'start',behavior:'instant'})
}, {flush:'post',immediate:true})
onBeforeUnmount(() => { scrollRequest++ })
</script>

<template>
  <div ref="directory" class="contact-directory">
    <p v-if="usesSelectedContacts && published?.error.value" role="status">Не удалось загрузить контакты. Обновите страницу.</p>
    <h2 v-if="settings.title">{{ settings.title }}</h2>
    <p v-if="settings.address">{{ settings.address }}</p>
    <p v-if="settings.hours">{{ settings.hours }}</p>
    <component v-if="commonGroup" :is="settings.title ? 'h3' : 'h2'" class="directory-heading">{{ commonGroup }}</component>
    <div v-if="showSearch" class="directory-search">
      <label :for="searchId">Поиск по контактам</label>
      <div class="search-box">
        <UIcon name="i-tabler-search" :size="20" mode="svg" aria-hidden="true" />
        <input ref="searchInput" :id="searchId" v-model="search" type="search" placeholder="Подразделение, телефон или почта" @keydown.esc="resetSearch" />
        <button v-if="search" type="button" aria-label="Сбросить поиск" @click="resetSearch">
          <UIcon name="i-tabler-x" :size="20" mode="svg" aria-hidden="true" />
        </button>
      </div>
      <span role="status">{{ visible.length ? 'Найдено ' + visible.length + ' из ' + contacts.length : 'Контакты не найдены.' }}</span>
    </div>
    <ul v-if="visible.length" class="contact-directory-grid" :class="{'contact-list': listMode}" :style="{'--contact-columns': Math.min(3, contacts.length)}">
      <li v-for="(entry, index) in visible" :key="entry.id || index" :id="contactAnchor(blockId,entry.id)" tabindex="-1">
        <span v-if="usesSelectedContacts && settings.sourceBlockId && settings.sourceBlockId !== blockId" :id="contactAnchor(settings.sourceBlockId,entry.id)" class="contact-anchor" aria-hidden="true"></span>
        <div class="contact-info"><component :is="commonGroup && settings.title ? 'h4' : 'h3'" class="entry-title">{{ entry.name || 'Контакт' }}</component>
        <p v-if="entry.group && !commonGroup" class="contact-group">{{ entry.group }}</p><p v-if="entry.purpose">{{ entry.purpose }}</p>
        <p v-if="entry.address" class="detail"><UIcon name="i-tabler-map-pin" mode="svg" aria-hidden="true" /><span><span class="sr-only">Адрес: </span>{{ entry.address }}</span></p>
        <p v-if="entry.hours" class="detail contact-hours"><UIcon name="i-tabler-clock" mode="svg" aria-hidden="true" /><span><span class="sr-only">График: </span>{{ entry.hours }}</span></p>
        </div>
        <div v-if="contactMethods(entry).some(method => method.value) || contactExtraLink(entry)" class="contact-ways">
        <p v-for="(method, methodIndex) in contactMethods(entry).filter(method => method.value)" :key="methodIndex" class="contact-method">
          <UIcon :name="method.kind === 'email' ? 'i-tabler-mail' : 'i-tabler-phone'" mode="svg" aria-hidden="true" />
          <span><small v-if="method.label">{{ method.label }}</small>
          <a v-if="contactMethodHref(method)" :href="contactMethodHref(method)">{{ method.value }}</a><span v-else>{{ method.value }}</span></span>
        </p>
          <NuxtLink v-if="contactExtraLink(entry)" class="contact-extra-link" :to="contactExtraLink(entry).href" :external="/^https?:/i.test(contactExtraLink(entry).href)">{{ contactExtraLink(entry).text }} <span aria-hidden="true"><UIcon name="i-tabler-arrow-right" mode="svg" :size="16" aria-hidden="true" /></span></NuxtLink>
        </div>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.contact-directory {color:var(--brand-graphite,#313b48);container-type:inline-size}
.contact-anchor {position:absolute;width:0;height:0;overflow:hidden}
.contact-directory h2 {font-size:clamp(22px,2.4vw,28px);font-weight:700;line-height:1.3;margin:0 0 16px}

.contact-directory .directory-heading { margin: 0 0 18px; font-size: clamp(20px, 2cqi, 26px); line-height: 1.3; font-weight: 700; }
.contact-directory-grid {
  display: grid;
  grid-template-columns: repeat(var(--contact-columns), minmax(0, 1fr));
  gap: 20px;
  padding: 0;
  margin: 16px 0 0;
  list-style: none;
}
.contact-directory-grid li {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-width: 0;
  padding: clamp(20px, 2cqi, 24px);
  background: white;
  border: 1px solid var(--brand-gray, #dbe0e8);
  border-radius: 16px;
  overflow-wrap: anywhere;
  scroll-margin-top: 100px;
}
.contact-info, .contact-ways { min-width: 0; display: grid; align-content: start; gap: 10px; }
.contact-ways { margin-top: auto; padding-top: 14px; border-top: 1px solid var(--brand-gray, #dbe0e8); }
.contact-directory .entry-title { margin: 0; font-size: 1.125rem; font-weight: 700; line-height: 1.35; }
.contact-directory li p { margin: 0; line-height: 1.5; }
.contact-group, .contact-method small, .directory-search [role=status] { display: block; font-size: .875rem; color: #536171; }
.detail, .contact-method { display: grid; grid-template-columns: 20px minmax(0, 1fr); gap: 10px; }
.detail > :first-child, .contact-method > :first-child { color: var(--brand-orange-dark,#a74400); width: 20px; height: 20px; margin-top: 2px; }
.contact-hours { white-space: pre-line; }
.contact-directory li a { color: inherit; font-weight: 600; text-decoration: underline; text-underline-offset: 3px; }
.contact-directory li a:hover { color: var(--brand-orange-dark,#a74400); }
.contact-extra-link { display: inline-flex; gap: 6px; align-items: center; justify-self: start; max-width: 100%; }
.contact-directory-grid.contact-list { display: block; border-top: 1px solid var(--brand-gray,#dbe0e8); }
.contact-list li { display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr); padding: 16px 0; border: 0; border-bottom: 1px solid var(--brand-gray,#dbe0e8); border-radius: 0; background: transparent; }
.contact-list .contact-ways { margin: 0; padding: 0; border: 0; }
.contact-list .contact-info:only-child { grid-column: 1 / -1; }
.directory-search { display: grid; grid-template-columns: minmax(0, 720px) auto; gap: 8px 16px; align-items: center; margin: 20px 0 24px; }
.directory-search label { grid-column: 1 / -1; font-weight: 600; }
.search-box { display: flex; align-items: center; gap: 10px; border: 1px solid #8794a2; border-radius: 10px; padding-inline: 14px 2px; background: white; }
.search-box input { flex: 1; min-width: 0; color: inherit; font: inherit; border: 0; background: transparent; padding: 0; height: 48px; outline: none; }
.search-box input::-webkit-search-cancel-button { display: none; }
.search-box button { display: grid; place-items: center; width: 44px; height: 44px; cursor: pointer; color: inherit; border: 0; background: transparent; }
.search-box:focus-within, .contact-directory :is(a,button,li):focus-visible, .contact-directory li:target { outline: 2px solid var(--brand-orange-dark,#a74400); outline-offset: 3px; }
@container (max-width: 1000px) {
  .contact-directory-grid { grid-template-columns: repeat(min(2, var(--contact-columns)), minmax(0, 1fr)); gap: 16px; }
}
@container (max-width: 660px) {
  .contact-directory-grid, .contact-list li, .directory-search { grid-template-columns: minmax(0, 1fr); }
  .contact-list li { gap: 10px; }
  .search-box input { font-size: 1rem; }
}
</style>
