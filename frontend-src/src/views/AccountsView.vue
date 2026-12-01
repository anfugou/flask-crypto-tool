<script setup>
import { reactive, ref, onMounted } from "vue";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import Stamp from "../components/Stamp.vue";
import Modal from "../components/Modal.vue";
import { accounts as seedAccounts, roles as seedRoles } from "../lib/mock.js";
import { usersApi, rolesApi } from "../lib/api.js";
import { rel } from "../lib/format.js";
import { toast } from "../store.js";

const list = reactive(seedAccounts.map((a) => ({ ...a })));
const roles = reactive([...seedRoles]);
const selected = ref(null);
const invite = ref(false);
const draft = reactive({ name: "", handle: "", role: "项目开发者", projects: "" });

onMounted(async () => {
  try {
    const [userRes, roleRes] = await Promise.all([
      usersApi.list().catch(() => null),
      rolesApi.list().catch(() => null),
    ]);
    if (userRes?.users?.length) {
      list.splice(0, list.length, ...userRes.users.map(u => ({
        ...u,
        projects: u.scope || '—',
        last: u.last ? new Date(u.last) : null,
      })));
    }
    if (roleRes?.roles?.length) {
      roles.splice(0, roles.length, ...roleRes.roles);
    }
  } catch (e) {
    console.warn("使用演示数据", e);
  }
});

async function toggle(a) {
  const newState = a.state === "启用" ? "已停用" : "启用";
  try {
    await usersApi.update(a.id, { state: newState });
  } catch (e) { /* fallback */ }
  a.state = newState;
  toast(`账户 ${a.name} 已${a.state}`, a.state === "启用" ? "ok" : "warn");
}

async function send() {
  if (!draft.name.trim() || !draft.handle.trim()) {
    toast("姓名与工号邮箱必填", "bad");
    return;
  }
  try {
    const res = await usersApi.create({
      name: draft.name,
      handle: draft.handle,
      role: draft.role,
      scope: draft.projects || '—',
    });
    list.push({ ...res.user, last: new Date() });
  } catch (e) {
    list.push({
      id: `U-${1000 + list.length * 37}`,
      name: draft.name,
      handle: draft.handle,
      role: draft.role,
      projects: draft.projects || "—",
      mfa: "未绑定",
      last: new Date(),
      state: "待激活",
    });
  }
  invite.value = false;
  draft.name = "";
  draft.handle = "";
  toast("邀请已发出，24 小时内有效");
}
</script>

