<script setup>
import { computed } from "vue";

const props = defineProps({
  items: { type: Array, required: true },
  total: { type: Number, default: 0 },
  tone: { type: String, default: "kraft" },
  compact: { type: Boolean, default: false },
});

const sum = computed(() => props.total || props.items.reduce((a, b) => a + b.n, 0) || 1);
const max = computed(() => Math.max(...props.items.map((i) => i.v)) || 1);
</script>

<template>
  <div class="bars" :class="{ compact }">
    <div v-for="(it, i) in items" :key="it.k" class="bar-row">
      <span class="bar-k mono">{{ it.k }}</span>
      <span class="bar-track">
        <span
          class="bar-fill"
          :data-tone="i === 0 ? tone : 'mute'"
          :style="{ transform: `scaleX(${it.v / max})` }"
        />
      </span>
      <span class="bar-v mono">{{ it.v }}{{ it.suffix || "%" }}</span>
      <span v-if="it.n" class="bar-n mono">{{ it.n.toLocaleString("en-US") }}</span>
    </div>
  </div>
</template>

<style scoped>
.bars {
  display: grid;
  gap: 9px;
}
.bar-row {
  display: grid;
  grid-template-columns: minmax(96px, 128px) minmax(0, 1fr) 52px;
  align-items: center;
  gap: 10px;
}
.bars.compact .bar-row {
  grid-template-columns: 118px minmax(0, 1fr) 46px;
}
.bar-k {
  font-size: 11px;
  color: var(--paper-dim);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.bar-track {
  position: relative;
  height: 9px;
  background: var(--ink-0);
  border: 1px solid var(--line);
}
.bar-fill {
  position: absolute;
  inset: 0;
  transform-origin: left center;
  background: var(--kraft);
  opacity: 0.82;
  transition: transform 0.5s cubic-bezier(0.2, 0.8, 0.2, 1);
}
.bar-fill[data-tone="mute"] {
  background: var(--line-3);
  opacity: 1;
}
.bar-v {
  font-size: 11px;
  color: var(--paper);
  text-align: right;
}
.bar-n {
  display: none;
  font-size: 10.5px;
  color: var(--paper-faint);
  text-align: right;
}
</style>
