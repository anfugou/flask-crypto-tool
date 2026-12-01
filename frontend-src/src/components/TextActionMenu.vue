<script setup>
import { ref, onMounted, onUnmounted } from 'vue';

const visible = ref(false);
const position = ref({ x: 0, y: 0 });
const selectedText = ref('');
const showResult = ref(false);
const resultContent = ref('');
const resultTitle = ref('');
const showSubMenu = ref(false);
const subMenuPosition = ref({ x: 0, y: 0 });

// 主菜单项（分类）
const mainMenu = [
  { id: 'encode', name: '编码', icon: '🔐' },
  { id: 'decode', name: '解码', icon: '🔓' },
  { id: 'jwt', name: 'JWT', icon: '🎫' },
  { id: 'hash', name: '哈希', icon: '🛡️' },
  { id: 'convert', name: '转换', icon: '🔄' },
];

// 子菜单
const subMenus = {
  encode: [
    { id: 'base64-encode', name: 'Base64 编码', action: base64Encode },
    { id: 'url-encode', name: 'URL 编码', action: urlEncode },
    { id: 'hex-encode', name: 'Hex 编码', action: hexEncode },
    { id: 'unicode-encode', name: 'Unicode 编码', action: unicodeEncode },
    { id: 'html-encode', name: 'HTML 编码', action: htmlEncode },
  ],
  decode: [
    { id: 'base64-decode', name: 'Base64 解码', action: base64Decode },
    { id: 'url-decode', name: 'URL 解码', action: urlDecode },
    { id: 'hex-decode', name: 'Hex 解码', action: hexDecode },
    { id: 'unicode-decode', name: 'Unicode 解码', action: unicodeDecode },
    { id: 'html-decode', name: 'HTML 解码', action: htmlDecode },
  ],
  jwt: [
    { id: 'jwt-decode', name: 'JWT 解码', action: jwtDecode },
  ],
  hash: [
    { id: 'md5', name: 'MD5', action: md5Hash },
    { id: 'sha1', name: 'SHA-1', action: sha1Hash },
    { id: 'sha256', name: 'SHA-256', action: sha256Hash },
  ],
  convert: [
    { id: 'upper', name: '转大写', action: toUpper },
    { id: 'lower', name: '转小写', action: toLower },
    { id: 'reverse', name: '反转', action: reverse },
    { id: 'binary', name: '二进制', action: toBinary },
  ],
};

// === 编码函数 ===
function base64Encode(text) {
  try {
    return btoa(unescape(encodeURIComponent(text)));
  } catch (e) {
    return '编码失败: ' + e.message;
  }
}

function urlEncode(text) {
  return encodeURIComponent(text);
}

function hexEncode(text) {
  const encoder = new TextEncoder();
  const bytes = encoder.encode(text);
  return Array.from(bytes)
    .map(b => b.toString(16).padStart(2, '0').toUpperCase())
    .join(' ');
}

function unicodeEncode(text) {
  return Array.from(text)
    .map(char => '\\u' + char.charCodeAt(0).toString(16).padStart(4, '0'))
    .join('');
}

