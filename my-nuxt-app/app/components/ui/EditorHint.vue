<template>
  <p class="editor-hint" role="note">
    <UIcon name="i-tabler-info-circle" :size="15" mode="svg" aria-hidden="true" />
    <span><slot /></span>
  </p>
</template>

<style scoped>
.editor-hint {
  display:flex;
  align-items:flex-start;
  gap:var(--editor-space-1);
  margin:0;
  color:var(--editor-ink-soft);
  font-size:12px;
  font-weight:400;
  line-height:1.45;
}
.editor-hint :deep(svg) { flex:0 0 auto; margin-top:1px; }
</style>
