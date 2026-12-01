<script setup>
import { ref, reactive, computed, onMounted } from "vue";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import CopyBtn from "../components/CopyBtn.vue";
import { toast } from "../store.js";

const mode = ref("encrypt");
const algorithm = ref("sm4");
const input = ref("");
const output = ref("");
const loading = ref(false);
const history = ref([]);
const historyLoading = ref(false);

// 历史记录过滤和搜索
const historyFilter = ref("");
const historySearch = ref("");

const config = reactive({
  sm4: { key: "", mode: "ECB", iv: "" },
  aes: { key: "", mode: "ECB", iv: "" },
  des: { key: "", mode: "ECB", iv: "" },
  "3des": { key: "", mode: "ECB", iv: "" },
  sm2: { publicKey: "", privateKey: "" },
  rsa: { publicKey: "", privateKey: "" }
});

const algorithms = [
  { value: "sm4", label: "SM4", type: "symmetric" },
  { value: "aes", label: "AES", type: "symmetric" },
  { value: "des", label: "DES", type: "symmetric" },
  { value: "3des", label: "3DES", type: "symmetric" },
  { value: "sm2", label: "SM2", type: "asymmetric" },
  { value: "rsa", label: "RSA", type: "asymmetric" },
  { value: "sm3", label: "SM3", type: "hash" }
];

// 过滤后的历史记录
const filteredHistory = computed(() => {
  let result = history.value;
  // 按算法过滤
  if (historyFilter.value) {
    result = result.filter(r => r.algorithm === historyFilter.value);
  }
  // 按关键词搜索
  if (historySearch.value.trim()) {
    const keyword = historySearch.value.trim().toLowerCase();
    result = result.filter(r =>
      (r.input && r.input.toLowerCase().includes(keyword)) ||
      (r.output && r.output.toLowerCase().includes(keyword)) ||
      (r.algorithm && r.algorithm.toLowerCase().includes(keyword))
    );
  }
  return result;
});

const currentAlgo = computed(() => algorithms.find(a => a.value === algorithm.value));
const currentConfig = computed(() => config[algorithm.value]);

async function execute() {
  if (!input.value.trim()) {
    toast("请输入数据", "bad");
    return;
  }

  const cfg = currentConfig.value;

  // SM3 是哈希算法，不需要密钥
  if (algorithm.value !== "sm3") {
    if (!cfg.key && currentAlgo.value.type === "symmetric") {
      toast("请输入密钥", "bad");
      return;
    }
  }

  loading.value = true;
  output.value = "";

  try {
    let url = "";
    let body = {};

    if (algorithm.value === "sm4") {
      url = mode.value === "encrypt" ? "/api/encrypt" : "/api/decrypt";
      body = {
        [mode.value === "encrypt" ? "plaintext" : "cipher"]: input.value,
        sm4_mode: cfg.mode,
        sm4_key: cfg.key
      };
      if (cfg.mode === "CBC" && cfg.iv) {
        body.iv = cfg.iv;
      }
    } else if (algorithm.value === "aes") {
      url = mode.value === "encrypt" ? "/api/aes-encrypt" : "/api/aes-decrypt";
      body = {
        [mode.value === "encrypt" ? "plaintext" : "cipher"]: input.value,
        aes_mode: cfg.mode,
        aes_key: cfg.key
      };
      if (cfg.mode === "CBC" && cfg.iv) {
        body.iv = cfg.iv;
      }
    } else if (algorithm.value === "des") {
      url = mode.value === "encrypt" ? "/api/des-encrypt" : "/api/des-decrypt";
      body = {
        [mode.value === "encrypt" ? "plaintext" : "cipher"]: input.value,
        des_mode: cfg.mode,
        des_key: cfg.key
      };
      if (cfg.mode === "CBC" && cfg.iv) {
        body.iv = cfg.iv;
      }
    } else if (algorithm.value === "3des") {
      url = mode.value === "encrypt" ? "/api/3des-encrypt" : "/api/3des-decrypt";
      body = {
        [mode.value === "encrypt" ? "plaintext" : "cipher"]: input.value,
        des3_mode: cfg.mode,
        des3_key: cfg.key
      };
      if (cfg.mode === "CBC" && cfg.iv) {
        body.iv = cfg.iv;
      }
    } else if (algorithm.value === "sm2") {
      url = mode.value === "encrypt" ? "/api/sm2-encrypt" : "/api/sm2-decrypt";
      body = {
        [mode.value === "encrypt" ? "plaintext" : "ciphertext"]: input.value,
        public_key: cfg.publicKey || "",
        private_key: cfg.privateKey || ""
      };
    } else if (algorithm.value === "rsa") {
      url = mode.value === "encrypt" ? "/api/rsa-encrypt" : "/api/rsa-decrypt";
      body = {
        [mode.value === "encrypt" ? "plaintext" : "ciphertext"]: input.value,
        public_key: cfg.publicKey || "",
        private_key: cfg.privateKey || ""
      };
    } else if (algorithm.value === "sm3") {
      url = "/api/sm3-hash";
      body = {
        text: input.value
      };
    } else {
      toast("该算法暂不支持快速排查", "bad");
      return;
    }

    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body)
    });

    const data = await res.json();
    if (data.success) {
      let result = "";
      if (algorithm.value === "sm3") {
        result = data.hash || "";
      } else {
        result = mode.value === "encrypt" ? data.ciphertext : data.plaintext;
      }
      output.value = result;
      toast(`${algorithm.value === "sm3" ? "哈希计算" : (mode.value === "encrypt" ? "加密" : "解密")}成功`);

      // 保存历史记录
      await saveHistory(result);
    } else {
      toast(data.error || "操作失败", "bad");
    }
  } catch (e) {
    console.error("执行失败", e);
    toast("请求失败", "bad");
  } finally {
    loading.value = false;
  }
}

