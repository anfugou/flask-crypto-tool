<script setup>
import { reactive } from "vue";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import Stamp from "../components/Stamp.vue";
import CopyBtn from "../components/CopyBtn.vue";
import { store } from "../store.js";
import { fingerprint } from "../lib/crypto.js";
import { full, rel } from "../lib/format.js";
import { toast } from "../store.js";

const me = reactive({
  name: store.user.name,
  handle: store.user.handle,
  mail: `${store.user.handle}@corp`,
  role: store.user.role,
  scope: store.user.scope,
  phone: "138****0417",
  dept: "基础架构部 · 平台组",
});

const sessions = [
  { id: "S-1", dev: "MacBook Pro 14 · Chrome 142", ip: "10.20.4.71", where: "杭州 · 内网", at: 2, now: true },
  { id: "S-2", dev: "Windows 11 · Edge 142", ip: "10.20.8.19", where: "杭州 · 内网", at: 96, now: false },
  { id: "S-3", dev: "iPhone 16 · Safari", ip: "112.10.24.8", where: "上海 · 公网", at: 1460, now: false },
];

const notify = reactive({ fail: true, rotate: true, weekly: false, export: true });

function save() {
  toast("个人信息已保存并同步至账户目录");
}
</script>

<template>
  <div>
    <PageHead no="12" title="个人信息" lede="你的身份、授权范围与安全设置。这里能看到别人看不到的东西：你的密钥指纹与登录设备。">
      <template #actions>
        <button class="btn" type="button" @click="toast('已生成个人操作摘要（近 30 天）')">我的操作摘要</button>
        <button class="btn primary" type="button" @click="save">保存信息</button>
      </template>
    </PageHead>

    <div class="grid-2">
      <CaseCard no="12-A" title="身份档案" :sub="store.user.id">
        <div class="who-card">
          <span class="avatar-xl">{{ store.user.initials }}</span>
          <div>
            <div class="who-n">{{ me.name }}</div>
            <div class="mono who-h">{{ me.mail }}</div>
            <div class="row" style="gap: 7px; margin-top: 7px">
              <Stamp tone="ok">{{ me.role }}</Stamp>
              <span class="chip">授权 {{ me.scope }}</span>
            </div>
          </div>
        </div>

        <div class="form-grid" style="margin-top: 18px">
          <div class="field">
            <label>姓名</label>
            <input v-model="me.name" class="input" />
          </div>
          <div class="field">
            <label>手机号</label>
            <input v-model="me.phone" class="input mono" />
          </div>
          <div class="field">
            <label>工号邮箱</label>
            <input v-model="me.mail" class="input mono" />
          </div>
          <div class="field">
            <label>部门</label>
            <input v-model="me.dept" class="input" />
          </div>
        </div>

        <dl class="kv" style="margin-top: 16px">
          <dt>账户角色</dt>
          <dd>{{ me.role }} · 由管理员授予，不可自改</dd>
          <dt>数据范围</dt>
          <dd>{{ me.scope }}</dd>
          <dt>加入时间</dt>
          <dd class="mono">2024-03-11</dd>
        </dl>
      </CaseCard>

      <div class="stack">
        <CaseCard no="12-B" title="安全设置" sub="2 项待关注">
          <dl class="kv">
            <dt>动态口令</dt>
            <dd class="row">
              <span>已绑定 TOTP</span>
              <Stamp tone="ok">安全</Stamp>
            </dd>
            <dt>我的密钥指纹</dt>
            <dd class="row">
              <span class="mono">{{ fingerprint(store.user.id + me.handle) }}</span>
              <CopyBtn :value="fingerprint(store.user.id + me.handle)" label="指纹已复制" />
            </dd>
            <dt>口令到期</dt>
            <dd>还有 <b class="mono">64</b> 天，届时强制更换</dd>
          </dl>
          <div class="row wrap" style="margin-top: 12px">
            <button class="btn sm" type="button" @click="toast('已发送口令重置邮件（合成演示）')">更换口令</button>
            <button class="btn sm" type="button" @click="toast('请用认证器扫描新的 TOTP 二维码')">重绑 MFA</button>
          </div>
        </CaseCard>

        <CaseCard no="12-C" title="登录设备" :sub="`${sessions.length} 个会话`">
          <div class="sess">
            <div v-for="s in sessions" :key="s.id" class="sess-row" :data-now="s.now">
              <span class="sess-dev">{{ s.dev }}</span>
              <span class="mono dim">{{ s.ip }} · {{ s.where }}</span>
              <span class="mono dim right">{{ s.now ? "当前会话" : rel(Date.now() - s.at * 60000) }}</span>
            </div>
          </div>
          <template #foot>
            <div class="row" style="padding: 11px 18px; border-top: 1px solid var(--line)">
              <span class="hintline">发现异常设备？立即下线全部其他会话。</span>
              <button class="btn sm danger right" type="button" @click="toast('已下线 2 个其他会话', 'warn')">下线其他设备</button>
            </div>
          </template>
        </CaseCard>

        <CaseCard no="12-D" title="通知偏好" sub="仅影响你自己">
          <div class="notify">
            <button class="switch" :class="{ on: notify.fail }" type="button" @click="notify.fail = !notify.fail">
              <i aria-hidden="true" />加密失败率超阈值时提醒
            </button>
            <button class="switch" :class="{ on: notify.rotate }" type="button" @click="notify.rotate = !notify.rotate">
              <i aria-hidden="true" />密钥轮换到期前 7 天提醒
            </button>
            <button class="switch" :class="{ on: notify.export }" type="button" @click="notify.export = !notify.export">
              <i aria-hidden="true" />我的导出行为抄送我
            </button>
            <button class="switch" :class="{ on: notify.weekly }" type="button" @click="notify.weekly = !notify.weekly">
              <i aria-hidden="true" />每周审计摘要
            </button>
          </div>
        </CaseCard>
      </div>
    </div>

    <p class="hintline" style="margin-top: 18px">
      最近一次信息修改：{{ full(new Date()) }} · 所有改动记入日志，审计员可查。
    </p>
  </div>
</template>

<style scoped>
.who-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--line);
}
.avatar-xl {
  display: grid;
  place-items: center;
  width: 52px;
  height: 52px;
  background: var(--kraft);
  color: var(--on-kraft);
  font-family: var(--font-mono);
  font-size: 18px;
  letter-spacing: 0.02em;
}
.who-n {
  font-size: 17px;
  color: var(--paper);
}
.who-h {
  font-size: 11px;
  color: var(--paper-faint);
  letter-spacing: 0.06em;
  margin-top: 2px;
}
.sess {
  display: grid;
  margin: -18px;
}
.sess-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 16px;
  border-bottom: 1px solid var(--line);
  font-size: 11.5px;
}
.sess-row:last-child {
  border-bottom: 0;
}
.sess-row[data-now="true"] {
  box-shadow: inset 2px 0 0 var(--kraft);
}
.sess-dev {
  color: var(--paper);
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.notify {
  display: grid;
  gap: 11px;
}
.dim {
  color: var(--paper-faint);
}
</style>
