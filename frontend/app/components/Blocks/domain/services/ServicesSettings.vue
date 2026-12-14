<script setup>
import { computed, useId } from 'vue'
import SettingsField from '~/components/ui/SettingsField.vue'
import CollectionEditor from '../../../builder/settings/CollectionEditor.vue'
import { useSettingsCollection } from '../../../../composables/useSettingsCollection.js'
import { readServiceItems, serviceLink } from '../../../../shared/blocks/services.js'

const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting'])
const prefix = useId()
const items = computed(() => readServiceItems(props.settings))
const cards = useSettingsCollection(
  () => items.value,
  value => emit('update-setting', 'items', value),
  () => ({
    id: `service-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    icon: '📌', title: 'Новый раздел', text: '',
  }),
)
function hasInvalidLink(value) {
  return typeof value === 'string' && value.trim() !== '' && !serviceLink(value)
}
</script>

<template>
  <section>
    <SettingsField label="Заголовок раздела" :for="`${prefix}-title`">
      <input :id="`${prefix}-title`" :value="settings.title ?? ''" type="text"
        @input="emit('update-setting', 'title', $event.target.value)" />
    </SettingsField>
    <SettingsField label="Описание раздела" :for="`${prefix}-description`">
      <textarea :id="`${prefix}-description`" :value="settings.description ?? ''" rows="3"
        @input="emit('update-setting', 'description', $event.target.value)" />
    </SettingsField>

    <CollectionEditor title="Карточки разделов" :items="items"
      :item-title="(item, index) => `Раздел ${index + 1} · ${item.title || 'Без названия'}`"
      add-label="Добавить раздел" remove-label="Удалить раздел"
      @add="cards.add" @move="cards.move" @remove="cards.remove">
      <template #default="{ item, index }">
        <SettingsField label="Значок" :for="`${prefix}-icon-${index}`">
          <input :id="`${prefix}-icon-${index}`" :value="item.icon ?? ''" type="text"
            @input="cards.update(index, 'icon', $event.target.value)" />
        </SettingsField>
        <SettingsField label="Название" :for="`${prefix}-name-${index}`">
          <input :id="`${prefix}-name-${index}`" :value="item.title ?? ''" type="text"
            @input="cards.update(index, 'title', $event.target.value)" />
        </SettingsField>
        <SettingsField label="Описание" :for="`${prefix}-text-${index}`">
          <textarea :id="`${prefix}-text-${index}`" :value="item.text ?? ''" rows="3"
            @input="cards.update(index, 'text', $event.target.value)" />
        </SettingsField>
        <SettingsField label="Ссылка (необязательно)" :for="`${prefix}-url-${index}`">
          <input :id="`${prefix}-url-${index}`" :value="item.url ?? ''" type="text"
            placeholder="/contacts или https://…"
            :aria-invalid="hasInvalidLink(item.url)"
            :aria-describedby="hasInvalidLink(item.url) ? `${prefix}-url-error-${index}` : undefined"
            @input="cards.update(index, 'url', $event.target.value)" />
          <small v-if="hasInvalidLink(item.url)" :id="`${prefix}-url-error-${index}`" class="link-error">
            Укажите путь с «/», якорь с «#» или полный адрес с https:// или http://.
          </small>
        </SettingsField>
      </template>
    </CollectionEditor>
  </section>
</template>

<style scoped>
.link-error { color: var(--aokb-danger); }
</style>
