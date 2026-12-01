<script setup>
import { computed, reactive, ref, watch, onMounted } from "vue";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import Stamp from "../components/Stamp.vue";
import CopyBtn from "../components/CopyBtn.vue";
import Modal from "../components/Modal.vue";
import { rules as seedRules, projects as seedProjects, fingerprints, users as seedUsers } from "../lib/mock.js";
import { rulesApi, projectsApi } from "../lib/api.js";
import { CIPHER_ALGOS, CIPHER_MODES, PADDINGS, DIGESTS, encrypt, decrypt, digest, demoKey, demoIv, fingerprint } from "../lib/crypto.js";
import { full, num } from "../lib/format.js";
import { toast } from "../store.js";

const list = reactive(seedRules.map((r) => ({ ...r })));
const projects = reactive([...seedProjects]);
const users = reactive([...seedUsers]);
const selectedId = ref("R-01");
const tab = ref("params");
const selected = computed(() => list.find((r) => r.id === selectedId.value));

const form = reactive({});

onMounted(async () => {
  try {
    const [rulesRes, projRes] = await Promise.all([
      rulesApi.list().catch(() => null),
      projectsApi.list().catch(() => null),
    ]);
    if (rulesRes?.rules?.length) {
      list.splice(0, list.length, ...rulesRes.rules);
    }
    if (projRes?.projects?.length) {
      projects.splice(0, projects.length, ...projRes.projects);
    }
  } catch (e) {
    console.warn("使用演示数据", e);
  }
});

/* ---------- 算法自测 ---------- */
const plain = ref("card_no=6222 0000 1234 5678&uid=U-0512&ts=1795000000");
const key = ref(demoKey(32));
const iv = ref(demoIv(16));
const output = ref("Base64");
const result = ref(null);
const digestKind = ref("SHA256");

watch(
  selected,
  (r) => {
    if (!r) return;
    Object.assign(form, {
      algo: r.algo,
      mode: r.mode === "—" ? "CBC" : r.mode,
      padding: r.padding === "—" ? "Pkcs7" : r.padding,
      keyBits: r.keyBits,
      field: r.field,
      ivMode: r.ivMode,
    });
    key.value = demoKey(Math.max(8, Math.ceil((r.keyBits || 128) / 8)));
    iv.value = demoIv(16);
    result.value = null;
  },
  { immediate: true }
);

function runEncrypt() {
  const r = encrypt({
    algo: form.algo,
    mode: form.mode,
    padding: form.padding,
    key: key.value,
    iv: iv.value,
    plaintext: plain.value,
    output: output.value,
  });
  result.value = { ...r, kind: "encrypt" };
  toast(r.ok ? `加密完成 · ${r.bytes} 字节 · ${r.ms}ms` : r.error, r.ok ? "ok" : "bad");
}
function runDecrypt() {
  const r = decrypt({
    algo: form.algo,
    mode: form.mode,
    padding: form.padding,
    key: key.value,
    iv: iv.value,
    cipher: result.value?.cipher || "",
    input: output.value,
  });
  if (!result.value?.cipher) {
    toast("请先执行一次加密，得到密文后再解密", "warn");
    return;
  }
  result.value = { ...result.value, dec: r };
  toast(r.ok ? `解密还原成功 · ${r.ms}ms` : r.error, r.ok ? "ok" : "bad");
}
function runDigest() {
  const r = digest({ kind: digestKind.value, text: plain.value, hmacKey: key.value });
  result.value = { ok: r.ok, cipher: r.hex, kind: "digest", algo: digestKind.value, bytes: (r.hex.length / 2) | 0, ms: 0 };
  toast(`${digestKind.value} 摘要已生成`);
}
function rotateKey() {
  key.value = demoKey(form.algo === "AES" ? 32 : 24);
  iv.value = demoIv(16);
  toast("已生成本地演示密钥（不会下发到任何服务）");
}

/* ---------- 新增规则 ---------- */
const modal = ref(false);
const draft = reactive({ name: "", algo: "AES", mode: "CBC", project: "PRJ-01", field: "", keyBits: 256 });

