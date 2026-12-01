<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { store, toggleTheme, toast, logout as doLogout } from "../store.js";

const route = useRoute();
const router = useRouter();

const pages = [
  { to: "/", label: "首页记录", root: "观测台" },
  { to: "/stats", label: "数据统计", root: "观测台" },
  { to: "/http", label: "HTTP 请求记录", root: "观测台" },
  { to: "/crypto-rules", label: "加解密配置", root: "工作间" },
  { to: "/records", label: "加解密记录", root: "工作间" },
  { to: "/projects", label: "项目管理", root: "工作间" },
  { to: "/data", label: "数据管理", root: "工作间" },
  { to: "/backup", label: "数据备份", root: "工作间" },
  { to: "/database", label: "数据库配置", root: "控制室" },
  { to: "/logs", label: "日志记录", root: "控制室" },
  { to: "/accounts", label: "系统账户", root: "控制室" },
  { to: "/profile", label: "个人信息", root: "控制室" },
];

const q = ref("");
const open = ref(false);
const inputEl = ref(null);
const userMenuOpen = ref(false);

const results = computed(() => {
  const s = q.value.trim();
  if (!s) return pages.slice(0, 5);
  return pages.filter((p) => p.label.includes(s) || p.root.includes(s)).slice(0, 6);
});

function commit(p) {
  if (!p) return;
  router.push(p.to);
  q.value = "";
  open.value = false;
}

function onKeydown(e) {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    inputEl.value?.focus();
    open.value = true;
  }
  if (e.key === "Escape") open.value = false;
}

onMounted(() => {
  window.addEventListener("keydown", onKeydown);
  document.addEventListener("click", (e) => {
    if (!e.target.closest(".user-menu-wrap")) {
      userMenuOpen.value = false;
    }
  });
});
onBeforeUnmount(() => window.removeEventListener("keydown", onKeydown));

function logout() {
  doLogout();
  router.push("/login");
}

function toggleUserMenu() {
  userMenuOpen.value = !userMenuOpen.value;
}
</script>

<template>
  <header class="topbar">
    <button class="icon-btn menu-btn" type="button" aria-label="打开导航" @click="store.navOpen = !store.navOpen">
      <svg width="13" height="11" viewBox="0 0 13 11" aria-hidden="true">
        <path d="M0 1h13M0 5.5h13M0 10h13" stroke="currentColor" stroke-width="1.1" />
      </svg>
    </button>

    <div class="crumb">
      <span class="root">密钥台</span>
      <span class="sep">/</span>
      <span v-if="route.meta.root" class="root">{{ route.meta.root }}</span>
      <span v-if="route.meta.root" class="sep">/</span>
      <span class="here">{{ route.meta.title }}</span>
    </div>

    <div class="searchbox" style="position: relative">
      <svg width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true" style="flex: none; color: var(--paper-faint)">
        <circle cx="5" cy="5" r="3.6" stroke="currentColor" stroke-width="1.1" />
        <path d="M8 8l3 3" stroke="currentColor" stroke-width="1.1" />
      </svg>
      <input
        ref="inputEl"
        v-model="q"
        type="text"
        placeholder="检索卷宗 / 页面"
        aria-label="检索"
        @focus="open = true"
        @blur="open = false"
        @keydown.enter="commit(results[0])"
      />
      <span class="kbd">⌘K</span>
      <Transition name="pop">
        <div v-if="open && results.length" class="palette">
          <button v-for="p in results" :key="p.to" type="button" class="palette-row" @mousedown.prevent="commit(p)">
            <span class="mono palette-root">{{ p.root }}</span>
            <span>{{ p.label }}</span>
            <span class="mono palette-go">↵</span>
          </button>
        </div>
      </Transition>
    </div>

    <button class="icon-btn" type="button" :aria-label="store.theme === 'dark' ? '切换到浅色主题' : '切换到深色主题'" @click="toggleTheme">
      <svg v-if="store.theme === 'dark'" width="13" height="13" viewBox="0 0 14 14" fill="none" aria-hidden="true">
        <circle cx="7" cy="7" r="3" stroke="currentColor" stroke-width="1.1" />
        <path d="M7 0v2M7 12v2M0 7h2M12 7h2M2 2l1.4 1.4M10.6 10.6L12 12M12 2l-1.4 1.4M3.4 10.6L2 12" stroke="currentColor" stroke-width="1.1" />
      </svg>
      <svg v-else width="13" height="13" viewBox="0 0 14 14" fill="none" aria-hidden="true">
        <path d="M11.6 8.6A5 5 0 0 1 5.4 2.4a5 5 0 1 0 6.2 6.2Z" stroke="currentColor" stroke-width="1.1" />
      </svg>
    </button>

    <div class="user-menu-wrap" style="position: relative">
      <button class="user-chip" type="button" @click="toggleUserMenu">
        <span class="user-avatar">{{ store.user.initials }}</span>
        <span class="user-info">
          <span class="user-name">{{ store.user.name }}</span>
          <span class="user-role">{{ store.user.role }}</span>
        </span>
        <svg width="10" height="10" viewBox="0 0 10 10" fill="none" aria-hidden="true" style="color: var(--paper-faint)">
          <path d="M2 4l3 3 3-3" stroke="currentColor" stroke-width="1.1" />
        </svg>
      </button>
      <Transition name="pop">
        <div v-if="userMenuOpen" class="user-dropdown">
          <RouterLink to="/profile" class="user-dropdown-item" @click="userMenuOpen = false">
            <svg width="13" height="13" viewBox="0 0 14 14" fill="none" aria-hidden="true">
              <circle cx="7" cy="5" r="2.5" stroke="currentColor" stroke-width="1.1" />
              <path d="M2 12c0-2.8 2.2-5 5-5s5 2.2 5 5" stroke="currentColor" stroke-width="1.1" />
            </svg>
            <span>个人信息</span>
          </RouterLink>
          <div class="user-dropdown-divider"></div>
          <button class="user-dropdown-item danger" type="button" @click="logout">
            <svg width="13" height="13" viewBox="0 0 14 14" fill="none" aria-hidden="true">
              <path d="M5 2.5H2.5v9H5M9 4.5L12 7l-3 2.5M12 7H5" stroke="currentColor" stroke-width="1.1" />
            </svg>
            <span>退出登录</span>
          </button>
        </div>
      </Transition>
    </div>
  </header>
