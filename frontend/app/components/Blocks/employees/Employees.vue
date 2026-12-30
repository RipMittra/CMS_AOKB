<script setup>
import { computed, inject, ref, watch } from 'vue'
import { employeeUrl } from '../../../shared/blocks/employees.js'
import { phoneHref } from '../../../shared/contactLinks.js'
import EmployeeCatalog from './EmployeeCatalog.vue'
import TextBlock from '../basic/text/TextBlock.vue'
import EmployeeSelectedProfile from './EmployeeSelectedProfile.vue'
const catalogHeadingLevel = inject('catalogHeadingLevel', null)
const catalogDepartmentTitle = inject('catalogDepartmentTitle', null)
const catalogOrigin = inject('employeeCatalogOrigin', null)
const headingLevel = computed(() => catalogHeadingLevel?.value === 4 ? 4 : catalogHeadingLevel?.value === 3 ? 3 : 2)
const props = defineProps({
  publicItems: Boolean,
  settings: {
    type: Object,
    default: () => ({}),
  },
})

const photoFailed = ref(false)
const defaultItems = []
const storedItems = computed(() => Array.isArray(props.settings.items) ? props.settings.items : defaultItems)
watch(() => storedItems.value[0]?.imageUrl, () => { photoFailed.value = false })
const referenceId = item => (Number.isInteger(item.employeeId) && item.employeeId > 0 ? String(item.employeeId) : /^profile-([1-9][0-9]{0,9})$/.exec(item.id || '')?.[1])
const referenceIds = computed(() => props.settings.displayMode === 'profile' || props.publicItems ? '' : [...new Set(storedItems.value.map(referenceId).filter(Boolean))].join(','))
const preview = inject('previewEmployeeId', null) !== null
const { data: references, error: referenceError, status: referenceStatus } = useFetch(preview ? '/api/cms/employees/resolve/' : '/api/public/employees/resolve/', {
  server: !preview,
  query: computed(() => ({ ids: referenceIds.value })), immediate: Boolean(referenceIds.value),
  watch: [referenceIds], retry: 0,
})
const items = computed(() => storedItems.value.flatMap(item => {
  if (!referenceId(item) || props.publicItems || props.settings.displayMode === 'profile') return [item]
  const live = references.value?.items?.find(row => String(row.employeeId) === referenceId(item))
  return live && !referenceError.value ? [live] : /^profile-([1-9][0-9]{0,9})$/.test(item.id || '') ? [] : [item]
}))
const normalizedTitle = value => String(value || '').trim().replace(/\s+/g, ' ').toLocaleLowerCase('ru')
function otherDepartments(department) {
  return [...new Set((department || '').split('; ').filter(title =>
    normalizedTitle(title) !== normalizedTitle(catalogDepartmentTitle?.value)))].join('; ')
}
function profileLink(item) {
  if (preview && referenceId(item)) return '/employee-preview?id=' + referenceId(item)
  const url = employeeUrl(item.linkUrl)
  if (!catalogOrigin?.value || !/^\/employee\/?\?id=[1-9]\d{0,9}$/.test(url)) return url
  return url + '&' + new URLSearchParams(catalogOrigin.value).toString()
}
function officialProfile(url) {
  const safe = employeeUrl(url)
  if (!safe) return false
  try { return ['aokb28.su', 'www.aokb28.su'].includes(new URL(safe).hostname) } catch { return false }
}
const leader = computed(() => props.settings.title === 'Руководитель' && storedItems.value.length === 1)
const allProfilesOfficial = computed(() => {
  const linked = items.value.filter(item => employeeUrl(item.linkUrl))
  return linked.length > 0 && linked.every(item => officialProfile(item.linkUrl))
})
const initials = name => (typeof name === 'string' ? name.trim().split(/\s+/).slice(0,2).map(part => Array.from(part)[0] || '').join('').toLocaleUpperCase('ru') : '') || '—'
</script>

