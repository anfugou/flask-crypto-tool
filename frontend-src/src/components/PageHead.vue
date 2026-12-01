<script setup>
defineProps({
  title: { type: String, required: true },
  lede: { type: String, default: "" },
  no: { type: String, default: "" },
});
</script>

<template>
  <div class="page-head">
    <div style="min-width: 0">
      <h1>
        <span v-if="no" class="mono" style="font-size: 11px; letter-spacing: 0.18em; color: var(--kraft); margin-right: 9px">{{ no }}</span>
        {{ title }}
      </h1>
      <p v-if="lede" class="lede">{{ lede }}</p>
    </div>
    <div v-if="$slots.actions" class="actions">
      <slot name="actions" />
    </div>
  </div>
</template>
