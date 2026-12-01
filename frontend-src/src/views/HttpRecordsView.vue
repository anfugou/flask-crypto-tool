<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { useRoute } from "vue-router";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import Stamp from "../components/Stamp.vue";
import CopyBtn from "../components/CopyBtn.vue";
import JsonBlock from "../components/JsonBlock.vue";
import { full, hhmmss, kb, num } from "../lib/format.js";
import { downloadCsv } from "../lib/csv.js";
import { toast } from "../store.js";

const route = useRoute();
const httpRecords = ref([]);
const projects = ref([]);
const cryptoRecords = ref([]);
const loading = ref(true);

async function fetchData() {
  loading.value = true;
  try {
    const res = await fetch("/api/cd/http-records");
    const data = await res.json();
    if (data.success) {
      httpRecords.value = data.records || [];
    }
    const projRes = await fetch("/api/cd/projects");
    const projData = await projRes.json();
    if (projData.success) {
      projects.value = projData.projects || [];
    }
  } catch (e) {
    console.error("Failed to fetch data:", e);
  }
  loading.value = false;
}

onMounted(fetchData);

const q = ref(route.query.q || "");
const onlyFail = ref(false);
const method = ref("全部");

const list = computed(() =>
  httpRecords.value.filter((r) => {
    if (onlyFail.value && r.status < 400) return false;
    if (method.value !== "全部" && r.method !== method.value) return false;
    const s = q.value.trim().toLowerCase();
    if (!s) return true;
    return (
      (r.path || "").toLowerCase().includes(s) ||
      (r.traceId || "").toLowerCase().includes(s) ||
      (r.id || "").toLowerCase().includes(s) ||
      (r.actor || "").includes(s) ||
      String(r.status).includes(s)
    );
  })
);

const selectedId = ref(null);
watch(
  list,
  (v) => {
    if (!v.find((x) => x.id === selectedId.value)) selectedId.value = v[0]?.id ?? null;
  },
  { immediate: true }
);

const selected = computed(() => list.value.find((r) => r.id === selectedId.value) || null);

const failCount = computed(() => httpRecords.value.filter((r) => r.status >= 400).length);
const avgMs = computed(() => {
  if (!httpRecords.value.length) return 0;
  return Math.round(httpRecords.value.reduce((a, b) => a + (b.ms || 0), 0) / httpRecords.value.length);
});

const totalPhases = computed(() => {
  if (!selected.value?.phases) return 1;
  return selected.value.phases.reduce((a, b) => a + b.ms, 0) || 1;
});

const relatedCrypto = computed(() => {
  if (!selected.value) return [];
  return cryptoRecords.value.filter((r) => r.project === selected.value.project).slice(0, 3);
});

const methodTone = { GET: "sage", POST: "kraft", PUT: "info", DELETE: "seal" };

function isOk(r) {
  return r.status < 400;
}
function exportCsv() {
  downloadCsv(
    "http-requests.csv",
    ["请求号", "时间", "方法", "路径", "状态码", "耗时(ms)", "体积(B)", "来源IP", "操作人", "追踪ID"],
    list.value.map((r) => [r.id, r.ts, r.method, r.path, r.status, r.ms, r.size, r.ip, r.actor, r.traceId])
  );
  toast(`已导出 ${list.value.length} 条 HTTP 记录`);
}
</script>