<template>
  <EmployeeSelectedProfile v-if="settings.displayMode === 'selected'" />
  <EmployeeCatalog v-else-if="settings.displayMode === 'directory'" :settings="settings" />
  <section v-else-if="settings.displayMode === 'profile' && storedItems[0]" class="employee-profile">
    <div class="employee-profile-text">
      <div v-if="storedItems[0].position || storedItems[0].department || storedItems[0].experience" class="profile-summary">
        <p v-if="storedItems[0].position" class="profile-position"><strong>Должность</strong>{{ storedItems[0].position }}</p>
        <p v-if="storedItems[0].department"><strong>Подразделение</strong>{{ storedItems[0].department }}</p>
        <p v-if="storedItems[0].experience"><strong>Стаж</strong>{{ storedItems[0].experience }}</p>
      </div>
      <div v-if="storedItems[0].description || storedItems[0].biographyHtml" class="profile-detail">
        <p v-if="storedItems[0].description">{{ storedItems[0].description }}</p>
        <TextBlock v-if="storedItems[0].biographyHtml" :settings="{ descriptionHtml: storedItems[0].biographyHtml }" />
      </div>
      <div v-if="storedItems[0].education" class="profile-detail"><strong>Образование</strong><p>{{ storedItems[0].education }}</p></div>
      <div v-if="storedItems[0].accreditation" class="profile-detail"><strong>Периодическая аккредитация</strong><p>{{ storedItems[0].accreditation }}</p></div>
      <div v-if="storedItems[0].qualification" class="profile-detail"><strong>Квалификационная категория</strong><p>{{ storedItems[0].qualification }}</p></div>
    </div>
    <div class="employee-profile-media">
      <img v-if="employeeUrl(storedItems[0].imageUrl) && !photoFailed" @error="photoFailed = true" class="employee-profile-photo" :src="employeeUrl(storedItems[0].imageUrl)" :alt="storedItems[0].name" />
      <div v-else class="employee-profile-placeholder" aria-label="Фотография пока не добавлена">{{ initials(storedItems[0].name) }}</div>
    </div>
  </section>
  <section v-else class="employees-block" :class="{'employee-compact': settings.presentation === 'people'}">
    <component :is="`h${headingLevel}`" v-if="settings.title" class="employees-heading">{{ settings.title }}</component>
    <p v-if="settings.description && !leader" class="section-description">{{ settings.description }}</p>
    <p v-if="allProfilesOfficial" class="employee-source-note">Подробные сведения о сотрудниках — на официальном сайте АОКБ.</p>

    <p v-if="referenceError && referenceIds" role="status">Не удалось загрузить связанные профили сотрудников.</p>
    <p v-else-if="referenceStatus === 'pending' && referenceIds" role="status">Загрузка сотрудников…</p>
    <p v-else-if="!items.length" class="section-description">{{ storedItems.length ? 'Нет опубликованных профилей для этой подборки.' : 'Сотрудники пока не добавлены.' }}</p>
    <div v-else class="employee-grid" :style="{'--employee-columns': Math.min(3, items.length)}">
      <article
        v-for="(item, index) in items"
        :key="item.id || index"
        class="employee-card"
      >
        <div class="employee-media">
        <img
          v-if="employeeUrl(item.imageUrl)"
          class="employee-image"
          :src="employeeUrl(item.imageUrl)"
          :alt="item.name || 'Фотография сотрудника'"
          loading="lazy"
          decoding="async"
        />
        <div v-else class="employee-image-placeholder" aria-hidden="true">
          <span>{{ initials(item.name) }}</span>
        </div>
        </div>

        <div class="employee-card-content">
          <component :is="`h${headingLevel + 1}`" class="employee-name">{{ item.name }}</component>
          <p v-if="leader && settings.description" class="employee-position">{{ settings.description }}</p>
          <p v-else-if="item.position" class="employee-position">{{ item.position }}</p>
          <p v-if="otherDepartments(item.department)" class="employee-department">{{ otherDepartments(item.department) }}</p>
          <p v-if="!referenceId(item) && item.experience" class="employee-experience">Стаж: {{ item.experience }}</p>
          <p v-if="!referenceId(item) && item.description">{{ item.description }}</p>
          <p v-if="item.phone" class="employee-phone"><span v-if="item.phoneLabel">{{ item.phoneLabel }}: </span><a v-if="phoneHref(item.phone)" :href="phoneHref(item.phone)">{{ item.phone }}</a><span v-else>{{ item.phone }}</span></p>
          <a v-if="employeeUrl(item.linkUrl)" class="employee-link" :href="profileLink(item)" :aria-label="`${item.name ? `Подробнее: ${item.name}` : 'Подробнее о сотруднике'}${officialProfile(item.linkUrl) ? ' — официальный сайт АОКБ' : ''}`">Подробнее<span v-if="!allProfilesOfficial && officialProfile(item.linkUrl)" class="employee-link-note">На сайте АОКБ</span></a>
        </div>
      </article>
    </div>
  </section>
