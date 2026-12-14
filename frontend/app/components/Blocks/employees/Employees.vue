<script setup>
import { computed, inject } from 'vue'
import { employeeUrl } from '../../../shared/blocks/employees.js'
const catalogHeadingLevel = inject('catalogHeadingLevel', null)
const catalogDepartmentTitle = inject('catalogDepartmentTitle', null)
const headingLevel = computed(() => catalogHeadingLevel?.value === 4 ? 4 : catalogHeadingLevel?.value === 3 ? 3 : 2)
const props = defineProps({
  settings: {
    type: Object,
    default: () => ({}),
  },
})

const defaultItems = []
const items = computed(() => Array.isArray(props.settings.items) ? props.settings.items : defaultItems)
const normalizedTitle = value => String(value || '').trim().replace(/\s+/g, ' ').toLocaleLowerCase('ru')
function showDepartment(department) {
  return department && normalizedTitle(department) !== normalizedTitle(catalogDepartmentTitle?.value)
}
function officialProfile(url) {
  const safe = employeeUrl(url)
  if (!safe) return false
  try { return ['aokb28.su', 'www.aokb28.su'].includes(new URL(safe).hostname) } catch { return false }
}
const allProfilesOfficial = computed(() => {
  const linked = items.value.filter(item => employeeUrl(item.linkUrl))
  return linked.length > 0 && linked.every(item => officialProfile(item.linkUrl))
})
const initials = name => (typeof name === 'string' ? name.trim().split(/\s+/).slice(0,2).map(part => Array.from(part)[0] || '').join('').toLocaleUpperCase('ru') : '') || '—'
</script>

<template>
  <section class="employees-block">
    <component :is="`h${headingLevel}`" v-if="settings.title" class="employees-heading">{{ settings.title }}</component>
    <p v-if="settings.description" class="section-description">{{ settings.description }}</p>
    <p v-if="allProfilesOfficial" class="employee-source-note">Подробные сведения о сотрудниках — на официальном сайте АОКБ.</p>

    <p v-if="!items.length" class="section-description">Сотрудники пока не добавлены.</p>
    <div v-else class="employee-grid">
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
          <p v-if="item.position" class="employee-position">{{ item.position }}</p>
          <p v-if="showDepartment(item.department)" class="employee-department">{{ item.department }}</p>
          <p v-if="item.experience" class="employee-experience">Стаж: {{ item.experience }}</p>
          <p v-if="item.description">{{ item.description }}</p>
          <a v-if="employeeUrl(item.linkUrl)" class="employee-link" :href="employeeUrl(item.linkUrl)" :aria-label="`${item.name ? `Подробнее: ${item.name}` : 'Подробнее о сотруднике'}${officialProfile(item.linkUrl) ? ' — официальный сайт АОКБ' : ''}`">Подробнее<span v-if="!allProfilesOfficial && officialProfile(item.linkUrl)" class="employee-link-note">На сайте АОКБ</span></a>
        </div>
      </article>
    </div>
  </section>
</template>

<style scoped>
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
@container(max-width:759px) { .employee-grid {grid-template-columns:1fr} }
@container(max-width:379px) {
  .employee-card {grid-template-columns:80px minmax(0,1fr);gap:12px;padding:16px;min-height:144px}
  .employee-media {width:80px;height:80px}
}
@container(max-width:279px) {
  .employee-card {grid-template-columns:minmax(0,1fr)}
}
</style>
