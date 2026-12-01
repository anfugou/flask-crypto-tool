<script setup>
import { nextTick, ref } from "vue";
import { useRouter } from "vue-router";
import { login, store, toast } from "../store.js";

const router = useRouter();
const account = ref("chenmo@corp");
const password = ref("cd-demo-2026");
const remember = ref(true);
const busy = ref(false);
const err = ref("");
const otp = ref(["0", "4", "4", "8", "1", "7"]);
const otpEls = ref([]);

function onOtp(i, e) {
  const v = e.target.value.replace(/\D/g, "").slice(-1);
  otp.value[i] = v;
  if (v && i < 5) nextTick(() => otpEls.value[i + 1]?.focus());
}
function onOtpBack(i, e) {
  if (e.key === "Backspace" && !otp.value[i] && i > 0) {
    otpEls.value[i - 1]?.focus();
  }
}

async function submit() {
  err.value = "";
  if (!account.value.trim() || password.value.length < 6) {
    err.value = "账号或口令不符合格式要求";
    return;
  }
  if (otp.value.join("").length !== 6) {
    err.value = "请输入 6 位动态口令";
    return;
  }
  busy.value = true;
  await new Promise((r) => setTimeout(r, 620));
  busy.value = false;
  login();
  toast(`身份已核验 · 欢迎回来，${store.user.name}`);
  router.push("/");
}

const spine = [
  "CD-2604-118",
  "CD-2604-117",
  "CD-2604-109",
  "CD-2604-102",
  "CD-2604-096",
  "CD-2604-091",
  "CD-2604-088",
  "CD-2604-074",
  "CD-2604-061",
  "CD-2604-055",
  "CD-2604-042",
  "CD-2604-031",
];
</script>

<template>
  <div class="gate">
    <!-- 左：档案库房 -->
    <section class="vault">
      <div class="vault-head">
        <span class="brand-mark" aria-hidden="true"><i /><i /><i /></span>
        <span class="brand-name">CIPHERDESK</span>
        <span class="vault-cn">密钥台</span>
        <span class="right mono vault-env">ENV · {{ store.env.toUpperCase() }}</span>
      </div>

      <div class="vault-mid">
        <div class="spine" aria-hidden="true">
          <span v-for="s in spine" :key="s">{{ s }}</span>
        </div>
        <p class="kicker mono">加密数据管理后台 / CLOSED STACKS</p>
        <h1>每一条密文<br />都该有它的架位。</h1>
        <p class="vault-lede">
          规则、记录、请求 —— 一份卷宗，一个编号，一条从配置到故障现场的可回溯链路。研发自助，审计只读，密钥永不以明文示人。
        </p>
      </div>

      <div class="vault-foot">
        <div class="vf">
          <span class="mono vf-k">规则在册</span>
          <span class="mono vf-v">09</span>
        </div>
        <div class="vf">
          <span class="mono vf-k">近 24h 调用</span>
          <span class="mono vf-v">72,289</span>
        </div>
        <div class="vf">
          <span class="mono vf-k">待处理异常</span>
          <span class="mono vf-v" style="color: var(--seal)">01</span>
        </div>
        <div class="vf">
          <span class="mono vf-k">密钥轮换</span>
          <span class="mono vf-v" style="color: var(--sage)">按期</span>
        </div>
      </div>
    </section>

    <!-- 右：身份核验 -->
    <section class="ident">
      <form class="ident-card" @submit.prevent="submit">
        <div class="ident-head">
          <span class="tab-no">进 01</span>
          <span class="mono ident-title">身份核验</span>
          <span class="right mono ident-tag">MFA 必需</span>
        </div>

        <div class="ident-body">
          <div class="field">
            <label for="acc">企业账号</label>
            <input id="acc" v-model="account" class="input mono" autocomplete="username" />
          </div>

          <div class="field">
            <label for="pwd">口令</label>
            <input id="pwd" v-model="password" type="password" class="input mono" autocomplete="current-password" />
            <span class="hint">口令由企业 SSO 同步，90 天强制更换。</span>
          </div>

          <div class="field">
            <label>动态口令 · 6 位</label>
            <div class="otp">
              <input
                v-for="(d, i) in otp"
                :key="i"
                ref="otpEls"
                :value="d"
                class="otp-cell mono"
                inputmode="numeric"
                maxlength="1"
                :aria-label="`第 ${i + 1} 位动态口令`"
                @input="onOtp(i, $event)"
                @keydown="onOtpBack(i, $event)"
              />
            </div>
            <span class="hint">演示环境已预填，直接登录即可。</span>
          </div>

          <div class="row" style="justify-content: space-between; margin-top: 2px">
            <button type="button" class="switch" :class="{ on: remember }" @click="remember = !remember">
              <i aria-hidden="true" />
              记住此设备 30 天
            </button>
            <a class="link mono" href="#" @click.prevent="toast('请通过企业 SSO 重置口令', 'warn')">忘记口令</a>
          </div>

          <p v-if="err" class="err mono" role="alert">{{ err }}</p>

          <button class="btn primary ident-btn" type="submit" :disabled="busy">
            {{ busy ? "核验中…" : "进入密钥台" }}
            <svg v-if="!busy" width="12" height="10" viewBox="0 0 12 10" fill="none" aria-hidden="true">
              <path d="M0 5h10.5M7 1l4 4-4 4" stroke="currentColor" stroke-width="1.2" />
            </svg>
          </button>

          <div class="ident-alt">
            <span class="mono">或使用</span>
            <button type="button" class="btn ghost sm" @click="toast('SSO 通道未在本演示中接通', 'warn')">企业 SSO 单点登录</button>
          </div>
        </div>

        <div class="ident-foot">
          <span class="mono">所有登录行为记入日志 · LG-26041000+</span>
        </div>
      </form>

      <p class="ident-warn">
        本系统仅限内部授权人员使用。当前为 <b class="mono">STAGING</b> 演示实例，数据全部为合成样例。
      </p>
    </section>
  </div>
