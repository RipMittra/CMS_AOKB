<script setup>
import { apiRequest } from '../../../api/index.js'
import { navigation, sectionOverviewPaths } from '../../../shared/siteNavigation.js'

const pages = ref([]), state = ref(null), menu = ref([]), baseline = ref('')
const active = ref(0), busy = ref(false), error = ref(''), notice = ref('')
const dirty = computed(() => JSON.stringify(menu.value) !== baseline.value)
defineExpose({ hasUnsaved: () => Boolean(state.value && dirty.value) || busy.value })

function pageId(path) {
  return pages.value.find(page => page.path.replace(/\/$/, '') === path.replace(/\/$/, ''))?.pageId
}
function target(path, preferred = path) {
  const id = pageId(preferred) || pageId(path)
  return id ? { pageId: id } : path.startsWith('https://') ? { url: path } : { pageId: null }
}
function defaults() {
  return navigation.map(section => ({
    id: section.id, target: target(section.to, sectionOverviewPaths[section.id]),
    groups: (section.groups ?? []).map(group => ({ title: group.title,
      links: group.links.filter(link => !link.publishedOnly || pageId(link.to)).map(link => ({
        title: link.title, target: target(link.to, link.localPath),
      })),
    })),
  }))
}
function setTarget(row, value) {
  row.target = value === 'external' ? { url: '' } : { pageId: Number(value) || null }
}
function move(links, index, step) {
  const [link] = links.splice(index, 1)
  links.splice(index + step, 0, link)
}
async function loadPages() {
  const options = await apiRequest('/cms/link-options/')
  pages.value = options.filter(page => page.state === 'published').map(page => ({ ...page, pageId: Number(page.id.slice(10)) }))
}
async function refreshPages() {
  busy.value = true
  error.value = ''
  try { await loadPages() }
  catch (failure) { error.value = failure.message }
  finally { busy.value = false }
}
async function request(action) {
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    if (!action) await loadPages()
    state.value = await apiRequest('/cms/navigation/', action ? {
      method: 'POST', body: JSON.stringify({ action, revision: state.value.revision, ...(action === 'save' ? { menu: menu.value } : {}) }),
    } : undefined)
    menu.value = state.value.menu ?? defaults()
    baseline.value = JSON.stringify(menu.value)
    if (action) notice.value = action === 'save' ? 'Черновик меню сохранён.' : 'Меню опубликовано.'
  } catch (failure) { error.value = failure.message }
  finally { busy.value = false }
}
const section = computed(() => menu.value[active.value])
onMounted(() => request())
</script>

<template>
  <section class="navigation-editor">
    <h1>Навигация сайта</h1>
    <p>Выберите раздел меню, затем настройте его основную ссылку и ссылки внутри раздела.</p>
    <p v-if="notice" role="status">{{ notice }}</p>
    <p v-if="error" role="alert">{{ error }}</p>
    <button v-if="!state && error" type="button" @click="request()">Повторить загрузку</button>
    <fieldset v-if="section" :disabled="busy">
      <button type="button" @click="refreshPages">Обновить список страниц</button>
      <label>Раздел <select v-model="active"><option v-for="(row, index) in navigation" :key="row.id" :value="index">{{ row.title }}</option></select></label>
      <label>Основная ссылка
        <select :value="section.target.url !== undefined ? 'external' : section.target.pageId" @change="setTarget(section, $event.target.value)">
          <option value="">Выберите страницу</option><option value="external">Внешний адрес</option>
          <option v-if="section.target.pageId && !pages.some(page => page.pageId === section.target.pageId)" :value="section.target.pageId">Ранее выбранная страница</option>
          <option v-for="page in pages" :key="page.id" :value="page.pageId">{{ page.title }} · {{ page.path }}</option>
        </select>
      </label>
      <label v-if="section.target.url !== undefined">Внешний адрес <input v-model="section.target.url" type="url" /></label>
      <section v-for="(group, groupIndex) in section.groups" :key="groupIndex" class="navigation-group">
        <label>Подпись группы <input v-model="group.title" maxlength="120" /></label>
        <div v-for="(link, index) in group.links" :key="index" class="navigation-item">
          <label>Подпись пункта <input v-model="link.title" maxlength="120" /></label>
          <label>Куда ведёт пункт
            <select :value="link.target.url !== undefined ? 'external' : link.target.pageId" @change="setTarget(link, $event.target.value)">
              <option value="">Выберите страницу</option><option value="external">Внешний адрес</option>
              <option v-if="link.target.pageId && !pages.some(page => page.pageId === link.target.pageId)" :value="link.target.pageId">Ранее выбранная страница</option>
              <option v-for="page in pages" :key="page.id" :value="page.pageId">{{ page.title }} · {{ page.path }}</option>
            </select>
          </label>
          <label v-if="link.target.url !== undefined">Внешний адрес <input v-model="link.target.url" type="url" /></label>
          <div class="navigation-actions">
            <button type="button" :disabled="index === 0" @click="move(group.links, index, -1)">Выше</button>
            <button type="button" :disabled="index === group.links.length - 1" @click="move(group.links, index, 1)">Ниже</button>
            <button type="button" @click="group.links.splice(index, 1)">Удалить пункт</button>
          </div>
        </div>
        <div class="navigation-actions">
          <button type="button" :disabled="group.links.length >= 30" @click="group.links.push({ title: '', target: { pageId: null } })">Добавить пункт</button>
          <button type="button" @click="section.groups.splice(groupIndex, 1)">Удалить группу</button>
        </div>
      </section>
      <button type="button" :disabled="section.groups.length >= 12" @click="section.groups.push({ title: '', links: [] })">Добавить группу ссылок</button>
      <div class="navigation-actions">
        <button type="button" :disabled="!dirty && Boolean(state.revision)" @click="request('save')">Сохранить черновик</button>
        <button class="navigation-publish" type="button" :disabled="dirty || !state.has_changes" @click="request('publish')">Опубликовать меню</button>
      </div>
    </fieldset>
  </section>
</template>

<style scoped>
.navigation-editor { max-width: 62rem; padding: 1.5rem; }
h1 { font-size: 1.5rem; font-weight: 700; }
fieldset, .navigation-group, .navigation-item, label { display: grid; gap: .55rem; min-width: 0; }
fieldset { margin-top: 1rem; }
.navigation-group, .navigation-item { border: 1px solid #d5dce6; border-radius: .5rem; padding: .8rem; }
input, select, button { border: 1px solid #aebccd; border-radius: .4rem; padding: .45rem .65rem; background: white; }
button { justify-self: start; }
button:disabled { opacity: .5; }
.navigation-actions { display: flex; flex-wrap: wrap; gap: .45rem; }
.navigation-publish { background: #ff781f; color: #202936; }
</style>