async function createRule() {
  if (!draft.name.trim()) {
    toast("请填写规则名称", "bad");
    return;
  }
  try {
    const res = await rulesApi.create({
      name: draft.name,
      algo: draft.algo,
      mode: draft.mode,
      padding: "Pkcs7",
      keyBits: Number(draft.keyBits),
      field: draft.field || "payload",
      project: draft.project,
    });
    list.push(res.rule);
    selectedId.value = res.rule.id;
    toast(`规则 ${res.rule.id} 已建立并排入下发队列`);
  } catch (e) {
    const id = `R-${String(list.length + 1).padStart(2, "0")}`;
    list.push({
      id,
      name: draft.name,
      algo: draft.algo,
      mode: draft.mode,
      padding: "Pkcs7",
      keyRef: `kms://new/${draft.field || "field"}/v1`,
      keyBits: Number(draft.keyBits),
      ivMode: "随机 IV · 前置拼接",
      field: draft.field || "payload",
      project: draft.project,
      status: "启用",
      updated: new Date(),
      operator: users[0]?.name || "系统",
      hits: 0,
      failRate: 0,
      note: "新建规则，尚未产生调用",
    });
    selectedId.value = id;
    toast(`规则 ${id} 已建立（本地）`);
  }
  modal.value = false;
  draft.name = "";
  draft.field = "";
}

async function toggleStatus() {
  if (!selected.value) return;
  const newStatus = selected.value.status === "启用" ? "已停用" : "启用";
  try {
    await rulesApi.update(selected.value.id, { status: newStatus });
  } catch (e) { /* fallback */ }
  selected.value.status = newStatus;
  toast(`规则 ${selected.value.id} 已${newStatus}`);
}
</script>

