<script setup>
import { computed } from "vue";
import { useRouter, useRoute } from "vue-router";
import { store } from "../store.js";
import { activeTasks, taskStats } from "../lib/exportManager.js";

const router = useRouter();
const route = useRoute();

// 检测是否在项目详情页
const isProjectPage = computed(() => {
  return route.path.startsWith("/projects/") && route.path !== "/projects";
});

const projectId = computed(() => {
  if (isProjectPage.value) {
    return route.params.id;
  }
  return null;
});

// 导航图标 SVG paths
const navIcons = {
  home: "M3 12l9-9 9 9M5 10v10h14V10",
  chart: "M18 20V10M12 20V4M6 20v-6",
  globe: "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zM2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20",
  folder: "M3 7v10a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-6l-2-2H5a2 2 0 0 0-2 2z",
  database: "M12 2C6.5 2 2 3.5 2 5.5v13C2 20.5 6.5 22 12 22s10-1.5 10-3.5v-13C22 3.5 17.5 2 12 2zM2 12c0 2 4.5 3.5 10 3.5s10-1.5 10-3.5",
  save: "M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2zM17 21v-8H7v8M7 3v5h8",
  download: "M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3",
  settings: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z",
  file: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M16 13H8M16 17H8M10 9H8",
  fileText: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M16 13H8M16 17H8M10 9H8",
  users: "M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75",
  user: "M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z",
  arrowLeft: "M19 12H5M12 19l-7-7 7-7",
  info: "M12 22c5.5 0 10-4.5 10-10S17.5 2 12 2 2 6.5 2 12s4.5 10 10 10zM12 16v-4M12 8h0",
  lock: "M19 11H5a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7a2 2 0 0 0-2-2zM7 11V7a5 5 0 0 1 10 0v4",
  key: "M21 2l-2 2m-7.6 7.6a5.5 5.5 0 1 1-7.8 7.8 5.5 5.5 0 0 1 7.8-7.8zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4",
  clock: "M12 22c5.5 0 10-4.5 10-10S17.5 2 12 2 2 6.5 2 12s4.5 10 10 10zM12 6v6l4 2",
  wrench: "M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z",
  envelope: "M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2zM22 6l-10 7L2 6",
  pen: "M12 20h9M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z",
};

// 全局导航
const globalGroups = [
  {
    name: "观测台",
    color: "var(--kraft)",
    items: [
      { label: "首页记录", to: "/", icon: "home" },
      { label: "数据统计", to: "/stats", icon: "chart" },
      { label: "HTTP 请求记录", to: "/http", icon: "globe" },
    ],
  },
  {
    name: "工作间",
    color: "var(--sage)",
    items: [
      { label: "项目管理", to: "/projects", icon: "folder" },
      { label: "数据管理", to: "/data", icon: "database" },
      { label: "数据备份", to: "/backup", icon: "save" },
      { label: "报告导出", to: "/reports", icon: "download" },
      { label: "报告模板", to: "/report-templates", icon: "fileText" },
      { label: "国密加解密", to: "/crypto-workbench", icon: "lock" },
      { label: "数字信封", to: "/digital-envelope", icon: "envelope" },
      { label: "快速排查", to: "/quick-crypto", icon: "key" },
      { label: "工具箱", to: "/toolbox", icon: "wrench" },
    ],
  },
  {
    name: "控制室",
    color: "var(--slate)",
    items: [
      { label: "个人信息", to: "/profile", icon: "user" },
    ],
  },
];

// 项目导航
const projectGroups = computed(() => {
  if (!projectId.value) return [];
  return [
    {
      name: "项目",
      color: "var(--seal)",
      items: [
        { label: "← 返回项目列表", to: "/projects", icon: "arrowLeft" },
      ],
    },
    {
      name: "功能模块",
      color: "var(--seal)",
      items: [
        { label: "项目详情", to: `/projects/${projectId.value}?tab=overview`, icon: "info" },
        { label: "国密加解密", to: `/projects/${projectId.value}?tab=crypto`, icon: "lock" },
        { label: "操作历史", to: `/projects/${projectId.value}?tab=records`, icon: "clock" },
        { label: "项目密钥配置", to: `/projects/${projectId.value}?tab=config`, icon: "settings" },
      ],
    },
  ];
});

const groups = computed(() => isProjectPage.value ? projectGroups.value : globalGroups);
const badges = { "/backup": "1", "/database": "1" };

function isActive(to) {
  // Handle query params for project tabs
  if (to.includes('?')) {
    const [path, query] = to.split('?');
    const params = new URLSearchParams(query);
    return route.path === path && route.query.tab === params.get('tab');
  }
  // Exact match for root
  if (to === '/') return route.path === '/';
  return route.path === to || route.path.startsWith(to + '/');
}

