<script setup>
import { computed } from "vue";

const props = defineProps({
  value: { type: [Object, String], required: true },
});

const text = computed(() =>
  typeof props.value === "string" ? props.value : JSON.stringify(props.value, null, 2)
);
</script>

<template>
  <pre class="code" tabindex="0">{{ text }}</pre>
</template>
