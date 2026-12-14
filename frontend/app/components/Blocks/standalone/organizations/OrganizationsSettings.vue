<script setup>
import { computed, useId } from 'vue'
import SettingsField from '~/components/ui/SettingsField.vue'
import LinkPicker from '~/components/ui/LinkPicker.vue'
import CollectionEditor from '../../../builder/settings/CollectionEditor.vue'
import MediaPicker from '../../../builder/settings/MediaPicker.vue'
import { useSettingsCollection } from '../../../../composables/useSettingsCollection.js'

const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting'])
const prefix = useId()
const items = computed(() => props.settings.items ?? [])
const organizations = useSettingsCollection(
  () => items.value,
  value => emit('update-setting', 'items', value),
  () => ({
    id: `organization-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    name: 'Новая организация', logo: '', url: '',
  }),
)
</script>

<template>
  <section>
    <h3 class="aokb-settings-group-title">Основные параметры</h3>
    <SettingsField label="Заголовок" :for="`${prefix}-title`">
      <input :id="`${prefix}-title`" :value="settings.title ?? ''" type="text"
        @input="emit('update-setting', 'title', $event.target.value)" />
    </SettingsField>
    <SettingsField label="Описание" :for="`${prefix}-description`">
      <textarea :id="`${prefix}-description`" :value="settings.description ?? ''" rows="3"
        @input="emit('update-setting', 'description', $event.target.value)" />
    </SettingsField>
    <SettingsField label="Количество карточек на экране" :for="`${prefix}-count`">
      <select :id="`${prefix}-count`" :value="settings.itemsPerView ?? 4"
        @change="emit('update-setting', 'itemsPerView', Number($event.target.value))">
        <option :value="2">2 карточки</option>
        <option :value="3">3 карточки</option>
        <option :value="4">4 карточки</option>
        <option :value="5">5 карточек</option>
      </select>
    </SettingsField>

    <CollectionEditor title="Организации" :items="items"
      :item-title="(item, index) => `Организация ${index + 1} · ${item.name || 'Без названия'}`"
      add-label="Добавить организацию" remove-label="Удалить организацию"
      @add="organizations.add" @move="organizations.move" @remove="organizations.remove">
      <template #default="{ item, index }">
        <SettingsField label="Название" :for="`${prefix}-name-${index}`">
          <input :id="`${prefix}-name-${index}`" :value="item.name ?? ''" type="text"
            @input="organizations.update(index, 'name', $event.target.value)" />
        </SettingsField>
        <MediaPicker :source="item.logo" :alt="item.name" @select="organizations.update(index, 'logo', $event.url)" />
        <SettingsField label="URL логотипа" :for="`${prefix}-logo-${index}`">
          <input :id="`${prefix}-logo-${index}`" :value="item.logo ?? ''" type="text"
            placeholder="/images/organizations/logo.png" @input="organizations.update(index, 'logo', $event.target.value)" />
        </SettingsField>
        <LinkPicker label="Ссылка на сайт" :model-value="item.url ?? ''"
          @update:model-value="organizations.update(index, 'url', $event)" />
      </template>
    </CollectionEditor>
  </section>
</template>
