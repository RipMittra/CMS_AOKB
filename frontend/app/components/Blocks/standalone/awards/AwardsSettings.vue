<script setup>
import { computed, useId } from 'vue'
import SettingsField from '~/components/ui/SettingsField.vue'
import CollectionEditor from '../../../builder/settings/CollectionEditor.vue'
import MediaPicker from '../../../builder/settings/MediaPicker.vue'
import { useSettingsCollection } from '../../../../composables/useSettingsCollection.js'

const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting'])
const prefix = useId()
const items = computed(() => props.settings.awards ?? [])
const awards = useSettingsCollection(
  () => items.value,
  value => emit('update-setting', 'awards', value),
  () => ({ id: `award-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`, title: '', image: '' }),
)
</script>

<template>
  <section>
    <h3 class="aokb-settings-group-title">Основные параметры</h3>
    <SettingsField label="Заголовок блока" :for="`${prefix}-title`">
      <input :id="`${prefix}-title`" :value="settings.title ?? ''" type="text"
        @input="emit('update-setting', 'title', $event.target.value)" />
    </SettingsField>
    <SettingsField label="Описание" :for="`${prefix}-description`">
      <input :id="`${prefix}-description`" :value="settings.description ?? ''" type="text"
        @input="emit('update-setting', 'description', $event.target.value)" />
    </SettingsField>

    <CollectionEditor title="Награды" :items="items"
      :item-title="(award, index) => `Награда ${index + 1} · ${award.title || 'Без названия'}`"
      add-label="Добавить награду" remove-label="Удалить награду"
      @add="awards.add" @move="awards.move" @remove="awards.remove">
      <template #default="{ item: award, index }">
        <SettingsField label="Название награды" :for="`${prefix}-name-${index}`">
          <input :id="`${prefix}-name-${index}`" :value="award.title ?? ''" type="text"
            @input="awards.update(index, 'title', $event.target.value)" />
        </SettingsField>
        <MediaPicker :source="award.image" :alt="award.title || 'Предпросмотр награды'"
          @select="awards.update(index, 'image', $event.url)" />
        <SettingsField label="URL фотографии" :for="`${prefix}-image-${index}`">
          <input :id="`${prefix}-image-${index}`" :value="award.image ?? ''" type="text"
            placeholder="/images/awards/diploma.jpg" @input="awards.update(index, 'image', $event.target.value)" />
        </SettingsField>
      </template>
    </CollectionEditor>
  </section>
</template>
