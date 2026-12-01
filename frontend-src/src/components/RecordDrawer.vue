<script setup>
import { computed } from "vue";
import { useRouter } from "vue-router";
import Drawer from "./Drawer.vue";
import Stamp from "./Stamp.vue";
import CopyBtn from "./CopyBtn.vue";
import { full, kb } from "../lib/format.js";
import { projects, rules, fingerprints } from "../lib/mock.js";

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  record: { type: Object, default: null },
});
const emit = defineEmits(["update:modelValue"]);

const router = useRouter();
const proj = computed(() => projects.find((p) => p.id === props.record?.project));
const rule = computed(() => rules.find((r) => r.id === props.record?.ruleId));

function close() {
  emit("update:modelValue", false);
}
function gotoTrace() {
  const id = props.record?.traceId;
  close();
  router.push({ path: "/http", query: { q: id } });
}
</script>

<template>
  <Drawer
    :open="modelValue"
    :title="record ? `${record.direction}记录` : ''"
    :sub="record ? `${record.id} · TRACE ${record.traceId}` : ''"
    :wide="true"
    @close="close"
  >
    <template #headActions>
      <Stamp v-if="record" :tone="record.status === '成功' ? 'ok' : 'bad'">{{ record.status }}</Stamp>
    </template>

    <template v-if="record">
      <div class="row" style="justify-content: space-between; margin-bottom: 14px">
        <span class="caps">卷宗摘要 / CASE FILE</span>
        <span class="mono" style="font-size: 10.5px; color: var(--paper-faint)">{{ full(record.ts) }}</span>
      </div>

      <dl class="kv">
        <dt>方向</dt>
        <dd>{{ record.direction }} · {{ record.requestedBy === "—" ? "系统自动" : record.requestedBy }}</dd>
        <dt>规则</dt>
        <dd>
          <RouterLink to="/crypto-rules" class="inline-link" @click="close">{{ record.rule }}</RouterLink>
          <span class="mono" style="color: var(--paper-faint); margin-left: 8px">{{ rule?.id }}</span>
        </dd>
        <dt>算法 / 模式</dt>
        <dd class="mono">{{ record.algo }}</dd>
        <dt>密钥引用</dt>
        <dd class="mono" style="display: flex; align-items: center; gap: 8px">
          <span class="ellip">{{ rule?.keyRef }}</span>
          <span class="chip">指纹 {{ fingerprints[record.ruleId] }}</span>
        </dd>
        <dt>所属项目</dt>
        <dd>{{ proj?.name }} <span class="mono dim">{{ proj?.code }}</span></dd>
        <dt>字段</dt>
        <dd class="mono">{{ record.field }}</dd>
        <dt>载荷体积</dt>
        <dd class="mono">{{ kb(record.sizeIn) }} → {{ kb(record.sizeOut) }}</dd>
        <dt>耗时</dt>
        <dd class="mono">{{ record.ms }} ms</dd>
        <dt>操作人</dt>
        <dd>{{ record.actor }}</dd>
        <dt>追踪 ID</dt>
        <dd class="mono" style="display: flex; align-items: center; gap: 7px">
          {{ record.traceId }}
          <CopyBtn :value="record.traceId" label="追踪 ID 已复制" />
        </dd>
      </dl>

      <p v-if="record.status === '失败'" class="fail-box">
        <span class="mono" style="font-size: 9.5px; letter-spacing: 0.16em; color: var(--seal)">FAILURE</span>
        <span>{{ record.error }}</span>
        <span class="hintline">建议：核对密钥引用版本与 IV 长度，或在「加解密配置」中重跑一次自测。</span>
      </p>

      <div class="stack" style="margin-top: 18px">
        <div>
          <div class="row" style="justify-content: space-between; margin-bottom: 7px">
            <span class="caps">载荷预览 / PAYLOAD</span>
            <CopyBtn :value="record.id" label="卷宗号已复制" />
          </div>
          <pre class="code" tabindex="0">{{
            JSON.stringify(
              {
                case: record.id,
                field: record.field,
                cipher: "··（已按脱敏策略隐藏，展开需二次确认）··",
                digest: "sha256:" + record.traceId,
                bytes: record.sizeOut,
              },
              null,
              2
            )
          }}</pre>
        </div>

        <div class="chain">
          <span class="caps">链路 / CHAIN</span>
          <div class="chain-row">
            <span class="node mono">规则 {{ rule?.id }}</span>
            <span class="arrow">→</span>
            <span class="node mono">{{ proj?.code }}</span>
            <span class="arrow">→</span>
            <span class="node mono">{{ record.field }}</span>
            <span class="arrow">→</span>
            <span class="node mono hl">REQ {{ record.traceId.slice(0, 8) }}</span>
          </div>
        </div>
      </div>
    </template>

    <template #foot>
      <button class="btn primary sm" type="button" @click="gotoTrace">按追踪 ID 查请求</button>
      <button class="btn sm" type="button" @click="close">关闭</button>
      <span class="right mono" style="font-size: 10px; color: var(--paper-faint)">合成演示记录</span>
    </template>
  </Drawer>
</template>

<style scoped>
.inline-link {
  border-bottom: 1px solid var(--line-2);
}
.inline-link:hover {
  color: var(--kraft);
  border-color: var(--kraft);
}
.fail-box {
  display: grid;
  gap: 6px;
  margin-top: 16px;
  padding: 11px 13px;
  border: 1px solid var(--seal-soft);
  background: color-mix(in srgb, var(--seal) 7%, transparent);
  font-size: 12px;
  color: var(--paper);
}
.chain {
  padding: 12px 13px;
  border: 1px solid var(--line);
}
.chain-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 9px;
}
.node {
  font-size: 10.5px;
  padding: 3px 8px;
  border: 1px solid var(--line-2);
  color: var(--paper-dim);
}
.node.hl {
  color: var(--kraft);
  border-color: var(--kraft-soft);
}
.arrow {
  color: var(--line-3);
  font-size: 11px;
}
.dim {
  color: var(--paper-faint);
  margin-left: 6px;
}
</style>