function htmlEncode(text) {
  const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
  return text.replace(/[&<>"']/g, m => map[m]);
}

// === 解码函数 ===
function base64Decode(text) {
  try {
    return decodeURIComponent(escape(atob(text.trim())));
  } catch (e) {
    return '解码失败: 无效的 Base64 字符串';
  }
}

function urlDecode(text) {
  try {
    return decodeURIComponent(text);
  } catch (e) {
    return '解码失败: ' + e.message;
  }
}

function hexDecode(text) {
  try {
    const hex = text.trim().replace(/\s+/g, '');
    if (!/^[0-9a-fA-F]*$/.test(hex)) {
      return '解码失败: 无效的 Hex 字符串';
    }
    const bytes = new Uint8Array(hex.length / 2);
    for (let i = 0; i < hex.length; i += 2) {
      bytes[i / 2] = parseInt(hex.substr(i, 2), 16);
    }
    const decoder = new TextDecoder('utf-8');
    return decoder.decode(bytes);
  } catch (e) {
    return '解码失败: ' + e.message;
  }
}

function unicodeDecode(text) {
  return text.replace(/\\u([0-9a-fA-F]{4})/g, (match, p1) =>
    String.fromCharCode(parseInt(p1, 16))
  );
}

function htmlDecode(text) {
  const map = { '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#039;': "'" };
  return text.replace(/&(amp|lt|gt|quot|#039);/g, m => map[m]);
}

const jwtData = ref(null);
const isJwtResult = ref(false);

function jwtDecode(text) {
  try {
    const parts = text.trim().split('.');
    if (parts.length !== 3) {
      return '❌ 无效的 JWT Token（应包含 3 部分，用 . 分隔）';
    }

    const header = JSON.parse(atob(parts[0].replace(/-/g, '+').replace(/_/g, '/')));
    const payload = JSON.parse(atob(parts[1].replace(/-/g, '+').replace(/_/g, '/')));

    // 保存 JWT 数据用于特殊展示
    jwtData.value = {
      header: parts[0],
      payload: parts[1],
      signature: parts[2],
      headerJson: header,
      payloadJson: payload,
      raw: text.trim()
    };
    isJwtResult.value = true;

    return `JWT Token 解码成功`;
  } catch (e) {
    isJwtResult.value = false;
    return '❌ 解码失败: ' + e.message;
  }
}

// === 哈希函数 ===
async function md5Hash(text) {
  return '⚠️ MD5 需要后端支持，请使用专业加密工具页面';
}

async function sha1Hash(text) {
  const encoder = new TextEncoder();
  const data = encoder.encode(text);
  const hashBuffer = await crypto.subtle.digest('SHA-1', data);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  return hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
}

async function sha256Hash(text) {
  const encoder = new TextEncoder();
  const data = encoder.encode(text);
  const hashBuffer = await crypto.subtle.digest('SHA-256', data);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  return hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
}

// === 转换函数 ===
function toUpper(text) {
  return text.toUpperCase();
}

function toLower(text) {
  return text.toLowerCase();
}

function reverse(text) {
  return text.split('').reverse().join('');
}

function toBinary(text) {
  return Array.from(text)
    .map(char => char.charCodeAt(0).toString(2).padStart(8, '0'))
    .join(' ');
}

// === 事件处理 ===
let hideTimeout = null;

function handleMouseUp(e) {
  if (e.target.closest('.text-action-menu')) {
    return;
  }

  // 清除之前的隐藏定时器
  if (hideTimeout) {
    clearTimeout(hideTimeout);
    hideTimeout = null;
  }

  setTimeout(() => {
    let text = '';
    let rect = null;

    // 检查是否在 input/textarea 中
    const target = e.target;
    if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA') {
      const start = target.selectionStart;
      const end = target.selectionEnd;
      if (start !== end && start !== null && end !== null) {
        text = target.value.substring(start, end);
        // 估算光标位置
        const targetRect = target.getBoundingClientRect();
        rect = {
          left: targetRect.left,
          top: targetRect.top,
          width: targetRect.width,
          height: targetRect.height
        };
      }
    } else {
      // 普通文本选择
      const selection = window.getSelection();
      text = selection?.toString().trim();
      if (text && selection.rangeCount > 0) {
        const range = selection.getRangeAt(0);
        rect = range.getBoundingClientRect();
      }
    }

    if (text && text.length > 0 && rect) {
      selectedText.value = text;
      position.value = {
        x: rect.left + rect.width / 2,
        y: rect.top - 10
      };

      visible.value = true;
      showSubMenu.value = false;
    }
  }, 10);
}

function handleClickOutside(e) {
  if (!e.target.closest('.text-action-menu') && !e.target.closest('.text-action-result')) {
    hideTimeout = setTimeout(() => {
      visible.value = false;
      showSubMenu.value = false;
    }, 100);
  }
}

function handleMenuLeave() {
  hideTimeout = setTimeout(() => {
    visible.value = false;
    showSubMenu.value = false;
  }, 200);
}

function handleMenuEnter() {
  if (hideTimeout) {
    clearTimeout(hideTimeout);
    hideTimeout = null;
  }
}

function showSubmenu(menuId, event) {
  const rect = event.currentTarget.getBoundingClientRect();
  subMenuPosition.value = {
    x: rect.right + 8,
    y: rect.top
  };
  showSubMenu.value = true;
}

function hideSubmenu() {
  showSubMenu.value = false;
}

async function executeAction(action) {
  // 重置 JWT 状态
  jwtData.value = null;
  isJwtResult.value = false;

  const result = action.action(selectedText.value);
  resultTitle.value = action.name;

  if (result instanceof Promise) {
    resultContent.value = '处理中...';
    showResult.value = true;
    visible.value = false;
    showSubMenu.value = false;
    resultContent.value = await result;
  } else {
    resultContent.value = result;
    showResult.value = true;
    visible.value = false;
    showSubMenu.value = false;
  }
}

const copySuccess = ref(false);

function copyResult() {
  // JWT 结果时复制原始 Token
  const textToCopy = isJwtResult.value && jwtData.value ? jwtData.value.raw : resultContent.value;

  navigator.clipboard.writeText(textToCopy).then(() => {
    copySuccess.value = true;
    showToast('✅ 已复制到剪贴板');
    setTimeout(() => {
      copySuccess.value = false;
    }, 1500);
  }).catch(() => {
    // fallback
    const textarea = document.createElement('textarea');
    textarea.value = textToCopy;
    document.body.appendChild(textarea);
    textarea.select();
    document.execCommand('copy');
    document.body.removeChild(textarea);
    copySuccess.value = true;
    showToast('✅ 已复制到剪贴板');
    setTimeout(() => {
      copySuccess.value = false;
    }, 1500);
  });
}

// 简单的 toast 提示
function showToast(message) {
  const toast = document.createElement('div');
  toast.className = 'text-action-toast';
  toast.textContent = message;
  document.body.appendChild(toast);

  // 触发动画
  requestAnimationFrame(() => {
    toast.classList.add('show');
  });

  // 2秒后消失
  setTimeout(() => {
    toast.classList.remove('show');
    setTimeout(() => {
      document.body.removeChild(toast);
    }, 300);
  }, 2000);
}

function closeResult() {
  showResult.value = false;
  jwtData.value = null;
  isJwtResult.value = false;
}

function formatJson(obj) {
  return JSON.stringify(obj, null, 2);
}

function getCurrentSubMenu() {
  // 返回当前悬停的主菜单对应的子菜单
  return subMenus;
}

onMounted(() => {
  document.addEventListener('mouseup', handleMouseUp);
  document.addEventListener('mousedown', handleClickOutside);
});

onUnmounted(() => {
  document.removeEventListener('mouseup', handleMouseUp);
  document.removeEventListener('mousedown', handleClickOutside);
});
</script>

<template>
  <!-- 主浮动菜单 -->
  <Transition name="menu-fade">
    <div
      v-if="visible"
      class="text-action-menu"
      :style="{
        left: `${position.x}px`,
        top: `${position.y}px`
      }"
      @mouseenter="handleMenuEnter"
      @mouseleave="handleMenuLeave"
    >
      <div class="menu-arrow"></div>
      <div class="menu-content">
        <div class="menu-items">
          <div
            v-for="item in mainMenu"
            :key="item.id"
            class="menu-item"
            @mouseenter="showSubmenu(item.id, $event)"
            @click="executeAction(subMenus[item.id][0])"
          >
            <span class="item-icon">{{ item.icon }}</span>
            <span class="item-name">{{ item.name }}</span>
            <span v-if="subMenus[item.id].length > 1" class="item-arrow">▸</span>
          </div>
        </div>
      </div>
    </div>
  </Transition>

  <!-- 子菜单 -->
  <Transition name="menu-fade">
    <div
      v-if="showSubMenu"
      class="text-action-menu sub-menu"
      :style="{
        left: `${subMenuPosition.x}px`,
        top: `${subMenuPosition.y}px`
      }"
      @mouseenter="handleMenuEnter"
      @mouseleave="hideSubmenu"
    >
      <div class="menu-content">
        <div class="menu-items">
          <!-- 动态显示当前悬停分类的子菜单 -->
          <template v-for="(items, categoryId) in subMenus" :key="categoryId">
            <div
              v-if="isCurrentCategory(categoryId)"
              v-for="action in items"
              :key="action.id"
              class="menu-item"
              @click="executeAction(action)"
            >
              <span class="item-name">{{ action.name }}</span>
            </div>
          </template>
        </div>
      </div>
    </div>
  </Transition>

  <!-- 结果弹窗 -->
  <Transition name="fade">
    <div v-if="showResult" class="text-action-result" @click.self="closeResult">
      <div class="result-content" :class="{ 'jwt-result': isJwtResult }">
        <div class="result-header">
          <h3>{{ resultTitle }}</h3>
          <div class="result-actions">
            <button class="copy-btn" :class="{ success: copySuccess }" @click="copyResult">{{ copySuccess ? '✅ 已复制' : '📋 复制' }}</button>
            <button class="close-btn" @click="closeResult">×</button>
          </div>
        </div>

        <!-- JWT 专业视图 -->
        <div v-if="isJwtResult && jwtData" class="jwt-view">
          <!-- 编码部分 -->
          <div class="jwt-encoded">
            <div class="jwt-encoded-label">Encoded</div>
            <div class="jwt-encoded-content">
              <span class="jwt-part jwt-header" :title="jwtData.header">{{ jwtData.header }}</span><span class="jwt-dot">.</span><span class="jwt-part jwt-payload" :title="jwtData.payload">{{ jwtData.payload }}</span><span class="jwt-dot">.</span><span class="jwt-part jwt-signature" :title="jwtData.signature">{{ jwtData.signature }}</span>
            </div>
          </div>
          <!-- 解码部分 -->
          <div class="jwt-decoded">
            <div class="jwt-decoded-section header-section">
              <div class="jwt-decoded-label header-label">HEADER</div>
              <pre class="jwt-json"><code>{{ formatJson(jwtData.headerJson) }}</code></pre>
            </div>
            <div class="jwt-decoded-section payload-section">
              <div class="jwt-decoded-label payload-label">PAYLOAD</div>
              <pre class="jwt-json"><code>{{ formatJson(jwtData.payloadJson) }}</code></pre>
            </div>
          </div>
        </div>

        <!-- 普通结果视图 -->
        <div v-else class="result-body">
          <pre class="result-text">{{ resultContent }}</pre>
        </div>
      </div>
    </div>
  </Transition>
</template>

<script>
// 辅助函数：判断当前悬停的分类
let currentHoverCategory = null;

export default {
  methods: {
    isCurrentCategory(categoryId) {
      return currentHoverCategory === categoryId;
    }
  },
  created() {
    // 监听鼠标悬停事件更新当前分类
    const originalShowSubmenu = this.$options.showSubmenu;
  }
};
</script>

<style scoped>
.text-action-menu {
  position: fixed;
  z-index: 9999;
  transform: translate(-50%, -100%);
  pointer-events: auto;
}

.text-action-menu.sub-menu {
  transform: translate(0, 0);
}

.menu-arrow {
  position: absolute;
  bottom: -6px;
  left: 50%;
  transform: translateX(-50%);
  width: 0;
  height: 0;
  border-left: 6px solid transparent;
  border-right: 6px solid transparent;
  border-top: 6px solid var(--ink-3);
}

.sub-menu .menu-arrow {
  display: none;
}

.menu-content {
  background: var(--ink-3);
  border: 1px solid var(--line);
  border-radius: 10px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.4);
  min-width: 120px;
  overflow: hidden;
}