</template>

<style scoped>
.menu-btn {
  display: none;
}
.user-chip {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 10px 5px 5px;
  border: 1px solid var(--line);
  background: none;
  cursor: pointer;
  color: var(--paper);
  border-radius: 4px;
  transition: background-color 0.14s ease, border-color 0.14s ease;
}
.user-chip:hover {
  background: var(--ink-2);
  border-color: var(--line-2);
}
.user-avatar {
  width: 24px;
  height: 24px;
  display: grid;
  place-items: center;
  font-size: 10px;
  font-family: var(--font-mono);
  letter-spacing: 0.06em;
  color: var(--on-kraft);
  background: var(--kraft);
}
.user-info {
  display: flex;
  flex-direction: column;
  gap: 1px;
  line-height: 1.2;
}
.user-name {
  font-size: 12px;
  color: var(--paper);
}
.user-role {
  font-size: 10px;
  color: var(--paper-faint);
}
.user-dropdown {
  position: absolute;
  top: 100%;
  right: 0;
  margin-top: 6px;
  min-width: 160px;
  background: var(--ink-1);
  border: 1px solid var(--line-2);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  z-index: 30;
  padding: 4px;
  border-radius: 4px;
}
.user-dropdown-item {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 9px 12px;
  font-size: 12.5px;
  color: var(--paper-dim);
  text-decoration: none;
  background: none;
  border: none;
  cursor: pointer;
  text-align: left;
  border-radius: 3px;
  transition: background-color 0.12s ease, color 0.12s ease;
}
.user-dropdown-item:hover {
  background: var(--ink-3);
  color: var(--paper);
}
.user-dropdown-item.danger:hover {
  background: var(--seal-soft);
  color: var(--paper);
}
.user-dropdown-divider {
  height: 1px;
  background: var(--line);
  margin: 4px 8px;
}

/* Pop transition */
.pop-enter-active,
.pop-leave-active {
  transition: opacity 0.15s ease, transform 0.15s ease;
}
.pop-enter-from,
.pop-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
.palette {
  position: absolute;
  top: 34px;
  left: 0;
  right: 0;
  background: var(--ink-2);
  border: 1px solid var(--line-3);
  z-index: 20;
  padding: 3px;
}
.palette-row {
  display: flex;
  align-items: center;
  gap: 9px;
  width: 100%;
  padding: 6px 8px;
  font-size: 12px;
  color: var(--paper-dim);
  text-align: left;
}
.palette-row:hover {
  background: var(--ink-3);
  color: var(--paper);
}
.palette-root {
  font-size: 9.5px;
  letter-spacing: 0.12em;
  color: var(--paper-faint);
}
.palette-go {
  margin-left: auto;
  font-size: 10px;
  color: var(--paper-faint);
}
@media (max-width: 860px) {
  .menu-btn {
    display: grid;
  }
}
</style>
