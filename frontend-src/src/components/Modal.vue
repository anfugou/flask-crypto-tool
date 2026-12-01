<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";

const props = defineProps({
  open: { type: Boolean, default: false },
  title: { type: String, default: "" },
  no: { type: String, default: "" },
  projectName: { type: String, default: "" },
  fullscreenable: { type: Boolean, default: false },
});
const emit = defineEmits(["close"]);

const isFullscreen = ref(false);

function toggleFullscreen() {
  isFullscreen.value = !isFullscreen.value;
}

function onKey(e) {
  if (e.key === "Escape") emit("close");
}
onMounted(() => window.addEventListener("keydown", onKey));
onBeforeUnmount(() => window.removeEventListener("keydown", onKey));
</script>

<template>
  <Teleport to="body">
    <div v-show="open" class="veil" style="z-index: 49" @click="emit('close')" />
    <div v-show="open" class="modal" role="dialog" aria-modal="true" :aria-label="title" :class="{ 'is-fullscreen': isFullscreen }">
      <div v-if="projectName" class="modal-project-name">{{ projectName }}</div>
      <header class="modal-head">
        <span v-if="no" class="tab-no">{{ no }}</span>
        <h2 style="font-size: 13.5px; font-weight: 500">{{ title }}</h2>
        <div style="flex: 1" />
        <button v-if="fullscreenable" class="icon-btn" type="button" :aria-label="isFullscreen ? '缩小' : '全屏'" @click="toggleFullscreen">
          <svg v-if="isFullscreen" width="11" height="11" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M8 3v3a2 2 0 0 1-2 2H3m18 0h-3a2 2 0 0 1-2-2V3m0 18v-3a2 2 0 0 1 2-2h3M3 16h3a2 2 0 0 1 2 2v3" stroke="currentColor" stroke-width="1.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
          <svg v-else width="11" height="11" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M8 3H5a2 2 0 0 0-2 2v3m18 0V5a2 2 0 0 0-2-2h-3m0 18h3a2 2 0 0 0 2-2v-3M3 16v3a2 2 0 0 0 2 2h3" stroke="currentColor" stroke-width="1.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </button>
        <button class="icon-btn" type="button" aria-label="关闭" @click="emit('close')">
          <svg width="11" height="11" viewBox="0 0 11 11" aria-hidden="true">
            <path d="M1 1l9 9M10 1l-9 9" stroke="currentColor" stroke-width="1.2" />
          </svg>
        </button>
      </header>
      <div class="modal-body">
        <slot />
      </div>
      <footer v-if="$slots.foot" class="modal-foot">
        <slot name="foot" />
      </footer>
    </div>
  </Teleport>
</template>

<style scoped>
.modal-project-name {
  text-align: center;
  font-size: 13px;
  font-weight: 700;
  color: var(--paper);
  padding: 10px 12px;
  border-bottom: 1px solid var(--line);
  background: var(--ink-1);
}

/* 全屏模式 */
.modal.is-fullscreen {
  width: 95vw !important;
  max-width: 95vw !important;
  height: 90vh !important;
  max-height: 90vh !important;
  top: 50% !important;
  left: 50% !important;
  transform: translate(-50%, -50%) !important;
  margin: 0 !important;
}

.modal.is-fullscreen .modal-body {
  max-height: calc(90vh - 120px);
}
</style>