<template>
  <div>
    <PageHead
      no="04"
      title="加解密配置"
      lede="规则是配置项，不是代码常量。定义算法、模式、密钥引用与字段映射，保存即在浏览器侧跑一次真加解密自测。"
    >
      <template #actions>
        <button class="btn" type="button" @click="tab = 'test'">算法自测</button>
        <button class="btn primary" type="button" @click="modal = true">+ 新建规则</button>
      </template>
    </PageHead>

    <div class="grid-2" style="align-items: start">
      <!-- 规则架 -->
      <CaseCard no="04-A" title="规则在册" :sub="`${list.length} 条`">
        <template #actions>
          <span class="mono" style="font-size: 10px; color: var(--paper-faint)">按更新时间排序</span>
        </template>
        <div class="rule-list" style="margin: -18px">
          <button
            v-for="r in list"
            :key="r.id"
            type="button"
            class="rule"
            :class="{ on: r.id === selectedId }"
            @click="selectedId = r.id"
          >
            <span class="rule-l1">
              <span class="mono rule-no">{{ r.id }}</span>
              <span class="rule-name">{{ r.name }}</span>
              <Stamp :tone="r.status === '启用' ? 'ok' : r.status === '降级' ? 'bad' : 'idle'">{{ r.status }}</Stamp>
            </span>
            <span class="rule-l2">
              <span class="mono">{{ r.algo }}{{ r.keyBits ? "-" + r.keyBits : "" }}{{ r.mode !== "—" ? " · " + r.mode : "" }}</span>
              <span class="mono dim">{{ projects.find((p) => p.id === r.project)?.code }}</span>
              <span class="mono dim">{{ r.field }}</span>
              <span class="mono right dim">{{ num(r.hits) }} 次</span>
            </span>
          </button>
        </div>
      </CaseCard>

      <!-- 规则详情 / 自测 -->
      <div v-if="selected" class="stack">
        <CaseCard no="04-B" :title="selected.name" :sub="selected.id">
          <template #actions>
            <Stamp :tone="selected.status === '启用' ? 'ok' : selected.status === '降级' ? 'bad' : 'idle'">{{ selected.status }}</Stamp>
            <button class="btn ghost sm" type="button" @click="toggleStatus">{{ selected.status === "启用" ? "停用" : "启用" }}</button>
          </template>

          <div class="seg" style="margin-bottom: 16px">
            <button :class="{ on: tab === 'params' }" @click="tab = 'params'">规则参数</button>
            <button :class="{ on: tab === 'test' }" @click="tab = 'test'">算法自测</button>
            <button :class="{ on: tab === 'meta' }" @click="tab = 'meta'">下发记录</button>
          </div>

          <div v-if="tab === 'params'" class="form-grid">
            <div class="field">
              <label>算法</label>
              <select v-model="form.algo" class="select">
                <option v-for="a in CIPHER_ALGOS" :key="a.id" :value="a.id">{{ a.label }}{{ a.legacy ? "（遗留）" : "" }}</option>
                <option v-for="d in DIGESTS" :key="d" :value="d">{{ d }}</option>
              </select>
            </div>
            <div class="field">
              <label>模式</label>
              <select v-model="form.mode" class="select">
                <option v-for="m in CIPHER_MODES" :key="m" :value="m">{{ m }}</option>
              </select>
              <span class="hint">ECB 不参与 IV 派生，仅遗留兼容时使用。</span>
            </div>
            <div class="field">
              <label>填充</label>
              <select v-model="form.padding" class="select">
                <option v-for="p in PADDINGS" :key="p" :value="p">{{ p }}</option>
              </select>
            </div>
            <div class="field">
              <label>密钥长度</label>
              <select v-model.number="form.keyBits" class="select">
                <option :value="128">128 bit</option>
                <option :value="192">192 bit</option>
                <option :value="256">256 bit</option>
              </select>
            </div>
            <div class="field">
              <label>字段映射</label>
              <input v-model="form.field" class="input mono" />
            </div>
            <div class="field">
              <label>所属项目</label>
              <select v-model="selected.project" class="select">
                <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.code }} · {{ p.name }}</option>
              </select>
            </div>
            <div class="field full">
              <label>密钥引用（KMS）</label>
              <div class="row">
                <input :value="selected.keyRef" class="input mono" readonly />
                <span class="chip">指纹 {{ fingerprint(selected.keyRef) }}</span>
              </div>
              <span class="hint">界面永不显示明文密钥。下方自测使用浏览器侧临时密钥，不落库、不上传。</span>
            </div>
            <div class="field full">
              <label>备注</label>
              <textarea v-model="selected.note" class="textarea" rows="2" />
            </div>
            <div class="full row" style="justify-content: flex-end; gap: 8px">
              <button class="btn" type="button" @click="toast('已放弃本次修改')">放弃</button>
              <button class="btn primary" type="button" @click="toast(`规则 ${selected.id} 已保存并下发（合成演示）`)">保存并下发</button>
            </div>
          </div>

          <div v-else-if="tab === 'test'" class="test">
            <div class="field">
              <label>待处理明文</label>
              <textarea v-model="plain" class="textarea mono" rows="3" />
            </div>
            <div class="form-grid">
              <div class="field">
                <label>演示密钥（本地）</label>
                <input v-model="key" class="input mono" />
              </div>
              <div class="field">
                <label>IV / Nonce</label>
                <input v-model="iv" class="input mono" />
              </div>
              <div class="field">
                <label>输出格式</label>
                <select v-model="output" class="select">
                  <option>Base64</option>
                  <option>Hex</option>
                </select>
              </div>
              <div class="field">
                <label>摘要算法</label>
                <select v-model="digestKind" class="select">
                  <option v-for="d in DIGESTS" :key="d" :value="d">{{ d }}</option>
                </select>
              </div>
            </div>

            <div class="row wrap" style="margin-top: 12px">
              <button class="btn primary" type="button" @click="runEncrypt">加密</button>
              <button class="btn" type="button" @click="runDecrypt">解密还原</button>
              <button class="btn" type="button" @click="runDigest">生成摘要</button>
              <button class="btn ghost" type="button" @click="rotateKey">换一把演示密钥</button>
            </div>

            <div v-if="result" class="out">
              <div class="row" style="justify-content: space-between">
                <span class="caps">
                  {{ result.kind === "digest" ? "摘要结果" : "密文结果" }} · {{ result.algo }} · {{ result.bytes }} byte
                </span>
                <span class="row" style="gap: 6px">
                  <span class="mono" style="font-size: 10px; color: var(--paper-faint)">{{ result.ms }}ms</span>
                  <CopyBtn :value="result.cipher" label="结果已复制" />
                </span>
              </div>
              <pre class="code" style="margin-top: 7px" tabindex="0">{{ result.cipher }}</pre>

              <div v-if="result.dec" class="dec" :data-ok="result.dec.ok">
                <span class="caps">{{ result.dec.ok ? "还原成功" : "还原失败" }}</span>
                <span class="mono" style="font-size: 11.5px">{{ result.dec.ok ? result.dec.text : result.dec.error }}</span>
              </div>
            </div>
            <p v-else class="hintline" style="margin-top: 12px">
              这里跑的是真实的 crypto-js 运算：AES / DES / 3DES / Rabbit 分组与流加密，MD5 / SHA / HMAC 摘要。密钥只存在于当前标签页内存中。
            </p>
          </div>

          <div v-else class="stack">
            <dl class="kv">
              <dt>最近更新</dt>
              <dd class="mono">{{ full(selected.updated) }}</dd>
              <dt>操作人</dt>
              <dd>{{ selected.operator }}</dd>
              <dt>命中次数</dt>
              <dd class="mono">{{ num(selected.hits) }}</dd>
              <dt>失败率</dt>
              <dd class="mono" :style="selected.failRate > 1 ? 'color: var(--seal)' : ''">{{ selected.failRate }}%</dd>
              <dt>IV 策略</dt>
              <dd>{{ selected.ivMode }}</dd>
            </dl>
            <p class="hintline">{{ selected.note }}</p>
            <div class="legend" style="border-top: 1px solid var(--line)">
              <b>下发链路</b>
              <span class="mono">cipherdesk → config-sync → 各项目 SDK</span>
            </div>
          </div>
        </CaseCard>
      </div>
      <div v-else class="empty">未选择规则</div>
    </div>

    <Modal :open="modal" no="04-N" title="新建加解密规则" @close="modal = false">
      <div class="form-grid">
        <div class="field full">
          <label>规则名称</label>
          <input v-model="draft.name" class="input" placeholder="例如：合同编号落库加密" />
        </div>
        <div class="field">
          <label>算法</label>
          <select v-model="draft.algo" class="select">
            <option v-for="a in CIPHER_ALGOS" :key="a.id" :value="a.id">{{ a.label }}</option>
          </select>
        </div>
        <div class="field">
          <label>模式</label>
          <select v-model="draft.mode" class="select">
            <option v-for="m in CIPHER_MODES" :key="m" :value="m">{{ m }}</option>
          </select>
        </div>
        <div class="field">
          <label>密钥长度</label>
          <select v-model.number="draft.keyBits" class="select">
            <option :value="128">128 bit</option>
            <option :value="192">192 bit</option>
            <option :value="256">256 bit</option>
          </select>
        </div>
        <div class="field">
          <label>所属项目</label>
          <select v-model="draft.project" class="select">
            <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.code }}</option>
          </select>
        </div>
        <div class="field full">
          <label>字段映射</label>
          <input v-model="draft.field" class="input mono" placeholder="contract_no" />
        </div>
      </div>
      <template #foot>
        <button class="btn" type="button" @click="modal = false">取消</button>
        <button class="btn primary" type="button" @click="createRule">建立规则</button>
      </template>
    </Modal>
  </div>
