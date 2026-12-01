<script setup>
import { computed, onBeforeUnmount, reactive, ref, watch } from "vue";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import Stamp from "../components/Stamp.vue";
import Modal from "../components/Modal.vue";
import { dbConnections } from "../lib/mock.js";
import { rel } from "../lib/format.js";
import { toast } from "../store.js";

const list = reactive(dbConnections.map((d) => ({ ...d })));
const selectedId = ref("DB-01");
const selected = computed(() => list.find((d) => d.id === selectedId.value));

const form = reactive({});

/* ---------- 连接测试 ---------- */
const steps = ref([]);
const testing = ref(false);
let timers = [];

watch(
  selected,
  (d) => {
    if (!d) return;
    Object.assign(form, {
      name: d.name,
      kind: d.kind,
      host: d.host,
      port: d.port,
      database: d.database,
      user: d.user,
      password: "················",
      pool: d.pool,
      ssl: d.ssl,
      readonly: d.role === "只读副本" || d.role === "归档",
    });
    steps.value = [];
    testing.value = false;
  },
  { immediate: true }
);

const STEPS = [
  { k: "解析主机", d: 260 },
  { k: "TCP 建连", d: 340 },
  { k: "TLS 握手", d: 300 },
  { k: "身份鉴权", d: 420 },
  { k: "执行 SELECT 1", d: 300 },
];

function runTest() {
  clearTimers();
  steps.value = STEPS.map((s) => ({ k: s.k, state: "wait", ms: null }));
  testing.value = true;
  let t = 0;
  STEPS.forEach((s, i) => {
    timers.push(
      setTimeout(() => {
        const bad = !form.host || (selected.value.status === "未测试" && i === 4);
        steps.value[i].state = bad && i > 0 ? "fail" : "ok";
        steps.value[i].ms = Math.round(2 + Math.random() * 30);
        if (steps.value[i].state === "fail") {
          steps.value.forEach((x, j) => {
            if (j > i) x.state = "skip";
          });
          testing.value = false;
          selected.value.status = "连接失败";
          toast("连接测试未通过：鉴权被拒绝", "bad");
        }
        if (i === STEPS.length - 1 && steps.value[i].state === "ok") {
          testing.value = false;
          selected.value.status = "已连接";
          selected.value.latency = steps.value.reduce((a, b) => a + (b.ms || 0), 0);
          selected.value.checked = new Date();
          toast(`连接测试通过 · 往返 ${selected.value.latency}ms`);
        }
      }, t)
    );
    t += s.d;
  });
}

function clearTimers() {
  timers.forEach(clearTimeout);
  timers = [];
}
onBeforeUnmount(clearTimers);

const confirmOpen = ref(false);
function save() {
  selected.value.host = form.host;
  selected.value.port = Number(form.port);
  selected.value.database = form.database;
  selected.value.user = form.user;
  selected.value.pool = Number(form.pool);
  selected.value.ssl = form.ssl;
  selected.value.name = form.name;
  confirmOpen.value = false;
  toast(`${selected.value.id} 配置已保存，需重新测试连接`);
}

const statusTone = (s) => (s === "已连接" ? "ok" : s === "延迟" ? "warn" : s === "连接失败" ? "bad" : "idle");
</script>

