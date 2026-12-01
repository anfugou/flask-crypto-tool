<script setup>
defineProps({
  no: { type: String, default: "" },
  title: { type: String, default: "" },
  sub: { type: String, default: "" },
  flush: { type: Boolean, default: false },
  bodyClass: { type: String, default: "" },
});
</script>

<template>
  <section class="card">
    <header class="card-head">
      <span v-if="no" class="tab-no">{{ no }}</span>
      <h2 v-if="title">{{ title }}</h2>
      <span v-if="sub" class="sub">{{ sub }}</span>
      <span class="spacer" />
      <slot name="actions" />
    </header>
    <div class="card-body" :class="[bodyClass, { flush }]">
      <slot />
    </div>
    <slot name="foot" />
  </section>
</template>
