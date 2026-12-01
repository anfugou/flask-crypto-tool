<script setup>
import { reactive, ref, onMounted, computed } from "vue";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import Stamp from "../components/Stamp.vue";
import CopyBtn from "../components/CopyBtn.vue";
import Modal from "../components/Modal.vue";
import { toast } from "../store.js";

/* ==================== 配置 ==================== */
const config = reactive({
  sm4_key: "0123456789ABCDEF0123456789ABCDEF",
  sm4_mode: "ECB",
  sm4_iv: "",
  sm2_public_key: "",
});

const showConfigModal = ref(false);
const configDraft = reactive({ sm4_key: "", sm4_mode: "ECB", sm4_iv: "", sm2_public_key: "" });

async function loadConfig() {
  try {
    const res = await fetch("/api/config");
    const data = await res.json();
    if (data.success && data.config) {
      Object.assign(config, data.config);
    }
  } catch (e) {
    console.warn("使用默认配置");
  }
}

function openConfig() {
  Object.assign(configDraft, config);
  showConfigModal.value = true;
}

async function saveConfig() {
  try {
    const res = await fetch("/api/config", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(configDraft),
    });
    const data = await res.json();
    if (data.success) {
      Object.assign(config, configDraft);
      showConfigModal.value = false;
      toast("配置已保存");
    } else {
      toast("保存失败: " + data.error, "bad");
    }
  } catch (e) {
    toast("请求失败: " + e.message, "bad");
  }
}

/* ==================== SM4 加解密 ==================== */
const sm4 = reactive({ operation: "decrypt", input: "", output: "", loading: false });

async function doSm4() {
  if (!sm4.input.trim()) { toast("请输入数据", "bad"); return; }
  sm4.loading = true;
  sm4.output = "";
  try {
    const url = sm4.operation === "encrypt" ? "/api/encrypt" : "/api/decrypt";
    const body = sm4.operation === "encrypt"
      ? { plaintext: sm4.input, sm4_mode: config.sm4_mode, iv: config.sm4_mode === "CBC" ? config.sm4_iv : undefined }
      : { cipher: sm4.input, sm4_mode: config.sm4_mode, iv: config.sm4_mode === "CBC" ? config.sm4_iv : undefined };
    const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const data = await res.json();
    if (data.success) {
      sm4.output = sm4.operation === "encrypt" ? data.ciphertext : data.plaintext;
      toast(`${sm4.operation === "encrypt" ? "加密" : "解密"}成功`);
      loadHistory(1);
    } else {
      toast(data.error || "操作失败", "bad");
    }
  } catch (e) {
    toast("请求失败: " + e.message, "bad");
  } finally {
    sm4.loading = false;
  }
}

/* ==================== SM2 解密 ==================== */
const sm2 = reactive({ ciphertext: "", privateKey: "", output: "", loading: false });

async function doSm2Decrypt() {
  if (!sm2.ciphertext.trim()) { toast("请输入密文", "bad"); return; }
  if (!sm2.privateKey.trim()) { toast("请输入私钥", "bad"); return; }
  sm2.loading = true;
  sm2.output = "";
  try {
    const res = await fetch("/api/sm2-decrypt", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ciphertext: sm2.ciphertext, private_key: sm2.privateKey }),
    });
    const data = await res.json();
    if (data.success) {
      sm2.output = data.plaintext;
      toast("SM2 解密成功");
      loadHistory(1);
    } else {
      toast(data.error || "解密失败", "bad");
    }
  } catch (e) {
    toast("请求失败: " + e.message, "bad");
  } finally {
    sm2.loading = false;
  }
}

/* ==================== 构造请求 ==================== */
const build = reactive({ plaintext: "", output: null, loading: false });

async function doBuild() {
  if (!build.plaintext.trim()) { toast("请输入 JSON 明文", "bad"); return; }
  build.loading = true;
  build.output = null;
  try {
    const res = await fetch("/api/build-request", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ plaintext: build.plaintext }),
    });
    const data = await res.json();
    if (data.success) {
      build.output = data.request;
      toast("请求构造成功");
      loadHistory(1);
    } else {
      toast(data.error || "构造失败", "bad");
    }
  } catch (e) {
    toast("请求失败: " + e.message, "bad");
  } finally {
    build.loading = false;
  }
}

/* ==================== 请求转发 ==================== */
const forward = reactive({ url: "", plaintext: "", output: null, loading: false });

async function doForward() {
  if (!forward.url.trim()) { toast("请输入目标 URL", "bad"); return; }
  if (!forward.plaintext.trim()) { toast("请输入 JSON 明文", "bad"); return; }
  forward.loading = true;
  forward.output = null;
  try {
    const buildRes = await fetch("/api/build-request", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ plaintext: forward.plaintext }),
    });
    const buildData = await buildRes.json();
    if (!buildData.success) { toast("构造请求失败: " + buildData.error, "bad"); return; }
    const fwdRes = await fetch("/api/forward", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: forward.url, key: buildData.request.key, encryptBody: buildData.request.encryptBody }),
    });
    const fwdData = await fwdRes.json();
    if (fwdData.success) {
      forward.output = fwdData;
      toast("请求转发成功");
    } else {
      toast(fwdData.error || "转发失败", "bad");
    }
  } catch (e) {
    toast("请求失败: " + e.message, "bad");
  } finally {
    forward.loading = false;
  }
}

/* ==================== 批量处理 ==================== */
const batch = reactive({ operation: "encrypt", inputs: "", results: [], loading: false });

