<script setup>
import { onBeforeUnmount, onMounted } from "vue";

defineProps({
  open: { type: Boolean, default: false },
  title: { type: String, default: "" },
  sub: { type: String, default: "" },
  wide: { type: Boolean, default: false },
});
const emit = defineEmits(["close"]);

function onKey(e) {
  if (e.key === "Escape") emit("close");
}
onMounted(() => window.addEventListener("keydown", onKey));
onBeforeUnmount(() => window.removeEventListener("keydown", onKey));
</script>

<template>
  <Teleport to="body">
    <div v-show="open" class="veil" @click="emit('close')" />
    <aside v-show="open" class="drawer" :class="{ wide }" role="dialog" aria-modal="true" :aria-label="title">
      <header class="drawer-head">
        <div style="min-width: 0">
          <div class="title">{{ title }}</div>
          <div v-if="sub" class="sub">{{ sub }}</div>
        </div>
        <div style="flex: 1" />
        <slot name="headActions" />
        <button class="icon-btn" type="button" aria-label="关闭" @click="emit('close')">
          <svg width="11" height="11" viewBox="0 0 11 11" aria-hidden="true">
            <path d="M1 1l9 9M10 1l-9 9" stroke="currentColor" stroke-width="1.2" />
          </svg>
        </button>
      </header>
      <div class="drawer-body">
        <slot />
      </div>
      <footer v-if="$slots.foot" class="drawer-foot">
        <slot name="foot" />
      </footer>
    </aside>
  </Teleport>
</template>
