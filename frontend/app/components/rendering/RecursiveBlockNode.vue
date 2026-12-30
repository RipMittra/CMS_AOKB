
<script setup>
import { historyGalleryRows } from '../../shared/historyGallery.js'
import { effectiveSettings, extraStyles, gridLayoutForDevice } from '../../shared/blockStyles.js'
import { getCompositeRenderer } from '../Blocks/composite/renderer.js'
import { getCatalogRenderer } from '../Blocks/catalog/renderer.js'
import { STYLE_KEYS } from '../../shared/pageDocument.js'
import { safeTileUrl } from '../../shared/blocks/infoTiles.js'
import {
  getBlockDefinition,
  getBlockProps
} from './blockRegistry.js'

defineOptions({ name: 'RecursiveBlockNode' })

const props = defineProps({
  block: { type: Object, required: true },
  depth: { type: Number, default: 0 },
  device: { type: String, default: 'desktop' },
  editorMode: Boolean, selectedId: String,
  siteTheme: Boolean, catalogView:Object, galleryImages: Array, historyPeriod: Boolean,
})

provide('siteContentTheme', computed(() => props.siteTheme || props.block.type === 'catalog'))

const sectionId = computed(() => {
  const ids = {
    hero: 'about',
    services: 'services',
    departments: 'departments',
    news: 'news',
    contacts: 'contacts'
  }

  return props.depth === 0
    ? (ids[props.block.type] ?? `section-${props.block.id}`)
    : `section-${props.block.id}`
})

const layoutRenderer = computed(() => getCatalogRenderer(props.block.type) ?? getCompositeRenderer(props.block.type))

const isContainer = computed(
  () => layoutRenderer.value?.mode === 'grid'
)

const children = computed(() => {
  const rows = Array.isArray(props.block.children) ? props.block.children : []
  return props.historyPeriod ? historyGalleryRows(rows, props.editorMode) : rows
})

function settingsFor(block) {
  return props.siteTheme
    ? Object.fromEntries(Object.entries(block.settings ?? {}).filter(([key]) => !STYLE_KEYS.includes(key) && key !== 'responsive'))
    : effectiveSettings(block.settings, props.device)
}

const settings = computed(() => settingsFor(props.block))

const childGalleryImages = computed(() => {
  // A historical period can span several rows. Otherwise each explicit
  // photo group owns its viewer, including groups inside disclosures.
  if (props.galleryImages) return props.galleryImages
  if (!props.historyPeriod && settings.value.presentation !== 'gallery') return undefined

  const photoBlocks = children.value.filter(child => !child.hidden).flatMap(child =>
    child.settings?.presentation === 'gallery' ? child.children ?? [] : [child],
  )

  return photoBlocks.filter(child => !child.hidden && child.type === 'image').flatMap(child => {
    const image = settingsFor(child)
    if (!image.openOriginal || !safeTileUrl(image.src)) return []
    return [{ id: child.id, src: image.src, alt: image.alt || image.caption || 'Изображение' }]
  })
})

const componentProps = computed(() => {
  const blockProps = getBlockProps({ ...props.block, settings: settings.value })
  if (props.block.type === 'button') return { ...blockProps, blockId: props.block.id }
  if (props.block.type !== 'image' || !props.galleryImages) return blockProps

  return {
    ...blockProps,
    galleryImages: props.galleryImages,
    galleryIndex: props.galleryImages.findIndex(image => image.id === props.block.id),
  }
})

const containerStyle = computed(() => {
  const { columns, narrowColumns, gap } = gridLayoutForDevice(props.block.type, props.siteTheme ? {} : props.block.settings, props.device)

  return {
    '--nested-columns': String(props.block.type === 'cardGroup' ? Math.min(columns, Math.max(1, children.value.filter(child => !child.hidden).length)) : columns),
    '--nested-narrow-columns': String(narrowColumns),
    '--nested-gap': `${gap}px`
  }
})