async function doBatch() {
  const items = batch.inputs.split("\n").map(s => s.trim()).filter(Boolean);
  if (!items.length) { toast("请输入数据（每行一条）", "bad"); return; }
  batch.loading = true;
  batch.results = [];
  try {
    const url = batch.operation === "encrypt" ? "/api/batch-encrypt" : "/api/batch-decrypt";
    const key = batch.operation === "encrypt" ? "plaintexts" : "ciphertexts";
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ [key]: items }),
    });
    const data = await res.json();
    if (data.success) {
      batch.results = data.results;
      toast(`批量${batch.operation === "encrypt" ? "加密" : "解密"}完成 · ${data.total} 条`);
      loadHistory(1);
    } else {
      toast(data.error || "批量处理失败", "bad");
    }
  } catch (e) {
    toast("请求失败: " + e.message, "bad");
  } finally {
    batch.loading = false;
  }
}

/* ==================== 数字信封 ==================== */
const envelopeTab = ref("create");
const envelope = reactive({
  recipientPublicKey: "",
  plaintext: "",
  mode: "ECB",
  expireHours: null,
  output: null,
  loading: false,
  parseJson: "",
  privateKey: "",
  parseResult: null,
});

async function doCreateEnvelope() {
  if (!envelope.plaintext.trim()) { toast("请输入明文数据", "bad"); return; }
  if (!envelope.recipientPublicKey.trim()) { toast("请输入接收方公钥", "bad"); return; }
  envelope.loading = true;
  envelope.output = null;
  try {
    const res = await fetch("/api/digital-envelope/create", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        plaintext: envelope.plaintext,
        public_key: envelope.recipientPublicKey,
        key_type: "sm4",
        mode: envelope.mode,
        expire_hours: envelope.expireHours,
      }),
    });
    const data = await res.json();
    if (data.success) {
      envelope.output = data.envelope;
      toast("数字信封创建成功");
      loadHistory(1);
    } else {
      toast(data.error || "创建失败", "bad");
    }
  } catch (e) {
    toast("请求失败: " + e.message, "bad");
  } finally {
    envelope.loading = false;
  }
}

async function doParseEnvelope() {
  if (!envelope.parseJson.trim()) { toast("请输入信封数据", "bad"); return; }
  if (!envelope.privateKey.trim()) { toast("请输入私钥", "bad"); return; }
  envelope.loading = true;
  envelope.parseResult = null;
  try {
    let envelopeData = envelope.parseJson;
    try {
      envelopeData = JSON.parse(envelope.parseJson);
    } catch (e) {
      toast("信封 JSON 格式错误", "bad");
      envelope.loading = false;
      return;
    }
    const res = await fetch("/api/digital-envelope/parse", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        envelope: envelopeData,
        private_key: envelope.privateKey,
      }),
    });
    envelope.parseResult = await res.json();
    if (envelope.parseResult.success) {
      toast("数字信封解析成功");
      loadHistory(1);
    } else {
      toast(envelope.parseResult.error || "解析失败", "bad");
    }
  } catch (e) {
    toast("请求失败: " + e.message, "bad");
  } finally {
    envelope.loading = false;
  }
}

/* ==================== 历史记录 ==================== */
const history = reactive({ records: [], total: 0, page: 1, totalPages: 0, loading: false });
const historyFilter = reactive({ type: "all", keyword: "" });
const selectedIds = ref(new Set());
const showDetailModal = ref(false);
const detailRecord = ref(null);

async function loadHistory(page = 1) {
  history.loading = true;
  try {
    const params = new URLSearchParams({ page, type: historyFilter.type, keyword: historyFilter.keyword });
    const res = await fetch(`/api/history?${params}`);
    const data = await res.json();
    if (data.success) {
      history.records = data.records;
      history.total = data.total;
      history.page = data.page;
      history.totalPages = data.total_pages;
    }
  } catch (e) {
    console.warn("加载历史记录失败", e);
  } finally {
    history.loading = false;
  }
}

async function showDetail(id) {
  try {
    const res = await fetch(`/api/history/${id}`);
    const data = await res.json();
    if (data.success) {
      detailRecord.value = data.record;
      showDetailModal.value = true;
    }
  } catch (e) {
    toast("加载详情失败", "bad");
  }
}

async function clearHistory() {
  if (!confirm("确定要清空所有历史记录吗？")) return;
  try {
    const res = await fetch("/api/history/clear", { method: "POST" });
    const data = await res.json();
    if (data.success) { toast("历史记录已清空"); loadHistory(1); }
  } catch (e) { toast("操作失败", "bad"); }
}

function toggleSelect(id) {
  if (selectedIds.value.has(id)) selectedIds.value.delete(id);
  else selectedIds.value.add(id);
}

function toggleSelectAll() {
  if (selectedIds.value.size === history.records.length) selectedIds.value.clear();
  else history.records.forEach(r => selectedIds.value.add(r[0]));
}

async function batchDelete() {
  if (!selectedIds.value.size) { toast("请先选择记录", "bad"); return; }
  if (!confirm(`确定删除选中的 ${selectedIds.value.size} 条记录吗？`)) return;
  try {
    const res = await fetch("/api/history/batch-delete", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ids: Array.from(selectedIds.value) }),
    });
    const data = await res.json();
    if (data.success) { toast(data.message); selectedIds.value.clear(); loadHistory(history.page); }
  } catch (e) { toast("删除失败", "bad"); }
}

/* ==================== 导出/导入 ==================== */
const showImportModal = ref(false);
const importData = ref("");