<template>
  <div>
    <PageHead
      no="09"
      title="数据库配置"
      lede="密钥台自己的库、只读副本与归档库连接都在这里维护。改动会立即生效，因此每一次保存都要过一次连接测试。"
    >
      <template #actions>
        <button class="btn" type="button" @click="toast('连接串已复制（已脱敏）')">复制连接串</button>
        <button class="btn primary" type="button" @click="save">保存配置</button>
      </template>
    </PageHead>

    <div class="db-grid">
      <CaseCard no="09-A" title="连接在册" :sub="`${list.length} 条`">
        <div class="conn-list" style="margin: -18px">
          <button
            v-for="d in list"
            :key="d.id"
            type="button"
            class="conn"
            :class="{ on: d.id === selectedId }"
            @click="selectedId = d.id"
          >
            <div class="conn-l1">
              <span class="mono conn-no">{{ d.id }}</span>
              <span class="conn-name">{{ d.name }}</span>
              <Stamp :tone="statusTone(d.status)">{{ d.status }}</Stamp>
            </div>
            <div class="conn-l2 mono">
              <span>{{ d.kind }}</span>
              <span class="dim">{{ d.host }}{{ d.port ? ":" + d.port : "" }}</span>
            </div>
            <div class="conn-l3">
              <span class="chip">{{ d.role }}</span>
              <span class="mono dim">{{ d.latency !== null ? d.latency + "ms" : "未测" }}</span>
              <span class="mono dim right">{{ d.checked ? rel(d.checked) : "—" }}</span>
            </div>
          </button>
        </div>
        <template #foot>
          <div class="legend">
            <b><i class="sq" style="background: var(--sage)" />已连接</b>
            <b><i class="sq" style="background: var(--kraft)" />延迟</b>
            <b><i class="sq" style="background: var(--line-3)" />未测试</b>
          </div>
        </template>
      </CaseCard>

      <div v-if="selected" class="stack">
        <CaseCard no="09-B" :title="selected.name" :sub="`${selected.id} · ${selected.kind}`">
          <template #actions>
            <Stamp :tone="statusTone(selected.status)">{{ selected.status }}</Stamp>
          </template>

          <div class="form-grid">
            <div class="field full">
              <label>连接名称</label>
              <input v-model="form.name" class="input" />
            </div>
            <div class="field">
              <label>主机 / Host</label>
              <input v-model="form.host" class="input mono" placeholder="10.20.4.11" :disabled="form.readonly" />
            </div>
            <div class="field">
              <label>端口 / Port</label>
              <input v-model="form.port" class="input mono" placeholder="3306" :disabled="form.readonly" />
            </div>
            <div class="field">
              <label>库名 / Database</label>
              <input v-model="form.database" class="input mono" :disabled="form.readonly" />
            </div>
            <div class="field">
              <label>账号 / User</label>
              <input v-model="form.user" class="input mono" :disabled="form.readonly" />
            </div>
            <div class="field">
              <label>口令 / Password</label>
              <input v-model="form.password" type="password" class="input mono" :disabled="form.readonly" />
              <span class="hint">口令存于 KMS，界面只保留掩码与指纹。</span>
            </div>
            <div class="field">
              <label>连接池上限</label>
              <input v-model="form.pool" class="input mono" />
            </div>
            <div class="field full">
              <div class="row wrap" style="gap: 22px">
                <button type="button" class="switch" :class="{ on: form.ssl }" @click="form.ssl = !form.ssl">
                  <i aria-hidden="true" />强制 TLS
                </button>
                <button type="button" class="switch" :class="{ on: form.readonly }" @click="form.readonly = !form.readonly">
                  <i aria-hidden="true" />只读连接
                </button>
                <span class="hintline right">最后测试：{{ selected.checked ? rel(selected.checked) : "从未测试" }}</span>
              </div>
            </div>
          </div>

          <div class="test-strip">
            <button class="btn primary" type="button" :disabled="testing" @click="runTest">
              {{ testing ? "测试中…" : "测试连接" }}
            </button>
            <div class="steps">
              <span v-for="s in steps" :key="s.k" class="step" :data-state="s.state">
                <i class="dot" />
                <span class="step-k">{{ s.k }}</span>
                <span class="mono step-ms">{{ s.ms !== null ? s.ms + "ms" : s.state === "skip" ? "跳过" : "—" }}</span>
              </span>
              <span v-if="!steps.length" class="hintline">点击「测试连接」按解析 → 建连 → 握手 → 鉴权 → 探活 五步验证。</span>
            </div>
          </div>
        </CaseCard>

        <CaseCard no="09-C" title="影响面" sub="保存前的最后一次核对">
          <dl class="kv">
            <dt>影响范围</dt>
            <dd>{{ selected.role === "主库" ? "所有读写路径 · 规则下发 · 记录落库" : "只影响查询与导出路径" }}</dd>
            <dt>存储占用</dt>
            <dd class="mono">{{ selected.storage }} GB</dd>
            <dt>当前连接数</dt>
            <dd class="mono">{{ Math.round(selected.pool * 0.62) }} / {{ selected.pool }}</dd>
            <dt>建议</dt>
            <dd>
              {{
                selected.status === "延迟"
                  ? "归档库延迟偏高，导出任务建议错峰到凌晨 02:00 之后。"
                  : "连接健康。改动前先切换到只读副本验证语句。"
              }}
            </dd>
          </dl>
          <template #foot>
            <div class="row" style="padding: 11px 18px; border-top: 1px solid var(--line)">
              <span class="hintline">切换主库属于高危操作，需二次确认并记录操作日志。</span>
              <button class="btn danger sm right" type="button" @click="confirmOpen = true">设为主库</button>
            </div>
          </template>
        </CaseCard>
      </div>
    </div>

    <Modal :open="confirmOpen" no="09-X" title="确认切换主库？" @close="confirmOpen = false">
      <p style="font-size: 12.5px; line-height: 1.8; color: var(--paper-dim)">
        将 <b class="mono">{{ selected?.name }}</b>（{{ selected?.host }}）设为主库后：
      </p>
      <ul class="risk">
        <li>所有写入路径瞬时切换，未完成的事务会被回滚；</li>
        <li>规则下发通道需重启 config-sync；</li>
        <li>本次操作记入日志，仅超级管理员可执行。</li>
      </ul>
      <label class="confirm-line">
        <span class="hintline">输入 <b class="mono">SWITCH</b> 以确认</span>
        <input class="input mono" placeholder="SWITCH" />
      </label>
      <template #foot>
        <button class="btn" type="button" @click="confirmOpen = false">取消</button>
        <button class="btn danger" type="button" @click="save">确认切换</button>
      </template>
    </Modal>
  </div>
