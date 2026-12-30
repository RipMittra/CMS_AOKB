<script setup>
defineProps({ items: { type: Array, required: true } })
</script>

<template>
  <nav v-if="items.length > 1" class="container breadcrumbs" aria-label="Хлебные крошки">
    <ol itemscope itemtype="https://schema.org/BreadcrumbList">
      <li v-for="(item, index) in items" :key="index" itemprop="itemListElement"
        itemscope itemtype="https://schema.org/ListItem">
        <NuxtLink v-if="index < items.length - 1" :to="item.path" itemprop="item">
          <span itemprop="name">{{ item.title }}</span>
        </NuxtLink>
        <span v-else aria-current="page" itemprop="name">{{ item.title }}</span>
        <meta itemprop="position" :content="String(index + 1)" />
      </li>
    </ol>
  </nav>
</template>

<style scoped>
.breadcrumbs { margin-block-end: 20px; font-size: .9375rem; line-height: 1.5; }
.breadcrumbs ol { display: flex; flex-wrap: wrap; gap: 4px 12px; margin: 0; padding: 0; list-style: none; }
.breadcrumbs li { display: flex; align-items: baseline; min-width: 0; gap: 12px; overflow-wrap: anywhere; }
.breadcrumbs li + li::before {
  content: ''; flex: none; width: .42em; height: .42em; align-self: flex-start;
  margin-top: .52em; border: solid currentColor; border-width: 1.5px 1.5px 0 0;
  transform: rotate(45deg); opacity: .65;
}
.breadcrumbs a { color: var(--brand-orange-dark, #a74400); text-decoration: underline; text-underline-offset: .2em; }
.breadcrumbs a:hover { text-decoration-thickness: 2px; }
.breadcrumbs a:focus-visible { outline: 2px solid currentColor; outline-offset: 3px; }
.breadcrumbs [aria-current] { font-weight: 600; }
@media (max-width: 700px) {
  .breadcrumbs { margin-block-end: 14px; font-size: .875rem; }
  .breadcrumbs ol, .breadcrumbs li { column-gap: 8px; }
}
</style>
