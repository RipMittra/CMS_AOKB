
<script setup>
import { computed } from 'vue'
import { visibleDocuments } from '../../../shared/blocks/documents.js'

const props = defineProps({
  settings: {
    type: Object,
    default: () => ({})
  }
})

const documents = computed(() => visibleDocuments(props.settings))
</script>

<template>
  <section v-if="documents.length" class="documents">
    <h2
      v-if="settings.title"
      class="documents-heading"
    >
      {{ settings.title }}
    </h2>

    <ul class="documents-list">
      <li
        v-for="(item, index) in documents"
        :key="index"
        class="document-item"
      >
        <div class="document-icon" aria-hidden="true">
          <UIcon
            name="i-tabler-file-text"
            :size="26"
            mode="svg"
          />
        </div>

        <div class="document-info">
          <a
            :href="item.url"
            target="_blank"
            rel="noopener noreferrer"
            class="document-title"
          >
            {{ item.title }}
          </a>

          <span class="document-format">
            {{ item.format }}
          </span>
        </div>

        <div class="document-actions">
          <a
            :href="item.url"
            target="_blank"
            rel="noopener noreferrer"
            class="document-action"
            :aria-label="`Открыть: ${item.title}`"
            title="Открыть документ"
          >
            <UIcon
              name="i-tabler-external-link"
              :size="20"
              mode="svg"
              aria-hidden="true"
            />
          </a>

          <a
            v-if="item.canDownload"
            :href="item.url"
            download
            class="document-action"
            :aria-label="`Скачать: ${item.title}`"
            title="Скачать документ"
          >
            <UIcon
              name="i-tabler-download"
              :size="20"
              mode="svg"
              aria-hidden="true"
            />
          </a>
        </div>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.documents {
  width: 100%;
  min-width: 0;
  color: var(--brand-graphite);
}

.documents-heading {
  margin: 0 0 20px;
  font-size: 26px;
  font-weight: 700;
  line-height: 1.3;
}

.documents-list {
  display: grid;
  gap: 12px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.document-item {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 0;
  padding: 12px 14px;
  background: var(--brand-white);
  border: 1px solid var(--brand-gray);
  border-radius: 8px;
  transition:
    border-color 0.2s ease,
    background-color 0.2s ease;
}

.document-item:hover {
  border-color: var(--brand-orange);
}

.document-icon {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  border-radius: 8px;
  background: var(--brand-gray-light);
  color: var(--brand-orange-dark);
}

.document-info {
  display: flex;
  flex-direction: column;
  flex: 1;
  gap: 5px;
  min-width: 0;
}

.documents .document-title {
  color: var(--brand-graphite);
  font-size: 15px;
  font-weight: 600;
  line-height: 1.5;
  text-decoration: none;
  overflow-wrap: anywhere;
}

.documents .document-title:hover, .documents .document-title:focus-visible {
  color: var(--brand-orange-dark);
  text-decoration: underline;
}

.document-format {
  color: var(--text-muted);
  font-size: 12px;
  font-weight: 500;
}

.document-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.document-action {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  border-radius: 6px;
  color: var(--brand-graphite);
  transition:
    background-color 0.2s ease,
    color 0.2s ease;
}

.document-action:hover {
  background: var(--brand-gray-light);
  color: var(--brand-orange-dark);
}

.document-title:focus-visible,
.document-action:focus-visible {
  outline: 2px solid var(--brand-orange-dark);
  outline-offset: 3px;
}

@media (max-width: 480px) {
  .document-item {
    flex-wrap: wrap;
    gap: 10px;
    padding: 12px;
  }

  .document-icon {
    width: 40px;
    height: 40px;
  }

  .document-info {
    flex: 1;
  }

  .document-title {
    font-size: 14px;
  }

  .document-actions {
    width: 100%;
    justify-content: flex-end;
  }
}

@media (prefers-reduced-motion: reduce) {
  .document-item,
  .document-action {
    transition: none;
  }
}
</style>
