<script setup>

import {filterContacts,contactAnchor,contactMethods,contactMethodHref,hasContactContent,contactExtraLink,publishedContactSource} from '~/shared/contactDirectory.js'
import {contactFromHash} from '~/shared/contentNavigation.js'

const props=defineProps({ settings: { type: Object, required: true }, blockId: String })
const search=ref(''), searchId=useId()
const navigation=inject('pageBlockNavigation',null)
const directory=ref(null)
const published = !props.settings.siteContacts ? usePublishedContacts() : null
const usesSelectedContacts = computed(() => !props.settings.siteContacts && props.settings.contactMode === 'selected')
const entries = computed(() => {
  if (!usesSelectedContacts.value) return props.settings.entries ?? []
  const ids = new Set(props.settings.selectedContactIds ?? [])
  const source = publishedContactSource(published?.data.value)?.entries ?? []
  return [...ids].map(id => source.find(entry => entry.id === id)).filter(Boolean)
})
const contacts=computed(()=>entries.value.filter(hasContactContent))
const showSearch=computed(()=>props.settings.searchable!==false && contacts.value.length>3)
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
    <p v-if="settings.hours">{{ settings.hours }}</p><p v-if="commonGroup" class="contact-group">{{ commonGroup }}</p>
    <label v-if="showSearch" :for="searchId">Поиск по контактам
      <input :id="searchId" v-model="search" type="search" placeholder="Подразделение, телефон или почта" />
    </label>
    <button v-if="showSearch && search" type="button" @click="search=''">Сбросить поиск</button>
    <p v-if="search && !visible.length" role="status">Контакты не найдены.</p>
    <ul v-if="visible.length" class="contact-directory-grid" :class="{'contact-list': contacts.length>3}" :style="{'--contact-columns': Math.min(3, visible.length)}">
      <li v-for="(entry, index) in visible" :key="entry.id || index" :id="contactAnchor(blockId,entry.id)" tabindex="-1">
        <span v-if="usesSelectedContacts && settings.sourceBlockId && settings.sourceBlockId !== blockId" :id="contactAnchor(settings.sourceBlockId,entry.id)" class="contact-anchor" aria-hidden="true"></span>
        <div class="contact-info"><h3>{{ entry.name || 'Контакт' }}</h3>
        <p v-if="entry.group && !commonGroup" class="contact-group">{{ entry.group }}</p><p v-if="entry.purpose">{{ entry.purpose }}</p>
        <p v-if="entry.address"><strong>Адрес:</strong> {{ entry.address }}</p>
        <p v-if="entry.hours" class="contact-hours"><strong>График:</strong> {{ entry.hours }}</p>
        </div><div class="contact-ways"><p v-for="(method, methodIndex) in contactMethods(entry)" :key="methodIndex" class="contact-method">
          <span v-if="method.label">{{ method.label }}: </span>
          <a v-if="contactMethodHref(method)" :href="contactMethodHref(method)">{{ method.value }}</a><span v-else>{{ method.value }}</span>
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
.contact-directory-grid {display:grid;grid-template-columns:repeat(var(--contact-columns,3),minmax(0,1fr));gap:16px;padding:0;margin:12px 0 0;list-style:none}
.contact-directory-grid li {padding:20px;border:1px solid var(--brand-gray,#dbe0e8);border-radius:8px;min-width:0;overflow-wrap:anywhere}
.contact-directory-grid.contact-list {display:block;border-top:1px solid var(--brand-gray,#dbe0e8)}
.contact-list li {display:grid;grid-template-columns:minmax(0,1.7fr) minmax(220px,1fr);gap:24px;padding:16px 0;border:0;border-bottom:1px solid var(--brand-gray,#dbe0e8);border-radius:0}
.contact-directory h3 {font-size:17px;font-weight:650;line-height:1.45;margin:0 0 10px}
.contact-directory p {margin:6px 0;line-height:1.55}.contact-group {color:#5f6b79;font-size:14px}
.contact-method span {display:block;font-size:14px}.contact-method a {font-weight:600;color:inherit;text-decoration:underline;text-underline-offset:3px}
.contact-method a:hover {color:var(--brand-orange-dark,#a74400)}
.contact-ways {align-self:start;min-width:0}.contact-directory strong {font-weight:500;color:#5f6b79}
.contact-hours {white-space:pre-line}
.contact-extra-link {display:inline-flex;align-items:center;gap:6px;margin-top:12px;font-size:14px;font-weight:500;color:inherit;text-decoration:underline;text-underline-offset:3px}
.contact-extra-link:hover {color:var(--brand-orange-dark,#a74400)}
.contact-directory label {display:grid;gap:6px;margin:20px 0 12px;max-width:520px;font-size:14px}
.contact-directory input {padding:11px 12px;border:1px solid var(--brand-gray,#dbe0e8);border-radius:6px;font:inherit;color:inherit;background:white;width:100%;box-sizing:border-box}
.contact-directory button {font:inherit;font-size:14px;color:inherit;border:0;background:transparent;text-decoration:underline;cursor:pointer}
.contact-directory :is(a,button,input,li):focus-visible {outline:2px solid var(--brand-orange,#ff6f15);outline-offset:3px}
.contact-directory li:target {outline:2px solid var(--brand-orange,#ff6f15);outline-offset:4px;scroll-margin-top:100px}
@container(max-width:800px){.contact-directory-grid {grid-template-columns:1fr}.contact-list li {grid-template-columns:1fr;gap:8px}}
</style>