async function exportHistory() {
  try {
    const params = new URLSearchParams({ type: historyFilter.type, keyword: historyFilter.keyword });
    const res = await fetch(`/api/history/export?${params}`);
    const data = await res.json();
    if (data.success) {
      const blob = new Blob([JSON.stringify(data.data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `crypto_history_${Date.now()}.json`;
      a.click();
      URL.revokeObjectURL(url);
      toast(`已导出 ${data.total} 条记录`);
    }
  } catch (e) { toast("导出失败", "bad"); }
}

async function doImport() {
  if (!importData.value.trim()) { toast("请输入数据", "bad"); return; }
  try {
    const records = JSON.parse(importData.value);
    const res = await fetch("/api/history/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ records }),
    });
    const data = await res.json();
    if (data.success) { toast(data.message); importData.value = ""; showImportModal.value = false; loadHistory(1); }
    else toast(data.error, "bad");
  } catch (e) { toast("JSON 解析失败", "bad"); }
}

/* ==================== 统计 ==================== */
const showStatsModal = ref(false);
const stats = reactive({ total: 0, encrypt: 0, decrypt: 0, build_request: 0, http_record: 0 });

async function openStats() {
  try {
    const res = await fetch("/api/stats");
    const data = await res.json();
    if (data.success) Object.assign(stats, data.stats);
    showStatsModal.value = true;
  } catch (e) { toast("加载统计失败", "bad"); }
}

/* ==================== 日志 ==================== */
const showLogsModal = ref(false);
const logs = reactive({ items: [], total: 0, page: 1 });

async function openLogs() {
  try {
    const res = await fetch("/api/logs?page=1");
    const data = await res.json();
    if (data.success) { logs.items = data.logs; logs.total = data.total; }
    showLogsModal.value = true;
  } catch (e) { toast("加载日志失败", "bad"); }
}

/* ==================== 备份 ==================== */
async function doBackup() {
  if (!confirm("确定要备份数据库吗？")) return;
  try {
    const res = await fetch("/api/backup", { method: "POST" });
    const data = await res.json();
    if (data.success) toast(data.message);
    else toast(data.error, "bad");
  } catch (e) { toast("备份失败", "bad"); }
}

/* ==================== 标签 ==================== */
const tab = ref("sm4");

/* ==================== 辅助函数 ==================== */
function formatTime(t) {
  if (!t) return "";
  return new Date(t).toLocaleString("zh-CN");
}

function getRecordFields(record) {
  const [id, type, input, output, sm4Mode, sm4Key, sm2Key, tagsJson, rawReq, rawRsp, time] =
    record.length >= 11 ? record : [...record, null, null, record[record.length - 1]];
  return { id, type, input, output, sm4Mode, sm4Key, sm2Key, tagsJson, rawReq, rawRsp, time };
}

const typeLabels = { encrypt: "加密", decrypt: "解密", "build-request": "构造请求", "http-record": "HTTP" };
const typeTones = { encrypt: "ok", decrypt: "kraft", "build-request": "sage", "http-record": "idle" };

/* ==================== 生命周期 ==================== */
onMounted(() => {
  loadConfig();
  loadHistory(1);
});
</script>

<template>
  <div>
    <PageHead
      no="SM"
      title="国密加解密"
      lede="SM4 对称加解密 · SM2 非对称加解密 · 构造完整加密请求 · 转发到目标服务器"
    >
      <template #actions>
        <button class="btn" type="button" @click="openStats">📊 统计</button>
        <button class="btn" type="button" @click="openLogs">📝 日志</button>
        <button class="btn" type="button" @click="doBackup">💾 备份</button>
        <button class="btn" type="button" @click="exportHistory">📤 导出</button>
        <button class="btn" type="button" @click="showImportModal = true">📥 导入</button>
        <button class="btn primary" type="button" @click="openConfig">⚙️ 配置</button>
      </template>
    </PageHead>

    <!-- 当前配置信息栏 -->
    <div class="config-bar">
      <div class="config-bar-item">
        <span class="config-bar-label">SM4 模式</span>
        <span class="config-bar-value mono">{{ config.sm4_mode }}</span>
      </div>
      <div class="config-bar-item">
        <span class="config-bar-label">SM4 密钥</span>
        <span class="config-bar-value mono">{{ config.sm4_key }}</span>
      </div>
      <div v-if="config.sm4_mode === 'CBC'" class="config-bar-item">
        <span class="config-bar-label">SM4 IV</span>
        <span class="config-bar-value mono">{{ config.sm4_iv || '(默认全零)' }}</span>
      </div>
      <div class="config-bar-item" style="flex: 1; min-width: 200px">
        <span class="config-bar-label">SM2 公钥</span>
        <span class="config-bar-value mono" style="word-break: break-all; font-size: 11px">{{ config.sm2_public_key }}</span>
      </div>
    </div>

    <!-- 标签切换 -->
    <div class="seg" style="margin-bottom: 16px">
      <button :class="{ on: tab === 'sm4' }" @click="tab = 'sm4'">SM4 加解密</button>
      <button :class="{ on: tab === 'sm2' }" @click="tab = 'sm2'">SM2 解密</button>
      <button :class="{ on: tab === 'envelope' }" @click="tab = 'envelope'">🔐 数字信封</button>
      <button :class="{ on: tab === 'build' }" @click="tab = 'build'">构造请求</button>
      <button :class="{ on: tab === 'forward' }" @click="tab = 'forward'">请求转发</button>
      <button :class="{ on: tab === 'batch' }" @click="tab = 'batch'">批量处理</button>
      <button :class="{ on: tab === 'history' }" @click="tab = 'history'; loadHistory(1)">历史记录</button>
    </div>

    <!-- SM4 加解密 -->
    <div v-if="tab === 'sm4'" class="grid-2" style="align-items: start">
      <CaseCard no="SM4-A" title="SM4 加解密" :sub="config.sm4_mode">
        <template #actions>
          <select v-model="sm4.operation" class="select" style="width: auto">
            <option value="decrypt">解密</option>
            <option value="encrypt">加密</option>
          </select>
        </template>

        <div class="form-grid">
          <div class="field full">
            <label>{{ sm4.operation === 'encrypt' ? '明文' : '密文 (Hex)' }}</label>
            <textarea v-model="sm4.input" class="textarea mono" rows="5" :placeholder="sm4.operation === 'encrypt' ? '输入要加密的明文...' : '输入要解密的密文 (Hex)...'" />
          </div>
        </div>

        <div class="row" style="margin-top: 12px">
          <button class="btn primary" type="button" @click="doSm4" :disabled="sm4.loading">
            {{ sm4.loading ? '处理中...' : '执行' }}
          </button>
          <button class="btn" type="button" @click="sm4.input = ''; sm4.output = ''">清空</button>
        </div>

        <div v-if="sm4.output" class="out" style="margin-top: 14px">
          <div class="row" style="justify-content: space-between">
            <span class="caps">结果</span>
            <CopyBtn :value="sm4.output" label="已复制" />
          </div>
          <pre class="code" style="margin-top: 7px" tabindex="0">{{ sm4.output }}</pre>
        </div>
      </CaseCard>

      <CaseCard no="SM4-B" title="快速参考" sub="常用操作">
        <div class="quick-ref">
          <div class="quick-ref-item" @click="sm4.operation = 'decrypt'; tab = 'sm4'">
            <span class="quick-ref-icon">🔓</span>
            <div>
              <div class="quick-ref-title">解密</div>
              <div class="quick-ref-desc">粘贴 encryptBody 的 hex 值进行 SM4 解密</div>
            </div>
          </div>
          <div class="quick-ref-item" @click="sm4.operation = 'encrypt'; tab = 'sm4'">
            <span class="quick-ref-icon">🔒</span>
            <div>
              <div class="quick-ref-title">加密</div>
              <div class="quick-ref-desc">输入 JSON 明文进行 SM4 加密</div>
            </div>
          </div>
          <div class="quick-ref-item" @click="tab = 'build'">
            <span class="quick-ref-icon">📦</span>
            <div>
              <div class="quick-ref-title">构造请求</div>
              <div class="quick-ref-desc">SM2+SM4 组合加密，生成完整请求</div>
            </div>
          </div>
          <div class="quick-ref-item" @click="tab = 'forward'">
            <span class="quick-ref-icon">🌐</span>
            <div>
              <div class="quick-ref-title">请求转发</div>
              <div class="quick-ref-desc">发送加密请求到目标服务器</div>
            </div>
          </div>
        </div>
      </CaseCard>
    </div>

    <!-- SM2 解密 -->
    <div v-if="tab === 'sm2'">
      <CaseCard no="SM2-A" title="SM2 非对称解密" sub="使用私钥解密">
        <div class="form-grid">
          <div class="field full">
            <label>密文 (Hex)</label>
            <textarea v-model="sm2.ciphertext" class="textarea mono" rows="4" placeholder="输入 SM2 加密后的密文 (Hex)..." />
          </div>
          <div class="field full">
            <label>私钥 (Hex)</label>
            <textarea v-model="sm2.privateKey" class="textarea mono" rows="3" placeholder="输入 SM2 私钥 (Hex)..." />
          </div>
        </div>

        <div class="row" style="margin-top: 12px">
          <button class="btn primary" type="button" @click="doSm2Decrypt" :disabled="sm2.loading">
            {{ sm2.loading ? '解密中...' : '解密' }}
          </button>
          <button class="btn" type="button" @click="sm2.ciphertext = ''; sm2.privateKey = ''; sm2.output = ''">清空</button>
        </div>

        <div v-if="sm2.output" class="out" style="margin-top: 14px">
          <div class="row" style="justify-content: space-between">
            <span class="caps">解密结果</span>
            <CopyBtn :value="sm2.output" label="已复制" />
          </div>
          <pre class="code" style="margin-top: 7px" tabindex="0">{{ sm2.output }}</pre>
        </div>
      </CaseCard>
    </div>

    <!-- 数字信封 -->
    <div v-if="tab === 'envelope'">
      <CaseCard no="ENV-A" title="🔐 数字信封" sub="银行级加密传输方案 · SM4+SM2">
        <div class="info-box">
          数字信封 = 随机会话密钥 + SM4 加密数据 + SM2 加密密钥。接收方用私钥解密会话密钥，再解密数据。
        </div>

        <!-- 信封标签 -->
        <div class="seg" style="margin-bottom: 14px">
          <button :class="{ on: envelopeTab === 'create' }" @click="envelopeTab = 'create'">🔒 创建信封</button>
          <button :class="{ on: envelopeTab === 'parse' }" @click="envelopeTab = 'parse'">🔓 解析信封</button>
        </div>

        <!-- 创建信封 -->
        <div v-if="envelopeTab === 'create'">
          <div class="form-grid">
            <div class="field full">
              <label>接收方公钥 (Hex)</label>
              <textarea v-model="envelope.recipientPublicKey" class="textarea mono" rows="3" placeholder="粘贴接收方 SM2 公钥..." />
            </div>
            <div class="field full">
              <label>明文数据</label>
              <textarea v-model="envelope.plaintext" class="textarea mono" rows="4" placeholder="输入需要加密的明文..." />
            </div>
            <div class="field" style="width: 50%">
              <label>加密模式</label>
              <select v-model="envelope.mode" class="select">
                <option value="ECB">ECB</option>
                <option value="CBC">CBC</option>
              </select>
            </div>
            <div class="field" style="width: 50%">
              <label>有效期</label>
              <select v-model="envelope.expireHours" class="select">
                <option :value="null">永不过期</option>
                <option :value="1">1 小时</option>
                <option :value="24">24 小时</option>
                <option :value="72">3 天</option>
                <option :value="168">7 天</option>
              </select>
            </div>
          </div>

          <div class="row" style="margin-top: 12px">
            <button class="btn primary" type="button" @click="doCreateEnvelope" :disabled="envelope.loading">
              {{ envelope.loading ? '创建中...' : '🔒 创建数字信封' }}
            </button>
            <button class="btn" type="button" @click="envelope.plaintext = ''; envelope.output = null">清空</button>
          </div>

          <div v-if="envelope.output" class="out" style="margin-top: 14px">
            <div class="row" style="justify-content: space-between">
              <span class="caps">📦 生成的数字信封</span>
              <CopyBtn :value="JSON.stringify(envelope.output, null, 2)" label="已复制" />
            </div>
            <div class="form-grid" style="margin-top: 10px">
              <div class="field full">
                <label>算法</label>
                <pre class="code" tabindex="0">{{ envelope.output.algorithm }}</pre>
              </div>
              <div class="field full">
                <label>加密密钥</label>
                <pre class="code" tabindex="0" style="font-size: 11px">{{ envelope.output.encryptedKey }}</pre>
              </div>
              <div class="field full">
                <label>加密数据</label>
                <pre class="code" tabindex="0">{{ envelope.output.encryptedData }}</pre>
              </div>
              <div v-if="envelope.output.expireTime" class="field full">
                <label>过期时间</label>
                <pre class="code" tabindex="0">{{ new Date(Number(envelope.output.expireTime) * 1000).toLocaleString('zh-CN') }}</pre>
              </div>
            </div>
          </div>
        </div>

        <!-- 解析信封 -->
        <div v-if="envelopeTab === 'parse'">
          <div class="form-grid">
            <div class="field full">
              <label>信封数据 (JSON)</label>
              <textarea v-model="envelope.parseJson" class="textarea mono" rows="6" placeholder='粘贴数字信封 JSON...' />
            </div>
            <div class="field full">
              <label>你的私钥 (Hex)</label>
              <textarea v-model="envelope.privateKey" class="textarea mono" rows="3" placeholder="输入你的 SM2 私钥..." />
            </div>
          </div>

          <div class="row" style="margin-top: 12px">
            <button class="btn primary" type="button" @click="doParseEnvelope" :disabled="envelope.loading">
              {{ envelope.loading ? '解析中...' : '🔓 解析数字信封' }}
            </button>
            <button class="btn" type="button" @click="envelope.parseJson = ''; envelope.privateKey = ''; envelope.parseResult = null">清空</button>
          </div>

          <div v-if="envelope.parseResult" class="out" style="margin-top: 14px">
            <div v-if="envelope.parseResult.success">
              <div class="row" style="justify-content: space-between">
                <span class="caps">✅ 解析成功 · 解密明文</span>
                <CopyBtn :value="envelope.parseResult.plaintext" label="已复制" />
              </div>
              <pre class="code" tabindex="0" style="margin-top: 7px">{{ envelope.parseResult.plaintext }}</pre>
              <div class="form-grid" style="margin-top: 10px">
                <div class="field">
                  <label>会话密钥</label>
                  <pre class="code" tabindex="0">{{ envelope.parseResult.sessionKey }}</pre>
                </div>
                <div class="field">
                  <label>算法</label>
                  <pre class="code" tabindex="0">{{ envelope.parseResult.algorithm }}</pre>
                </div>
              </div>
              <div v-if="envelope.parseResult.hmacValid !== undefined" class="row" style="margin-top: 8px; gap: 16px">
                <span :class="envelope.parseResult.hmacValid ? 'text-ok' : 'text-bad'">
                  {{ envelope.parseResult.hmacValid ? '✅ HMAC 校验通过' : '❌ HMAC 校验失败' }}
                </span>
                <span v-if="envelope.parseResult.signatureValid !== undefined" :class="envelope.parseResult.signatureValid ? 'text-ok' : 'text-bad'">
                  {{ envelope.parseResult.signatureValid ? '✅ 签名有效' : '❌ 签名无效' }}
                </span>
              </div>
            </div>
            <div v-else>
              <span class="text-bad">❌ 解析失败：{{ envelope.parseResult.error }}</span>
            </div>
          </div>
        </div>
      </CaseCard>
    </div>

    <!-- 构造请求 -->
    <div v-if="tab === 'build'">
      <CaseCard no="BD-A" title="构造完整加密请求" sub="SM2 + SM4 组合加密">
        <div class="info-box">
          输入 JSON 格式明文，系统将自动使用 SM4 加密请求体，SM2 加密 SM4 密钥，生成完整的加密请求结构。
        </div>

        <div class="form-grid">
          <div class="field full">
            <label>JSON 明文</label>
            <textarea v-model="build.plaintext" class="textarea mono" rows="6" placeholder='{"order_no": "202611260001", "amount": 100.00, "user_id": "U-0512"}' />
          </div>
        </div>

        <div class="row" style="margin-top: 12px">
          <button class="btn primary" type="button" @click="doBuild" :disabled="build.loading">
            {{ build.loading ? '构造中...' : '构造请求' }}
          </button>
          <button class="btn" type="button" @click="build.plaintext = ''; build.output = null">清空</button>
        </div>

        <div v-if="build.output" class="out" style="margin-top: 14px">
          <div class="row" style="justify-content: space-between">
            <span class="caps">构造结果</span>
            <CopyBtn :value="JSON.stringify(build.output, null, 2)" label="已复制" />
          </div>
          <div class="form-grid" style="margin-top: 10px">
            <div class="field full">
              <label>加密后的 key (SM2 加密 SM4 密钥)</label>
              <pre class="code" tabindex="0" style="word-break: break-all; font-size: 11px">{{ build.output.key }}</pre>
            </div>
            <div class="field full">
              <label>加密后的 encryptBody (SM4 加密请求体)</label>
              <pre class="code" tabindex="0">{{ build.output.encryptBody }}</pre>
            </div>
          </div>
        </div>
      </CaseCard>
    </div>

    <!-- 请求转发 -->
    <div v-if="tab === 'forward'">
      <CaseCard no="FW-A" title="请求转发" sub="发送加密请求到目标服务器">
        <div class="form-grid">
          <div class="field full">
            <label>目标 URL</label>
            <input v-model="forward.url" class="input mono" placeholder="https://api.example.com/endpoint" />
          </div>
          <div class="field full">
            <label>JSON 明文</label>
            <textarea v-model="forward.plaintext" class="textarea mono" rows="4" placeholder='{"data": "value"}' />
          </div>
        </div>

        <div class="row" style="margin-top: 12px">
          <button class="btn primary" type="button" @click="doForward" :disabled="forward.loading">
            {{ forward.loading ? '转发中...' : '构造并转发' }}
          </button>
          <button class="btn" type="button" @click="forward.url = ''; forward.plaintext = ''; forward.output = null">清空</button>
        </div>

        <div v-if="forward.output" class="out" style="margin-top: 14px">
          <div class="row" style="justify-content: space-between; margin-bottom: 8px">
            <span class="caps">响应结果 · HTTP {{ forward.output.status_code }}</span>
            <CopyBtn :value="forward.output.response" label="已复制" />
          </div>
          <pre class="code" tabindex="0">{{ forward.output.response }}</pre>
        </div>
      </CaseCard>
    </div>

    <!-- 批量处理 -->
    <div v-if="tab === 'batch'">
      <CaseCard no="BT-A" title="批量处理" sub="每行一条数据">
        <template #actions>
          <select v-model="batch.operation" class="select" style="width: auto">
            <option value="encrypt">批量加密</option>
            <option value="decrypt">批量解密</option>
          </select>
        </template>

        <div class="form-grid">
          <div class="field full">
            <label>输入数据（每行一条）</label>
            <textarea v-model="batch.inputs" class="textarea mono" rows="6" :placeholder="batch.operation === 'encrypt' ? '明文1\n明文2\n明文3' : '密文1 (Hex)\n密文2 (Hex)\n密文3 (Hex)'" />
          </div>
        </div>

        <div class="row" style="margin-top: 12px">
          <button class="btn primary" type="button" @click="doBatch" :disabled="batch.loading">
            {{ batch.loading ? '处理中...' : '批量执行' }}
          </button>
          <button class="btn" type="button" @click="batch.inputs = ''; batch.results = []">清空</button>
        </div>

        <div v-if="batch.results.length" class="out" style="margin-top: 14px">
          <span class="caps">处理结果 · {{ batch.results.length }} 条</span>
          <div class="tbl-wrap" tabindex="0" style="margin-top: 10px">
            <table class="tbl">
              <thead>
                <tr>
                  <th>#</th>
                  <th>{{ batch.operation === 'encrypt' ? '明文' : '密文' }}</th>
                  <th>{{ batch.operation === 'encrypt' ? '密文' : '明文' }}</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(r, i) in batch.results" :key="i">
                  <td class="id">{{ i + 1 }}</td>
                  <td class="mono" style="max-width: 300px; overflow: hidden; text-overflow: ellipsis">{{ r.plaintext }}</td>
                  <td class="mono" style="max-width: 300px; overflow: hidden; text-overflow: ellipsis">{{ r.ciphertext }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </CaseCard>
    </div>

    <!-- 历史记录 -->
    <div v-if="tab === 'history'">
      <CaseCard no="HS-A" title="操作历史记录" :sub="`共 ${history.total} 条`">
        <template #actions>
          <select v-model="historyFilter.type" class="select" style="width: auto; font-size: 12px" @change="loadHistory(1)">
            <option value="all">全部类型</option>
            <option value="encrypt">加密</option>
            <option value="decrypt">解密</option>
            <option value="build-request">构造请求</option>
          </select>
          <input v-model="historyFilter.keyword" class="input" style="width: 160px; font-size: 12px" placeholder="搜索关键词..." @keyup.enter="loadHistory(1)" />
          <button class="btn ghost sm" type="button" @click="batchDelete" v-if="selectedIds.size">🗑️ 删除 ({{ selectedIds.size }})</button>
          <button class="btn ghost sm" type="button" @click="clearHistory">清空</button>
        </template>

        <div class="tbl-wrap" tabindex="0" style="margin: -18px">
          <table class="tbl">
            <thead>
              <tr>
                <th style="width: 30px"><input type="checkbox" @change="toggleSelectAll" :checked="selectedIds.size === history.records.length && history.records.length > 0" /></th>
                <th>ID</th>
                <th>类型</th>
                <th>模式</th>
                <th>输入预览</th>
                <th>时间</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="record in history.records" :key="record[0]" @click="showDetail(record[0])" style="cursor: pointer">
                <td @click.stop><input type="checkbox" :checked="selectedIds.has(record[0])" @change="toggleSelect(record[0])" /></td>
                <td class="id">#{{ record[0] }}</td>
                <td><Stamp :tone="typeTones[record[1]] || 'idle'">{{ typeLabels[record[1]] || record[1] }}</Stamp></td>
                <td class="mono dim">{{ record[4] || '-' }}</td>
                <td class="mono dim" style="max-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap">{{ record[2] }}</td>
                <td class="mono dim" style="font-size: 11px">{{ formatTime(record[10]) }}</td>
              </tr>
              <tr v-if="!history.records.length">
                <td colspan="6"><div class="tbl-empty">暂无历史记录</div></td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- 分页 -->
        <div v-if="history.totalPages > 1" class="row" style="justify-content: center; margin-top: 12px; gap: 8px">
          <button class="btn sm" :disabled="history.page <= 1" @click="loadHistory(1)">首页</button>
          <button class="btn sm" :disabled="history.page <= 1" @click="loadHistory(history.page - 1)">上一页</button>
          <span class="mono dim" style="font-size: 12px; line-height: 28px">第 {{ history.page }} / {{ history.totalPages }} 页</span>
          <button class="btn sm" :disabled="history.page >= history.totalPages" @click="loadHistory(history.page + 1)">下一页</button>
          <button class="btn sm" :disabled="history.page >= history.totalPages" @click="loadHistory(history.totalPages)">末页</button>
        </div>
      </CaseCard>
    </div>

    <!-- 配置模态框 -->
    <Modal :open="showConfigModal" no="CFG" title="配置设置" @close="showConfigModal = false">
      <div class="form-grid">
        <div class="field full">
          <label>SM4 加密模式</label>
          <select v-model="configDraft.sm4_mode" class="select">
            <option value="ECB">ECB</option>
            <option value="CBC">CBC</option>
          </select>
        </div>
        <div class="field full">
          <label>SM4 密钥 (32位 hex)</label>
          <input v-model="configDraft.sm4_key" class="input mono" placeholder="0123456789ABCDEF0123456789ABCDEF" />
        </div>
        <div v-if="configDraft.sm4_mode === 'CBC'" class="field full">
          <label>SM4 IV (32位 hex，留空则默认全零)</label>
          <input v-model="configDraft.sm4_iv" class="input mono" placeholder="00000000000000000000000000000000" />
        </div>
        <div class="field full">
          <label>SM2 公钥 (hex)</label>
          <textarea v-model="configDraft.sm2_public_key" class="textarea mono" rows="2" placeholder="04ef264711a207663bb2d39cfb4eeb39..." />
        </div>
      </div>
      <template #foot>
        <button class="btn" type="button" @click="showConfigModal = false">取消</button>
        <button class="btn primary" type="button" @click="saveConfig">保存配置</button>
      </template>
    </Modal>

    <!-- 详情模态框 -->
    <Modal :open="showDetailModal" no="DTL" title="操作详情" @close="showDetailModal = false">
      <div v-if="detailRecord" class="detail-content">
        <div class="detail-meta">
          <div class="detail-meta-item">
            <span class="detail-meta-label">ID</span>
            <span class="detail-meta-value">#{{ detailRecord[0] }}</span>
          </div>
          <div class="detail-meta-item">
            <span class="detail-meta-label">类型</span>
            <span class="detail-meta-value">{{ typeLabels[detailRecord[1]] || detailRecord[1] }}</span>
          </div>
          <div class="detail-meta-item">
            <span class="detail-meta-label">模式</span>
            <span class="detail-meta-value mono">{{ detailRecord[4] || '-' }}</span>
          </div>
          <div class="detail-meta-item">
            <span class="detail-meta-label">时间</span>
            <span class="detail-meta-value">{{ formatTime(detailRecord[10]) }}</span>
          </div>
        </div>

        <div v-if="detailRecord[4] || detailRecord[5] || detailRecord[6]" class="detail-keys">
          <div v-if="detailRecord[4]" class="detail-key-item">
            <span class="detail-key-label">SM4 模式:</span>
            <code>{{ detailRecord[4] }}</code>
          </div>
          <div v-if="detailRecord[5]" class="detail-key-item">
            <span class="detail-key-label">SM4 密钥:</span>
            <code>{{ detailRecord[5] }}</code>
          </div>
          <div v-if="detailRecord[6]" class="detail-key-item">
            <span class="detail-key-label">SM2 公钥:</span>
            <code style="word-break: break-all">{{ detailRecord[6] }}</code>
          </div>
        </div>

        <div class="detail-section">
          <h4>📥 输入</h4>
          <pre class="detail-pre">{{ detailRecord[2] }}</pre>
        </div>
        <div class="detail-section">
          <h4>📤 输出</h4>
          <pre class="detail-pre">{{ detailRecord[3] }}</pre>
        </div>
      </div>
      <template #foot>
        <button class="btn" type="button" @click="showDetailModal = false">关闭</button>
      </template>
    </Modal>

    <!-- 导入模态框 -->
    <Modal :open="showImportModal" no="IMP" title="导入历史记录" @close="showImportModal = false">
      <div class="info-box" style="margin-bottom: 12px">粘贴之前导出的 JSON 数据进行导入</div>
      <textarea v-model="importData" class="textarea mono" rows="10" placeholder='粘贴 JSON 数据...' />
      <template #foot>
        <button class="btn" type="button" @click="showImportModal = false">取消</button>
        <button class="btn primary" type="button" @click="doImport">开始导入</button>
      </template>
    </Modal>

    <!-- 统计模态框 -->
    <Modal :open="showStatsModal" no="STS" title="数据统计" @close="showStatsModal = false">
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-card-value">{{ stats.total }}</div>
          <div class="stat-card-label">总记录数</div>
        </div>
        <div class="stat-card" style="--card-color: #4CAF50">
          <div class="stat-card-value">{{ stats.encrypt }}</div>
          <div class="stat-card-label">加密操作</div>
        </div>
        <div class="stat-card" style="--card-color: #FF9800">
          <div class="stat-card-value">{{ stats.decrypt }}</div>
          <div class="stat-card-label">解密操作</div>
        </div>
        <div class="stat-card" style="--card-color: #2196F3">
          <div class="stat-card-value">{{ stats.build_request }}</div>
          <div class="stat-card-label">构造请求</div>
        </div>
      </div>
      <template #foot>
        <button class="btn" type="button" @click="showStatsModal = false">关闭</button>
      </template>
    </Modal>

    <!-- 日志模态框 -->
    <Modal :open="showLogsModal" no="LOG" title="操作日志" @close="showLogsModal = false">
      <div class="tbl-wrap" tabindex="0">
        <table class="tbl">
          <thead>
            <tr>
              <th>时间</th>
              <th>操作</th>
              <th>详情</th>
              <th>IP</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="log in logs.items" :key="log.id">
              <td class="mono dim" style="font-size: 11px">{{ log.created_at }}</td>
              <td class="strong">{{ log.user_action }}</td>
              <td class="dim" style="font-size: 12px">{{ log.details || '-' }}</td>
              <td class="mono dim" style="font-size: 11px">{{ log.ip_address || '-' }}</td>
            </tr>
            <tr v-if="!logs.items.length">
              <td colspan="4"><div class="tbl-empty">暂无日志</div></td>
            </tr>
          </tbody>
        </table>
      </div>
      <template #foot>
        <span class="mono dim" style="font-size: 12px">共 {{ logs.total }} 条</span>
        <button class="btn" type="button" @click="showLogsModal = false">关闭</button>
      </template>
    </Modal>
  </div>
</template>

<style scoped>
.config-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 0;
  border: 1px solid var(--line);
  background: var(--ink-1);
  margin-bottom: 16px;
  padding: 10px 14px;
}
.config-bar-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 14px;
  border-right: 1px solid var(--line);
}
.config-bar-item:last-child { border-right: 0; }
.config-bar-label { font-size: 11px; color: var(--paper-faint); white-space: nowrap; }
.config-bar-value { font-size: 12px; color: var(--kraft); }

.info-box {
  background: var(--ink-2);
  border: 1px solid var(--line);
  padding: 12px 14px;
  margin-bottom: 14px;
  font-size: 12px;
  color: var(--paper-dim);
  line-height: 1.6;
}
.out {
  border: 1px solid var(--line);
  padding: 11px 12px;
  background: var(--ink-1);
}

/* 快速参考 */
.quick-ref { display: grid; gap: 0; margin: -18px; }
.quick-ref-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  border-bottom: 1px solid var(--line);
  cursor: pointer;
  transition: background 0.14s;
}
.quick-ref-item:last-child { border-bottom: 0; }
.quick-ref-item:hover { background: var(--ink-2); }
.quick-ref-icon { font-size: 20px; }
.quick-ref-title { font-size: 13px; color: var(--paper); }
.quick-ref-desc { font-size: 11px; color: var(--paper-faint); margin-top: 2px; }

