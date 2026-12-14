<script setup>
defineProps({ settings: { type: Object, required: true } })
defineEmits(['update-setting', 'replace-settings'])
</script>
<template>
  <p>Разделитель не содержит текста. Оформление соответствует стилю сайта.</p>
</template>