async function saveHistory(result) {
  const cfg = currentConfig.value;
  try {
    await fetch("/api/cd/quick-crypto/history", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        operation_type: mode.value,
        input: input.value,
        output: result,
        algorithm: algorithm.value,
        mode: cfg.mode || "",
        key: cfg.key || "",
        iv: cfg.iv || ""
      })
    });
    // 重新加载历史记录
    loadHistory();
  } catch (e) {
    console.error("保存历史记录失败", e);
  }
}

async function loadHistory() {
  historyLoading.value = true;
  try {
    const res = await fetch("/api/cd/quick-crypto/history?per_page=50");
    const data = await res.json();
    if (data.success) {
      history.value = data.history;
    }
  } catch (e) {
    console.error("加载历史记录失败", e);
  } finally {
    historyLoading.value = false;
  }
}

async function deleteHistoryRecord(id, event) {
  // 阻止事件冒泡，避免触发历史记录点击
  event.stopPropagation();
  if (!confirm("确认删除此历史记录？")) return;

  try {
    const res = await fetch(`/api/cd/quick-crypto/history/${id}`, {
      method: "DELETE"
    });
    const data = await res.json();
    if (data.success) {
      toast("记录已删除");
      loadHistory();
    } else {
      toast(data.error || "删除失败", "bad");
    }
  } catch (e) {
    console.error("删除历史记录失败", e);
    toast("删除失败", "bad");
  }
}

async function clearAllHistory() {
  if (!confirm("确认清空所有历史记录？此操作不可恢复！")) return;

  try {
    const res = await fetch("/api/cd/quick-crypto/history/clear", {
      method: "DELETE"
    });
    const data = await res.json();
    if (data.success) {
      toast(`已清空 ${data.deleted || ""} 条记录`);
      loadHistory();
    } else {
      toast(data.error || "清空失败", "bad");
    }
  } catch (e) {
    console.error("清空历史记录失败", e);
    toast("清空失败", "bad");
  }
}

function formatTime(isoString) {
  if (!isoString) return "";
  const date = new Date(isoString);
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  const hours = String(date.getHours()).padStart(2, '0');
  const minutes = String(date.getMinutes()).padStart(2, '0');
  return `${month}-${day} ${hours}:${minutes}`;
}

const lastLoadedId = ref(null);
const dataLoaded = ref(false);

