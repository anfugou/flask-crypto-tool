<script setup>
import { computed, onMounted, ref } from "vue";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import Stamp from "../components/Stamp.vue";
import Drawer from "../components/Drawer.vue";
import CopyBtn from "../components/CopyBtn.vue";
import { mdhm, num } from "../lib/format.js";
import { toast } from "../store.js";

const dataRows = ref([]);
const projects = ref([]);
const loading = ref(true);

async function fetchData() {
  loading.value = true;
  try {
    // Fetch data records
    const res = await fetch("/api/cd/data");
    const data = await res.json();
    if (data.success) {
      dataRows.value = data.records || [];
    }
    // Fetch projects for display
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

const q = ref("");
const onlyMasked = ref(false);
const maskedGlobal = ref(true);

const list = computed(() =>
  dataRows.value.filter((d) => {
    if (onlyMasked.value && !d.masked) return false;
    const s = q.value.trim().toLowerCase();
    if (!s) return true;
    return (d.key || "").includes(s) || (d.field || "").includes(s) || (d.algo || "").toLowerCase().includes(s);
  })
);

const active = ref(null);
const open = ref(false);
const revealed = ref(false);
const confirming = ref(false);

function pick(d) {
  active.value = d;
  revealed.value = false;
  confirming.value = false;
  open.value = true;
}

function reveal() {
  if (!confirming.value) {
    confirming.value = true;
    return;
  }
  revealed.value = true;
  confirming.value = false;
  toast("明文查看功能暂未实现");
}

const samplePlain = "";
</script>

<template>
  <div>
    <PageHead
      no="07"
      title="数据管理"
      lede="受管数据的架位图：哪张表的哪个字段被加密、用哪条规则、有多少行、密文长什么样。默认一律脱敏。"
    >
      <template #actions>
        <button class="btn" type="button" @click="toast('清单下载功能开发中')">下载清单</button>
        <RouterLink to="/backup" class="btn primary">去备份</RouterLink>
      </template>
    </PageHead>

    <div class="stat-row" style="margin-bottom: 16px">
      <div class="stat">
        <div class="k">受管字段</div>
        <div class="v">{{ dataRows.length }}<small>个</small></div>
        <div class="d"><span>覆盖 {{ projects.length }} 个项目</span></div>
      </div>
      <div class="stat">
        <div class="k">总行数</div>
        <div class="v">{{ num(dataRows.reduce((a, b) => a + (b.rows || 0), 0)) }}<small>行</small></div>
        <div class="d"><span>暂无数据</span></div>
      </div>
      <div class="stat">
        <div class="k">总体积</div>
        <div class="v">{{ dataRows.reduce((a, b) => a + (b.size || 0), 0).toFixed(1) }}<small>GB</small></div>
        <div class="d"><span>含索引</span></div>
      </div>
      <div class="stat">
        <div class="k">默认脱敏</div>
        <div class="v">{{ maskedGlobal ? "开" : "关" }}</div>
        <div class="d"><span>关闭需超级管理员</span></div>
      </div>
    </div>

    <CaseCard no="07-A" title="受管字段" :sub="`${list.length} 项`">
      <template #actions>
        <input v-model="q" class="filter-input" style="max-width: 190px" placeholder="字段 / 键 / 算法" />
        <button class="switch" :class="{ on: onlyMasked }" type="button" @click="onlyMasked = !onlyMasked">
          <i aria-hidden="true" />仅看脱敏
        </button>
      </template>

      <div v-if="loading" style="padding: 40px; text-align: center; color: var(--paper-faint)">加载中...</div>
      <div v-else-if="list.length === 0" style="padding: 40px; text-align: center; color: var(--paper-faint)">
        暂无受管数据记录
      </div>
      <div v-else class="tbl-wrap" tabindex="0" style="margin: -18px">
        <table class="tbl">
          <thead>
            <tr>
              <th>数据键</th>
              <th>项目</th>
              <th>字段</th>
              <th>算法</th>
              <th class="r">行数</th>
              <th class="r">体积</th>
              <th>密文样例</th>
              <th class="r">更新</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="d in list" :key="d.id" @click="pick(d)">
              <td class="id">{{ d.key }}</td>
              <td class="mono dim">{{ projects.find((p) => p.id === d.project)?.code || d.project }}</td>
              <td class="mono">{{ d.field }}</td>
              <td class="mono dim">{{ d.algo }}</td>
              <td class="r mono">{{ num(d.rows) }}</td>
              <td class="r mono">{{ d.size }} GB</td>
              <td>
                <span class="mono cipher">{{ d.masked ? d.cipher?.slice(0, 18) + "…" : "（明文）" }}</span>
                <span v-if="d.masked" class="chip" style="margin-left: 7px">脱敏</span>
              </td>
              <td class="r mono dim">{{ mdhm(d.updated) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </CaseCard>

    <Drawer
      :open="open"
      :title="active ? active.key : ''"
      :sub="active ? `${active.id} · ${projects.find((p) => p.id === active.project)?.code || active.project}` : ''"
      @close="open = false"
    >
      <template #headActions>
        <Stamp tone="ok">受管</Stamp>
      </template>
      <template v-if="active">
        <dl class="kv">
          <dt>字段</dt>
          <dd class="mono">{{ active.field }}</dd>
          <dt>算法</dt>
          <dd class="mono">{{ active.algo }}</dd>
          <dt>行数 / 体积</dt>
          <dd class="mono">{{ num(active.rows) }} 行 · {{ active.size }} GB</dd>
          <dt>密文样例</dt>
          <dd>
            <div class="row">
              <span class="mono ellip">{{ active.cipher }}</span>
              <CopyBtn :value="active.cipher || ''" label="密文已复制" />
            </div>
          </dd>
          <dt>明文</dt>
          <dd>
            <span v-if="!revealed" class="masked mono">•••• •••• •••• ••••</span>
            <span v-else class="mono" style="color: var(--kraft)">{{ samplePlain || '暂无明文数据' }}</span>
          </dd>
          <dt>最后更新</dt>
          <dd class="mono">{{ mdhm(active.updated) }}</dd>
        </dl>

        <div class="reveal-box">
          <span class="hintline">
            展开明文属于高危操作：需要二次确认，操作人、IP 与时间会写入日志，审计员可见。
          </span>
          <button class="btn sm" :class="confirming ? 'danger' : ''" type="button" @click="reveal">
            {{ revealed ? "已展开" : confirming ? "确认展开明文" : "展开明文" }}
          </button>
        </div>
      </template>
      <template #foot>
        <button class="btn sm" type="button" @click="open = false">关闭</button>
        <RouterLink to="/records" class="btn sm primary" @click="open = false">查相关记录</RouterLink>
      </template>
    </Drawer>
  </div>
</template>

<style scoped>
.cipher {
  font-size: 11px;
  color: var(--paper-dim);
}
.dim {
  color: var(--paper-faint);
}
.masked {
  color: var(--paper-faint);
  letter-spacing: 0.08em;
}
.reveal-box {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 18px;
  padding: 11px 13px;
  border: 1px dashed var(--line-2);
}
.reveal-box .hintline {
  flex: 1;
}
</style>
