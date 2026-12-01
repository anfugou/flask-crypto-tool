<script setup>
import { computed, onBeforeUnmount, onMounted, ref, reactive } from "vue";
import { useRouter } from "vue-router";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import PulsePlot from "../components/PulsePlot.vue";
import Stamp from "../components/Stamp.vue";
import { projectsApi } from "../lib/api.js";
import { num } from "../lib/format.js";
import { toast } from "../store.js";

const router = useRouter();
const range = ref("24h");
const projects = reactive([]);
const stats = reactive({ total: 0, encrypt: 0, decrypt: 0, build_request: 0, throughput: [] });

async function loadData() {
  try {
    const [projRes, statsRes] = await Promise.all([
      projectsApi.list().catch(() => null),
      fetch("/api/cd/stats").then(r => r.json()).catch(() => null),
    ]);
    if (projRes?.projects) {
      projects.splice(0, projects.length, ...projRes.projects);
    }
    if (statsRes?.success && statsRes.stats) {
      Object.assign(stats, statsRes.stats);
    }
  } catch (e) {
    console.warn("加载数据失败", e);
  }
}

onMounted(loadData);

const statCards = computed(() => [
  { k: "项目总数", v: projects.length, unit: "个" },
  { k: "加密操作", v: stats.encCount || 0, unit: "次" },
  { k: "解密操作", v: stats.decCount || 0, unit: "次" },
  { k: "构造请求", v: stats.totalHttp || 0, unit: "次" },
]);
</script>

<template>
  <div>
    <PageHead
      no="01"
      title="首页记录"
      lede="密钥台总览：项目状态、加解密操作统计、以及最近的调用记录。"
    >
      <template #actions>
        <RouterLink to="/projects" class="btn primary">项目管理 →</RouterLink>
      </template>
    </PageHead>

    <!-- 测试数据提示 -->
    <div class="seed-notice">
      <span class="seed-notice-icon">ⓘ</span>
      <span>系统内置测试数据，非真实数据。统计数据中不包含测试记录。</span>
    </div>

    <!-- 统计卡片 -->
    <div class="stat-row">
      <div v-for="s in statCards" :key="s.k" class="stat">
        <div class="k">{{ s.k }}</div>
        <div class="v">{{ s.v }}<small>{{ s.unit }}</small></div>
      </div>
    </div>

    <!-- 项目列表 -->
    <CaseCard no="02" title="项目概览" :sub="`共 ${projects.length} 个项目`" style="margin-top: 16px">
      <template #actions>
        <RouterLink to="/projects" class="btn ghost sm">查看全部 →</RouterLink>
      </template>

      <div class="tbl-wrap" tabindex="0" style="margin: -18px">
        <table class="tbl">
          <thead>
            <tr>
              <th>代号</th>
              <th>项目</th>
              <th>负责人</th>
              <th class="r">规则</th>
              <th class="r">24h 调用</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in projects" :key="p.id" @click="router.push(`/projects/${p.id}`)" style="cursor: pointer">
              <td class="id">{{ p.code }}</td>
              <td class="strong">{{ p.name }}</td>
              <td class="dim">{{ p.owner }}</td>
              <td class="r mono">{{ p.rules }}</td>
              <td class="r mono">{{ num(p.records24h) }}</td>
              <td>
                <Stamp :tone="p.status === '运行中' ? 'ok' : p.status === '降级' ? 'bad' : 'idle'">{{ p.status }}</Stamp>
              </td>
            </tr>
            <tr v-if="!projects.length">
              <td colspan="6"><div class="tbl-empty">暂无项目</div></td>
            </tr>
          </tbody>
        </table>
      </div>
    </CaseCard>

    <!-- 通量图谱 -->
    <CaseCard no="03" title="加解密通量" sub="操作趋势（最近24小时）" style="margin-top: 16px">
      <PulsePlot :data="stats.throughput || []" :height="180" />
    </CaseCard>
  </div>
</template>

<style scoped>
.seed-notice {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  margin-bottom: 16px;
  background: var(--ink-2);
  border: 1px dashed var(--line-2);
  font-size: 12px;
  color: var(--paper-faint);
}
.seed-notice-icon {
  color: var(--kraft);
  font-size: 14px;
}
</style>