.menu-items {
  padding: 4px;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.1s ease;
  color: var(--paper);
  font-size: 12px;
  white-space: nowrap;
}

.menu-item:hover {
  background: var(--kraft);
  color: var(--ink);
}

.item-icon {
  font-size: 14px;
  width: 20px;
  text-align: center;
}

.item-name {
  flex: 1;
}

.item-arrow {
  font-size: 10px;
  opacity: 0.5;
}

/* 结果弹窗 */
.text-action-result {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 10000;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.5);
  backdrop-filter: blur(4px);
}

.result-content {
  background: var(--ink-2);
  border: 1px solid var(--line);
  border-radius: 12px;
  box-shadow: 0 8px 40px rgba(0, 0, 0, 0.4);
  width: 90%;
  max-width: 600px;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  animation: result-in 0.2s ease-out;
}

@keyframes result-in {
  from {
    opacity: 0;
    transform: scale(0.95);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

.result-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  background: var(--ink-3);
  border-bottom: 1px solid var(--line);
}

.result-header h3 {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--paper);
}

.result-actions {
  display: flex;
  gap: 8px;
}

.copy-btn {
  padding: 6px 14px;
  background: var(--kraft);
  border: none;
  border-radius: 6px;
  color: var(--ink);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.copy-btn:hover {
  background: var(--kraft-dark);
}

.copy-btn.success {
  background: var(--sage);
  color: white;
  animation: copy-success-pulse 0.3s ease;
}

@keyframes copy-success-pulse {
  0% { transform: scale(1); }
  50% { transform: scale(1.05); }
  100% { transform: scale(1); }
}

/* JWT 专业视图样式 */
.result-content.jwt-result {
  max-width: 900px;
  width: 95%;
}

.jwt-view {
  display: flex;
  flex-direction: column;
  gap: 0;
  font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
  font-size: 12px;
}

.jwt-encoded {
  background: #1a1a2e;
  padding: 16px 20px;
  border-bottom: 1px solid var(--line);
}

.jwt-encoded-label {
  font-size: 10px;
  font-weight: 700;
  color: #888;
  letter-spacing: 1px;
  margin-bottom: 8px;
}

.jwt-encoded-content {
  word-break: break-all;
  line-height: 1.6;
  font-size: 11px;
}

.jwt-part {
  cursor: pointer;
  padding: 1px 2px;
  border-radius: 2px;
  transition: background 0.15s;
}

.jwt-part:hover {
  background: rgba(255, 255, 255, 0.1);
}

.jwt-header {
  color: #fb4934;
}

.jwt-payload {
  color: #b8bb26;
}

.jwt-signature {
  color: #83a598;
}

.jwt-dot {
  color: #666;
}

.jwt-decoded {
  display: flex;
  min-height: 200px;
}

.jwt-decoded-section {
  flex: 1;
  padding: 16px 20px;
  overflow: auto;
}

.jwt-decoded-section:first-child {
  border-right: 1px solid var(--line);
}

.jwt-decoded-label {
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 1.5px;
  margin-bottom: 12px;
  padding: 4px 8px;
  border-radius: 3px;
  display: inline-block;
}

.header-label {
  background: rgba(251, 73, 52, 0.15);
  color: #fb4934;
}

.payload-label {
  background: rgba(184, 187, 38, 0.15);
  color: #b8bb26;
}

.jwt-json {
  margin: 0;
  font-size: 12px;
  line-height: 1.7;
  color: var(--paper);
  white-space: pre-wrap;
  word-break: break-word;
}

.jwt-json code {
  font-family: inherit;
}

@media (max-width: 600px) {
  .jwt-decoded {
    flex-direction: column;
  }

  .jwt-decoded-section:first-child {
    border-right: none;
    border-bottom: 1px solid var(--line);
  }
}

.close-btn {
  background: var(--ink-1);
  border: none;
  color: var(--paper-dim);
  font-size: 20px;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  cursor: pointer;
}

.close-btn:hover {
  background: var(--ink-3);
  color: var(--paper);
}

.result-body {
  flex: 1;
  overflow: auto;
  padding: 20px;
}

.result-text {
  margin: 0;
  font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
  font-size: 12px;
  line-height: 1.6;
  color: var(--paper);
  white-space: pre-wrap;
  word-break: break-all;
}

/* 过渡动画 */
.menu-fade-enter-active,
.menu-fade-leave-active {
  transition: opacity 0.15s ease, transform 0.15s ease;
}

.menu-fade-enter-from,
.menu-fade-leave-to {
  opacity: 0;
  transform: translate(-50%, -100%) scale(0.9);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* 滚动条 */
.result-body::-webkit-scrollbar {
  width: 6px;
}

.result-body::-webkit-scrollbar-track {
  background: var(--ink-1);
}

.result-body::-webkit-scrollbar-thumb {
  background: var(--line-2);
  border-radius: 3px;
}

/* Toast 提示样式（全局，不加 scoped） */
</style>

<style>
.text-action-toast {
  position: fixed;
  bottom: 40px;
  left: 50%;
  transform: translateX(-50%) translateY(20px);
  background: var(--sage, #6aa84f);
  color: white;
  padding: 12px 24px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
  z-index: 99999;
  opacity: 0;
  transition: all 0.3s ease;
  pointer-events: none;
}

.text-action-toast.show {
  opacity: 1;
  transform: translateX(-50%) translateY(0);
}
</style>