</template>

<style scoped>
.gate {
  display: grid;
  grid-template-columns: minmax(0, 1.06fr) minmax(430px, 0.94fr);
  min-height: 100%;
  background: var(--ink-0);
}

/* ---------- left ---------- */
.vault {
  position: relative;
  display: grid;
  grid-template-rows: auto 1fr auto;
  padding: 26px 44px 30px;
  border-right: 1px solid var(--line);
  overflow: hidden;
}
.vault::before {
  /* shelf rule lines: the room's own walls */
  content: "";
  position: absolute;
  inset: 0;
  background-image: repeating-linear-gradient(
    90deg,
    transparent 0 71px,
    var(--line) 71px 72px
  );
  opacity: 0.42;
  pointer-events: none;
}
.vault::after {
  content: "";
  position: absolute;
  inset: 0;
  background: radial-gradient(120% 80% at 12% 8%, rgba(201, 144, 62, 0.09), transparent 62%);
  pointer-events: none;
}
.vault > * {
  position: relative;
  z-index: 1;
}
.vault-head {
  display: flex;
  align-items: center;
  gap: 11px;
}
.vault-cn {
  font-size: 10.5px;
  letter-spacing: 0.3em;
  color: var(--paper-faint);
  border-left: 1px solid var(--line-2);
  padding-left: 11px;
}
.vault-env {
  font-size: 9.5px;
  letter-spacing: 0.18em;
  color: var(--paper-faint);
  margin-left: auto;
}

