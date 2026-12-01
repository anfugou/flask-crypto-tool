<script setup>
defineProps({
  tone: { type: String, default: "idle" },
});
</script>

<template>
  <span class="stamp" :data-tone="tone"><slot /></span>
</template>