function go() {
  store.navOpen = false;
}
</script>

<template>
  <nav class="rail" :class="{ open: store.navOpen }" aria-label="主导航">
    <div class="brand">
      <span class="brand-mark" aria-hidden="true"><i /><i /><i /></span>
      <span>
        <span class="brand-name">CIPHERDESK</span>
        <span class="brand-sub">密钥台</span>
      </span>
    </div>

    <!-- 导出状态指示器 -->
    <div v-if="activeTasks.length > 0" class="export-status">
      <div class="export-status-header">
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3" />
        </svg>
        <span>导出中 ({{ taskStats.processing }}/{{ taskStats.processing + taskStats.pending }})</span>
      </div>
      <div v-for="task in activeTasks.slice(0, 3)" :key="task.id" class="export-task-item">
        <div class="export-task-name">{{ task.projectName }}</div>
        <div class="export-task-progress">
          <div class="progress-bar">
            <div class="progress-fill" :style="{ width: task.progress + '%' }"></div>
          </div>
          <span class="progress-text">{{ Math.round(task.progress) }}%</span>
        </div>
      </div>
    </div>

    <div class="nav">
      <div v-for="g in groups" :key="g.name" class="nav-group">
        <div class="nav-head">
          <span class="nav-color-block" :style="{ background: g.color }"></span>
          <span class="nav-group-title">{{ g.name }}</span>
        </div>
        <RouterLink
          v-for="it in g.items"
          :key="it.to"
          :to="it.to"
          class="nav-item"
          :class="{ 'is-active': isActive(it.to) }"
          :style="{ '--active-color': g.color }"
          active-class="router-link-active"
          :exact-active-class="it.exact ? 'router-link-active' : ''"
          @click="go"
        >
          <svg v-if="it.icon && navIcons[it.icon]" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" class="nav-icon">
            <path :d="navIcons[it.icon]" />
          </svg>
          <span>{{ it.label }}</span>
          <span v-if="badges[it.to]" class="nav-badge">{{ badges[it.to] }}</span>
        </RouterLink>
      </div>
    </div>
  </nav>
</template>

<style scoped>
/* 导航项图标 */
.nav-icon {
  flex-shrink: 0;
  opacity: 0.6;
  transition: opacity 0.14s ease;
}
.nav-item:hover .nav-icon,
.nav-item.is-active .nav-icon {
  opacity: 1;
}

/* 项目导航样式优化 */
.nav-group {
  margin-top: 24px;
}

.nav-group:first-child {
  margin-top: 24px;
}

.nav-group + .nav-group {
  margin-top: 24px;
}

.nav-group .nav-item {
  font-size: 12.5px;
  height: 36px;
  padding: 0 10px;
  margin-bottom: 2px;
}

.nav-group .nav-item:last-child {
  margin-bottom: 0;
}

/* 分组色块标识 */
.nav-color-block {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 2px;
  flex-shrink: 0;
}

/* 功能模块标题 */
.nav-group-title {
  font-size: 9.5px !important;
  letter-spacing: 0.15em;
}

/* 激活状态使用分组颜色 */
.nav-item.is-active {
  color: var(--paper) !important;
  background: var(--ink-3) !important;
  border-left-color: var(--active-color, var(--kraft)) !important;
}

/* 底部退出按钮 */
.rail-foot {
  padding: 12px 20px;
  border-top: 1px solid var(--line);
}
.rail-foot-content {
  display: flex;
  justify-content: center;
}

/* 导出状态指示器 */
.export-status {
  margin: 8px 12px;
  padding: 10px;
  background: var(--ink-2);
  border: 1px solid var(--line);
  border-radius: 6px;
  font-size: 11px;
}
.export-status-header {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--paper);
  font-weight: 500;
  margin-bottom: 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--line);
}
.export-task-item {
  margin-bottom: 6px;
}
.export-task-item:last-child {
  margin-bottom: 0;
}
.export-task-name {
  color: var(--paper);
  font-size: 10.5px;
  margin-bottom: 3px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.export-task-progress {
  display: flex;
  align-items: center;
  gap: 6px;
}
.progress-bar {
  flex: 1;
  height: 4px;
  background: var(--ink-3);
  border-radius: 2px;
  overflow: hidden;
}
.progress-fill {
  height: 100%;
  background: var(--sage);
  border-radius: 2px;
  transition: width 0.3s ease;
}
.progress-text {
  font-size: 9px;
  color: var(--paper-dim);
  min-width: 28px;
  text-align: right;
}
</style>