</template>

<style scoped>
.db-grid {
  display: grid;
  grid-template-columns: minmax(300px, 0.72fr) minmax(0, 1.28fr);
  gap: 16px;
  align-items: start;
}
.conn-list {
  display: grid;
}
.conn {
  display: grid;
  gap: 6px;
  padding: 12px 16px 13px;
  text-align: left;
  border-bottom: 1px solid var(--line);
  transition: background-color 0.12s ease, box-shadow 0.12s ease;
}
.conn:last-child {
  border-bottom: 0;
}
.conn:hover {
  background: var(--ink-2);
}
.conn.on {
  background: var(--ink-3);
  box-shadow: inset 2px 0 0 var(--kraft);
}
.conn-l1 {
  display: flex;
  align-items: center;
  gap: 9px;
}
.conn-no {
  font-size: 9.5px;
  letter-spacing: 0.12em;
  color: var(--kraft);
}
.conn-name {
  font-size: 12.5px;
  color: var(--paper);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.conn-l1 .stamp {
  margin-left: auto;
}
.conn-l2 {
  display: flex;
  gap: 10px;
  font-size: 10.5px;
  color: var(--paper-dim);
}
.conn-l3 {
  display: flex;
  align-items: center;
  gap: 9px;
  font-size: 10px;
}
.dim {
  color: var(--paper-faint);
}

.test-strip {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--line);
  display: flex;
  gap: 16px;
  align-items: flex-start;
  flex-wrap: wrap;
}
.steps {
  display: grid;
  gap: 6px;
  flex: 1;
  min-width: 220px;
}
.step {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 11.5px;
  color: var(--paper-faint);
}
.step .dot {
  width: 6px;
  height: 6px;
  background: var(--line-3);
  flex: none;
}
.step[data-state="ok"] {
  color: var(--paper-dim);
}
.step[data-state="ok"] .dot {
  background: var(--sage);
}
.step[data-state="fail"] {
  color: var(--seal);
}
.step[data-state="fail"] .dot {
  background: var(--seal);
}
.step[data-state="wait"] .dot {
  background: var(--kraft);
  animation: pulse 1s infinite alternate;
}
@keyframes pulse {
  from {
    opacity: 0.3;
  }
  to {
    opacity: 1;
  }
}
.step-k {
  min-width: 74px;
}
.step-ms {
  font-size: 10px;
  color: var(--paper-faint);
}
.risk {
  margin: 12px 0 18px;
  padding-left: 18px;
  font-size: 12px;
  line-height: 1.9;
  color: var(--paper-dim);
}
.confirm-line {
  display: grid;
  gap: 6px;
}
@media (max-width: 1180px) {
  .db-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