function getBlockStyle(block) {
  if (props.siteTheme || block.type === 'catalog') return {}
  const s = settings.value
  const standardHeading = block.type === 'heading' && s.customHeadingStyle !== true

  const hasMargin = [
    'marginTop',
    'marginRight',
    'marginBottom',
    'marginLeft'
  ].some(k => s[k] !== undefined)

  return {
    ...extraStyles(standardHeading ? { ...s, width: undefined, minWidth: undefined, maxWidth: undefined, height: undefined, minHeight: undefined, maxHeight: undefined } : s),
    '--block-text-color': s.textColor || undefined,

    fontSize: !standardHeading && s.fontSize !== undefined ? `${s.fontSize}px` : undefined,

    backgroundColor: s.backgroundColor || undefined,

    borderRadius: s.borderRadius !== undefined
      ? `${s.borderRadius}px`
      : undefined,

    margin: !standardHeading && hasMargin
      ? `${s.marginTop ?? 0}px ${s.marginRight ?? 0}px ${s.marginBottom ?? 0}px ${s.marginLeft ?? 0}px`
      : undefined,
  }
}

function getContentStyle(block) {
  if (props.siteTheme || block.type === 'catalog') return {}
  const s = settings.value
  if (block.type === 'heading' && s.customHeadingStyle !== true) return {}

  const hasPadding = [
    'paddingTop',
    'paddingRight',
    'paddingBottom',
    'paddingLeft'
  ].some(k => s[k] !== undefined)

  if (!hasPadding && s.padding === undefined) {
    return {}
  }

  return {
    padding: `${s.paddingTop ?? s.padding ?? 0}px ${s.paddingRight ?? s.padding ?? 0}px ${s.paddingBottom ?? s.padding ?? 0}px ${s.paddingLeft ?? s.padding ?? 0}px`
  }
}
</script>

<template>
  <section
    v-if="!block.hidden"
    :id="sectionId"
    :data-render-block="block.id" :data-block-label="block.name || block.type"
    :data-content-presentation="block.settings?.presentation"
    :data-block-type="block.type"
    class="content-section"
    :class="{
      'editor-node':editorMode, 'editor-selected':editorMode && selectedId === block.id,
      'basic-section':['heading','text','image','list','button','divider','table','tabs','contactDirectory','contactMap'].includes(block.type),
      'hero-section': block.type === 'hero',
      'services-section': block.type === 'services',
      'news-section': block.type === 'news',
      'nested-section': depth > 0,
      'standard-heading': block.type === 'heading' && settings.customHeadingStyle !== true,
      'employee-directory-section': block.type === 'employees' && settings.displayMode === 'directory'
    }"
    :style="getBlockStyle(block)"
  >
    <div
      class="container"
      :style="getContentStyle(block)"
    >
      <component v-if="layoutRenderer?.mode === 'catalog'" :is="layoutRenderer.component" :block="block" :selected-id="selectedId" :editor-mode="editorMode" :editor-view="catalogView">
        <template #default="{ blocks }">
          <RecursiveBlockNode v-for="child in blocks" :key="child.id" :block="child" :depth="depth + 2" :device="device" :editor-mode="editorMode" :selected-id="selectedId" :catalog-view="catalogView" site-theme />
        </template>
      </component>
      <component v-else-if="layoutRenderer?.mode === 'tabs'" :is="layoutRenderer.component" :panels="children" :block-id="block.id" :editor-mode="editorMode" :selected-id="selectedId">
        <template #default="{ panel }">
          <RecursiveBlockNode
            :block="panel"
            :depth="depth + 1"
            :device="device"
            :editor-mode="editorMode"
            :selected-id="selectedId"
            :site-theme="siteTheme" :catalog-view="catalogView"
            :history-period="block.settings?.presentation === 'history' || (block.id === 'v3-history' && panel.id === 'photos')"
          />
        </template>
      </component>
      <details v-else-if="isContainer && block.type === 'section' && settings.collapsible === true" class="content-disclosure" :open="editorMode">
        <summary><UIcon class="disclosure-chevron" name="i-tabler-chevron-right" :size="20" mode="svg" aria-hidden="true" /><span>{{ settings.title || 'Подробнее' }}</span></summary>
        <div class="nested-grid" :style="containerStyle">
          <RecursiveBlockNode v-for="child in children" :key="child.id" :block="child" :depth="depth + 1" :device="device" :editor-mode="editorMode" :selected-id="selectedId" :site-theme="siteTheme" :catalog-view="catalogView" />
        </div>
      </details>
      <div
        v-else-if="isContainer"
        class="nested-grid"
        :style="containerStyle"
      >
        <RecursiveBlockNode
          v-for="child in children"
          :key="child.id"
          :block="child"
          :depth="depth + 1"
          :device="device" :editor-mode="editorMode" :selected-id="selectedId"
          :site-theme="siteTheme" :catalog-view="catalogView"
          :gallery-images="childGalleryImages"
        />
      </div>

      <component
        v-else-if="getBlockDefinition(block.type)"
        :is="getBlockDefinition(block.type).component"
        v-bind="componentProps"
      />

      <section
        v-else
        class="unknown-block"
      >
        <h2>
          {{ block.settings?.title || block.name || 'Блок' }}
        </h2>

        <p
          v-if="block.settings?.description"
          class="section-description"
        >
          {{ block.settings.description }}
        </p>

        <p class="unknown-block-note">
          Для типа «{{ block.type }}»
          ещё не назначен компонент отображения.
        </p>
      </section>
    </div>
  </section>
