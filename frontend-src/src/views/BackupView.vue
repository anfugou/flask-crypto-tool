<script setup>
import { computed, onMounted, ref } from "vue";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import Stamp from "../components/Stamp.vue";
import BarRows from "../components/BarRows.vue";
import Modal from "../components/Modal.vue";
import CopyBtn from "../components/CopyBtn.vue";
import { full, num, rel } from "../lib/format.js";
import { toast } from "../store.js";

const backups = ref([]);
const loading = ref(true);

async function fetchBackups() {
  loading.value = true;
  try {
    const res = await fetch("/api/cd/backups");
    const data = await res.json();
    if (data.success) {
      backups.value = data.backups || [];
    }
  } catch (e) {
    console.error("Failed to fetch backups:", e);
  }
  loading.value = false;
}

onMounted(fetchBackups);

const filter = ref("全部");
const list = computed(() => backups.value.filter((b) => (filter.value === "全部" ? true : b.status === filter.value)));
const totalSize = computed(() => backups.value.reduce((a, b) => a + (b.size || 0), 0));

const restoreTarget = ref(null);
function confirmRestore() {
  toast(`恢复功能暂未实现`, "warn", 3000);
  restoreTarget.value = null;
}

const tone = (s) => (s === "完成" ? "ok" : s === "校验失败" ? "bad" : s === "进行中" ? "warn" : "idle");
</script>

<template>
  <div>
    <PageHead
      no="08"
      title="数据备份"
      lede="备份不只是复制一份，还要能证明它没坏。每一份都有校验摘要与保留期，作废的不会被删除，只会被盖章。"
    >
      <template #actions>
        <button class="btn" type="button" @click="toast('备份策略面板开发中')">备份策略</button>
        <button class="btn primary" type="button" @click="toast('备份功能开发中')">立即备份</button>
      </template>
    </PageHead>

    <div class="stat-row" style="margin-bottom: 16px">
      <div class="stat">
        <div class="k">备份总数</div>
        <div class="v">{{ backups.length }}<small>份</small></div>
        <div class="d"><span>暂无备份记录</span></div>
      </div>
      <div class="stat">
        <div class="k">占用空间</div>
        <div class="v">{{ totalSize.toFixed(1) }}<small>GB</small></div>
        <div class="d"><span>配额 512 GB</span></div>
      </div>
      <div class="stat">
        <div class="k">最近成功</div>
        <div class="v" style="font-size: 20px">—</div>
        <div class="d"><span>暂无数据</span></div>
      </div>
      <div class="stat">
        <div class="k">异常</div>
        <div class="v" style="color: var(--seal)">0<small>份</small></div>
        <div class="d"><span>无异常</span></div>
      </div>
    </div>

    <div class="grid-2">
      <CaseCard no="08-A" title="备份清单" :sub="`${list.length} 份`">
        <template #actions>
          <div class="seg">
            <button :class="{ on: filter === '全部' }" @click="filter = '全部'">全部</button>
            <button :class="{ on: filter === '完成' }" @click="filter = '完成'">完成</button>
            <button :class="{ on: filter === '已作废' }" @click="filter = '已作废'">异常</button>
          </div>
        </template>

        <div v-if="loading" style="padding: 40px; text-align: center; color: var(--paper-faint)">加载中...</div>
        <div v-else-if="list.length === 0" style="padding: 40px; text-align: center; color: var(--paper-faint)">
          暂无备份记录
        </div>
        <div v-else class="tbl-wrap" tabindex="0" style="margin: -18px">
          <table class="tbl">
            <thead>
              <tr>
                <th>编号</th>
                <th>名称</th>
                <th>类型</th>
                <th class="r">体积</th>
                <th>状态</th>
                <th class="r">开始</th>
                <th class="r">操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="b in list" :key="b.id">
                <td class="id">{{ b.id }}</td>
                <td>
                  <span class="strong">{{ b.name }}</span>
                  <span class="mono dim" style="margin-left: 7px">{{ b.target }}</span>
                </td>
                <td class="dim">{{ b.mode }}</td>
                <td class="r mono">{{ b.size }} GB</td>
                <td><Stamp :tone="tone(b.status)">{{ b.status }}</Stamp></td>
                <td class="r mono dim">{{ rel(b.at) }}</td>
                <td class="r">
                  <button class="btn ghost sm" type="button" @click.stop="restoreTarget = b">恢复</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </CaseCard>

      <div class="stack">
        <CaseCard no="08-B" title="空间占用" sub="按数据域">
          <div v-if="backups.length === 0" style="padding: 20px; text-align: center; color: var(--paper-faint)">
            暂无数据
          </div>
          <BarRows v-else :items="[]" />
          <div class="legend" style="padding-left: 0">
            <b>共 {{ totalSize.toFixed(1) }} GB</b>
            <span class="right">配额 512 GB</span>
          </div>
        </CaseCard>

        <CaseCard no="08-C" title="校验与保留" sub="最近一份">
          <div v-if="backups.length === 0" style="padding: 20px; text-align: center; color: var(--paper-faint)">
            暂无备份记录
          </div>
          <dl v-else class="kv">
            <dt>校验摘要</dt>
            <dd>
              <div class="row">
                <span class="mono ellip" style="font-size: 10.5px">{{ backups[0]?.checksum }}</span>
                <CopyBtn :value="backups[0]?.checksum || ''" label="摘要已复制" />
              </div>
            </dd>
            <dt>保留期</dt>
            <dd>{{ backups[0]?.keep }}</dd>
            <dt>行数</dt>
            <dd class="mono">{{ num(backups[0]?.rows || 0) }}</dd>
            <dt>耗时</dt>
            <dd class="mono">{{ backups[0]?.dur }}</dd>
            <dt>完成于</dt>
            <dd class="mono">{{ full(backups[0]?.at) }}</dd>
          </dl>
          <p class="hintline" style="margin-top: 12px">
            校验失败的备份不会被自动删除：先保留故障现场，再决定重跑或作废。
          </p>
        </CaseCard>
      </div>
    </div>

    <Modal :open="!!restoreTarget" no="08-X" title="恢复这份备份？" @close="restoreTarget = null">
      <p style="font-size: 12.5px; line-height: 1.8; color: var(--paper-dim)">
        将把 <b class="mono">{{ restoreTarget?.id }}</b>（{{ restoreTarget?.name }}）恢复到
        <b class="mono">{{ restoreTarget?.target }}</b>。
      </p>
      <ul class="risk">
        <li>恢复会覆盖目标表当前数据，且不可撤销；</li>
        <li>恢复期间该表写入将被挂起，服务进入只读；</li>
        <li>建议先在只读副本上演练一遍。</li>
      </ul>
      <template #foot>
        <button class="btn" type="button" @click="restoreTarget = null">取消</button>
        <button class="btn danger" type="button" @click="confirmRestore">确认恢复</button>
      </template>
    </Modal>
  </div>
</template>

<style scoped>
.dim {
  color: var(--paper-faint);
}
.risk {
  margin: 12px 0 0;
  padding-left: 18px;
  font-size: 12px;
  line-height: 1.9;
  color: var(--paper-dim);
}
</style>
