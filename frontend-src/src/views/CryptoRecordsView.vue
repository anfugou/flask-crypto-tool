<script setup>
import { computed, ref } from "vue";
import { useRoute } from "vue-router";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import Stamp from "../components/Stamp.vue";
import RecordDrawer from "../components/RecordDrawer.vue";
import { cryptoRecords, projects, rules } from "../lib/mock.js";
import { mdhm, num } from "../lib/format.js";
import { downloadCsv } from "../lib/csv.js";
import { toast } from "../store.js";

const route = useRoute();
const q = ref("");
const dir = ref(route.query.direction || "全部");
const status = ref(route.query.status || "全部");
const project = ref("全部");
const page = ref(1);
const pageSize = 12;

const open = ref(false);
const active = ref(null);

const filtered = computed(() =>
  cryptoRecords.filter((r) => {
    if (dir.value !== "全部" && r.direction !== dir.value) return false;
    if (status.value !== "全部" && r.status !== status.value) return false;
    if (project.value !== "全部" && r.project !== project.value) return false;
    const s = q.value.trim().toLowerCase();
    if (!s) return true;
    return (
      r.id.toLowerCase().includes(s) ||
      r.rule.toLowerCase().includes(s) ||
      r.field.toLowerCase().includes(s) ||
      r.traceId.toLowerCase().includes(s) ||
      r.actor.includes(s)
    );
  })
);

const pages = computed(() => Math.max(1, Math.ceil(filtered.value.length / pageSize)));
const paged = computed(() => filtered.value.slice((page.value - 1) * pageSize, page.value * pageSize));

const summary = computed(() => {
  const list = filtered.value;
  const fail = list.filter((r) => r.status === "失败").length;
  const avg = list.length ? list.reduce((a, b) => a + b.ms, 0) / list.length : 0;
  return { total: list.length, fail, avg: avg.toFixed(2) };
});

function reset() {
  q.value = "";
  dir.value = "全部";
  status.value = "全部";
  project.value = "全部";
  page.value = 1;
}
function watchReset() {
  page.value = 1;
}
function pick(r) {
  active.value = r;
  open.value = true;
}
function exportCsv() {
  downloadCsv(
    "crypto-records-filtered.csv",
    ["卷宗号", "时间", "方向", "规则", "算法", "项目", "字段", "操作人", "耗时(ms)", "状态", "追踪ID"],
    filtered.value.map((r) => [
      r.id,
      r.ts.toISOString(),
      r.direction,
      r.rule,
      r.algo,
      projects.find((p) => p.id === r.project)?.code,
      r.field,
      r.actor,
      r.ms,
      r.status,
      r.traceId,
    ])
  );
  toast(`已导出 ${filtered.value.length} 条记录（含脱敏字段）`);
}
</script>

<template>
  <div>
    <PageHead
      no="05"
      title="加解密记录"
      lede="每一次加密与解密都被记成一份卷宗：谁、在哪个项目、用哪条规则、对哪个字段、花了多久。"
    >
      <template #actions>
        <button class="btn" type="button" @click="exportCsv">导出 CSV</button>
        <RouterLink to="/crypto-rules" class="btn primary">去配置规则</RouterLink>
      </template>
    </PageHead>

    <div class="stat-row" style="margin-bottom: 16px">
      <div class="stat">
        <div class="k">命中筛选</div>
        <div class="v">{{ num(summary.total) }}<small>条</small></div>
        <div class="d"><span>共 {{ cryptoRecords.length }} 份卷宗</span></div>
      </div>
      <div class="stat">
        <div class="k">失败</div>
        <div class="v" :style="summary.fail ? 'color: var(--seal)' : ''">{{ summary.fail }}<small>条</small></div>
        <div class="d"><span>需在 24h 内定位</span></div>
      </div>
      <div class="stat">
        <div class="k">平均耗时</div>
        <div class="v">{{ summary.avg }}<small>ms</small></div>
        <div class="d"><span>p99 见数据统计</span></div>
      </div>
      <div class="stat">
        <div class="k">在册规则</div>
        <div class="v">{{ rules.length }}<small>条</small></div>
        <div class="d"><span>1 条待下线</span></div>
      </div>
    </div>

    <CaseCard no="05-A" title="卷宗清单" :sub="`第 ${page} / ${pages} 页`">
      <template #actions>
        <button class="btn ghost sm" type="button" @click="reset">重置筛选</button>
      </template>

      <div class="toolbar" style="margin: -18px -18px 0">
        <input v-model="q" class="filter-input" type="text" placeholder="卷宗号 / 规则 / 字段 / 追踪 ID" @input="watchReset" />
        <select v-model="dir" class="select sm" aria-label="方向筛选" @change="watchReset">
          <option>全部</option>
          <option>加密</option>
          <option>解密</option>
        </select>
        <select v-model="status" class="select sm" aria-label="状态筛选" @change="watchReset">
          <option>全部</option>
          <option>成功</option>
          <option>失败</option>
        </select>
        <select v-model="project" class="select sm" aria-label="项目筛选" @change="watchReset">
          <option value="全部">全部项目</option>
          <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.code }}</option>
        </select>
        <span class="grow" />
        <span class="mono" style="font-size: 10px; color: var(--paper-faint)">{{ num(filtered.length) }} / {{ cryptoRecords.length }}</span>
      </div>

      <div class="tbl-wrap" tabindex="0" style="margin: 0 -18px">
        <table class="tbl">
          <thead>
            <tr>
              <th>卷宗号</th>
              <th>落架时间</th>
              <th>方向</th>
              <th>规则 / 算法</th>
              <th>项目</th>
              <th>字段</th>
              <th>操作人</th>
              <th class="r">耗时</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in paged" :key="r.id" @click="pick(r)">
              <td class="id">{{ r.id }}</td>
              <td class="mono dim">{{ mdhm(r.ts) }}</td>
              <td>
                <span class="chip" :data-tone="r.direction === '加密' ? 'kraft' : 'sage'">{{ r.direction }}</span>
              </td>
              <td>
                <span class="strong">{{ r.rule }}</span>
                <span class="mono dim" style="margin-left: 7px">{{ r.algo }}</span>
              </td>
              <td class="mono dim">{{ projects.find((p) => p.id === r.project)?.code }}</td>
              <td class="mono">{{ r.field }}</td>
              <td class="dim">{{ r.actor }}</td>
              <td class="r mono">{{ r.ms }} ms</td>
              <td><Stamp :tone="r.status === '成功' ? 'ok' : 'bad'">{{ r.status }}</Stamp></td>
            </tr>
            <tr v-if="!paged.length">
              <td colspan="9">
                <div class="tbl-empty">没有符合条件的卷宗。试试放宽筛选条件。</div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <template #foot>
        <div class="pager">
          <button class="btn sm" type="button" :disabled="page <= 1" @click="page -= 1">← 上一页</button>
          <span class="mono">{{ page }} / {{ pages }}</span>
          <button class="btn sm" type="button" :disabled="page >= pages" @click="page += 1">下一页 →</button>
          <span class="right mono" style="font-size: 10px; color: var(--paper-faint)">点击任一行展开卷宗卡 · 密文默认脱敏</span>
        </div>
      </template>
    </CaseCard>

    <RecordDrawer v-model="open" :record="active" />
  </div>
</template>

<style scoped>
.pager {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 18px;
  border-top: 1px solid var(--line);
}
.pager .mono {
  font-size: 10.5px;
  color: var(--paper-faint);
  letter-spacing: 0.1em;
}
</style>
