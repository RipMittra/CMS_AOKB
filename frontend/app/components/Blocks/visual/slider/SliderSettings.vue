<script setup>
import { computed, useId } from 'vue'
import SettingsField from '~/components/ui/SettingsField.vue'
import CollectionEditor from '../../../builder/settings/CollectionEditor.vue'
import MediaPicker from '../../../builder/settings/MediaPicker.vue'
import { useSettingsCollection } from '../../../../composables/useSettingsCollection.js'

const props = defineProps({ settings: { type: Object, required: true } })
const emit = defineEmits(['update-setting'])
const prefix = useId()
const items = computed(() => props.settings.slides ?? [])
const minimum = 1
const slides = useSettingsCollection(
  () => items.value,
  value => emit('update-setting', 'slides', value),
  () => ({ id: `slider-slide-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`, image: '' }),
  { minimum },
)
</script>

<template>
  <CollectionEditor title="Слайды" :items="items" :minimum="minimum"
    :item-title="(_, index) => `Слайд ${index + 1}`"
    add-label="Добавить слайд" remove-label="Удалить слайд"
    @add="slides.add" @move="slides.move" @remove="slides.remove">
    <template #default="{ item: slide, index }">
      <MediaPicker :source="slide.image" @select="slides.update(index, 'image', $event.url)" />
      <SettingsField label="URL изображения" :for="`${prefix}-image-${index}`">
        <input :id="`${prefix}-image-${index}`" :value="slide.image ?? ''" type="text"
          placeholder="/images/slide.jpg" @input="slides.update(index, 'image', $event.target.value)" />
      </SettingsField>
    </template>
  </CollectionEditor>
</template>
