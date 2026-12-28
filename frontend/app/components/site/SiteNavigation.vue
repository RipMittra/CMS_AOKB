<script setup>
const props = defineProps({ menu: { type: Array, required: true } })
const route = useRoute()
const root = ref(null)
const mobileOpen = ref(false)
const openId = ref(null)
const activeGroup = ref(0)
const triggers = new Map()
const navigationId = useId()
const panelId = `${navigationId}-panel`
const current = computed(() => props.menu.find(item => item.id === openId.value && item.groups?.length))
const currentGroup = computed(() => current.value?.groups?.[activeGroup.value] ?? current.value?.groups?.[0])
function groupTarget(group) {
  return (group.links.find(link => link.title === group.title) || group.links[0])?.to
}
watch(current, value => { if (!value) close(); else if (!value.groups[activeGroup.value]) activeGroup.value = 0 })
function open(item) { openId.value = item.id; activeGroup.value = 0 }
function close(restoreFocus = false) {
  const id = openId.value
  openId.value = null
  if (restoreFocus) triggers.get(id)?.focus()
}
function outside(event) { if (!root.value?.contains(event.target)) { close(); mobileOpen.value = false } }
function escape(event) { if (event.key === 'Escape') { if (openId.value) close(true); else mobileOpen.value = false } }
function leaveMenu(event) { if (!root.value?.contains(event.relatedTarget)) close() }
function desktopHover() {
  return window.matchMedia('(min-width: 801px) and (hover: hover) and (pointer: fine)').matches
}
function hover(item) {
  if (!desktopHover()) return
  if (item) open(item)
  else close()
}
async function chooseSection(item) {
  open(item)
  if (mobileOpen.value) {
    await nextTick()
    document.getElementById(panelId)?.scrollIntoView({ block: 'nearest' })
  }
}
watch(() => route.fullPath, () => { close(); mobileOpen.value = false })
onMounted(() => { document.addEventListener('click', outside); document.addEventListener('keydown', escape) })
onBeforeUnmount(() => { document.removeEventListener('click', outside); document.removeEventListener('keydown', escape) })
</script>
<template>
  <nav ref="root" class="main-nav" aria-label="Главное меню" @focusout="leaveMenu" @mouseleave="desktopHover() && leaveMenu($event)">
    <div class="container navigation-inner">
      <button type="button" class="mobile-menu-toggle" :aria-expanded="mobileOpen" :aria-controls="navigationId" @click="mobileOpen = !mobileOpen; close()">
        <UIcon name="i-tabler-menu-2" :size="20" mode="svg" aria-hidden="true" /> Меню сайта <UIcon :name="mobileOpen ? 'i-tabler-chevron-up' : 'i-tabler-chevron-down'" :size="18" mode="svg" aria-hidden="true" />
      </button>
      <div :id="navigationId" class="nav-content" :class="{ 'is-open': mobileOpen }">
        <template v-for="item in menu" :key="item.id">
          <button v-if="item.groups?.length" :ref="el => el ? triggers.set(item.id, el) : triggers.delete(item.id)" type="button" class="nav-link nav-disclosure" :aria-expanded="openId === item.id" :aria-controls="panelId" @mouseenter="hover(item)" @click="chooseSection(item)">
            {{ item.title }} <UIcon name="i-tabler-chevron-down" :size="16" mode="svg" aria-hidden="true" />
          </button>
          <NuxtLink v-else-if="item.to" :to="item.to" :external="item.to.startsWith('https:')" class="nav-link" @mouseenter="hover()">{{ item.title }}</NuxtLink>
        </template>
      </div>
      <section v-if="current" :id="panelId" class="navigation-panel" :aria-label="current.title">
        <div class="navigation-panel-heading"><h2>{{ current.title }}</h2>
        <NuxtLink v-if="current.to" :to="current.to" :external="current.to.startsWith('https:')" class="navigation-overview" @click="close(); mobileOpen = false">
          {{ current.to.startsWith('https:') ? 'Весь раздел на официальном сайте' : 'Все материалы раздела' }}
          <UIcon :name="current.to.startsWith('https:') ? 'i-tabler-external-link' : 'i-tabler-arrow-right'" :size="14" mode="svg" aria-hidden="true" />
        </NuxtLink>
        <button type="button" class="navigation-close" aria-label="Закрыть раздел меню" @click="close(true)"><UIcon name="i-tabler-x" :size="20" mode="svg" aria-hidden="true" /></button></div>
        <div class="navigation-panel-body">
          <div class="navigation-categories" aria-label="Категории раздела">
            <div v-for="(group, index) in current.groups" :key="group.title"
            class="navigation-category" :class="{ 'is-current': activeGroup === index }"
            @mouseenter="desktopHover() && (activeGroup = index)">
            <NuxtLink v-if="groupTarget(group)" :to="groupTarget(group)"
              :external="groupTarget(group).startsWith('https:')"
              @click="close(); mobileOpen = false">{{ group.title }}</NuxtLink>
            <button type="button" :aria-pressed="activeGroup === index"
              :aria-label="'Показать материалы: ' + group.title" @click="activeGroup = index">
              <UIcon name="i-tabler-chevron-right" :size="18" mode="svg" aria-hidden="true" />
            </button>
          </div>
          </div>
          <div v-if="currentGroup" class="navigation-destinations">
            <h3>{{ currentGroup.title }}</h3>
            <NuxtLink v-for="link in currentGroup.links" :key="`${link.title}:${link.to}`" :to="link.to" :external="link.to.startsWith('https:')" @click="close(); mobileOpen = false">{{ link.title }} <UIcon :name="link.to.startsWith('https:') ? 'i-tabler-external-link' : 'i-tabler-arrow-right'" :size="16" mode="svg" aria-hidden="true" /></NuxtLink>
          </div>
        </div>
      </section>
    </div>
  </nav>
</template>