/* 详情模态框 */
.detail-content { display: grid; gap: 14px; }
.detail-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  padding: 10px 12px;
  background: var(--ink-1);
  border: 1px solid var(--line);
}
.detail-meta-item { display: flex; flex-direction: column; gap: 2px; }
.detail-meta-label { font-size: 10px; color: var(--paper-faint); text-transform: uppercase; letter-spacing: 0.06em; }
.detail-meta-value { font-size: 13px; color: var(--paper); }
.detail-keys {
  padding: 10px 12px;
  background: var(--ink-2);
  border: 1px solid var(--line);
  display: grid;
  gap: 8px;
}
.detail-key-item { display: flex; align-items: center; gap: 8px; }
.detail-key-label { font-size: 11px; color: var(--paper-faint); min-width: 70px; }
.detail-key-item code {
  font-family: var(--mono);
  font-size: 11px;
  background: var(--ink-1);
  padding: 2px 6px;
  border: 1px solid var(--line);
  word-break: break-all;
  flex: 1;
}
.detail-section h4 { font-size: 12px; color: var(--paper-dim); margin-bottom: 6px; }
.detail-pre {
  background: var(--ink-1);
  border: 1px solid var(--line);
  padding: 10px;
  font-family: var(--mono);
  font-size: 12px;
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 200px;
  overflow-y: auto;
}

/* 统计卡片 */
.stats-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
.stat-card {
  padding: 16px;
  border: 1px solid var(--line);
  background: var(--ink-1);
  text-align: center;
}
.stat-card-value { font-size: 28px; font-weight: 700; color: var(--kraft); }
.stat-card-label { font-size: 12px; color: var(--paper-faint); margin-top: 4px; }
</style>
