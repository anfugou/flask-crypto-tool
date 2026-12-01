<script setup>
import { computed, onMounted, ref } from "vue";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import BarRows from "../components/BarRows.vue";
import Stamp from "../components/Stamp.vue";
import PulsePlot from "../components/PulsePlot.vue";
import { num } from "../lib/format.js";

const stats = ref(null);
const loading = ref(true);

async function fetchStats() {
  loading.value = true;
  try {
    const res = await fetch("/api/cd/stats");
    const data = await res.json();
    if (data.success) {
      stats.value = data;
    }
  } catch (e) {
    console.error("Failed to fetch stats:", e);
  }
  loading.value = false;
}

onMounted(fetchStats);

const days = ["一", "二", "三", "四", "五", "六", "日"];
const LEVEL = [10, 28, 46, 66, 90];
const heat = Array.from({ length: 28 }, (_, i) => {
  const n = (i * 37 + Math.round(Math.sin(i / 2.4) * 3)) % 10;
  const lvl = n > 7 ? 4 : n > 5 ? 3 : n > 3 ? 2 : n > 1 ? 1 : 0;
  return { d: i + 1, lvl };
});

// Placeholder data for charts (empty)
const throughput = [];
const algoShare = [];
const latencyBuckets = [];
const failReasons = [];
const topProjects = computed(() => stats.value?.top_projects || []);

const latencyPct = computed(() => {
  if (!latencyBuckets.length) return 0;
  return num(latencyBuckets.reduce((a, b) => a + b.n, 0));
});
const failTotal = computed(() => failReasons.reduce((a, b) => a + b.n, 0));
</script>

