<script setup>
import { ref, watch, nextTick } from "vue";
import { useRoute } from "vue-router";
import { store } from "./store.js";
import RailNav from "./components/RailNav.vue";
import TopBar from "./components/TopBar.vue";
import Toasts from "./components/Toasts.vue";
import TextActionMenu from "./components/TextActionMenu.vue";

const route = useRoute();
const scroller = ref(null);

/* 换页回到卷宗顶部，与书架归位一致 */
watch(
  () => route.path,
  async () => {
    store.navOpen = false;
    await nextTick();
    if (scroller.value) scroller.value.scrollTop = 0;
    requestAnimationFrame(() => {
      if (scroller.value) scroller.value.scrollTop = 0;
    });
  }
);
</script>

<template>
  <RouterView v-if="$route.meta.bare" />
  <div v-else class="shell">
    <RailNav />
    <div class="stage">
      <TopBar />
      <main ref="scroller" class="scroll">
        <RouterView v-slot="{ Component }">
          <div :key="route.path" class="page-enter">
            <component :is="Component" />
          </div>
        </RouterView>
        <footer class="demo-note">
          <span class="mono">SYNTHETIC</span>
          <span>本页所有记录、指标与密文均为合成演示数据，不代表任何真实业务与个人。</span>
          <span class="right mono">seed 2f7caf55 · v0.4.2</span>
        </footer>
      </main>
    </div>
    <Transition name="veil">
      <div v-if="store.navOpen" class="veil nav-veil" @click="store.navOpen = false" />
    </Transition>
  </div>
  <Toasts />
  <TextActionMenu />
</template>

<style>
.page-enter {
  animation: page-in 0.24s cubic-bezier(0.2, 0.8, 0.2, 1);
}
@keyframes page-in {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: none;
  }
}
.demo-note {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-top: 26px;
  padding-top: 12px;
  border-top: 1px solid var(--line);
  font-size: 11px;
  color: var(--paper-faint);
}
.demo-note .mono {
  font-size: 9px;
  letter-spacing: 0.22em;
  padding: 1px 5px;
  border: 1px dashed var(--line-3);
  color: var(--line-3);
}
.nav-veil {
  z-index: 44;
}
@media (min-width: 861px) {
  .nav-veil {
    display: none;
  }
}
</style>