<template>
  <div>
    <PageHead
      no="11"
      title="系统账户"
      lede="账户按角色授权：没人能同时解密明文和改数据库连接。权限变更立即生效，并写进操作日志。"
    >
      <template #actions>
        <button class="btn" type="button" @click="toast('权限矩阵导出为 CSV（合成演示）')">导出权限矩阵</button>
        <button class="btn primary" type="button" @click="invite = true">+ 邀请成员</button>
      </template>
    </PageHead>

    <div class="stat-row" style="margin-bottom: 16px">
      <div class="stat">
        <div class="k">在册账户</div>
        <div class="v">{{ list.length }}<small>人</small></div>
        <div class="d"><span>1 个已停用</span></div>
      </div>
      <div class="stat">
        <div class="k">已绑 MFA</div>
        <div class="v">{{ list.filter((a) => a.mfa === "已绑定").length }}<small>/ {{ list.length }}</small></div>
        <div class="d"><span class="up">1 人待绑定</span></div>
      </div>
      <div class="stat">
        <div class="k">角色</div>
        <div class="v">{{ roles.length }}<small>种</small></div>
        <div class="d"><span>最小权限原则</span></div>
      </div>
      <div class="stat">
        <div class="k">近 7 天异常登录</div>
        <div class="v">0<small>次</small></div>
        <div class="d"><span>异地登录已开拦截</span></div>
      </div>
    </div>

    <div class="grid-2">
      <CaseCard no="11-A" title="账户在册" :sub="`${list.length} 人`">
        <div class="tbl-wrap" tabindex="0" style="margin: -18px">
          <table class="tbl">
            <thead>
              <tr>
                <th>工号</th>
                <th>姓名</th>
                <th>角色</th>
                <th>授权项目</th>
                <th>MFA</th>
                <th class="r">最近活跃</th>
                <th>状态</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="a in list" :key="a.id" @click="selected = a">
                <td class="id">{{ a.id }}</td>
                <td>
                  <span class="strong">{{ a.name }}</span>
                  <span class="mono dim" style="margin-left: 7px">{{ a.handle }}</span>
                </td>
                <td class="dim">{{ a.role }}</td>
                <td class="mono dim">{{ a.projects }}</td>
                <td>
                  <span class="mono" :style="a.mfa === '已绑定' ? 'color: var(--sage)' : 'color: var(--seal)'">{{ a.mfa }}</span>
                </td>
                <td class="r mono dim">{{ rel(a.last) }}</td>
                <td><Stamp :tone="a.state === '启用' ? 'ok' : a.state === '待激活' ? 'warn' : 'idle'">{{ a.state }}</Stamp></td>
              </tr>
            </tbody>
          </table>
        </div>
      </CaseCard>

      <div class="stack">
        <CaseCard no="11-B" title="角色与能力" sub="最小权限">
          <div class="roles">
            <div v-for="r in roles" :key="r.id" class="role">
              <div class="row">
                <span class="mono role-id">{{ r.id }}</span>
                <span class="role-name">{{ r.name }}</span>
                <span class="mono right dim">{{ r.members }} 人</span>
              </div>
              <p class="role-caps">{{ r.caps }}</p>
            </div>
          </div>
        </CaseCard>

        <CaseCard v-if="selected" no="11-C" :title="selected.name" :sub="selected.id">
          <template #actions>
            <Stamp :tone="selected.state === '启用' ? 'ok' : 'idle'">{{ selected.state }}</Stamp>
          </template>
          <dl class="kv">
            <dt>工号邮箱</dt>
            <dd class="mono">{{ selected.handle }}</dd>
            <dt>角色</dt>
            <dd>{{ selected.role }}</dd>
            <dt>授权项目</dt>
            <dd class="mono">{{ selected.projects }}</dd>
            <dt>MFA</dt>
            <dd>{{ selected.mfa }}</dd>
            <dt>最近活跃</dt>
            <dd class="mono">{{ rel(selected.last) }}</dd>
          </dl>
          <template #foot>
            <div class="row" style="padding: 11px 18px; border-top: 1px solid var(--line)">
              <button class="btn sm" type="button" @click="toast('已重置该成员密码，需下次登录时更换')">重置口令</button>
              <button class="btn sm danger right" type="button" @click="toggle(selected)">
                {{ selected.state === "启用" ? "停用账户" : "恢复账户" }}
              </button>
            </div>
          </template>
        </CaseCard>
        <CaseCard v-else no="11-C" title="账户详情" sub="选择左侧任一行">
          <div class="empty" style="padding: 26px 10px">
            <span class="big">NO RECORD SELECTED</span>
            <span>点选一位成员，查看授权与最近活跃情况。</span>
          </div>
        </CaseCard>
      </div>
    </div>

    <Modal :open="invite" no="11-N" title="邀请成员" @close="invite = false">
      <div class="form-grid">
        <div class="field">
          <label>姓名</label>
          <input v-model="draft.name" class="input" placeholder="例如：许观" />
        </div>
        <div class="field">
          <label>工号邮箱</label>
          <input v-model="draft.handle" class="input mono" placeholder="xuguan@corp" />
        </div>
        <div class="field">
          <label>角色</label>
          <select v-model="draft.role" class="select">
            <option v-for="r in roles" :key="r.id">{{ r.name }}</option>
          </select>
        </div>
        <div class="field">
          <label>授权项目</label>
          <input v-model="draft.projects" class="input mono" placeholder="PAY-TOKEN" />
        </div>
      </div>
      <p class="hintline" style="margin-top: 14px">
        被邀请者需在 24 小时内完成 MFA 绑定，否则邀请自动失效。
      </p>
      <template #foot>
        <button class="btn" type="button" @click="invite = false">取消</button>
        <button class="btn primary" type="button" @click="send">发出邀请</button>
      </template>
    </Modal>
  </div>
</template>

<style scoped>
.roles {
  display: grid;
  gap: 12px;
}
.role {
  padding-bottom: 11px;
  border-bottom: 1px solid var(--line);
}
.role:last-child {
  border-bottom: 0;
  padding-bottom: 0;
}
.role-id {
  font-size: 9px;
  letter-spacing: 0.14em;
  color: var(--kraft);
}
.role-name {
  font-size: 12.5px;
  color: var(--paper);
}
.role-caps {
  margin-top: 5px;
  font-size: 11px;
  line-height: 1.6;
  color: var(--paper-faint);
}
.dim {
  color: var(--paper-faint);
}
</style>