</template>

<style scoped>
.content-disclosure {border:1px solid #dce5eb;border-radius:8px;background:#fff;min-width:0}
.content-disclosure > summary {cursor:pointer;padding:14px 16px;font-size:18px;line-height:1.4;font-weight:650;color:#313b48;transition:background .15s}
.content-disclosure > summary:hover {background:#f6f8fa}
.content-disclosure[open] > summary {border-bottom:1px solid #e6ebef;margin-bottom:14px}
.content-disclosure > summary:focus-visible {outline:2px solid #17679b;outline-offset:3px}
.content-disclosure > .nested-grid {padding:0 16px 16px;gap:14px}
.container {
  box-sizing: border-box;
  width: min(var(--container-width, 1320px), calc(100% - 2 * var(--container-gutter, 24px)));
  margin: 0 auto;
  max-width: none;
}

.content-section {
  padding: 24px 0;
  position:relative;
  color: var(--block-text-color, inherit);
  overflow: visible;
}

.hero-section {
  background: linear-gradient(110deg, #eaf5fb, #f7fbfd);
}

.services-section {
  background: white;
}

.news-section {
  background: #eff5f8;
}

.nested-section {
  min-width: 0;
  padding: 0;
  overflow: visible;
}

.nested-section > .container {
  width: 100%;
}

.nested-grid {
  display: grid;
  grid-template-columns: repeat(
    var(--nested-columns),
    minmax(0, 1fr)
  );
  gap: var(--nested-gap);
  min-width: 0;
}

.basic-section {
  padding:12px 0;
}
.content-section.standard-heading, .content-section.employee-directory-section { padding: 12px 0; }
.content-section.standard-heading.nested-section, .content-section.employee-directory-section.nested-section { padding: 0; }
.editor-node:hover {
  outline:1px dashed var(--editor-selected-border);
  outline-offset:-1px;
  cursor:pointer;
}
.editor-selected {
  outline:2px solid var(--editor-selected-border);
  outline-offset:-2px;
}
.editor-node:not(.standard-heading)::before {
  content:attr(data-block-label);
  position:absolute;
  z-index:20;
  left:0;top:0;
  transform:translateY(-100%);
  background:var(--editor-ink);
  color:#fff;
  font:600 10px/1.5 system-ui;
  padding:3px 8px;
  border-radius:4px 4px 0 0;
  opacity:0;
  pointer-events:none;
}
.editor-node:hover::before,.editor-selected::before {
  opacity:1;
}
.unknown-block-note {

  font-size: 13px;
}

@media (max-width: 700px) {
  .nested-grid {
    grid-template-columns: repeat(var(--nested-narrow-columns, 1), minmax(0, 1fr));
  }
}

@media (max-width: 520px) {
  .container {
    width: min(var(--container-width, 1320px), calc(100% - 32px));
  }

  .content-section {
    padding: 28px 0;
  }

  .basic-section {padding:10px 0;}
  .nested-section {
    padding: 0;
  }
}

.content-disclosure > summary { display:flex; align-items:center; gap:10px; list-style:none; }
.content-disclosure > summary::-webkit-details-marker { display:none; }
.content-disclosure > summary::marker { content:''; }
.disclosure-chevron { flex:none; transition:transform 150ms ease; }
.content-disclosure[open] > summary .disclosure-chevron { transform:rotate(90deg); }

</style>
