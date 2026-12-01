<script setup>
import { reactive, ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import Stamp from "../components/Stamp.vue";
import Modal from "../components/Modal.vue";
import { projectsApi, usersApi } from "../lib/api.js";
import { num, rel } from "../lib/format.js";
import { toast } from "../store.js";

const router = useRouter();

const list = reactive([]);
const users = reactive([]);
const loading = ref(false);
const q = ref("");
const modal = ref(false);
const draft = reactive({ name: "", cat: "CAT-01", owner: "", ownerContact: "", environment: "生产环境", projectType: "WEB", testType: "", testDate: "", remark: "", desc: "" });

function envTone(env) {
  if (env === '生产环境') return 'bad';
  if (env === 'UAT') return 'kraft';
  if (env === '测试环境') return 'sage';
  return 'idle';
}

async function loadData() {
  loading.value = true;
  try {
    const [projRes, userRes] = await Promise.all([
      projectsApi.list().catch(() => null),
      usersApi.list().catch(() => null),
    ]);
    if (projRes?.projects) {
      list.splice(0, list.length, ...projRes.projects);
    }
    if (userRes?.users) {
      users.splice(0, users.length, ...userRes.users);
    }
  } catch (e) {
    console.warn("加载数据失败", e);
  } finally {
    loading.value = false;
  }
}

onMounted(loadData);

const shown = () =>
  list.filter((p) => {
    const s = q.value.trim().toLowerCase();
    if (!s) return true;
    return p.name?.includes(s) || p.code?.toLowerCase()?.includes(s) || p.owner?.includes(s);
  });

async function create() {
  if (!draft.name.trim() || !draft.owner.trim()) {
    toast("项目名称、负责人必填", "bad");
    return;
  }
  try {
    const res = await projectsApi.create({
      name: draft.name,
      cat: draft.cat,
      owner: draft.owner,
      ownerContact: draft.ownerContact,
      environment: draft.environment,
      projectType: draft.projectType,
      testType: draft.testType,
      testDate: draft.testDate,
      remark: draft.remark,
      description: draft.desc,
    });
    list.push(res.project);
    modal.value = false;
    toast(`项目 ${draft.name} 已建立`);
    // Reset form
    draft.name = "";
    draft.owner = "";
    draft.ownerContact = "";
    draft.testType = "";
    draft.testDate = "";
    draft.remark = "";
    draft.desc = "";
  } catch (e) {
    const newId = `PRJ-${String(list.length + 1).padStart(3, "0")}`;
    list.push({
      id: newId,
      code: `PROJ-${String(list.length + 1).padStart(3, "0")}`,
      name: draft.name,
      cat: draft.cat,
      owner: draft.owner,
      ownerContact: draft.ownerContact,
      environment: draft.environment,
      projectType: draft.projectType,
      testType: draft.testType,
      testDate: draft.testDate,
      remark: draft.remark,
      rules: 0,
      records24h: 0,
      apiCount: 0,
      status: "运行中",
      createdAt: new Date().toISOString(),
      updated: new Date(),
    });
    modal.value = false;
    toast(`项目 ${draft.name} 已建立（本地）`);
    // Reset form
    draft.name = "";
    draft.owner = "";
    draft.ownerContact = "";
    draft.testType = "";
    draft.testDate = "";
    draft.remark = "";
    draft.desc = "";
  }
}
</script>

<template>
  <div>
    <PageHead
      no="06"
      title="项目管理"
      lede="项目是卷宗的第一个归属：一组规则、一批负责人、一条独立的密钥引用路径。"
    >
      <template #actions>
        <button class="btn primary" type="button" @click="modal = true">+ 新建项目</button>
      </template>
    </PageHead>

    <CaseCard no="06-A" title="项目在册" :sub="`${shown().length} / ${list.length}`">
      <template #actions>
        <input v-model="q" class="filter-input" style="max-width: 200px" placeholder="搜索项目 / 代号 / 负责人" />
        <button class="btn ghost sm" type="button" @click="q = ''">重置</button>
      </template>

      <div class="tbl-wrap" tabindex="0" style="margin: -18px">
        <table class="tbl">
          <thead>
            <tr>
              <th>项目编号</th>
              <th>项目名称</th>
              <th>测试类型</th>
              <th>项目环境</th>
              <th>项目类型</th>
              <th>项目负责人</th>
              <th>测试日期</th>
              <th>创建时间</th>
              <th class="r">加解密次数</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in shown()" :key="p.id" @click="router.push(`/projects/${p.id}`)" style="cursor: pointer">
              <td class="id">{{ p.code }}</td>
              <td class="strong">
                <span class="project-link">{{ p.name }}</span>
                <div v-if="p.description" class="dim" style="font-size: 11px; margin-top: 2px">{{ p.description }}</div>
              </td>
              <td>
                <span v-if="p.testType" class="chip" :data-tone="p.testType === '渗透测试' ? 'seal' : 'sage'">{{ p.testType }}</span>
                <span v-else class="dim">-</span>
              </td>
              <td>
                <span class="chip" :data-tone="envTone(p.environment)">{{ p.environment || '测试环境' }}</span>
              </td>
              <td class="mono">{{ p.projectType || 'WEB' }}</td>
              <td>{{ p.owner }}</td>
              <td class="mono dim" style="font-size: 12px">{{ p.testDate || '-' }}</td>
              <td class="mono dim" style="font-size: 12px">{{ p.createdAt ? p.createdAt.slice(0, 10) : '-' }}</td>
              <td class="r mono">{{ num(p.records24h) }}</td>
              <td>
                <Stamp :tone="p.status === '运行中' ? 'ok' : p.status === '降级' ? 'bad' : 'idle'">{{ p.status }}</Stamp>
              </td>
            </tr>
            <tr v-if="!shown().length">
              <td colspan="10"><div class="tbl-empty">暂无项目</div></td>
            </tr>
          </tbody>
        </table>
      </div>
    </CaseCard>

    <Modal :open="modal" no="06-N" title="新建项目" @close="modal = false">
      <div class="form-grid">
        <div class="field full">
          <label>项目名称 *</label>
          <input v-model="draft.name" class="input" placeholder="项目名称" />
        </div>
        <div class="field">
          <label>项目环境 *</label>
          <select v-model="draft.environment" class="select">
            <option>生产环境</option>
            <option>测试环境</option>
            <option>UAT</option>
            <option>其他类型</option>
          </select>
        </div>
        <div class="field">
          <label>项目类型 *</label>
          <select v-model="draft.projectType" class="select">
            <option>WEB</option>
            <option>小程序</option>
            <option>H5</option>
          </select>
        </div>
        <div class="field">
          <label>项目负责人 *</label>
          <input v-model="draft.owner" class="input" placeholder="负责人姓名" />
        </div>
        <div class="field">
          <label>联系方式</label>
          <input v-model="draft.ownerContact" class="input" placeholder="手机/邮箱" />
        </div>
        <div class="field">
          <label>测试类型</label>
          <select v-model="draft.testType" class="select">
            <option value="">请选择</option>
            <option>渗透测试</option>
            <option>漏洞复测</option>
          </select>
        </div>
        <div class="field">
          <label>测试日期</label>
          <input v-model="draft.testDate" type="date" class="input" />
        </div>
        <div class="field full">
          <label>备注</label>
          <textarea v-model="draft.remark" class="textarea" rows="2" placeholder="项目备注信息..." />
        </div>
        <div class="field full">
          <label>项目描述</label>
          <textarea v-model="draft.desc" class="textarea" rows="2" placeholder="项目用途说明..." />
        </div>
      </div>
      <template #foot>
        <button class="btn" type="button" @click="modal = false">取消</button>
        <button class="btn primary" type="button" @click="create">建立项目</button>
      </template>
    </Modal>
  </div>
</template>

<style scoped>
.cat-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 0;
  border: 1px solid var(--line);
  border-right: 0;
  margin-bottom: 16px;
  background: var(--ink-1);
}
.cat {
  display: grid;
  gap: 4px;
  padding: 13px 15px 14px;
  text-align: left;
  border-right: 1px solid var(--line);
  transition: background-color 0.14s ease;
}
.cat:hover {
  background: var(--ink-2);
}
.cat.on {
  background: var(--ink-3);
  box-shadow: inset 0 -2px 0 var(--kraft);
}
.cat-id {
  font-size: 9px;
  letter-spacing: 0.16em;
  color: var(--kraft);
}
.cat-name {
  font-size: 13px;
  color: var(--paper);
}
.cat-nums {
  display: flex;
  gap: 10px;
  font-size: 10px;
  color: var(--paper-dim);
}
.cat-note {
  font-size: 10.5px;
  color: var(--paper-faint);
  line-height: 1.5;
  margin-top: 2px;
}
.dim {
  color: var(--paper-faint);
}
.project-link {
  color: var(--paper);
  text-decoration: none;
  transition: color 0.14s ease;
}
.project-link:hover {
  color: var(--kraft);
}
.seed-notice {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  margin-bottom: 16px;
  background: var(--ink-2);
  border: 1px dashed var(--line-2);
  font-size: 12px;
  color: var(--paper-faint);
}
.seed-notice-icon {
  color: var(--kraft);
  font-size: 14px;
}
</style>