function useHistoryRecord(record) {
  // 先触发动画
  dataLoaded.value = false;

  // 将历史记录填充到当前表单
  algorithm.value = record.algorithm || "sm4";
  mode.value = record.op_type || "encrypt";

  // 延迟填充数据，让动画更明显
  setTimeout(() => {
    input.value = record.input || "";
    output.value = record.output || "";

    // 恢复密钥和IV（对于对称加密算法）
    const algoKey = record.algorithm;
    if (algoKey && config[algoKey]) {
      if (record.key) {
        config[algoKey].key = record.key;
      }
      if (record.iv) {
        config[algoKey].iv = record.iv;
      }
      // 恢复模式
      if (record.mode) {
        config[algoKey].mode = record.mode;
      }
    }

    // 触发数据加载动画
    dataLoaded.value = true;
    setTimeout(() => {
      dataLoaded.value = false;
    }, 1200);
  }, 50);

  // 设置历史记录高亮
  lastLoadedId.value = record.id;
  setTimeout(() => {
    lastLoadedId.value = null;
  }, 800);

  // 滚动到表单顶部
  const formEl = document.querySelector('.grid-2 > div:first-child');
  if (formEl) {
    formEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  toast("✅ 已加载到上方表单");
}

function clearForm() {
  input.value = "";
  output.value = "";
}

function swapMode() {
  mode.value = mode.value === "encrypt" ? "decrypt" : "encrypt";
  // 交换输入输出
  if (output.value) {
    input.value = output.value;
    output.value = "";
  }
}

// 页面加载时获取历史记录
onMounted(() => {
  loadHistory();
});
</script>

<template>
  <div>
    <PageHead
      no="QUICK"
      title="加解密快速排查"
      lede="全局加解密工具，无需选择项目，快速验证加密算法和密钥。"
    />

    <div class="grid-2" style="align-items: start; gap: 16px;">
      <!-- 左侧：操作区 -->
      <CaseCard no="QC-1" title="快速排查" :sub="currentAlgo?.label || 'SM4'">
        <template #actions>
          <div v-if="currentAlgo?.type !== 'hash'" class="seg">
            <button :class="{ on: mode === 'encrypt' }" @click="mode = 'encrypt'">🔒 加密</button>
            <button :class="{ on: mode === 'decrypt' }" @click="mode = 'decrypt'">🔓 解密</button>
          </div>
          <div v-else class="seg">
            <button class="on">🔏 哈希</button>
          </div>
        </template>

        <!-- 算法选择 -->
        <div class="field" style="margin-bottom: 14px;">
          <label>选择算法</label>
          <select v-model="algorithm" class="select">
            <option v-for="algo in algorithms" :key="algo.value" :value="algo.value">
              {{ algo.label }} ({{ algo.type === 'symmetric' ? '对称' : (algo.type === 'asymmetric' ? '非对称' : '哈希') }})
            </option>
          </select>
        </div>

        <!-- 密钥配置 -->
        <div v-if="currentAlgo?.type === 'symmetric'" class="config-section">
          <div class="field">
            <label>密钥 (Hex)</label>
            <input v-model="currentConfig.key" class="input mono input-animate" :class="{ 'data-loaded': dataLoaded }" placeholder="输入密钥..." />
          </div>
          <div class="field" v-if="currentConfig.mode === 'CBC'">
            <label>IV (Hex)</label>
            <input v-model="currentConfig.iv" class="input mono input-animate" :class="{ 'data-loaded': dataLoaded }" placeholder="输入IV..." />
          </div>
          <div class="field">
            <label>模式</label>
            <select v-model="currentConfig.mode" class="select">
              <option value="ECB">ECB</option>
              <option value="CBC">CBC</option>
              <option value="CTR">CTR</option>
              <option value="OFB">OFB</option>
              <option value="CFB">CFB</option>
            </select>
          </div>
        </div>

        <div v-else-if="currentAlgo?.type === 'asymmetric'" class="config-section">
          <div class="field full">
            <label>公钥</label>
            <textarea v-model="currentConfig.publicKey" class="textarea mono" rows="3" placeholder="输入公钥..." />
          </div>
          <div class="field full">
            <label>私钥</label>
            <textarea v-model="currentConfig.privateKey" class="textarea mono" rows="3" placeholder="输入私钥..." />
          </div>
        </div>

        <div v-else class="config-section">
          <div class="info-box" style="grid-column: 1 / -1;">
            <p style="font-size: 12px; color: var(--paper-dim);">
              <strong>SM3</strong> 是国密哈希算法，无需密钥，直接输入数据即可计算哈希值（摘要）。输出为 256 位（32 字节）的哈希值，以 Hex 格式显示。
            </p>
          </div>
        </div>

        <!-- 输入区 -->
        <div class="field full" style="margin-top: 14px;">
          <label>{{ currentAlgo?.type === 'hash' ? '输入数据' : (mode === 'encrypt' ? '明文' : '密文 (Hex)') }}</label>
          <textarea v-model="input" class="textarea mono input-animate" :class="{ 'data-loaded': dataLoaded }" rows="6" :placeholder="currentAlgo?.type === 'hash' ? '输入数据...' : (mode === 'encrypt' ? '输入明文...' : '输入密文 (Hex)...')" />
        </div>

        <!-- 操作按钮 -->
        <div class="row" style="margin-top: 12px; gap: 8px;">
          <button class="btn primary" @click="execute" :disabled="loading">
            {{ loading ? '处理中...' : '执行' }}
          </button>
          <button class="btn" @click="clearForm">清空</button>
          <button v-if="currentAlgo?.type !== 'hash'" class="btn ghost" @click="swapMode">🔄 切换模式</button>
        </div>

        <!-- 输出区 -->
        <div v-if="output" class="out" style="margin-top: 14px;">
          <div class="row" style="justify-content: space-between; margin-bottom: 8px;">
            <span class="caps">结果</span>
            <CopyBtn :value="output" />
          </div>
          <pre class="code">{{ output }}</pre>
        </div>

        <!-- 历史记录 -->
        <div class="history-section" style="margin-top: 20px;">
          <div class="row" style="justify-content: space-between; align-items: center; margin-bottom: 10px;">
            <span class="caps">历史记录</span>
            <div class="row" style="gap: 6px;">
              <button class="btn ghost" @click="loadHistory" :disabled="historyLoading" style="font-size: 11px; padding: 4px 10px;">
                {{ historyLoading ? '加载中...' : '刷新' }}
              </button>
              <button class="btn ghost" @click="clearAllHistory" :disabled="history.length === 0" style="font-size: 11px; padding: 4px 10px; color: #c44;">
                清空全部
              </button>
            </div>
          </div>

          <!-- 过滤和搜索 -->
          <div class="history-filter" style="display: flex; gap: 8px; margin-bottom: 10px;">
            <select v-model="historyFilter" class="select" style="flex: 0 0 120px; font-size: 11px; padding: 5px 8px;">
              <option value="">全部算法</option>
              <option v-for="algo in algorithms" :key="algo.value" :value="algo.value">
                {{ algo.label }}
              </option>
            </select>
            <input v-model="historySearch" class="input" placeholder="搜索输入/输出..." style="flex: 1; font-size: 11px; padding: 5px 10px;" />
          </div>

          <div v-if="filteredHistory.length === 0" class="history-empty">
            <p>{{ history.length === 0 ? '暂无历史记录' : '无匹配记录' }}</p>
          </div>
          <div v-else class="history-list">
            <div v-for="record in filteredHistory" :key="record.id" class="history-item" :class="{ loaded: lastLoadedId === record.id }" @click="useHistoryRecord(record)">
              <div class="history-item-header">
                <span class="history-algo">{{ record.algorithm?.toUpperCase() }}</span>
                <span class="history-op" :class="record.op_type">{{ record.op_type === 'encrypt' ? '加密' : '解密' }}</span>
                <span class="history-time">{{ formatTime(record.created_at) }}</span>
                <button class="history-delete-btn" @click="deleteHistoryRecord(record.id, $event)" title="删除此记录">🗑️</button>
              </div>
              <div class="history-item-content">
                <div class="history-input">
                  <span class="history-label">输入:</span>
                  <span class="history-value">{{ record.input?.substring(0, 40) }}{{ record.input?.length > 40 ? '...' : '' }}</span>
                </div>
                <div class="history-output">
                  <span class="history-label">输出:</span>
                  <span class="history-value">{{ record.output?.substring(0, 40) }}{{ record.output?.length > 40 ? '...' : '' }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </CaseCard>

      <!-- 右侧：说明 -->
      <div>
        <CaseCard no="QC-2" title="使用说明" sub="快速排查工具">
          <div class="info-box">
            <p><strong>🎯 用途</strong></p>
            <p style="margin-top: 4px; color: var(--paper-dim);">
              用于快速验证加密算法和密钥，无需创建项目或配置方案。适合临时排查、测试密钥是否正确。
            </p>

            <p style="margin-top: 14px;"><strong>🔐 支持的算法</strong></p>
            <ul style="margin-top: 4px; color: var(--paper-dim); padding-left: 20px;">
              <li>SM4 - 国密对称加密</li>
              <li>AES - 高级加密标准</li>
              <li>DES - 数据加密标准</li>
              <li>3DES - 三重DES</li>
              <li>SM2 - 国密非对称加密</li>
              <li>RSA - RSA非对称加密</li>
              <li>SM3 - 国密哈希算法（摘要）</li>
            </ul>

            <p style="margin-top: 14px;"><strong>⚠️ 注意事项</strong></p>
            <ul style="margin-top: 4px; color: var(--paper-dim); padding-left: 20px;">
              <li>密钥和IV使用Hex格式</li>
              <li>SM4/AES密钥长度：128位（32个Hex字符）</li>
              <li>DES密钥长度：64位（16个Hex字符）</li>
              <li>3DES密钥长度：192位（48个Hex字符）</li>
              <li>ECB模式不需要IV</li>
              <li>CBC/CTR/OFB/CFB模式需要IV</li>
            </ul>

            <p style="margin-top: 14px;"><strong>💡 提示</strong></p>
            <p style="margin-top: 4px; color: var(--paper-dim);">
              点击「🔄 切换模式」可以快速将加密结果作为解密输入，方便验证。
            </p>
          </div>
        </CaseCard>

        <CaseCard no="QC-3" title="当前配置" sub="算法参数" style="margin-top: 16px;">
          <div class="config-display">
            <div class="config-item">
              <span class="config-label">算法</span>
              <span class="config-value">{{ currentAlgo?.label }}</span>
            </div>
            <div class="config-item">
              <span class="config-label">类型</span>
              <span class="config-value">
                {{ currentAlgo?.type === 'symmetric' ? '对称加密' : (currentAlgo?.type === 'asymmetric' ? '非对称加密' : '哈希算法') }}
              </span>
            </div>
            <div v-if="currentAlgo?.type === 'symmetric'" class="config-item">
              <span class="config-label">模式</span>
              <span class="config-value mono">{{ currentConfig?.mode }}</span>
            </div>
            <div v-if="currentAlgo?.type === 'symmetric' && currentConfig?.key" class="config-item">
              <span class="config-label">密钥</span>
              <span class="config-value mono">{{ currentConfig.key.substring(0, 16) }}{{ currentConfig.key.length > 16 ? '...' : '' }}</span>
            </div>
            <div v-if="currentAlgo?.type === 'symmetric' && currentConfig?.mode === 'CBC' && currentConfig?.iv" class="config-item">
              <span class="config-label">IV</span>
              <span class="config-value mono">{{ currentConfig.iv.substring(0, 16) }}{{ currentConfig.iv.length > 16 ? '...' : '' }}</span>
            </div>
            <div v-if="currentAlgo?.type === 'hash'" class="config-item">
              <span class="config-label">输出长度</span>
              <span class="config-value">256 位 (32 字节)</span>
            </div>
          </div>
        </CaseCard>
      </div>
    </div>
  </div>
</template>

<style scoped>
.config-section {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  padding: 14px;
  background: var(--ink-1);
  border: 1px solid var(--line);
  margin-bottom: 14px;
}

.config-section .field.full {
  grid-column: 1 / -1;
}

.config-display {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.config-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px dashed var(--line);
}

.config-item:last-child {
  border-bottom: none;
}

.config-label {
  font-size: 12px;
  color: var(--paper-faint);
}

.config-value {
  font-size: 13px;
  color: var(--paper);
}

.config-value.mono {
  font-family: var(--mono);
  color: var(--kraft);
}

.info-box {
  background: var(--ink-1);
  border: 1px solid var(--line);
  padding: 14px;
  font-size: 13px;
  line-height: 1.6;
  color: var(--paper);
}

.info-box ul {
  margin: 4px 0;
}

.info-box li {
  margin: 2px 0;
}

.out {
  border: 1px solid var(--line);
  padding: 12px;
  background: var(--ink-1);
}

.code {
  background: var(--ink-0);
  border: 1px solid var(--line);
  padding: 12px 13px;
  font-family: var(--font-mono);
  font-size: 11.5px;
  line-height: 1.7;
  color: var(--paper-dim);
  overflow: auto;
  max-height: 420px;
  white-space: pre;
  tab-size: 2;
}

.seg {
  display: inline-flex;
  gap: 0;
  border: 1px solid var(--line);
  background: var(--ink-1);
}

.seg button {
  padding: 6px 14px;
  font-size: 12px;
  background: transparent;
  border: none;
  cursor: pointer;
  transition: all 0.14s ease;
  color: var(--paper-dim);
}

.seg button:not(:last-child) {
  border-right: 1px solid var(--line);
}

.seg button.on {
  background: var(--kraft);
  color: var(--paper);
}

.seg button:hover:not(.on) {
  background: var(--ink-2);
}

/* 历史记录样式 */
.history-section {
  border-top: 1px solid var(--line);
  padding-top: 16px;
}

.history-empty {
  text-align: center;
  padding: 24px;
  color: var(--paper-faint);
  font-size: 12px;
  background: var(--ink-1);
  border: 1px solid var(--line);
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 400px;
  overflow-y: auto;
}

.history-item {
  padding: 10px 12px;
  background: var(--ink-1);
  border: 1px solid var(--line);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.14s ease;
  position: relative;
}

.history-item:hover {
  background: var(--ink-2);
  border-color: var(--kraft);
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(201, 144, 62, 0.15);
}

.history-item:active {
  transform: scale(0.98);
  background: var(--ink-3);
}

.history-item.loaded {
  border-color: var(--sage);
  background: rgba(106, 168, 79, 0.08);
  animation: item-flash 0.6s ease;
}

@keyframes item-flash {
  0% { box-shadow: 0 0 0 0 rgba(106, 168, 79, 0.4); }
  50% { box-shadow: 0 0 0 4px rgba(106, 168, 79, 0.2); }
  100% { box-shadow: 0 0 0 0 rgba(106, 168, 79, 0); }
}

.history-item::after {
  content: '点击加载';
  position: absolute;
  right: 10px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 10px;
  color: var(--paper-faint);
  opacity: 0;
  transition: opacity 0.15s ease;
}

.history-item:hover::after {
  opacity: 1;
}

.history-item-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.history-algo {
  font-size: 10px;
  font-weight: 600;
  padding: 2px 6px;
  background: var(--kraft);
  color: var(--paper);
  border-radius: 3px;
  letter-spacing: 0.05em;
}

.history-op {
  font-size: 10px;
  padding: 2px 6px;
  border-radius: 3px;
  font-weight: 500;
}

.history-op.encrypt {
  background: var(--sage);
  color: var(--paper);
}

.history-op.decrypt {
  background: var(--slate);
  color: var(--paper);
}

.history-time {
  font-size: 10px;
  color: var(--paper-faint);
  margin-left: auto;
}

.history-delete-btn {
  background: transparent;
  border: none;
  cursor: pointer;
  font-size: 12px;
  padding: 2px 4px;
  opacity: 0.5;
  transition: opacity 0.14s ease;
  margin-left: 4px;
}

.history-delete-btn:hover {
  opacity: 1;
}

.history-item-content {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 11px;
}

.history-input,
.history-output {
  display: flex;
  gap: 6px;
  align-items: baseline;
}

.history-label {
  color: var(--paper-faint);
  font-size: 10px;
  min-width: 32px;
  flex-shrink: 0;
}

.history-value {
  color: var(--paper-dim);
  font-family: var(--mono);
  font-size: 10.5px;
  word-break: break-all;
  line-height: 1.5;
}

/* 数据加载动画 */
.input-animate {
  transition: all 0.3s ease;
}

.input-animate.data-loaded {
  animation: data-fill-flash 1.2s ease;
}

@keyframes data-fill-flash {
  0% {
    border-color: var(--line);
    box-shadow: none;
  }
  20% {
    border-color: var(--kraft);
    box-shadow: 0 0 0 3px rgba(201, 144, 62, 0.2);
    background: rgba(201, 144, 62, 0.05);
  }
  100% {
    border-color: var(--line);
    box-shadow: none;
    background: transparent;
  }
}
</style>