</template>

<style scoped>
.employee-profile{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,320px);gap:32px;align-items:start;container-type:inline-size}
.employee-profile-text{display:grid;gap:14px;min-width:0;line-height:1.6;overflow-wrap:anywhere;text-align:left;color:var(--brand-graphite,#313b48)}
.profile-summary{display:grid;gap:12px;padding:20px 24px;border-inline-start:4px solid var(--brand-orange,#ff6f15);border-radius:10px;background:var(--brand-gray-light,#f4f5f7)}
.profile-summary p,.profile-detail p{margin:0;white-space:pre-line}
.profile-summary strong,.profile-detail strong{display:block;font-size:.875rem;font-weight:650;margin-bottom:4px;color:var(--brand-graphite,#313b48)}
.profile-summary .profile-position{font-size:1.125rem;font-weight:600}
.profile-detail{padding:16px 20px;border:1px solid var(--brand-gray,#dbe0e8);border-radius:10px;background:var(--brand-white,#fff)}
.profile-detail>strong{display:flex;align-items:baseline;gap:10px;font-size:1rem;margin-bottom:8px}
.profile-detail>strong::before{content:"";flex:none;width:7px;height:7px;border-radius:50%;background:var(--brand-orange,#ff6f15);align-self:center}
.employee-profile-media{box-sizing:border-box;position:relative;width:100%;max-width:320px;aspect-ratio:4/5;border-radius:12px;overflow:hidden;justify-self:end;background:var(--brand-gray-light,#f4f5f7)}
.employee-profile-media .employee-profile-photo{position:absolute;inset:0;display:block;width:100%;height:100%;max-width:none;max-height:none;margin:0;border-radius:0;object-fit:cover;object-position:center 25%}
.employee-profile-placeholder{position:absolute;inset:0;display:grid;place-items:center;font-size:3rem;font-weight:600;color:var(--brand-graphite,#313b48);border-top:4px solid var(--brand-orange,#ff6f15)}
@media(max-width:700px){.employee-profile{grid-template-columns:minmax(0,1fr);gap:20px}.employee-profile-media{grid-row:1;justify-self:center}.profile-summary,.profile-detail{padding:16px}}
.employees-block {container-type:inline-size}
.employees-heading {
  margin: 0 0 10px;
  color: var(--brand-graphite, #313b48);
  font-size: 1.5rem;
  font-weight: 650;
  line-height: 1.3;
}
.section-description {
  max-width: 760px;
  margin: 0 0 22px;
  color: var(--text-muted, #737b86);
}
.employee-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  margin-top: 20px;
  align-items: stretch;
}
.employee-card {
  display: grid;
  grid-template-columns: 112px minmax(0, 1fr);
  align-items: start;
  gap: 20px;
  padding: 20px;
  min-height: 184px;
  box-sizing: border-box;
  min-width: 0;
  border: 1px solid var(--brand-gray, #dbe0e8);
  border-radius: 10px;
  background: var(--brand-white, #fff);
  overflow: hidden;
}
.employee-media {
  display: grid;
  place-items: center;
  width: 112px;
  height: 112px;
  border-radius: 50%;
  overflow: hidden;
  background: var(--brand-gray-light, #f4f5f7);
}
.employee-image {
  display: block;
  width: 100%;
  height: 100%;
  min-height: 0;
  object-fit: cover;
  object-position: center 25%;
}
.employee-image-placeholder {
  display: flex;
  width: 100%;
  height: 100%;
  border-radius: 50%;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: var(--brand-gray-light, #f4f5f7);
  color: var(--text-muted, #737b86);
  font-size: 13px;
}
.employee-image-placeholder span:first-child { font-size: 22px; font-weight:650; color:var(--brand-graphite,#313b48); }
.employee-card-content {
  display: flex;
  flex: 1;
  flex-direction: column;
  align-items: flex-start;
  padding: 0;
  overflow-wrap: anywhere;
  min-width: 0;
  align-self: stretch;
}
.employee-card-content .employee-name {
  margin: 0 0 8px;
  color: var(--brand-graphite, #313b48);
  font-size: 1.125rem;
  font-weight: 650;
  line-height: 1.4;
}
.employee-card-content p {
  margin: 0 0 8px;
  color: var(--text-muted, #737b86);
  font-size: 1rem;
  line-height: 1.5;
}
.employee-card-content .employee-position { color: var(--brand-graphite, #313b48); font-weight: 400; }
.employee-card-content .employee-experience { font-size: .875rem; }
.employee-link {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 10px;
  margin-top: auto;
  padding-top: 12px;
  padding-bottom: 6px;
  color: var(--brand-orange-dark, #d95b00);
  font-size: .875rem;
  font-weight: 600;
  text-decoration: underline;
  text-underline-offset: 3px;
}
.employee-link:hover { color: var(--brand-graphite, #313b48); }
.employee-link:focus-visible { outline: 2px solid var(--brand-orange, #ff6f15); outline-offset: 4px; border-radius: 2px; }
.employee-link-note { color: var(--text-muted, #737b86); font-weight: 400; }
.employee-source-note { margin: 0 0 16px; color: var(--text-muted, #737b86); font-size: .875rem; line-height: 1.5; }
.employee-compact .employee-grid {grid-template-columns:repeat(var(--employee-columns,3),minmax(0,1fr));gap:16px;margin-top:0}
.employee-compact .employee-card {grid-template-columns:72px minmax(0,1fr);gap:14px;padding:16px;min-height:0}
.employee-compact .employee-media {width:72px;height:88px;border-radius:8px}
.employee-compact .employee-image {width:100%;height:100%;object-fit:cover;object-position:center top;border-radius:8px}
.employee-compact .employee-image-placeholder {border-radius:8px}
.employee-compact .employee-name {font-size:17px}
.employee-compact .employee-card-content p {font-size:15px;line-height:1.55}
.employee-phone a {color:inherit;text-decoration:underline;text-underline-offset:3px}
.employee-phone a:focus-visible {outline:2px solid var(--brand-orange,#ff6f15);outline-offset:3px}
@container(max-width:1099px) and (min-width:760px){.employee-compact .employee-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@container(max-width:759px){.employee-compact .employee-grid{grid-template-columns:1fr}}
@container(max-width:759px) { .employee-grid {grid-template-columns:1fr} }
@container(max-width:379px) {
  .employee-card {grid-template-columns:80px minmax(0,1fr);gap:12px;padding:16px;min-height:144px}
  .employee-media {width:80px;height:80px}
}
@container(max-width:279px) {
  .employee-card {grid-template-columns:minmax(0,1fr)}
}
</style>