<template>
  <div>
    <PageHead
      no="02"
      title="数据统计"
      lede="按月、按项目、按算法看整座库房的压力。数字只回答一个问题：哪里该被调整。"
    >
      <template #actions>
        <div class="seg">
          <button class="on">本月</button>
          <button>上月</button>
          <button>本季</button>
        </div>
        <button class="btn" type="button">导出报表</button>
      </template>
    </PageHead>

    <div class="stat-row" style="margin-bottom: 16px">
      <div class="stat">
        <div class="k">本月调用</div>
        <div class="v">{{ stats?.total_records || 0 }}<small>次</small></div>
        <div class="d"><span>暂无环比数据</span></div>
      </div>
      <div class="stat">
        <div class="k">失败总数</div>
        <div class="v" style="color: var(--seal)">{{ stats?.fail_count || 0 }}<small>次</small></div>
        <div class="d"><span>暂无环比数据</span></div>
      </div>
      <div class="stat">
        <div class="k">p99 耗时</div>
        <div class="v">—<small>ms</small></div>
        <div class="d"><span>暂无数据</span></div>
      </div>
      <div class="stat">
        <div class="k">在册规则</div>
        <div class="v">{{ String(stats?.total_rules || 0).padStart(2, '0') }}<small>条</small></div>
        <div class="d"><span>覆盖 {{ stats?.total_projects || 0 }} 个项目</span></div>
      </div>
      <div class="stat">
        <div class="k">密钥轮换</div>
        <div class="v">0<small>次</small></div>
        <div class="d"><span>暂无记录</span></div>
      </div>
    </div>

    <CaseCard no="02-A" title="月度通量" sub="按 30 分钟聚合">
      <div v-if="throughput.length === 0" style="padding: 40px; text-align: center; color: var(--paper-faint)">
        暂无调用数据
      </div>
      <PulsePlot v-else :data="throughput" :height="180" />
      <div class="legend">
        <b><i style="background: var(--kraft); height: 2px" />加密</b>
        <b><i style="background: var(--slate); height: 2px" />解密</b>
        <b><i class="sq" style="background: var(--seal)" />失败</b>
        <span class="right">Y 轴上限随区间自适应</span>
      </div>
    </CaseCard>

    <div class="grid-2" style="margin-top: 16px">
      <div class="stack">
        <CaseCard no="02-B" title="算法分布" sub="按调用量">
          <div v-if="algoShare.length === 0" style="padding: 20px; text-align: center; color: var(--paper-faint)">
            暂无算法调用数据
          </div>
          <BarRows v-else :items="algoShare.map((a) => ({ k: a.k, v: a.v }))" />
        </CaseCard>

        <CaseCard no="02-C" title="耗时分布" :sub="`样本 ${latencyPct}`">
          <div v-if="latencyBuckets.length === 0" style="padding: 20px; text-align: center; color: var(--paper-faint)">
            暂无耗时数据
          </div>
          <BarRows
            v-else
            :items="latencyBuckets.map((b) => ({ k: b.k, v: +((b.n / latencyBuckets.reduce((x, y) => x + y.n, 0)) * 100).toFixed(2) }))"
          />
        </CaseCard>
      </div>

      <div class="stack">
        <CaseCard no="02-D" title="失败原因" :sub="`${failTotal} 次`">
          <div v-if="failReasons.length === 0" style="padding: 20px; text-align: center; color: var(--paper-faint)">
            暂无失败记录
          </div>
          <BarRows v-else :items="failReasons.map((f) => ({ k: f.k, v: f.n }))" />
        </CaseCard>

        <CaseCard no="02-E" title="调用密度" sub="近 28 天">
          <div class="heat">
            <div v-for="d in days" :key="d" class="heat-head">{{ d }}</div>
            <div
              v-for="h in heat"
              :key="h.d"
              class="cell"
              :style="{ background: `color-mix(in srgb, var(--kraft) ${LEVEL[h.lvl]}%, var(--ink-2))` }"
              :title="`第 ${h.d} 天 · 调用密度 ${h.lvl + 1}/5`"
            />
          </div>
          <div class="legend" style="padding-left: 0; border-top: 0; padding-top: 10px">
            <b>低</b>
            <span class="ramp">
              <i v-for="n in 5" :key="n" :style="{ background: `color-mix(in srgb, var(--kraft) ${LEVEL[n - 1]}%, var(--ink-2))` }" />
            </span>
            <b>高</b>
          </div>
        </CaseCard>
      </div>
    </div>

    <CaseCard no="02-F" title="项目排行" sub="按 24h 调用量" style="margin-top: 16px">
      <div v-if="loading" style="padding: 40px; text-align: center; color: var(--paper-faint)">加载中...</div>
      <div v-else-if="topProjects.length === 0" style="padding: 40px; text-align: center; color: var(--paper-faint)">
        暂无项目数据
      </div>
      <div v-else class="tbl-wrap" tabindex="0" style="margin: -18px">
        <table class="tbl">
          <thead>
            <tr>
              <th>#</th>
              <th>项目</th>
              <th>分类</th>
              <th>负责人</th>
              <th class="r">24h 调用</th>
              <th class="r">规则数</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(p, i) in topProjects" :key="p.id">
              <td class="mono dim">{{ String(i + 1).padStart(2, "0") }}</td>
              <td>
                <span class="strong">{{ p.name }}</span>
                <span class="mono dim" style="margin-left: 7px">{{ p.code }}</span>
              </td>
              <td class="dim">{{ p.cat }}</td>
              <td class="dim">{{ p.owner }}</td>
              <td class="r mono">{{ num(p.records24h) }}</td>
              <td class="r mono">{{ p.rules }}</td>
              <td>
                <Stamp :tone="p.status === '运行中' ? 'ok' : p.status === '降级' ? 'bad' : 'idle'">{{ p.status }}</Stamp>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </CaseCard>
  </div>
</template>

<style scoped>
.heat {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 4px;
}
.heat-head {
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.1em;
  color: var(--paper-faint);
  text-align: center;
  padding-bottom: 2px;
}
.cell {
  aspect-ratio: 1.6;
  border: 1px solid var(--ink-0);
  transition: transform 0.12s ease;
}
.cell:hover {
  transform: scale(1.12);
  outline: 1px solid var(--line-3);
}
.ramp {
  display: inline-flex;
  gap: 2px;
}
.ramp i {
  width: 14px;
  height: 8px;
}
</style>
