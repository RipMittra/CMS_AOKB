<script setup>
const openDirectory=inject('openServicesDirectory',null)
const canManage=inject('canManageServices',false)
defineProps({settings:{type:Object,required:true}})
const emit=defineEmits(['update-setting'])
</script>
<template><div class="service-settings">
  <label>Источник списка<select :value="settings.source==='published_service_list'?'published_service_list':'published_services'" @change="emit('update-setting','source',$event.target.value)"><option value="published_service_list">Полный опубликованный список услуг</option><option value="published_services">Отдельные опубликованные карточки</option></select></label>
  <p v-if="settings.source==='published_service_list'">Группы, категории и услуги берутся из опубликованного списка. Цена показывается только у однозначного совпадения с НСИ.</p>
  <template v-else>
  <label><input type="checkbox" :checked="settings.priceList===true" @change="emit('update-setting','priceList',$event.target.checked)" /> Показывать опубликованный прейскурант платных медицинских услуг</label>
  <p v-if="settings.priceList">Состав и цены публикуются отдельно в разделе «Услуги». Этот блок управляет размещением списка и блока «Как обратиться» на странице.</p>
  <label>Заголовок каталога<input maxlength="300" :value="settings.title" @input="emit('update-setting','title',$event.target.value)" /></label>
  <label><input type="checkbox" :checked="settings.searchable!==false" @change="emit('update-setting','searchable',$event.target.checked)" /> Показывать поиск</label>
  <label><input type="checkbox" :checked="settings.showCategories!==false" @change="emit('update-setting','showCategories',$event.target.checked)" /> Показывать направления</label>
  <p>Каталог использует только опубликованные услуги. Изменения этого блока относятся к компоновке страницы, а не к записям справочника.</p>
  <p>Если услуги ещё не опубликованы, посетитель увидит пустое состояние. Черновики не подставляются.</p>
  <button v-if="openDirectory && canManage" type="button" @click="openDirectory">Открыть справочник услуг</button>
  <p>Черновики создаются в справочнике. После проверки и предпросмотра услуга публикуется отдельным действием. Ручные карточки этим блоком не заменяются.</p>
  </template>
</div></template>
<style scoped>.service-settings{font-size:13px;line-height:1.5}.service-settings label{display:block;margin:12px 0}.service-settings input:not([type=checkbox]),.service-settings select{width:100%;padding:9px;border:1px solid var(--editor-border);border-radius:6px;font:inherit}.service-settings p{color:var(--editor-ink-soft)}</style>
