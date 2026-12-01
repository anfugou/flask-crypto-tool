<script setup>
import { computed, ref, reactive, onMounted } from "vue";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import Stamp from "../components/Stamp.vue";
import { users } from "../lib/mock.js";
import { full, num } from "../lib/format.js";
import { downloadCsv } from "../lib/csv.js";
import { toast } from "../store.js";

const actor = ref("全部");
const result = ref("全部");
const q = ref("");
const loading = ref(false);
const logs = reactive([]);

async function loadLogs() {
  loading.value = true;
  try {
    const res = await fetch("/api/cd/logs");
    const data = await res.json();
    if (data.success && data.logs) {
      logs.splice(0, logs.length, ...data.logs);
    }
  } catch (e) {
    console.warn("加载日志失败", e);
  } finally {
    loading.value = false;
  }
}

onMounted(loadLogs);

const list = computed(() =>
  logs.filter((l) => {
    if (actor.value !== "全部" && l.actor !== actor.value) return false;
    if (result.value !== "全部" && l.result !== result.value) return false;
    const s = q.value.trim();
    if (!s) return true;
    return l.action?.includes(s) || l.detail?.includes(s) || l.id?.toLowerCase().includes(s);
  })
);

function exportCsv() {
  downloadCsv(
    "operation-logs.csv",
    ["日志号", "时间", "操作人", "动作", "对象", "结果", "IP"],
    list.value.map((l) => [l.id, l.ts, l.actor, l.action, l.detail, l.result, l.ip])
  );
  toast(`已导出 ${list.value.length} 条日志`);
}
</script>

<template>
  <div>
    <PageHead
      no="10"
      title="日志记录"
      lede="谁在什么时候动了哪条规则、哪份备份、哪个连接。日志只增不改，审计员拥有全量只读权限。"
    >
      <template #actions>
        <button class="btn" type="button" @click="exportCsv">导出 CSV</button>
        <button class="btn primary" type="button" @click="toast('已订阅每周审计摘要邮件')">订阅周报</button>
      </template>
    </PageHead>

    <div class="stat-row" style="margin-bottom: 16px">
      <div class="stat">
        <div class="k">近 24h 操作</div>
        <div class="v">{{ num(148) }}<small>条</small></div>
        <div class="d"><span>含系统任务</span></div>
      </div>
      <div class="stat">
        <div class="k">失败操作</div>
        <div class="v" style="color: var(--seal)">1<small>条</small></div>
        <div class="d"><span>修改数据库连接</span></div>
      </div>
      <div class="stat">
        <div class="k">高危操作</div>
        <div class="v">3<small>条</small></div>
        <div class="d"><span>明文展开 · 恢复 · 切换主库</span></div>
      </div>
      <div class="stat">
        <div class="k">留存</div>
        <div class="v">180<small>天</small></div>
        <div class="d"><span>之后转归档库</span></div>
      </div>
    </div>

    <CaseCard no="10-A" title="操作流水" :sub="`${list.length} 条`">
      <template #actions>
        <input v-model="q" class="filter-input" style="max-width: 190px" placeholder="动作 / 对象 / 日志号" />
        <select v-model="actor" class="select sm" aria-label="操作人筛选">
          <option>全部</option>
          <option v-for="u in users" :key="u.id">{{ u.name }}</option>
        </select>
        <select v-model="result" class="select sm" aria-label="结果筛选">
          <option>全部</option>
          <option>成功</option>
          <option>失败</option>
        </select>
      </template>

      <div class="tbl-wrap" tabindex="0" style="margin: -18px">
        <table class="tbl">
          <thead>
            <tr>
              <th>日志号</th>
              <th>时间</th>
              <th>操作人</th>
              <th>动作</th>
              <th>对象</th>
              <th>来源 IP</th>
              <th>结果</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="l in list" :key="l.id">
              <td class="id">{{ l.id }}</td>
              <td class="mono dim">{{ full(l.ts).slice(5) }}</td>
              <td class="strong">{{ l.actor }}</td>
              <td>{{ l.action }}</td>
              <td class="mono dim">{{ l.detail }}</td>
              <td class="mono dim">{{ l.ip }}</td>
              <td><Stamp :tone="l.result === '成功' ? 'ok' : 'bad'">{{ l.result }}</Stamp></td>
            </tr>
            <tr v-if="!list.length">
              <td colspan="7"><div class="tbl-empty">没有匹配的日志。</div></td>
            </tr>
          </tbody>
        </table>
      </div>
    </CaseCard>
  </div>
</template>

<style scoped>
.dim {
  color: var(--paper-faint);
}
</style>