<template>
  <div>
    <PageHead
      no="03"
      title="HTTP 请求记录"
      lede="一次请求就是一张正本，它的响应是压在上面的副本。左侧选一行，右侧沿复写缝读完整条链路。"
    >
      <template #actions>
        <button class="btn" type="button" @click="exportCsv">导出 CSV</button>
        <RouterLink to="/records" class="btn primary">看加解密记录</RouterLink>
      </template>
    </PageHead>

    <div class="stat-row" style="margin-bottom: 16px">
      <div class="stat">
        <div class="k">近 24h 请求</div>
        <div class="v">{{ num(httpRecords.length) }}<small>次</small></div>
        <div class="d"><span>含网关与内部服务</span></div>
      </div>
      <div class="stat">
        <div class="k">当前列表</div>
        <div class="v">{{ list.length }}<small>条</small></div>
        <div class="d"><span>共 {{ httpRecords.length }} 条记录</span></div>
      </div>
      <div class="stat">
        <div class="k">4xx / 5xx</div>
        <div class="v" style="color: var(--seal)">{{ failCount }}<small>条</small></div>
        <div class="d"><span>异常请求</span></div>
      </div>
      <div class="stat">
        <div class="k">平均耗时</div>
        <div class="v">{{ avgMs }}<small>ms</small></div>
        <div class="d"><span>含加解密阶段</span></div>
      </div>
    </div>

    <div class="split">
      <!-- 左：请求清单 -->
      <CaseCard no="03-A" title="请求清单" :sub="`${list.length} 条`">
        <template #actions>
          <button class="btn ghost sm" type="button" @click="onlyFail = !onlyFail">
            {{ onlyFail ? "显示全部" : "只看异常" }}
          </button>
        </template>

        <div class="toolbar" style="margin: -18px -18px 0">
          <input v-model="q" class="filter-input" type="text" placeholder="路径 / 追踪 ID / IP / 状态码" />
          <select v-model="method" class="select sm" aria-label="请求方法筛选">
            <option>全部</option>
            <option>GET</option>
            <option>POST</option>
            <option>PUT</option>
            <option>DELETE</option>
          </select>
        </div>

        <div v-if="loading" class="req-list" style="padding: 40px; text-align: center; color: var(--paper-faint)">
          加载中...
        </div>
        <div v-else-if="!list.length" class="req-list" style="padding: 40px; text-align: center; color: var(--paper-faint)">
          暂无 HTTP 请求记录
        </div>
        <div v-else class="req-list" tabindex="0" style="margin: 0 -18px">
          <button
            v-for="r in list"
            :key="r.id"
            type="button"
            class="req"
            :class="{ on: r.id === selectedId }"
            @click="selectedId = r.id"
          >
            <span class="req-l1">
              <span class="chip" :data-tone="methodTone[r.method]">{{ r.method }}</span>
              <span class="req-path mono">{{ r.path }}</span>
              <span class="req-ms mono" :class="{ bad: !isOk(r) }">{{ r.ms }}ms</span>
            </span>
            <span class="req-l2">
              <span class="mono" :class="isOk(r) ? 'okcode' : 'badcode'">{{ r.status }}</span>
              <span class="mono dim">{{ hhmmss(r.ts) }}</span>
              <span class="mono dim">{{ projects.find((p) => p.id === r.project)?.code || r.project }}</span>
              <span class="mono dim">{{ r.ip }}</span>
              <span class="mono dim" style="margin-left: auto">{{ (r.traceId || '').slice(0, 8) }}</span>
            </span>
          </button>
        </div>
      </CaseCard>

      <!-- 右：正本 / 副本 -->
      <div v-if="selected" class="detail">
        <CaseCard no="03-B" :title="`${selected.method} ${selected.path}`" :sub="selected.id">
          <template #actions>
            <Stamp :tone="isOk(selected) ? 'ok' : 'bad'">{{ selected.status }}</Stamp>
            <CopyBtn :value="selected.traceId || ''" label="追踪 ID 已复制" />
          </template>

          <div class="meta-row">
            <span><span class="caps">时间</span><b class="mono">{{ full(selected.ts) }}</b></span>
            <span><span class="caps">耗时</span><b class="mono">{{ selected.ms }} ms</b></span>
            <span><span class="caps">体积</span><b class="mono">{{ kb(selected.size) }}</b></span>
            <span><span class="caps">来源</span><b>{{ selected.source }} · {{ selected.ip }}</b></span>
            <span><span class="caps">操作人</span><b>{{ selected.actor }}</b></span>
          </div>

          <div class="seam"><span class="mono">耗时构成 / TIMING</span></div>
          <div class="falls">
            <div v-for="p in (selected.phases || [])" :key="p.name" class="fall">
              <span class="fall-k">{{ p.name }}</span>
              <span class="fall-track">
                <span
                  class="fall-bar"
                  :data-crypto="p.name === '加解密'"
                  :style="{ width: Math.max(2, (p.ms / totalPhases) * 100) + '%' }"
                />
              </span>
              <span class="fall-v mono">{{ p.ms }}ms</span>
            </div>
          </div>

          <div v-if="!isOk(selected)" class="fail-row">
            <span class="mono" style="color: var(--seal); font-size: 9.5px; letter-spacing: 0.16em">响应异常</span>
            <span>{{ (selected.resBody || '').match(/"message":\s*"([^"]*)"/)?.[1] || "请求未按预期完成" }}</span>
          </div>

          <div class="seam"><span class="mono">正本 / REQUEST</span><span class="right mono">application/json</span></div>
          <JsonBlock :value="selected.reqBody" />

          <div class="seam carbon">
            <span class="mono">复写缝 · CARBON</span>
            <span class="right mono">REQ {{ (selected.traceId || '').slice(0, 8) }} → RES {{ (selected.traceId || '').slice(-8) }}</span>
          </div>

          <div class="seam"><span class="mono">副本 / RESPONSE</span><span class="right mono">{{ selected.status }} · {{ selected.ms }}ms</span></div>
          <JsonBlock :value="selected.resBody" />

          <div class="seam"><span class="mono">标头 / HEADERS</span></div>
          <div class="head-grid">
            <div>
              <span class="caps">正本标头</span>
              <dl class="kv tight">
                <template v-for="(v, k) in (selected.reqHeaders || {})" :key="k">
                  <dt>{{ k }}</dt>
                  <dd class="mono">{{ v }}</dd>
                </template>
              </dl>
            </div>
            <div>
              <span class="caps">副本标头</span>
              <dl class="kv tight">
                <template v-for="(v, k) in (selected.resHeaders || {})" :key="k">
                  <dt>{{ k }}</dt>
                  <dd class="mono">{{ v }}</dd>
                </template>
              </dl>
            </div>
          </div>

          <template #foot>
            <div class="related">
              <span class="caps">同项目加解密卷宗</span>
              <RouterLink v-for="c in relatedCrypto" :key="c.id" :to="`/records?q=${c.id}`" class="rel">
                <span class="mono">{{ c.id }}</span>
                <span class="dim">{{ c.rule }}</span>
                <span class="mono dim">{{ c.status }}</span>
              </RouterLink>
              <span v-if="!relatedCrypto.length" class="dim" style="font-size: 11px">暂无相关记录</span>
            </div>
          </template>
        </CaseCard>
      </div>
      <div v-else class="empty" style="border: 1px solid var(--line)">
        {{ loading ? '加载中...' : '暂无选中的请求' }}
      </div>
    </div>
  </div>
</template>

<style scoped>
.split {
  display: grid;
  grid-template-columns: minmax(0, 0.92fr) minmax(0, 1.08fr);
  gap: 16px;
  align-items: start;
}
.req-list {
  max-height: 720px;
  overflow-y: auto;
}
.req {
  display: grid;
  gap: 5px;
  width: 100%;
  padding: 9px 16px 10px;
  text-align: left;
  border-bottom: 1px solid var(--line);
  transition: background-color 0.12s ease, box-shadow 0.12s ease;
}
.req:hover {
  background: var(--ink-2);
}
.req.on {
  background: var(--ink-3);
  box-shadow: inset 2px 0 0 var(--kraft);
}
.req-l1 {
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 0;
}
.req-path {
  font-size: 11.5px;
  color: var(--paper);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.req-ms {
  margin-left: auto;
  font-size: 10.5px;
  color: var(--paper-faint);
  flex: none;
}
.req-ms.bad {
  color: var(--seal);
}
.req-l2 {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 10px;
  letter-spacing: 0.05em;
}
.okcode {
  color: var(--sage);
  font-weight: 500;
}
.badcode {
  color: var(--seal);
  font-weight: 500;
}
.dim {
  color: var(--paper-faint);
}

.detail {
  position: sticky;
  top: 0;
}
.meta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 22px;
  padding-bottom: 14px;
}
.meta-row > span {
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.meta-row b {
  font-size: 12px;
  font-weight: 400;
  color: var(--paper);
}
.seam {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 16px 0 9px;
  padding-top: 10px;
  border-top: 1px solid var(--line-2);
}
.seam .mono {
  font-size: 9px;
  letter-spacing: 0.18em;
  color: var(--paper-faint);
}
.seam .right {
  margin-left: auto;
}
.seam.carbon {
  border-top: 1px dashed var(--line-3);
}
.seam.carbon .mono:first-child {
  color: var(--kraft);
}

.falls {
  display: grid;
  gap: 6px;
}
.fall {
  display: grid;
  grid-template-columns: 74px minmax(0, 1fr) 56px;
  align-items: center;
  gap: 9px;
}
.fall-k {
  font-size: 11px;
  color: var(--paper-dim);
}
.fall-track {
  position: relative;
  height: 8px;
  background: var(--ink-0);
  border: 1px solid var(--line);
}
.fall-bar {
  position: absolute;
  inset: 0 auto 0 0;
  background: var(--line-3);
}
.fall-bar[data-crypto="true"] {
  background: var(--kraft);
}
.fall-v {
  font-size: 10.5px;
  color: var(--paper-faint);
  text-align: right;
}
.fail-row {
  display: flex;
  gap: 10px;
  align-items: baseline;
  margin-top: 12px;
  padding: 9px 12px;
  border: 1px solid var(--seal-soft);
  background: color-mix(in srgb, var(--seal) 7%, transparent);
  font-size: 12px;
}
.head-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
  gap: 6px 22px;
}
.kv.tight {
  grid-template-columns: 116px minmax(0, 1fr);
  margin-top: 6px;
}
.kv.tight dt,
.kv.tight dd {
  padding: 5px 0;
  font-size: 10.5px;
}
.related {
  display: grid;
  gap: 6px;
  width: 100%;
  padding: 2px 0;
}
.related .caps {
  margin-bottom: 2px;
}
.rel {
  display: flex;
  gap: 10px;
  align-items: baseline;
  font-size: 11px;
  color: var(--paper-dim);
  padding: 4px 0;
  border-bottom: 1px solid var(--line);
}
.rel:hover {
  color: var(--kraft);
}
.rel .dim {
  color: var(--paper-faint);
}
@media (max-width: 1180px) {
  .split {
    grid-template-columns: minmax(0, 1fr);
  }
  .detail {
    position: static;
  }
  .req-list {
    max-height: 420px;
  }
}
</style>
