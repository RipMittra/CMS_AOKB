<script setup>
import { computed } from 'vue'
const props = defineProps({ settings: { type: Object, required: true } })
const settings = computed(() => props.settings)
const emit = defineEmits(['update-setting'])
function updateSetting(key, value) { emit('update-setting', key, value) }
</script>

<template>
  <section class="infpanel-settings">

        <h3>Запись на приём</h3>

        <label for="registry-url">Ссылка на «Регистратура28»</label>
        <input
          id="registry-url"
          :value="settings.registryUrl ?? ''"
          type="url"
          placeholder="https://..."
          @input="updateSetting('registryUrl', $event.target.value)"
        />

        <label for="gosuslugi-url">Ссылка на Госуслуги</label>
        <input
          id="gosuslugi-url"
          :value="settings.gosuslugiUrl ?? ''"
          type="url"
          placeholder="https://..."
          @input="updateSetting('gosuslugiUrl', $event.target.value)"
        />

        <label for="infpanel-phone">Телефон колл-центра</label>
        <input
          id="infpanel-phone"
          :value="settings.phone ?? ''"
          type="text"
          placeholder="+7 (4162) 222-888"
          @input="updateSetting('phone', $event.target.value)"
        />

        <h3>Электронные обращения</h3>

        <label for="appeal-image">URL изображения баннера</label>

        <input
          id="appeal-image"
          :value="settings.appealImage ?? ''"
          type="text"
          placeholder="/images/appeal-image.png"
          @input="updateSetting('appealImage', $event.target.value)"
        />

        <img
          :src="settings.appealImage || '/images/appeal-image.png'"
          alt="Предпросмотр баннера электронных обращений"
        />

        <label for="appeal-url">Ссылка на форму обращения</label>
        <input
          id="appeal-url"
          :value="settings.appealUrl ?? ''"
          type="url"
          placeholder="https://..."
          @input="updateSetting('appealUrl', $event.target.value)"
        />

        <h3>Доска почёта</h3>

        <label class="demo-toggle">
          <input
            type="checkbox"
            :checked="settings.showDemoEmployees === true"
            @change="updateSetting('showDemoEmployees', $event.target.checked)"
          />
          Показывать тестовые карточки в пустых категориях
        </label>

        <label for="specialists-url">Ссылка на всех специалистов</label>
        <input
          id="specialists-url"
          :value="settings.allSpecialistsUrl ?? ''"
          type="text"
          placeholder="/doctors"
          @input="updateSetting('allSpecialistsUrl', $event.target.value)"
        />

        <label for="honor-interval">Интервал смены карточек (секунды)</label>
        <input
          id="honor-interval"
          type="number"
          min="1"
          max="120"
          :value="settings.intervalSeconds ?? 5"
          @input="updateSetting(
            'intervalSeconds',
            Math.max(1, Number($event.target.value) || 5)
          )"
        />
  </section>
</template>

<style scoped>
.infpanel-settings { display: flex; flex-direction: column; gap: 10px; }
h3 { margin: 12px 0 0; color: var(--aokb-ink); font-size: 15px; }
label { color: var(--aokb-ink); font-size: 13px; font-weight: 600; }
input { box-sizing: border-box; width: 100%; min-width: 0; padding: 10px; border: 1px solid var(--aokb-control-border); border-radius: 6px; color: var(--aokb-ink); background: #fff; font: inherit; }
.demo-toggle { display: flex; align-items: flex-start; gap: 8px; }
.demo-toggle input { width: auto; margin: 2px 0 0; }
img { display: block; max-width: 100%; height: auto; }
</style>