<script setup>
import { store } from "../store.js";
</script>

<template>
  <Teleport to="body">
    <div class="toasts" role="status" aria-live="polite">
      <TransitionGroup name="pop">
        <div v-for="t in store.toasts" :key="t.id" class="toast" :data-tone="t.tone">
          <span class="bar" />
          <span>{{ t.message }}</span>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>