</template>

<style scoped>
.rule-list {
  display: grid;
}
.rule {
  display: grid;
  gap: 5px;
  padding: 10px 16px 11px;
  text-align: left;
  border-bottom: 1px solid var(--line);
  transition: background-color 0.12s ease, box-shadow 0.12s ease;
}
.rule:last-child {
  border-bottom: 0;
}
.rule:hover {
  background: var(--ink-2);
}
.rule.on {
  background: var(--ink-3);
  box-shadow: inset 2px 0 0 var(--kraft);
}
.rule-l1 {
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 0;
}
.rule-no {
  font-size: 10px;
  letter-spacing: 0.1em;
  color: var(--kraft);
  flex: none;
}
.rule-name {
  font-size: 12.5px;
  color: var(--paper);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.rule-l1 .stamp {
  margin-left: auto;
  flex: none;
}
.rule-l2 {
  display: flex;
  gap: 12px;
  font-size: 10px;
  letter-spacing: 0.05em;
  color: var(--paper-dim);
}
.dim {
  color: var(--paper-faint);
}
.test {
  display: grid;
  gap: 12px;
}
.out {
  border: 1px solid var(--line);
  padding: 11px 12px;
  margin-top: 4px;
}
.dec {
  display: flex;
  gap: 10px;
  align-items: baseline;
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed var(--line-2);
  font-size: 12px;
}
.dec .caps {
  color: var(--paper-faint);
}
.dec[data-ok="true"] .caps {
  color: var(--sage);
}
.dec[data-ok="false"] .caps {
  color: var(--seal);
}
</style>
