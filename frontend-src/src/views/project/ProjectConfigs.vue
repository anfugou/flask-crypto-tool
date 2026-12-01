<script setup>
import { ref, reactive, onMounted } from "vue";
import CaseCard from "../../components/CaseCard.vue";
import Modal from "../../components/Modal.vue";
import { toast } from "../../store.js";

const props = defineProps({
  projectId: { type: String, required: true },
});

const configs = ref([]);
const showConfigSchemeModal = ref(false);
const editingConfigId = ref(null);
const configSchemeDraft = reactive({
  name: "",
  purpose: "general",  // encrypt, decrypt, sign, general
  is_default: false,
  algorithms: ["SM4"],
  encodings: [],  // 编码组合
  // SM4
  sm4_key: "", sm4_mode: "ECB", sm4_iv: "",
  // SM2
  sm2_public_key: "", sm2_private_key: "",
  // SM3
  sm3_salt: "",
  // AES
  aes_key: "", aes_mode: "ECB", aes_iv: "",
  // DES
  des_key: "", des_mode: "ECB", des_iv: "",
  // 3DES
  des3_key: "", des3_mode: "ECB", des3_iv: "",
  // RC4
  rc4_key: "",
  // Blowfish
  blowfish_key: "", blowfish_mode: "ECB", blowfish_iv: "",
  // RSA
  rsa_public_key: "", rsa_private_key: "",
  // Hash
  hash_type: "MD5", hash_salt: "",
});

async function loadConfigs() {
  try {
    const res = await fetch(`/api/cd/projects/${props.projectId}/configs`);
    const data = await res.json();
    if (data.success) {
      configs.value = data.configs || [];
    }
  } catch (e) {
    console.warn("加载配置方案失败");
  }
}

function openCreateConfig() {
  editingConfigId.value = null;
  Object.assign(configSchemeDraft, {
    name: "",
    purpose: "general",
    is_default: false,
    algorithms: ["SM4"],
    encodings: [],
    sm4_key: "", sm4_mode: "ECB", sm4_iv: "",
    sm2_public_key: "", sm2_private_key: "",
    sm3_salt: "",
    aes_key: "", aes_mode: "ECB", aes_iv: "",
    des_key: "", des_mode: "ECB", des_iv: "",
    des3_key: "", des3_mode: "ECB", des3_iv: "",
    rc4_key: "",
    blowfish_key: "", blowfish_mode: "ECB", blowfish_iv: "",
    rsa_public_key: "", rsa_private_key: "",
    hash_type: "MD5", hash_salt: "",
  });
  showConfigSchemeModal.value = true;
}

function editConfigScheme(cfg) {
  editingConfigId.value = cfg.id;
  Object.assign(configSchemeDraft, {
    name: cfg.name,
    purpose: cfg.purpose || "general",
    is_default: cfg.is_default,
    algorithms: [...(cfg.algorithms || [])],
    encodings: [...(cfg.encodings || [])],
    sm4_key: cfg.sm4_key || "",
    sm4_mode: cfg.sm4_mode || "ECB",
    sm4_iv: cfg.sm4_iv || "",
    sm2_public_key: cfg.sm2_public_key || "",
    sm2_private_key: cfg.sm2_private_key || "",
    sm3_salt: cfg.sm3_salt || "",
    aes_key: cfg.aes_key || "",
    aes_mode: cfg.aes_mode || "ECB",
    aes_iv: cfg.aes_iv || "",
    // New fields - use defaults if not in cfg
    des_key: cfg.des_key || "",
    des_mode: cfg.des_mode || "ECB",
    des_iv: cfg.des_iv || "",
    des3_key: cfg.des3_key || "",
    des3_mode: cfg.des3_mode || "ECB",
    des3_iv: cfg.des3_iv || "",
    rc4_key: cfg.rc4_key || "",
    blowfish_key: cfg.blowfish_key || "",
    blowfish_mode: cfg.blowfish_mode || "ECB",
    blowfish_iv: cfg.blowfish_iv || "",
    rsa_public_key: cfg.rsa_public_key || "",
    rsa_private_key: cfg.rsa_private_key || "",
    hash_type: cfg.hash_type || "MD5",
    hash_salt: cfg.hash_salt || "",
  });
  showConfigSchemeModal.value = true;
}

