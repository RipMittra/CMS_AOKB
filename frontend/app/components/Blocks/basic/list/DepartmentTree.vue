<script setup>
defineProps({ nodes: { type: Array, required: true } })
</script>

<template>
  <ul class="department-tree">
    <li v-for="(node, index) in nodes" :key="index">
      <details v-if="node.children.length">
        <summary>{{ node.name }}</summary>
        <DepartmentTree :nodes="node.children" />
      </details>
      <span v-else>{{ node.name }}</span>
    </li>
  </ul>
</template>

<style scoped>
.department-tree { list-style: none; margin: 0; padding: 0; overflow-wrap: anywhere; }
li { border-bottom: 1px solid #dce5eb; }
li:last-child { border: 0; }
summary, span { padding: 12px; line-height: 1.5; }
span { display: block; }
summary { cursor: pointer; font-weight: 600; background: #f2f6f9; }
summary:focus-visible { outline: 2px solid #17679b; outline-offset: -2px; }
details > ul { margin-left: 12px; border-left: 2px solid #dce5eb; }
</style>