.vault-mid {
  align-self: end;
  padding-bottom: 8vh;
  max-width: 560px;
}
.spine {
  display: grid;
  gap: 5px;
  margin-bottom: 34px;
  max-width: 190px;
  mask-image: linear-gradient(180deg, #000 10%, transparent 92%);
}
.spine span {
  font-family: var(--font-mono);
  font-size: 9.5px;
  letter-spacing: 0.16em;
  color: var(--line-3);
  border-bottom: 1px solid var(--line);
  padding-bottom: 4px;
}
.kicker {
  font-size: 10px;
  letter-spacing: 0.24em;
  color: var(--kraft);
  margin-bottom: 16px;
}
.vault-mid h1 {
  font-size: clamp(30px, 3.4vw, 46px);
  line-height: 1.16;
  font-weight: 600;
  letter-spacing: 0.01em;
  color: var(--paper);
}
.vault-lede {
  margin-top: 20px;
  max-width: 40ch;
  font-size: 13px;
  line-height: 1.85;
  color: var(--paper-dim);
}
.vault-foot {
  display: flex;
  gap: 40px;
  padding-top: 18px;
  border-top: 1px solid var(--line);
}
.vf {
  display: grid;
  gap: 3px;
}
.vf-k {
  font-size: 9px;
  letter-spacing: 0.16em;
  color: var(--paper-faint);
}
.vf-v {
  font-size: 15px;
  color: var(--paper);
}

/* ---------- right ---------- */
.ident {
  display: grid;
  align-content: center;
  justify-items: center;
  gap: 18px;
  padding: 40px;
  background: var(--ink-1);
}
.ident-card {
  width: min(396px, 100%);
  min-width: 0;
  border: 1px solid var(--line-2);
  background: var(--ink-0);
}
.ident-head {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border-bottom: 1px solid var(--line);
  position: relative;
}
.ident-head::before {
  content: "";
  position: absolute;
  left: -1px;
  top: -1px;
  bottom: -1px;
  width: 2px;
  background: var(--kraft);
}
.ident-title {
  font-size: 11px;
  letter-spacing: 0.2em;
  color: var(--paper);
}
.ident-tag {
  font-size: 9px;
  letter-spacing: 0.14em;
  color: var(--seal);
  border: 1px solid var(--seal-soft);
  padding: 1px 5px;
  margin-left: auto;
}
.ident-body {
  display: grid;
  gap: 16px;
  padding: 20px 16px 18px;
}
.ident-btn {
  width: 100%;
  height: 36px;
  margin-top: 4px;
}
.otp {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 6px;
}
.otp-cell {
  width: 100%;
  min-width: 0;
  height: 40px;
  text-align: center;
  font-size: 16px;
  background: var(--ink-1);
  border: 1px solid var(--line-2);
  color: var(--paper);
  outline: none;
  transition: border-color 0.14s;
}
.otp-cell:focus {
  border-color: var(--kraft);
  background: var(--ink-2);
}
.link {
  font-size: 10.5px;
  letter-spacing: 0.08em;
  color: var(--paper-faint);
  border-bottom: 1px solid var(--line-2);
}
.link:hover {
  color: var(--kraft);
  border-color: var(--kraft);
}
.err {
  font-size: 11px;
  color: var(--seal);
  border-left: 2px solid var(--seal);
  padding-left: 8px;
}
.ident-alt {
  display: flex;
  align-items: center;
  gap: 9px;
  padding-top: 12px;
  border-top: 1px solid var(--line);
}
.ident-alt .mono {
  font-size: 9.5px;
  letter-spacing: 0.14em;
  color: var(--paper-faint);
}
.ident-foot {
  border-top: 1px solid var(--line);
  padding: 9px 16px;
  background: var(--ink-1);
}
.ident-foot .mono {
  font-size: 9px;
  letter-spacing: 0.12em;
  color: var(--paper-faint);
}
.ident-warn {
  width: min(396px, 100%);
  font-size: 11px;
  line-height: 1.7;
  color: var(--paper-faint);
  text-align: center;
}
.ident-warn b {
  color: var(--paper-dim);
  letter-spacing: 0.1em;
}

@media (max-width: 980px) {
  .gate {
    grid-template-columns: minmax(0, 1fr);
  }
  .vault {
    border-right: 0;
    border-bottom: 1px solid var(--line);
    padding: 20px 22px 24px;
    min-height: 300px;
  }
  .vault-mid {
    padding-bottom: 24px;
  }
  .spine,
  .vault-foot {
    display: none;
  }
  .ident {
    padding: 26px 18px 40px;
  }
}
</style>