async function saveConfigScheme() {
  if (!configSchemeDraft.name.trim()) {
    toast("请输入配置名称", "bad");
    return;
  }
  if (!configSchemeDraft.algorithms.length) {
    toast("请至少选择一个算法", "bad");
    return;
  }

  const data = {
    name: configSchemeDraft.name,
    purpose: configSchemeDraft.purpose,
    is_default: configSchemeDraft.is_default,
    algorithms: configSchemeDraft.algorithms,
    encodings: configSchemeDraft.encodings,
    sm4_key: configSchemeDraft.sm4_key,
    sm4_mode: configSchemeDraft.sm4_mode,
    sm4_iv: configSchemeDraft.sm4_iv,
    sm2_public_key: configSchemeDraft.sm2_public_key,
    sm2_private_key: configSchemeDraft.sm2_private_key,
    sm3_salt: configSchemeDraft.sm3_salt,
    aes_key: configSchemeDraft.aes_key,
    aes_mode: configSchemeDraft.aes_mode,
    aes_iv: configSchemeDraft.aes_iv,
    des_key: configSchemeDraft.des_key,
    des_mode: configSchemeDraft.des_mode,
    des_iv: configSchemeDraft.des_iv,
    des3_key: configSchemeDraft.des3_key,
    des3_mode: configSchemeDraft.des3_mode,
    des3_iv: configSchemeDraft.des3_iv,
    rc4_key: configSchemeDraft.rc4_key,
    blowfish_key: configSchemeDraft.blowfish_key,
    blowfish_mode: configSchemeDraft.blowfish_mode,
    blowfish_iv: configSchemeDraft.blowfish_iv,
    rsa_public_key: configSchemeDraft.rsa_public_key,
    rsa_private_key: configSchemeDraft.rsa_private_key,
    hash_type: configSchemeDraft.hash_type,
    hash_salt: configSchemeDraft.hash_salt,
  };

  try {
    let url, method;
    if (editingConfigId.value) {
      url = `/api/cd/configs/${editingConfigId.value}`;
      method = "PUT";
    } else {
      url = `/api/cd/projects/${props.projectId}/configs`;
      method = "POST";
    }

    const res = await fetch(url, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    const result = await res.json();
    if (result.success) {
      toast(editingConfigId.value ? "配置已更新" : "配置已创建");
      showConfigSchemeModal.value = false;
      await loadConfigs();
    } else {
      toast(result.error || "保存失败", "bad");
    }
  } catch (e) {
    toast("请求失败", "bad");
  }
}

async function deleteConfigScheme(cfgId, cfgName) {
  if (!confirm(`确定删除配置"${cfgName}"吗？`)) return;
  try {
    const res = await fetch(`/api/cd/configs/${cfgId}`, { method: "DELETE" });
    const data = await res.json();
    if (data.success) {
      toast("配置已删除");
      await loadConfigs();
    } else {
      toast(data.error || "删除失败", "bad");
    }
  } catch (e) {
    toast("请求失败", "bad");
  }
}

function purposeLabel(purpose) {
  const labels = {
    'general': '通用',
    'encrypt': '加密',
    'decrypt': '解密',
    'sign': '签名',
    'verify': '验签',
  };
  return labels[purpose] || '通用';
}

function toggleAlgo(algo) {
  const idx = configSchemeDraft.algorithms.indexOf(algo);
  if (idx >= 0) {
    configSchemeDraft.algorithms.splice(idx, 1);
  } else {
    configSchemeDraft.algorithms.push(algo);
  }
}

function toggleEncoding(enc) {
  const idx = configSchemeDraft.encodings.indexOf(enc);
  if (idx >= 0) {
    configSchemeDraft.encodings.splice(idx, 1);
  } else {
    configSchemeDraft.encodings.push(enc);
  }
}

onMounted(() => {
  loadConfigs();
});
</script>

<template>
  <CaseCard no="CFG" title="加密配置方案" :sub="`共 ${configs.length} 个配置`">
    <template #actions>
      <button class="btn primary" @click="openCreateConfig">+ 新建配置</button>
    </template>

    <div v-if="configs.length" class="config-schemes">
      <div v-for="cfg in configs" :key="cfg.id" class="config-scheme-card">
        <div class="config-scheme-header">
          <div class="config-scheme-title">
            <span class="config-scheme-name">{{ cfg.name }}</span>
            <span v-if="cfg.is_default" class="config-scheme-badge">默认</span>
            <span class="config-scheme-badge purpose" :class="cfg.purpose || 'general'">{{ purposeLabel(cfg.purpose) }}</span>
          </div>
          <div class="config-scheme-actions">
            <button class="btn ghost sm" @click="editConfigScheme(cfg)">编辑</button>
            <button class="btn ghost sm" style="color: var(--seal)" @click="deleteConfigScheme(cfg.id, cfg.name)">删除</button>
          </div>
        </div>

        <!-- 算法标签 -->
        <div class="config-scheme-algos">
          <span v-for="algo in cfg.algorithms" :key="algo" class="chip" data-tone="kraft">{{ algo }}</span>
        </div>

        <!-- SM4 配置 -->
        <div v-if="cfg.algorithms.includes('SM4')" class="config-scheme-detail">
          <span class="config-scheme-label">SM4</span>
          <span class="mono dim">{{ cfg.sm4_mode || 'ECB' }}</span>
          <span class="mono dim" style="margin-left: 8px">密钥: {{ cfg.sm4_key || '未配置' }}</span>
        </div>

        <!-- SM2 配置 -->
        <div v-if="cfg.algorithms.includes('SM2')" class="config-scheme-detail">
          <span class="config-scheme-label">SM2</span>
          <span class="mono dim">公钥: {{ cfg.sm2_public_key ? cfg.sm2_public_key.slice(0, 20) + '...' : '未配置' }}</span>
          <span class="mono dim" style="margin-left: 8px">私钥: {{ cfg.sm2_private_key ? '已配置' : '未配置' }}</span>
        </div>

        <!-- SM3 配置 -->
        <div v-if="cfg.algorithms.includes('SM3')" class="config-scheme-detail">
          <span class="config-scheme-label">SM3</span>
          <span class="mono dim">盐值: {{ cfg.sm3_salt || '未配置' }}</span>
        </div>

        <!-- AES 配置 -->
        <div v-if="cfg.algorithms.includes('AES')" class="config-scheme-detail">
          <span class="config-scheme-label">AES</span>
          <span class="mono dim">{{ cfg.aes_mode || 'ECB' }}</span>
          <span class="mono dim" style="margin-left: 8px">密钥: {{ cfg.aes_key || '未配置' }}</span>
        </div>

        <!-- DES 配置 -->
        <div v-if="cfg.algorithms.includes('DES')" class="config-scheme-detail">
          <span class="config-scheme-label">DES</span>
          <span class="mono dim">{{ cfg.des_mode || 'ECB' }}</span>
          <span class="mono dim" style="margin-left: 8px">密钥: {{ cfg.des_key || '未配置' }}</span>
        </div>

        <!-- 3DES 配置 -->
        <div v-if="cfg.algorithms.includes('3DES')" class="config-scheme-detail">
          <span class="config-scheme-label">3DES</span>
          <span class="mono dim">{{ cfg.des3_mode || 'ECB' }}</span>
          <span class="mono dim" style="margin-left: 8px">密钥: {{ cfg.des3_key || '未配置' }}</span>
        </div>

        <!-- RC4 配置 -->
        <div v-if="cfg.algorithms.includes('RC4')" class="config-scheme-detail">
          <span class="config-scheme-label">RC4</span>
          <span class="mono dim">密钥: {{ cfg.rc4_key || '未配置' }}</span>
        </div>

        <!-- Blowfish 配置 -->
        <div v-if="cfg.algorithms.includes('Blowfish')" class="config-scheme-detail">
          <span class="config-scheme-label">Blowfish</span>
          <span class="mono dim">{{ cfg.blowfish_mode || 'ECB' }}</span>
          <span class="mono dim" style="margin-left: 8px">密钥: {{ cfg.blowfish_key || '未配置' }}</span>
        </div>

        <!-- RSA 配置 -->
        <div v-if="cfg.algorithms.includes('RSA')" class="config-scheme-detail">
          <span class="config-scheme-label">RSA</span>
          <span class="mono dim">公钥: {{ cfg.rsa_public_key ? '已配置' : '未配置' }}</span>
          <span class="mono dim" style="margin-left: 8px">私钥: {{ cfg.rsa_private_key ? '已配置' : '未配置' }}</span>
        </div>

        <!-- Hash 配置 -->
        <div v-if="cfg.algorithms.includes('Hash')" class="config-scheme-detail">
          <span class="config-scheme-label">Hash</span>
          <span class="mono dim">{{ cfg.hash_type || 'MD5' }}</span>
          <span class="mono dim" style="margin-left: 8px">盐值: {{ cfg.hash_salt || '未配置' }}</span>
        </div>

        <!-- 编码组合标签 -->
        <template v-if="cfg.encodings && cfg.encodings.length">
          <div v-for="enc in cfg.encodings" :key="enc" class="config-scheme-detail">
            <span class="config-scheme-label">{{ enc }}</span>
            <span class="mono dim">编码</span>
          </div>
        </template>
      </div>
    </div>
    <div v-else class="tbl-empty">暂无配置方案，点击上方按钮创建</div>
  </CaseCard>

  <!-- 配置方案编辑弹窗 -->
  <Modal :open="showConfigSchemeModal" :no="editingConfigId ? 'CFG-E' : 'CFG-N'" :title="editingConfigId ? '编辑配置方案' : '新建配置方案'" @close="showConfigSchemeModal = false">
    <div class="form-grid">
      <div class="field full">
        <label>配置名称 *</label>
        <input v-model="configSchemeDraft.name" class="input" placeholder="如：生产配置、测试配置" />
      </div>
      <div class="field full">
        <label>用途</label>
        <select v-model="configSchemeDraft.purpose" class="select">
          <option value="general">通用</option>
          <option value="encrypt">加密专用</option>
          <option value="decrypt">解密专用</option>
          <option value="sign">签名专用</option>
          <option value="verify">验签专用</option>
        </select>
      </div>
      <div class="field full">
        <label>
          <input type="checkbox" v-model="configSchemeDraft.is_default" /> 设为默认配置
        </label>
      </div>
      <div class="field full">
        <label>选择算法组合</label>
        <div class="algo-checkboxes">
          <label @click.prevent="toggleAlgo('SM2')" :class="{ checked: configSchemeDraft.algorithms.includes('SM2') }">SM2 (国密非对称)</label>
          <label @click.prevent="toggleAlgo('SM3')" :class="{ checked: configSchemeDraft.algorithms.includes('SM3') }">SM3 (国密哈希)</label>
          <label @click.prevent="toggleAlgo('SM4')" :class="{ checked: configSchemeDraft.algorithms.includes('SM4') }">SM4 (国密对称)</label>
          <label @click.prevent="toggleAlgo('AES')" :class="{ checked: configSchemeDraft.algorithms.includes('AES') }">AES (对称加密)</label>
          <label @click.prevent="toggleAlgo('DES')" :class="{ checked: configSchemeDraft.algorithms.includes('DES') }">DES (对称加密)</label>
          <label @click.prevent="toggleAlgo('3DES')" :class="{ checked: configSchemeDraft.algorithms.includes('3DES') }">3DES (三重DES)</label>
          <label @click.prevent="toggleAlgo('RC4')" :class="{ checked: configSchemeDraft.algorithms.includes('RC4') }">RC4 (流加密)</label>
          <label @click.prevent="toggleAlgo('Blowfish')" :class="{ checked: configSchemeDraft.algorithms.includes('Blowfish') }">Blowfish (对称)</label>
          <label @click.prevent="toggleAlgo('RSA')" :class="{ checked: configSchemeDraft.algorithms.includes('RSA') }">RSA (非对称)</label>
          <label @click.prevent="toggleAlgo('Hash')" :class="{ checked: configSchemeDraft.algorithms.includes('Hash') }">Hash (MD5/SHA)</label>
        </div>
      </div>

      <div class="field full">
        <label>选择编码组合</label>
        <div class="algo-checkboxes">
          <label @click.prevent="toggleEncoding('Base64')" :class="{ checked: configSchemeDraft.encodings.includes('Base64') }">Base64</label>
          <label @click.prevent="toggleEncoding('HEX')" :class="{ checked: configSchemeDraft.encodings.includes('HEX') }">HEX (十六进制)</label>
          <label @click.prevent="toggleEncoding('URL')" :class="{ checked: configSchemeDraft.encodings.includes('URL') }">URL</label>
          <label @click.prevent="toggleEncoding('Unicode')" :class="{ checked: configSchemeDraft.encodings.includes('Unicode') }">Unicode</label>
        </div>
      </div>

      <!-- SM4 -->
      <template v-if="configSchemeDraft.algorithms.includes('SM4')">
        <div class="field">
          <label>SM4 模式</label>
          <select v-model="configSchemeDraft.sm4_mode" class="select">
            <option value="ECB">ECB</option>
            <option value="CBC">CBC</option>
            <option value="CTR">CTR</option>
            <option value="OFB">OFB</option>
            <option value="CFB">CFB</option>
          </select>
        </div>
        <div class="field">
          <label>SM4 密钥 (32位 hex)</label>
          <input v-model="configSchemeDraft.sm4_key" class="input mono" placeholder="输入 SM4 密钥" />
        </div>
        <div v-if="configSchemeDraft.sm4_mode === 'CBC' || configSchemeDraft.sm4_mode === 'CTR' || configSchemeDraft.sm4_mode === 'OFB' || configSchemeDraft.sm4_mode === 'CFB'" class="field full">
          <label>SM4 IV</label>
          <input v-model="configSchemeDraft.sm4_iv" class="input mono" placeholder="输入 IV" />
        </div>
      </template>

      <!-- SM2 -->
      <template v-if="configSchemeDraft.algorithms.includes('SM2')">
        <div class="field full">
          <label>SM2 公钥</label>
          <textarea v-model="configSchemeDraft.sm2_public_key" class="textarea mono" rows="2" placeholder="输入 SM2 公钥" />
        </div>
        <div class="field full">
          <label>SM2 私钥 (用于解密)</label>
          <textarea v-model="configSchemeDraft.sm2_private_key" class="textarea mono" rows="2" placeholder="输入 SM2 私钥" />
        </div>
      </template>

      <!-- SM3 -->
      <template v-if="configSchemeDraft.algorithms.includes('SM3')">
        <div class="field full">
          <label>SM3 盐值 (可选)</label>
          <input v-model="configSchemeDraft.sm3_salt" class="input" placeholder="输入 SM3 盐值" />
        </div>
      </template>

      <!-- AES -->
      <template v-if="configSchemeDraft.algorithms.includes('AES')">
        <div class="field">
          <label>AES 模式</label>
          <select v-model="configSchemeDraft.aes_mode" class="select">
            <option value="ECB">ECB</option>
            <option value="CBC">CBC</option>
            <option value="CTR">CTR</option>
            <option value="OFB">OFB</option>
            <option value="CFB">CFB</option>
            <option value="GCM">GCM</option>
          </select>
        </div>
        <div class="field">
          <label>AES 密钥</label>
          <input v-model="configSchemeDraft.aes_key" class="input mono" placeholder="输入 AES 密钥" />
        </div>
        <div v-if="configSchemeDraft.aes_mode !== 'ECB'" class="field full">
          <label>AES IV</label>
          <input v-model="configSchemeDraft.aes_iv" class="input mono" placeholder="输入 IV" />
        </div>
      </template>

      <!-- DES -->
      <template v-if="configSchemeDraft.algorithms.includes('DES')">
        <div class="field">
          <label>DES 模式</label>
          <select v-model="configSchemeDraft.des_mode" class="select">
            <option value="ECB">ECB</option>
            <option value="CBC">CBC</option>
          </select>
        </div>
        <div class="field">
          <label>DES 密钥 (8字节)</label>
          <input v-model="configSchemeDraft.des_key" class="input mono" placeholder="输入 DES 密钥" />
        </div>
        <div v-if="configSchemeDraft.des_mode === 'CBC'" class="field full">
          <label>DES IV</label>
          <input v-model="configSchemeDraft.des_iv" class="input mono" placeholder="输入 IV" />
        </div>
      </template>

      <!-- 3DES -->
      <template v-if="configSchemeDraft.algorithms.includes('3DES')">
        <div class="field">
          <label>3DES 模式</label>
          <select v-model="configSchemeDraft.des3_mode" class="select">
            <option value="ECB">ECB</option>
            <option value="CBC">CBC</option>
          </select>
        </div>
        <div class="field">
          <label>3DES 密钥 (16或24字节)</label>
          <input v-model="configSchemeDraft.des3_key" class="input mono" placeholder="输入 3DES 密钥" />
        </div>
        <div v-if="configSchemeDraft.des3_mode === 'CBC'" class="field full">
          <label>3DES IV</label>
          <input v-model="configSchemeDraft.des3_iv" class="input mono" placeholder="输入 IV" />
        </div>
      </template>

      <!-- RC4 -->
      <template v-if="configSchemeDraft.algorithms.includes('RC4')">
        <div class="field full">
          <label>RC4 密钥</label>
          <input v-model="configSchemeDraft.rc4_key" class="input mono" placeholder="输入 RC4 密钥" />
        </div>
      </template>

      <!-- Blowfish -->
      <template v-if="configSchemeDraft.algorithms.includes('Blowfish')">
        <div class="field">
          <label>Blowfish 模式</label>
          <select v-model="configSchemeDraft.blowfish_mode" class="select">
            <option value="ECB">ECB</option>
            <option value="CBC">CBC</option>
          </select>
        </div>
        <div class="field">
          <label>Blowfish 密钥</label>
          <input v-model="configSchemeDraft.blowfish_key" class="input mono" placeholder="输入密钥" />
        </div>
        <div v-if="configSchemeDraft.blowfish_mode === 'CBC'" class="field full">
          <label>Blowfish IV</label>
          <input v-model="configSchemeDraft.blowfish_iv" class="input mono" placeholder="输入 IV" />
        </div>
      </template>

      <!-- RSA -->
      <template v-if="configSchemeDraft.algorithms.includes('RSA')">
        <div class="field full">
          <label>RSA 公钥 (PEM 格式)</label>
          <textarea v-model="configSchemeDraft.rsa_public_key" class="textarea mono" rows="3" placeholder="-----BEGIN PUBLIC KEY-----&#10;..." />
        </div>
        <div class="field full">
          <label>RSA 私钥 (PEM 格式)</label>
          <textarea v-model="configSchemeDraft.rsa_private_key" class="textarea mono" rows="3" placeholder="-----BEGIN PRIVATE KEY-----&#10;..." />
        </div>
      </template>

      <!-- Hash -->
      <template v-if="configSchemeDraft.algorithms.includes('Hash')">
        <div class="field">
          <label>哈希算法</label>
          <select v-model="configSchemeDraft.hash_type" class="select">
            <option value="MD5">MD5</option>
            <option value="SHA1">SHA1</option>
            <option value="SHA256">SHA256</option>
            <option value="SHA512">SHA512</option>
          </select>
        </div>
        <div class="field">
          <label>盐值 (可选)</label>
          <input v-model="configSchemeDraft.hash_salt" class="input" placeholder="输入盐值" />
        </div>
      </template>
    </div>
    <template #foot>
      <button class="btn" @click="showConfigSchemeModal = false">取消</button>
      <button class="btn primary" @click="saveConfigScheme">保存</button>
    </template>
  </Modal>
</template>

<style scoped>
.config-schemes {
  display: grid;
  gap: 12px;
  margin: -18px;
  padding: 0;
}
.config-scheme-card {
  border: 1px solid var(--line);
  background: var(--ink-1);
  overflow: hidden;
}
.config-scheme-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid var(--line);
  background: var(--ink-2);
}
.config-scheme-title {
  display: flex;
  align-items: center;
  gap: 8px;
}
.config-scheme-name {
  font-weight: 600;
  font-size: 14px;
  color: var(--paper);
}
.config-scheme-badge {
  font-size: 10px;
  padding: 2px 8px;
  background: var(--sage-soft, rgba(100, 180, 100, 0.15));
  color: var(--sage, #6ab04c);
  border-radius: 10px;
}
.config-scheme-badge.purpose {
  margin-left: 4px;
}
.config-scheme-badge.purpose.encrypt {
  background: rgba(59, 130, 246, 0.15);
  color: #3b82f6;
}
.config-scheme-badge.purpose.decrypt {
  background: rgba(16, 185, 129, 0.15);
  color: #10b981;
}
.config-scheme-badge.purpose.sign {
  background: rgba(245, 158, 11, 0.15);
  color: #f59e0b;
}
.config-scheme-badge.purpose.verify {
  background: rgba(139, 92, 246, 0.15);
  color: #8b5cf6;
}
.config-scheme-badge.purpose.general {
  background: rgba(107, 114, 128, 0.15);
  color: #6b7280;
}
.config-scheme-actions {
  display: flex;
  gap: 4px;
}
.config-scheme-algos {
  display: flex;
  gap: 8px;
  padding: 10px 16px;
  border-bottom: 1px solid var(--line);
}
.config-scheme-detail {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 16px;
  border-bottom: 1px solid var(--line);
  font-size: 12px;
}
.config-scheme-detail:last-child {
  border-bottom: none;
}
.config-scheme-label {
  font-weight: 600;
  font-size: 11px;
  color: var(--kraft);
  min-width: 40px;
}

/* 算法选择框 */
.algo-checkboxes {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.algo-checkboxes label {
  padding: 8px 14px;
  border: 1px solid var(--line);
  cursor: pointer;
  font-size: 12px;
  transition: all 0.15s;
  user-select: none;
}
.algo-checkboxes label:hover {
  border-color: var(--kraft);
}
.algo-checkboxes label.checked {
  background: var(--kraft);
  color: var(--on-kraft, white);
  border-color: var(--kraft);
}
</style>
