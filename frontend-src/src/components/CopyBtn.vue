<script setup>
import { ref } from "vue";
import { toast } from "../store.js";

const props = defineProps({
  value: { type: String, required: true },
  label: { type: String, default: "已复制" },
  size: { type: Number, default: 12 },
});

const copied = ref(false);
let timer = null;

async function copy() {
  try {
    await navigator.clipboard.writeText(props.value);
    toast(props.label);
    copied.value = true;
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => { copied.value = false; }, 1500);
  } catch {
    toast("浏览器拒绝了剪贴板访问", "bad");
  }
}
</script>

<template>
  <button class="copy" :class="{ copied }" type="button" title="复制" aria-label="复制" @click.stop="copy">
    <!-- 复制图标 -->
    <svg v-if="!copied" :width="size" :height="size" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <rect x="5.5" y="5.5" width="8" height="8" stroke="currentColor" stroke-width="1.1" />
      <path d="M10.5 3.5v-1h-8v8h1" stroke="currentColor" stroke-width="1.1" />
    </svg>
    <!-- 绿色对勾 -->
    <svg v-else :width="size" :height="size" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M3 8.5l3 3 7-7" stroke="#4ade80" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
    </svg>
  </button>
</template>

<style scoped>
.copy {
  transition: color 0.2s;
}
.copy.copied {
  color: #4ade80;
}
</style>
