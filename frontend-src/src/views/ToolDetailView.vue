<script setup>
import { ref, computed, watch, nextTick } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import PageHead from '../components/PageHead.vue';
import { toast } from '../store.js';
import { marked } from 'marked';

const route = useRoute();
const router = useRouter();

const toolId = computed(() => route.params.toolId);

// JS 解码工具状态
const jsInput = ref('');
const jsOutput = ref('');
const jsError = ref('');

// JWT 工具状态
const jwtInput = ref('eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQs5tCw');
const jwtHeader = ref('');
const jwtPayload = ref('');
const jwtPayloadRaw = ref(null); // 保存原始 payload 对象用于分析
const jwtSignature = ref('');
const jwtError = ref('');
const jwtTimeInfo = ref([]); // 时间相关信息

// 编码转换工具状态
const encodeInput = ref('');
const encodeOutput = ref('');
const encodeMode = ref('base64'); // base64, url, hex, unicode
const encodeAction = ref('encode'); // encode, decode
const encodeError = ref('');

// 时间戳转换工具状态
const tsInput = ref(Math.floor(Date.now() / 1000));
const tsMode = ref('tsToDate'); // tsToDate, dateToTs
const tsUnit = ref('s'); // s, ms
const tsDateInput = ref('');
const tsResult = ref({});

// 进制转换工具状态
const baseInput = ref('');
const baseFrom = ref(10);
const baseTo = ref(16);
const baseResult = ref('');
const baseError = ref('');

// UUID 生成器状态
const uuidCount = ref(5);
const uuidUppercase = ref(false);
const uuidWithHyphen = ref(true);
const uuidResults = ref([]);

// 密码生成器状态
const pwLength = ref(16);
const pwUppercase = ref(true);
const pwLowercase = ref(true);
const pwNumbers = ref(true);
const pwSymbols = ref(false);
const pwExcludeAmbiguous = ref(false);
const pwResults = ref([]);
const pwCount = ref(5);

// 存储单位转换状态
const storageInput = ref('1024');
const storageUnit = ref('KB');
const storageUnits = ['B', 'KB', 'MB', 'GB', 'TB', 'PB'];
const storageResults = computed(() => {
  const val = parseFloat(storageInput.value);
  if (isNaN(val)) return [];
  const multipliers = { B: 1, KB: 1024, MB: 1024**2, GB: 1024**3, TB: 1024**4, PB: 1024**5 };
  const bytes = val * (multipliers[storageUnit.value] || 1);
  return storageUnits
    .filter(u => u !== storageUnit.value)
    .map(u => ({ unit: u, value: formatStorageValue(bytes / multipliers[u]) }));
});

function formatStorageValue(v) {
  if (v === 0) return '0';
  if (Math.abs(v) < 0.000001) return v.toExponential(4);
  if (Math.abs(v) >= 1e15) return v.toExponential(4);
  // Remove trailing zeros
  return parseFloat(v.toPrecision(10)).toString();
}

// 颜色转换状态
const colorHex = ref('#4A90D9');
const colorRgb = ref({ r: 74, g: 144, b: 217 });
const colorHsl = ref({ h: 212, s: 64, l: 57 });

// 图片转 Base64 状态
const imageBase64File = ref(null);
const imageBase64Preview = ref('');
const imageBase64Result = ref('');
const imageBase64Dragging = ref(false);
const imageBase64Info = ref({ name: '', size: '', type: '' });

// Markdown 状态
const markdownInput = ref('# Hello Markdown\n\n这是一个 **Markdown** 编辑器。\n\n## 功能\n\n- 实时预览\n- 支持 HTML 渲染\n- 复制功能\n\n```js\nconsole.log("Hello World");\n```');
const markdownHtml = computed(() => {
  try {
    return marked.parse(markdownInput.value || '');
  } catch (e) {
    return '<p style="color: #ef4444;">渲染失败: ' + e.message + '</p>';
  }
});

// Crontab 状态
const cronMinute = ref('*');
const cronHour = ref('*');
const cronDay = ref('*');
const cronMonth = ref('*');
const cronWeekday = ref('*');
const cronExpression = computed(() => {
  return `${cronMinute.value} ${cronHour.value} ${cronDay.value} ${cronMonth.value} ${cronWeekday.value}`;
});
const cronNextRuns = computed(() => {
  try {
    return calcCronNext(cronExpression.value, 5);
  } catch (e) {
    return [];
  }
});
const cronPresets = [
  { label: '每分钟', expr: '* * * * *', fields: ['*', '*', '*', '*', '*'] },
  { label: '每小时', expr: '0 * * * *', fields: ['0', '*', '*', '*', '*'] },
  { label: '每天午夜', expr: '0 0 * * *', fields: ['0', '0', '*', '*', '*'] },
  { label: '每天中午', expr: '0 12 * * *', fields: ['0', '12', '*', '*', '*'] },
  { label: '每周一', expr: '0 0 * * 1', fields: ['0', '0', '*', '*', '1'] },
  { label: '每月1号', expr: '0 0 1 * *', fields: ['0', '0', '1', '*', '*'] },
  { label: '工作日每30分钟', expr: '*/30 * * * 1-5', fields: ['*/30', '*', '*', '*', '1-5'] },
  { label: '每天凌晨3点', expr: '0 3 * * *', fields: ['0', '3', '*', '*', '*'] },
];

function calcCronNext(expr, count = 5) {
  const parts = expr.trim().split(/\s+/);
  if (parts.length !== 5) return [];
  const [minP, hrP, domP, monP, dowP] = parts;
  const results = [];
  const now = new Date();
  const d = new Date(now.getFullYear(), now.getMonth(), now.getDate(), now.getHours(), now.getMinutes(), 0, 0);

  function matchField(pattern, value, min, max) {
    if (pattern === '*') return true;
    const parts = pattern.split(',');
    for (const part of parts) {
      if (part.includes('/')) {
        const [range, step] = part.split('/');
        const s = parseInt(step);
        if (range === '*') {
          if ((value - min) % s === 0) return true;
        } else if (range.includes('-')) {
          const [lo, hi] = range.split('-').map(Number);
          if (value >= lo && value <= hi && (value - lo) % s === 0) return true;
        } else {
          const start = parseInt(range);
          if (value >= start && (value - start) % s === 0) return true;
        }
      } else if (part.includes('-')) {
        const [lo, hi] = part.split('-').map(Number);
        if (value >= lo && value <= hi) return true;
      } else {
        if (parseInt(part) === value) return true;
      }
    }
    return false;
  }

  // Iterate minute by minute, max 2 years ahead
  const limit = 60 * 24 * 366 * 2;
  for (let i = 0; i < limit && results.length < count; i++) {
    d.setMinutes(d.getMinutes() + 1);
    const min = d.getMinutes();
    const hr = d.getHours();
    const dom = d.getDate();
    const mon = d.getMonth() + 1;
    const dow = d.getDay();

    if (matchField(minP, min, 0, 59) &&
        matchField(hrP, hr, 0, 23) &&
        matchField(domP, dom, 1, 31) &&
        matchField(monP, mon, 1, 12) &&
        matchField(dowP, dow, 0, 7)) {
      // Special: dom and dow both must match if both are restricted (not *)
      if (domP !== '*' && dowP !== '*') {
        if (!matchField(domP, dom, 1, 31) || !matchField(dowP, dow, 0, 7)) continue;
      }
      results.push(d.toLocaleString('zh-CN', { hour12: false }));
    }
  }
  return results;
}

function applyCronPreset(preset) {
  cronMinute.value = preset.fields[0];
  cronHour.value = preset.fields[1];
  cronDay.value = preset.fields[2];
  cronMonth.value = preset.fields[3];
  cronWeekday.value = preset.fields[4];
}

// 正则公式速查状态
const regexInput = ref('');
const regexTestText = ref('');
const regexFlags = ref('g');
const regexResults = ref([]);
const regexError = ref('');
const regexPresetList = [
  { name: '手机号', pattern: '1[3-9]\\d{9}', desc: '中国大陆11位手机号' },
  { name: '邮箱', pattern: '[\\w.-]+@[\\w.-]+\\.\\w+', desc: '电子邮箱地址' },
  { name: '身份证号', pattern: '[1-9]\\d{5}(18|19|20)\\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\\d|3[01])\\d{3}[\\dXx]', desc: '18位身份证号码' },
  { name: 'URL', pattern: 'https?://[\\w.-]+(?:/[\\w./?%&=-]*)?', desc: 'HTTP/HTTPS 链接' },
  { name: 'IPv4地址', pattern: '\\b(?:\\d{1,3}\\.){3}\\d{1,3}\\b', desc: 'IPv4 地址格式' },
  { name: '中文', pattern: '[\\u4e00-\\u9fa5]+', desc: '中文字符匹配' },
  { name: '日期(YYYY-MM-DD)', pattern: '\\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\\d|3[01])', desc: '标准日期格式' },
  { name: '整数', pattern: '-?\\d+', desc: '正负整数' },
  { name: '浮点数', pattern: '-?\\d+\\.\\d+', desc: '带小数的数字' },
  { name: '十六进制颜色', pattern: '#(?:[0-9a-fA-F]{3}){1,2}\\b', desc: '#RGB 或 #RRGGBB' },
];

// 文本/JSON Diff 状态
const diffLeft = ref('');
const diffRight = ref('');
const diffMode = ref('text'); // text, json
const diffResult = ref([]);
const diffError = ref('');

// 代码美化工具状态
const codeBeautifyInput = ref('');
const codeBeautifyOutput = ref('');
const codeBeautifyLang = ref('html');
const codeBeautifyError = ref('');

// 代码压缩工具状态
const codeMinifyInput = ref('');
const codeMinifyOutput = ref('');
const codeMinifyLang = ref('html');
const codeMinifyError = ref('');
const codeMinifySizeBefore = ref(0);
const codeMinifySizeAfter = ref(0);

// 简易 Postman 状态
const postmanMethod = ref('GET');
const postmanUrl = ref('');
const postmanHeaders = ref([{ key: '', value: '' }]);
const postmanBodyType = ref('json');
const postmanBody = ref('');
const postmanResponse = ref(null);
const postmanLoading = ref(false);
const postmanError = ref('');

// WebSocket 工具状态
const wsUrl = ref('');
const wsConnected = ref(false);
const wsMessages = ref([]);
const wsSendMsg = ref('');
const wsStatus = ref('disconnected'); // disconnected, connecting, connected, error
const wsInstance = ref(null);

// 二维码生成/解码状态
const qrcodeText = ref('');
const qrcodeImageUrl = ref('');
const qrcodeError = ref('');
const qrcodeDecodeResult = ref('');

// 工具定义
const tools = {
  'js-beautify': {
    name: 'JS 解码/美化工具',
    desc: 'JavaScript 代码格式化、美化、压缩',
    icon: 'JS',
  },
  'jwt': {
    name: 'JWT 解码器',
    desc: 'JWT Token 解码与验证，类似 jwt.io',
    icon: '🔐',
  },
  'encode': {
    name: '信息编码转换',
    desc: 'Base64/URL/Hex/Unicode 编解码',
    icon: 'EN',
  },
  'timestamp': {
    name: '时间(戳)转换',
    desc: '时间戳与日期互转',
    icon: 'TS',
  },
  'base-convert': {
    name: '进制转换工具',
    desc: '2-36 进制互转',
    icon: '36',
  },
  'uuid': {
    name: 'UUID/ID 生成器',
    desc: 'UUID v4 批量生成',
    icon: 'ID',
  },
  'password': {
    name: '随机密码生成',
    desc: '安全密码随机生成',
    icon: 'PW',
  },
  'storage-unit': {
    name: '存储单位转换',
    desc: 'B/KB/MB/GB/TB/PB 存储单位换算',
    icon: 'BU',
  },
  'color': {
    name: '颜色转换工具',
    desc: 'HEX/RGB/HSL 颜色格式互转',
    icon: 'RGB',
  },
  'image-base64': {
    name: '图片转 Base64',
    desc: '图片上传与 Base64 编码互转',
    icon: '64',
  },
  'markdown': {
    name: 'Markdown 转换',
    desc: 'Markdown 编写与实时预览',
    icon: 'MD',
  },
  'crontab': {
    name: 'Crontab 工具',
    desc: 'Crontab 表达式生成与解析',
    icon: 'CR',
  },
  'regex': {
    name: '正则公式速查',
    desc: '正则表达式测试与常用速查',
    icon: 'RE',
  },
  'text-diff': {
    name: '文本/JSON Diff',
    desc: '文本对比、JSON 结构化比对',
    icon: '≠',
  },
  'code-beautify': {
    name: '代码美化工具',
    desc: 'HTML/CSS/JS/SQL 代码格式化',
    icon: 'CB',
  },
  'code-minify': {
    name: '代码压缩工具',
    desc: 'HTML/JS/CSS 代码压缩',
    icon: 'ZIP',
  },
  'postman': {
    name: '简易 Postman',
    desc: 'HTTP 接口请求调试工具',
    icon: 'API',
  },
  'websocket': {
    name: 'WebSocket 工具',
    desc: 'WebSocket 连接与消息调试',
    icon: 'WS',
  },
  'qrcode': {
    name: '二维码生成/解码',
    desc: '二维码生成与图片识别解码',
    icon: 'QR',
  },
};

const currentTool = computed(() => tools[toolId.value]);

// JS 美化函数
function beautifyJS() {
  if (!jsInput.value.trim()) {
    jsOutput.value = '';
    return;
  }

  try {
    jsError.value = '';
    // 简单的 JS 格式化
    let code = jsInput.value;

    // 处理 Unicode 转义
    code = code.replace(/\\u([0-9a-fA-F]{4})/g, (match, p1) => {
      return String.fromCharCode(parseInt(p1, 16));
    });

    // 处理十六进制转义
    code = code.replace(/\\x([0-9a-fA-F]{2})/g, (match, p1) => {
      return String.fromCharCode(parseInt(p1, 16));
    });

    // 简单的缩进格式化
    let indent = 0;
    let formatted = '';
    let inString = false;
    let stringChar = '';

    for (let i = 0; i < code.length; i++) {
      const char = code[i];
      const prevChar = i > 0 ? code[i - 1] : '';
      const nextChar = i < code.length - 1 ? code[i + 1] : '';

      // 处理字符串
      if ((char === '"' || char === "'" || char === '`') && prevChar !== '\\') {
        if (!inString) {
          inString = true;
          stringChar = char;
        } else if (char === stringChar) {
          inString = false;
        }
      }

      if (inString) {
        formatted += char;
        continue;
      }

      // 处理大括号
      if (char === '{') {
        formatted += ' {\n' + '  '.repeat(++indent);
      } else if (char === '}') {
        formatted = formatted.trimEnd();
        formatted += '\n' + '  '.repeat(--indent) + '}';
      } else if (char === ';') {
        formatted += ';\n' + '  '.repeat(indent);
      } else if (char === '\n') {
        formatted += '\n' + '  '.repeat(indent);
      } else {
        formatted += char;
      }
    }

    jsOutput.value = formatted;
  } catch (e) {
    jsError.value = '格式化失败: ' + e.message;
  }
}

// JS 压缩函数
function minifyJS() {
  if (!jsInput.value.trim()) {
    jsOutput.value = '';
    return;
  }

  try {
    jsError.value = '';
    let code = jsInput.value;
    // 移除多余空白和换行
    code = code.replace(/\s+/g, ' ');
    code = code.replace(/\s*{\s*/g, '{');
    code = code.replace(/\s*}\s*/g, '}');
    code = code.replace(/\s*;\s*/g, ';');
    code = code.replace(/\s*,\s*/g, ',');
    code = code.trim();
    jsOutput.value = code;
  } catch (e) {
    jsError.value = '压缩失败: ' + e.message;
  }
}

// JWT 解码函数
function decodeJWT() {
  if (!jwtInput.value.trim()) {
    jwtHeader.value = '';
    jwtPayload.value = '';
    jwtPayloadRaw.value = null;
    jwtSignature.value = '';
    jwtTimeInfo.value = [];
    return;
  }

  try {
    jwtError.value = '';
    jwtTimeInfo.value = [];
    const parts = jwtInput.value.split('.');

    if (parts.length !== 3) {
      jwtError.value = '无效的 JWT 格式，应该包含 3 部分（用 . 分隔）';
      return;
    }

    // 解码 Header
    try {
      const header = JSON.parse(atob(parts[0].replace(/-/g, '+').replace(/_/g, '/')));
      jwtHeader.value = JSON.stringify(header, null, 2);
    } catch (e) {
      jwtHeader.value = '解码失败: ' + e.message;
    }

    // 解码 Payload（保持原始数据不变）
    try {
      const payload = JSON.parse(atob(parts[1].replace(/-/g, '+').replace(/_/g, '/')));
      jwtPayloadRaw.value = payload;
      jwtPayload.value = JSON.stringify(payload, null, 2);

      // 提取时间相关信息到单独数组
      const now = Date.now() / 1000;
      const timeFields = [
        { key: 'iat', label: '签发时间 (Issued At)' },
        { key: 'exp', label: '过期时间 (Expiration)' },
        { key: 'nbf', label: '生效时间 (Not Before)' },
      ];

      timeFields.forEach(field => {
        if (payload[field.key]) {
          const timestamp = payload[field.key];
          const date = new Date(timestamp * 1000);
          const info = {
            label: field.label,
            timestamp: timestamp,
            datetime: date.toISOString(),
            localTime: date.toLocaleString('zh-CN'),
          };

          // 添加过期状态
          if (field.key === 'exp') {
            info.valid = timestamp > now ? '✅ 未过期' : '❌ 已过期';
          }
          if (field.key === 'nbf') {
            info.valid = timestamp <= now ? '✅ 已生效' : '⏳ 未生效';
          }

          jwtTimeInfo.value.push(info);
        }
      });
    } catch (e) {
      jwtPayload.value = '解码失败: ' + e.message;
    }

    // Signature
    jwtSignature.value = parts[2];

  } catch (e) {
    jwtError.value = '解码失败: ' + e.message;
  }
}

// 编码转换函数
function convertEncode() {
  if (!encodeInput.value) {
    encodeOutput.value = '';
    return;
  }

  try {
    encodeError.value = '';
    const input = encodeInput.value;
    const action = encodeAction.value;
    const mode = encodeMode.value;

    if (mode === 'base64') {
      if (action === 'encode') {
        encodeOutput.value = btoa(unescape(encodeURIComponent(input)));
      } else {
        encodeOutput.value = decodeURIComponent(escape(atob(input)));
      }
    } else if (mode === 'url') {
      if (action === 'encode') {
        encodeOutput.value = encodeURIComponent(input);
      } else {
        encodeOutput.value = decodeURIComponent(input);
      }
    } else if (mode === 'hex') {
      if (action === 'encode') {
        encodeOutput.value = Array.from(new TextEncoder().encode(input))
          .map(b => b.toString(16).padStart(2, '0'))
          .join('');
      } else {
        const hex = input.replace(/\s/g, '');
        const bytes = new Uint8Array(hex.length / 2);
        for (let i = 0; i < hex.length; i += 2) {
          bytes[i / 2] = parseInt(hex.substr(i, 2), 16);
        }
        encodeOutput.value = new TextDecoder().decode(bytes);
      }
    } else if (mode === 'unicode') {
      if (action === 'encode') {
        encodeOutput.value = Array.from(input)
          .map(c => '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0'))
          .join('');
      } else {
        encodeOutput.value = input.replace(/\\u([0-9a-fA-F]{4})/g, (match, p1) => {
          return String.fromCharCode(parseInt(p1, 16));
        });
      }
    }
  } catch (e) {
    encodeError.value = '转换失败: ' + e.message;
    encodeOutput.value = '';
  }
}

// 时间戳转换函数
function convertTimestamp() {
  try {
    if (tsMode.value === 'tsToDate') {
      const ts = parseInt(tsInput.value);
      if (isNaN(ts)) {
        tsResult.value = { error: '请输入有效的数字时间戳' };
        return;
      }
      const ms = tsUnit.value === 's' ? ts * 1000 : ts;
      const date = new Date(ms);
      if (isNaN(date.getTime())) {
        tsResult.value = { error: '无效的时间戳' };
        return;
      }
      tsResult.value = {
        local: date.toLocaleString('zh-CN', { hour12: false }),
        iso: date.toISOString(),
        utc: date.toUTCString(),
        date: date.toLocaleDateString('zh-CN'),
        time: date.toLocaleTimeString('zh-CN', { hour12: false }),
        year: date.getFullYear(),
        month: date.getMonth() + 1,
        day: date.getDate(),
        hour: date.getHours(),
        minute: date.getMinutes(),
        second: date.getSeconds(),
        dayOfWeek: ['日', '一', '二', '三', '四', '五', '六'][date.getDay()],
      };
    } else {
      const dateStr = tsDateInput.value;
      if (!dateStr) {
        tsResult.value = { error: '请输入日期时间' };
        return;
      }
      const date = new Date(dateStr);
      if (isNaN(date.getTime())) {
        tsResult.value = { error: '无效的日期格式' };
        return;
      }
      tsResult.value = {
        timestampS: Math.floor(date.getTime() / 1000),
        timestampMs: date.getTime(),
        iso: date.toISOString(),
      };
    }
  } catch (e) {
    tsResult.value = { error: '转换失败: ' + e.message };
  }
}

// 获取当前时间戳
function setCurrentTimestamp() {
  tsInput.value = Math.floor(Date.now() / 1000);
  convertTimestamp();
}

// 设置当前日期
function setCurrentDate() {
  const now = new Date();
  const pad = n => String(n).padStart(2, '0');
  tsDateInput.value = `${now.getFullYear()}-${pad(now.getMonth()+1)}-${pad(now.getDate())}T${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`;
  convertTimestamp();
}

// 进制转换函数
function convertBase() {
  if (!baseInput.value.trim()) {
    baseResult.value = '';
    return;
  }
  try {
    baseError.value = '';
    const num = parseInt(baseInput.value, baseFrom.value);
    if (isNaN(num)) {
      baseResult.value = '';
      baseError.value = `无效的 ${baseFrom.value} 进制数`;
      return;
    }
    baseResult.value = num.toString(baseTo.value).toUpperCase();
  } catch (e) {
    baseError.value = '转换失败: ' + e.message;
    baseResult.value = '';
  }
}

// UUID 生成函数
function generateUUID() {
  const results = [];
  for (let i = 0; i < uuidCount.value; i++) {
    let uuid = 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => {
      const r = secureRandom() * 16 | 0;
      const v = c === 'x' ? r : (r & 0x3 | 0x8);
      return v.toString(16);
    });
    if (!uuidWithHyphen.value) uuid = uuid.replace(/-/g, '');
    if (uuidUppercase.value) uuid = uuid.toUpperCase();
    results.push(uuid);
  }
  uuidResults.value = results;
}

// 安全随机数函数（使用 Web Crypto API 替代 Math.random）
function secureRandom() {
  const array = new Uint32Array(1);
  window.crypto.getRandomValues(array);
  return array[0] / (0xFFFFFFFF + 1);
}

// 密码生成函数
function generatePassword() {
  const upper = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
  const lower = 'abcdefghijklmnopqrstuvwxyz';
  const numbers = '0123456789';
  const symbols = '!@#$%^&*()_+-=[]{}|;:,.<>?';
  const ambiguous = 'Il1O0';

  let chars = '';
  if (pwUppercase.value) chars += upper;
  if (pwLowercase.value) chars += lower;
  if (pwNumbers.value) chars += numbers;
  if (pwSymbols.value) chars += symbols;
  if (pwExcludeAmbiguous.value) {
    chars = chars.split('').filter(c => !ambiguous.includes(c)).join('');
  }

  if (!chars) {
    toast('至少选择一种字符类型', 'bad');
    return;
  }

  const results = [];
  for (let i = 0; i < pwCount.value; i++) {
    let password = '';
    for (let j = 0; j < pwLength.value; j++) {
      password += chars.charAt(Math.floor(secureRandom() * chars.length));
    }
    results.push(password);
  }
  pwResults.value = results;
}

// 复制功能
function copyToClipboard(text) {
  navigator.clipboard.writeText(text).then(() => {
    toast('✅ 已复制到剪贴板');
  }).catch(() => {
    toast('❌ 复制失败');
  });
}

// 颜色转换函数
function hexToRgb(hex) {
  hex = hex.replace(/^#/, '');
  if (hex.length === 3) hex = hex.split('').map(c => c + c).join('');
  const num = parseInt(hex, 16);
  if (isNaN(num)) return null;
  return { r: (num >> 16) & 255, g: (num >> 8) & 255, b: num & 255 };
}

function rgbToHex(r, g, b) {
  return '#' + [r, g, b].map(c => Math.max(0, Math.min(255, Math.round(c))).toString(16).padStart(2, '0')).join('');
}

function rgbToHsl(r, g, b) {
  r /= 255; g /= 255; b /= 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b);
  let h, s, l = (max + min) / 2;
  if (max === min) { h = s = 0; }
  else {
    const d = max - min;
    s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
    switch (max) {
      case r: h = ((g - b) / d + (g < b ? 6 : 0)) / 6; break;
      case g: h = ((b - r) / d + 2) / 6; break;
      case b: h = ((r - g) / d + 4) / 6; break;
    }
  }
  return { h: Math.round(h * 360), s: Math.round(s * 100), l: Math.round(l * 100) };
}

function hslToRgb(h, s, l) {
  h /= 360; s /= 100; l /= 100;
  let r, g, b;
  if (s === 0) { r = g = b = l; }
  else {
    const hue2rgb = (p, q, t) => {
      if (t < 0) t += 1; if (t > 1) t -= 1;
      if (t < 1/6) return p + (q - p) * 6 * t;
      if (t < 1/2) return q;
      if (t < 2/3) return p + (q - p) * (2/3 - t) * 6;
      return p;
    };
    const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
    const p = 2 * l - q;
    r = hue2rgb(p, q, h + 1/3);
    g = hue2rgb(p, q, h);
    b = hue2rgb(p, q, h - 1/3);
  }
  return { r: Math.round(r * 255), g: Math.round(g * 255), b: Math.round(b * 255) };
}

function updateColorFromHex() {
  const rgb = hexToRgb(colorHex.value);
  if (!rgb) return;
  colorRgb.value = rgb;
  colorHsl.value = rgbToHsl(rgb.r, rgb.g, rgb.b);
}

function updateColorFromRgb() {
  const { r, g, b } = colorRgb.value;
  colorHex.value = rgbToHex(r, g, b);
  colorHsl.value = rgbToHsl(r, g, b);
}

function updateColorFromHsl() {
  const { h, s, l } = colorHsl.value;
  const rgb = hslToRgb(h, s, l);
  colorRgb.value = rgb;
  colorHex.value = rgbToHex(rgb.r, rgb.g, rgb.b);
}

const colorPreview = computed(() => {
  return colorHex.value;
});

// 图片转 Base64 函数
function handleImageFile(file) {
  if (!file || !file.type.startsWith('image/')) {
    toast('请选择图片文件', 'bad');
    return;
  }
  imageBase64File.value = file;
  imageBase64Info.value = {
    name: file.name,
    size: formatFileSize(file.size),
    type: file.type,
  };

  const reader = new FileReader();
  reader.onload = (e) => {
    imageBase64Preview.value = e.target.result;
    // Extract just the base64 data part
    imageBase64Result.value = e.target.result;
  };
  reader.readAsDataURL(file);
}

function formatFileSize(bytes) {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function handleImageDrop(e) {
  imageBase64Dragging.value = false;
  const file = e.dataTransfer?.files[0];
  if (file) handleImageFile(file);
}

function handleImageSelect(e) {
  const file = e.target?.files[0];
  if (file) handleImageFile(file);
}

function clearImageBase64() {
  imageBase64File.value = null;
  imageBase64Preview.value = '';
  imageBase64Result.value = '';
  imageBase64Info.value = { name: '', size: '', type: '' };
}

// ==================== 正则公式速查函数 ====================
function runRegexTest() {
  regexError.value = '';
  regexResults.value = [];
  if (!regexInput.value || !regexTestText.value) return;
  try {
    const re = new RegExp(regexInput.value, regexFlags.value);
    const text = regexTestText.value;
    const results = [];
    let match;
    if (regexFlags.value.includes('g')) {
      let count = 0;
      while ((match = re.exec(text)) !== null && count < 500) {
        const groups = {};
        if (match.groups) {
          for (const [k, v] of Object.entries(match.groups)) {
            groups[k] = v;
          }
        }
        for (let i = 1; i < match.length; i++) {
          groups[`$${i}`] = match[i];
        }
        results.push({
          match: match[0],
          index: match.index,
          end: match.index + match[0].length,
          groups,
          hasGroups: match.length > 1 || match.groups,
        });
        if (!match[0]) re.lastIndex++;
        count++;
      }
    } else {
      match = re.exec(text);
      if (match) {
        const groups = {};
        if (match.groups) {
          for (const [k, v] of Object.entries(match.groups)) {
            groups[k] = v;
          }
        }
        for (let i = 1; i < match.length; i++) {
          groups[`$${i}`] = match[i];
        }
        results.push({
          match: match[0],
          index: match.index,
          end: match.index + match[0].length,
          groups,
          hasGroups: match.length > 1 || match.groups,
        });
      }
    }
    regexResults.value = results;
  } catch (e) {
    regexError.value = '正则表达式错误: ' + e.message;
  }
}

function applyRegexPreset(preset) {
  regexInput.value = preset.pattern;
  runRegexTest();
}

function toggleRegexFlag(flag) {
  const current = regexFlags.value;
  if (current.includes(flag)) {
    regexFlags.value = current.replace(new RegExp(flag, 'g'), '');
  } else {
    regexFlags.value = current + flag;
  }
}

// 计算高亮 HTML 片段（用于正则匹配结果高亮）
const regexHighlightedHtml = computed(() => {
  if (!regexTestText.value || regexResults.value.length === 0) {
    return escapeHtml(regexTestText.value);
  }
  const text = regexTestText.value;
  const sorted = [...regexResults.value].sort((a, b) => a.index - b.index);
  let html = '';
  let lastIdx = 0;
  for (const r of sorted) {
    if (r.index < lastIdx) continue; // skip overlapping
    html += escapeHtml(text.slice(lastIdx, r.index));
    html += `<mark class="regex-highlight">${escapeHtml(r.match)}</mark>`;
    lastIdx = r.index + r.match.length;
  }
  html += escapeHtml(text.slice(lastIdx));
  return html;
});

function escapeHtml(str) {
  if (!str) return '';
  return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

// ==================== 文本/JSON Diff 函数 ====================
function computeDiff() {
  diffError.value = '';
  diffResult.value = [];
  let leftText = diffLeft.value;
  let rightText = diffRight.value;

  if (diffMode.value === 'json') {
    try {
      if (leftText.trim()) leftText = JSON.stringify(JSON.parse(leftText), null, 2);
    } catch (e) {
      diffError.value = '左侧 JSON 格式错误: ' + e.message;
      return;
    }
    try {
      if (rightText.trim()) rightText = JSON.stringify(JSON.parse(rightText), null, 2);
    } catch (e) {
      diffError.value = '右侧 JSON 格式错误: ' + e.message;
      return;
    }
  }

  const leftLines = leftText.split('\n');
  const rightLines = rightText.split('\n');
  const maxLen = Math.max(leftLines.length, rightLines.length);
  const result = [];

  // Simple LCS-based diff
  const lcs = computeLCS(leftLines, rightLines);
  let li = 0, ri = 0, lcsI = 0;
  while (li < leftLines.length || ri < rightLines.length) {
    if (lcsI < lcs.length && li < leftLines.length && leftLines[li] === lcs[lcsI] &&
        ri < rightLines.length && rightLines[ri] === lcs[lcsI]) {
      result.push({ type: 'equal', left: leftLines[li], right: rightLines[ri], lineNum: li + 1 });
      li++; ri++; lcsI++;
    } else if (lcsI < lcs.length && ri < rightLines.length && rightLines[ri] === lcs[lcsI]) {
      result.push({ type: 'removed', left: leftLines[li], right: '', lineNum: li + 1 });
      li++;
    } else if (lcsI < lcs.length && li < leftLines.length && leftLines[li] === lcs[lcsI]) {
      result.push({ type: 'added', left: '', right: rightLines[ri], lineNum: ri + 1 });
      ri++;
    } else {
      result.push({ type: 'modified', left: leftLines[li] || '', right: rightLines[ri] || '', lineNum: Math.max(li, ri) + 1 });
      li++; ri++;
    }
  }
  diffResult.value = result;
}

function computeLCS(a, b) {
  const m = a.length, n = b.length;
  const dp = Array(m + 1).fill(null).map(() => Array(n + 1).fill(0));
  for (let i = 1; i <= m; i++) {
    for (let j = 1; j <= n; j++) {
      if (a[i-1] === b[j-1]) dp[i][j] = dp[i-1][j-1] + 1;
      else dp[i][j] = Math.max(dp[i-1][j], dp[i][j-1]);
    }
  }
  const result = [];
  let i = m, j = n;
  while (i > 0 && j > 0) {
    if (a[i-1] === b[j-1]) { result.unshift(a[i-1]); i--; j--; }
    else if (dp[i-1][j] > dp[i][j-1]) i--;
    else j--;
  }
  return result;
}

// ==================== 代码美化工具函数 ====================
function beautifyCode() {
  codeBeautifyError.value = '';
  if (!codeBeautifyInput.value.trim()) {
    codeBeautifyOutput.value = '';
    return;
  }
  try {
    const lang = codeBeautifyLang.value;
    const input = codeBeautifyInput.value;
    if (lang === 'html') {
      codeBeautifyOutput.value = formatHtml(input);
    } else if (lang === 'css') {
      codeBeautifyOutput.value = formatCss(input);
    } else if (lang === 'js') {
      codeBeautifyOutput.value = formatJs(input);
    } else if (lang === 'sql') {
      codeBeautifyOutput.value = formatSql(input);
    }
  } catch (e) {
    codeBeautifyError.value = '美化失败: ' + e.message;
  }
}

function formatHtml(html) {
  let indent = 0;
  const lines = html.replace(/>\s*</g, '>\n<').split('\n');
  const result = [];
  const selfClosing = /^<(area|base|br|col|embed|hr|img|input|link|meta|param|source|track|wbr)\b/i;
  const closing = /^<\//;
  const opening = /^<[a-zA-Z]/;
  for (let line of lines) {
    line = line.trim();
    if (!line) continue;
    if (closing.test(line)) indent = Math.max(0, indent - 1);
    result.push('  '.repeat(indent) + line);
    if (opening.test(line) && !selfClosing.test(line) && !closing.test(line) && !line.endsWith('/>')) {
      indent++;
    }
  }
  return result.join('\n');
}

function formatCss(css) {
  let result = css.replace(/\s*{\s*/g, ' {\n  ');
  result = result.replace(/;\s*/g, ';\n  ');
  result = result.replace(/\s*}\s*/g, '\n}\n\n');
  result = result.replace(/\n  \n/g, '\n');
  return result.trim();
}

function formatJs(js) {
  // reuse simple JS formatter
  let code = js;
  let indent = 0;
  let formatted = '';
  let inString = false;
  let stringChar = '';
  for (let i = 0; i < code.length; i++) {
    const char = code[i];
    const prevChar = i > 0 ? code[i - 1] : '';
    if ((char === '"' || char === "'" || char === '`') && prevChar !== '\\') {
      if (!inString) { inString = true; stringChar = char; }
      else if (char === stringChar) { inString = false; }
    }
    if (inString) { formatted += char; continue; }
    if (char === '{') formatted += ' {\n' + '  '.repeat(++indent);
    else if (char === '}') { formatted = formatted.trimEnd(); formatted += '\n' + '  '.repeat(--indent) + '}'; }
    else if (char === ';') formatted += ';\n' + '  '.repeat(indent);
    else if (char === '\n') formatted += '\n' + '  '.repeat(indent);
    else formatted += char;
  }
  return formatted;
}

function formatSql(sql) {
  const keywords = ['SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'INSERT', 'INTO', 'VALUES', 'UPDATE', 'SET', 'DELETE', 'CREATE', 'TABLE', 'ALTER', 'DROP', 'JOIN', 'LEFT', 'RIGHT', 'INNER', 'OUTER', 'ON', 'GROUP BY', 'ORDER BY', 'HAVING', 'LIMIT', 'OFFSET', 'UNION', 'AS', 'IN', 'NOT', 'NULL', 'IS', 'LIKE', 'BETWEEN', 'EXISTS', 'CASE', 'WHEN', 'THEN', 'ELSE', 'END', 'ASC', 'DESC'];
  let result = sql;
  const majorKeywords = ['SELECT', 'FROM', 'WHERE', 'AND', 'OR', 'JOIN', 'LEFT JOIN', 'RIGHT JOIN', 'INNER JOIN', 'OUTER JOIN', 'ON', 'GROUP BY', 'ORDER BY', 'HAVING', 'LIMIT', 'INSERT INTO', 'VALUES', 'UPDATE', 'SET', 'DELETE FROM'];
  for (const kw of majorKeywords) {
    const re = new RegExp('\\b' + kw.replace(/ /g, '\\s+') + '\\b', 'gi');
    result = result.replace(re, '\n' + kw);
  }
  // uppercase all keywords
  for (const kw of keywords) {
    const re = new RegExp('\\b' + kw.replace(/ /g, '\\s+') + '\\b', 'g');
    result = result.replace(re, kw);
  }
  return result.trim();
}

// ==================== 代码压缩工具函数 ====================
function minifyCode() {
  codeMinifyError.value = '';
  if (!codeMinifyInput.value.trim()) {
    codeMinifyOutput.value = '';
    codeMinifySizeBefore.value = 0;
    codeMinifySizeAfter.value = 0;
    return;
  }
  try {
    const input = codeMinifyInput.value;
    codeMinifySizeBefore.value = new Blob([input]).size;
    const lang = codeMinifyLang.value;
    let result = input;
    if (lang === 'html') {
      result = input.replace(/<!--[\s\S]*?-->/g, '')
        .replace(/\s+/g, ' ')
        .replace(/>\s+</g, '><')
        .trim();
    } else if (lang === 'js') {
      result = input.replace(/\/\/.*$/gm, '')
        .replace(/\/\*[\s\S]*?\*\//g, '')
        .replace(/\s+/g, ' ')
        .replace(/\s*{\s*/g, '{')
        .replace(/\s*}\s*/g, '}')
        .replace(/\s*;\s*/g, ';')
        .replace(/\s*,\s*/g, ',')
        .replace(/\s*=\s*/g, '=')
        .trim();
    } else if (lang === 'css') {
      result = input.replace(/\/\*[\s\S]*?\*\//g, '')
        .replace(/\s+/g, ' ')
        .replace(/\s*{\s*/g, '{')
        .replace(/\s*}\s*/g, '}')
        .replace(/\s*;\s*/g, ';')
        .replace(/\s*:\s*/g, ':')
        .replace(/\s*,\s*/g, ',')
        .trim();
    }
    codeMinifyOutput.value = result;
    codeMinifySizeAfter.value = new Blob([result]).size;
  } catch (e) {
    codeMinifyError.value = '压缩失败: ' + e.message;
  }
}

// ==================== 简易 Postman 函数 ====================
function addPostmanHeader() {
  postmanHeaders.value.push({ key: '', value: '' });
}

function removePostmanHeader(idx) {
  postmanHeaders.value.splice(idx, 1);
  if (postmanHeaders.value.length === 0) postmanHeaders.value.push({ key: '', value: '' });
}

async function sendPostmanRequest() {
  postmanError.value = '';
  postmanResponse.value = null;
  if (!postmanUrl.value.trim()) {
    postmanError.value = '请输入请求 URL';
    return;
  }
  postmanLoading.value = true;
  const startTime = performance.now();
  try {
    const headers = {};
    for (const h of postmanHeaders.value) {
      if (h.key.trim()) headers[h.key.trim()] = h.value;
    }
    const opts = { method: postmanMethod.value, headers };
    if (['POST', 'PUT', 'PATCH'].includes(postmanMethod.value) && postmanBody.value.trim()) {
      if (postmanBodyType.value === 'json') {
        opts.headers['Content-Type'] = 'application/json';
        opts.body = postmanBody.value;
      } else {
        opts.headers['Content-Type'] = 'application/x-www-form-urlencoded';
        opts.body = postmanBody.value;
      }
    }
    const resp = await fetch(postmanUrl.value, opts);
    const endTime = performance.now();
    const contentType = resp.headers.get('content-type') || '';
    let body = await resp.text();
    let parsedBody = body;
    if (contentType.includes('json')) {
      try { parsedBody = JSON.stringify(JSON.parse(body), null, 2); } catch (e) { /* keep raw */ }
    }
    postmanResponse.value = {
      status: resp.status,
      statusText: resp.statusText,
      time: Math.round(endTime - startTime),
      size: new Blob([body]).size,
      headers: Object.fromEntries(resp.headers.entries()),
      body: parsedBody,
      contentType,
    };
  } catch (e) {
    if (e.message.includes('Failed to fetch') || e.message.includes('CORS')) {
      postmanError.value = '请求失败：可能是浏览器的 CORS 跨域限制导致。建议：1) 目标服务器需要配置 CORS 响应头；2) 使用后端代理转发请求。';
    } else {
      postmanError.value = '请求失败: ' + e.message;
    }
  } finally {
    postmanLoading.value = false;
  }
}

// ==================== WebSocket 工具函数 ====================
function wsConnect() {
  if (!wsUrl.value.trim()) {
    toast('请输入 WebSocket URL', 'bad');
    return;
  }
  wsDisconnect(); // cleanup any existing
  wsStatus.value = 'connecting';
  wsMessages.value = [];
  try {
    const ws = new WebSocket(wsUrl.value);
    wsInstance.value = ws;

    ws.onopen = () => {
      wsStatus.value = 'connected';
      wsConnected.value = true;
      wsMessages.value.push({
        type: 'system',
        content: '连接已建立',
        time: new Date().toLocaleTimeString(),
      });
    };

    ws.onmessage = (event) => {
      wsMessages.value.push({
        type: 'received',
        content: event.data,
        time: new Date().toLocaleTimeString(),
      });
    };

    ws.onerror = () => {
      wsStatus.value = 'error';
      wsConnected.value = false;
      wsMessages.value.push({
        type: 'system',
        content: '连接发生错误，请检查 URL 是否正确或目标服务是否可用',
        time: new Date().toLocaleTimeString(),
      });
    };

    ws.onclose = (event) => {
      wsStatus.value = 'disconnected';
      wsConnected.value = false;
      wsInstance.value = null;
      const reasonText = event.reason ? `，原因: ${event.reason}` : '';
      const wasClean = event.wasClean ? '正常关闭' : '异常断开';
      wsMessages.value.push({
        type: 'system',
        content: `连接已断开 (${wasClean}, code: ${event.code}${reasonText})`,
        time: new Date().toLocaleTimeString(),
      });
    };
  } catch (e) {
    wsStatus.value = 'error';
    toast('WebSocket 连接失败: ' + e.message, 'bad');
  }
}

function wsDisconnect() {
  if (wsInstance.value) {
    wsInstance.value.close();
    wsInstance.value = null;
    wsConnected.value = false;
    wsStatus.value = 'disconnected';
    wsMessages.value.push({
      type: 'system',
      content: '已主动断开连接',
      time: new Date().toLocaleTimeString(),
    });
  }
}

function wsSend() {
  if (!wsConnected.value || !wsInstance.value) {
    toast('未连接到 WebSocket', 'bad');
    return;
  }
  if (!wsSendMsg.value) return;
  wsInstance.value.send(wsSendMsg.value);
  wsMessages.value.push({
    type: 'sent',
    content: wsSendMsg.value,
    time: new Date().toLocaleTimeString(),
  });
  wsSendMsg.value = '';
}

function wsClearMessages() {
  wsMessages.value = [];
}

// ==================== 二维码生成/解码函数 ====================
function generateQrcode() {
  qrcodeError.value = '';
  qrcodeImageUrl.value = '';
  if (!qrcodeText.value.trim()) {
    qrcodeError.value = '请输入要生成二维码的文本';
    return;
  }
  // Use qrcode.js from CDN (window.QRCode)
  try {
    if (typeof window.QRCode === 'undefined' && typeof window.qrcode === 'undefined') {
      // Fallback: use a free API
      qrcodeImageUrl.value = `https://api.qrserver.com/v1/create-qr-code/?size=256x256&data=${encodeURIComponent(qrcodeText.value)}`;
      return;
    }
    const QR = window.QRCode || window.qrcode;
    if (QR && typeof QR.toDataURL === 'function') {
      QR.toDataURL(qrcodeText.value, { width: 256, margin: 2 }, (err, url) => {
        if (err) {
          qrcodeError.value = '生成失败: ' + err;
        } else {
          qrcodeImageUrl.value = url;
        }
      });
    } else {
      // Fallback
      qrcodeImageUrl.value = `https://api.qrserver.com/v1/create-qr-code/?size=256x256&data=${encodeURIComponent(qrcodeText.value)}`;
    }
  } catch (e) {
    qrcodeError.value = '生成失败: ' + e.message;
    qrcodeImageUrl.value = `https://api.qrserver.com/v1/create-qr-code/?size=256x256&data=${encodeURIComponent(qrcodeText.value)}`;
  }
}

function decodeQrcodeFromFile(e) {
  qrcodeDecodeResult.value = '';
  qrcodeError.value = '';
  const file = e.target?.files?.[0];
  if (!file) return;
  if (!file.type.startsWith('image/')) {
    qrcodeError.value = '请选择图片文件';
    return;
  }
  // Use jsQR or browser BarcodeDetector if available
  const reader = new FileReader();
  reader.onload = async (ev) => {
    const dataUrl = ev.target.result;
    // Try BarcodeDetector API first
    if ('BarcodeDetector' in window) {
      try {
        const detector = new BarcodeDetector({ formats: ['qr_code'] });
        const img = new Image();
        img.src = dataUrl;
        await new Promise((resolve, reject) => {
          img.onload = resolve;
          img.onerror = reject;
        });
        const barcodes = await detector.detect(img);
        if (barcodes.length > 0) {
          qrcodeDecodeResult.value = barcodes[0].rawValue;
          return;
        }
      } catch (err) {
        // fall through
      }
    }
    qrcodeDecodeResult.value = '解码失败：浏览器不支持 BarcodeDetector API，请尝试使用 Chrome/Edge 最新版。';
  };
  reader.readAsDataURL(file);
}

// 初始化
watch(toolId, (newId) => {
  if (newId === 'jwt') {
    decodeJWT();
  }
}, { immediate: true });

watch(jwtInput, () => {
  if (toolId.value === 'jwt') {
    decodeJWT();
  }
});

// 编码转换自动执行
watch([encodeInput, encodeMode, encodeAction], () => {
  if (toolId.value === 'encode') {
    convertEncode();
  }
});

// 时间戳转换自动执行
watch([tsInput, tsMode, tsUnit], () => {
  if (toolId.value === 'timestamp' && tsMode.value === 'tsToDate') {
    convertTimestamp();
  }
});
watch(tsDateInput, () => {
  if (toolId.value === 'timestamp' && tsMode.value === 'dateToTs') {
    convertTimestamp();
  }
});

// 进制转换自动执行
watch([baseInput, baseFrom, baseTo], () => {
  if (toolId.value === 'base-convert') {
    convertBase();
  }
});

// UUID/密码生成器 - 当工具打开时自动生成
watch(toolId, (newId) => {
  if (newId === 'uuid') generateUUID();
  if (newId === 'password') generatePassword();
  if (newId === 'color') updateColorFromHex();
});

// 颜色转换自动执行 - 使用标志位防止循环更新
let colorUpdating = false;
watch(colorHex, () => {
  if (colorUpdating || toolId.value !== 'color') return;
  colorUpdating = true;
  updateColorFromHex();
  nextTick(() => { colorUpdating = false; });
});
watch(() => colorRgb.value, () => {
  if (colorUpdating || toolId.value !== 'color') return;
  colorUpdating = true;
  updateColorFromRgb();
  nextTick(() => { colorUpdating = false; });
}, { deep: true });
watch(() => colorHsl.value, () => {
  if (colorUpdating || toolId.value !== 'color') return;
  colorUpdating = true;
  updateColorFromHsl();
  nextTick(() => { colorUpdating = false; });
}, { deep: true });

// 正则表达式自动执行
watch([regexInput, regexTestText, regexFlags], () => {
  if (toolId.value === 'regex') runRegexTest();
});

// 文本 Diff 自动执行
watch([diffLeft, diffRight, diffMode], () => {
  if (toolId.value === 'text-diff') computeDiff();
});

// 代码美化自动执行
watch([codeBeautifyInput, codeBeautifyLang], () => {
  if (toolId.value === 'code-beautify') beautifyCode();
});

// 代码压缩自动执行
watch([codeMinifyInput, codeMinifyLang], () => {
  if (toolId.value === 'code-minify') minifyCode();
});
</script>

<template>
  <div class="page tool-detail-page">
    <PageHead
      :title="currentTool?.name || '工具详情'"
      :subtitle="currentTool?.desc || ''"
    >
      <button class="btn btn-ghost" @click="router.push('/toolbox')">← 返回工具箱</button>
    </PageHead>

    <!-- JS 解码工具 -->
    <div v-if="toolId === 'js-beautify'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>输入 JavaScript 代码</h3>
          <div class="section-actions">
            <button class="btn btn-sm btn-primary" @click="beautifyJS">🎨 美化</button>
            <button class="btn btn-sm btn-primary" @click="minifyJS">📦 压缩</button>
            <button class="btn btn-sm btn-ghost" @click="jsInput = ''">清空</button>
          </div>
        </div>
        <textarea
          v-model="jsInput"
          class="code-input"
          placeholder="粘贴 JavaScript 代码..."
          rows="12"
        ></textarea>
      </div>

      <div v-if="jsError" class="error-message">{{ jsError }}</div>

      <div v-if="jsOutput" class="tool-section">
        <div class="section-header">
          <h3>输出结果</h3>
          <button class="btn btn-sm btn-ghost" @click="copyToClipboard(jsOutput)">📋 复制</button>
        </div>
        <pre class="code-output">{{ jsOutput }}</pre>
      </div>
    </div>

    <!-- JWT 解码工具 -->
    <div v-if="toolId === 'jwt'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>🔐 Encoded JWT Token</h3>
          <button class="btn btn-sm btn-ghost" @click="jwtInput = ''">清空</button>
        </div>
        <textarea
          v-model="jwtInput"
          class="code-input jwt-input"
          placeholder="粘贴 JWT Token..."
          rows="4"
        ></textarea>
      </div>

      <div v-if="jwtError" class="error-message">{{ jwtError }}</div>

      <div class="jwt-sections">
        <!-- Header -->
        <div class="jwt-part header-part">
          <div class="section-header">
            <h3>
              <span class="jwt-label header-label">HEADER</span>
              ALGORITHM & TOKEN TYPE
            </h3>
            <button class="btn btn-sm btn-ghost" @click="copyToClipboard(jwtHeader)">📋 复制</button>
          </div>
          <pre class="code-output">{{ jwtHeader }}</pre>
        </div>

        <!-- Payload -->
        <div class="jwt-part payload-part">
          <div class="section-header">
            <h3>
              <span class="jwt-label payload-label">PAYLOAD</span>
              DATA
            </h3>
            <button class="btn btn-sm btn-ghost" @click="copyToClipboard(jwtPayload)">📋 复制</button>
          </div>
          <pre class="code-output">{{ jwtPayload }}</pre>
        </div>

        <!-- Signature -->
        <div class="jwt-part signature-part">
          <div class="section-header">
            <h3>
              <span class="jwt-label signature-label">SIGNATURE</span>
              VERIFY SIGNATURE
            </h3>
            <button class="btn btn-sm btn-ghost" @click="copyToClipboard(jwtSignature)">📋 复制</button>
          </div>
          <pre class="code-output signature-output">{{ jwtSignature }}</pre>
        </div>

        <!-- 时间信息（放在最下面） -->
        <div v-if="jwtTimeInfo.length > 0" class="jwt-part time-part">
          <div class="section-header">
            <h3>
              <span class="jwt-label time-label">TIME</span>
              时间信息解析
            </h3>
          </div>
          <div class="time-info-grid">
            <div v-for="info in jwtTimeInfo" :key="info.label" class="time-info-item">
              <div class="time-info-label">{{ info.label }}</div>
              <div class="time-info-value">
                <span class="time-timestamp">{{ info.timestamp }}</span>
                <span class="time-datetime">{{ info.localTime }}</span>
              </div>
              <div v-if="info.valid" class="time-status" :class="{ 'valid': info.valid.includes('✅'), 'invalid': info.valid.includes('❌'), 'pending': info.valid.includes('⏳') }">
                {{ info.valid }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 编码转换工具 -->
    <div v-if="toolId === 'encode'" class="tool-container">
      <!-- 控制选项 -->
      <div class="tool-section">
        <div class="section-header">
          <h3>编码选项</h3>
        </div>
        <div class="encode-options">
          <div class="option-group">
            <label>编码方式：</label>
            <div class="option-buttons">
              <button
                class="btn btn-sm"
                :class="{ 'btn-primary': encodeMode === 'base64', 'btn-ghost': encodeMode !== 'base64' }"
                @click="encodeMode = 'base64'"
              >Base64</button>
              <button
                class="btn btn-sm"
                :class="{ 'btn-primary': encodeMode === 'url', 'btn-ghost': encodeMode !== 'url' }"
                @click="encodeMode = 'url'"
              >URL</button>
              <button
                class="btn btn-sm"
                :class="{ 'btn-primary': encodeMode === 'hex', 'btn-ghost': encodeMode !== 'hex' }"
                @click="encodeMode = 'hex'"
              >Hex</button>
              <button
                class="btn btn-sm"
                :class="{ 'btn-primary': encodeMode === 'unicode', 'btn-ghost': encodeMode !== 'unicode' }"
                @click="encodeMode = 'unicode'"
              >Unicode</button>
            </div>
          </div>
          <div class="option-group">
            <label>操作：</label>
            <div class="option-buttons">
              <button
                class="btn btn-sm"
                :class="{ 'btn-primary': encodeAction === 'encode', 'btn-ghost': encodeAction !== 'encode' }"
                @click="encodeAction = 'encode'"
              >编码 →</button>
              <button
                class="btn btn-sm"
                :class="{ 'btn-primary': encodeAction === 'decode', 'btn-ghost': encodeAction !== 'decode' }"
                @click="encodeAction = 'decode'"
              >← 解码</button>
            </div>
          </div>
        </div>
      </div>

      <!-- 输入区域 -->
      <div class="tool-section">
        <div class="section-header">
          <h3>输入</h3>
          <button class="btn btn-sm btn-ghost" @click="encodeInput = ''">清空</button>
        </div>
        <textarea
          v-model="encodeInput"
          class="code-input"
          :placeholder="encodeAction === 'encode' ? '输入要编码的文本...' : '输入要解码的内容...'"
          rows="6"
        ></textarea>
      </div>

      <!-- 错误信息 -->
      <div v-if="encodeError" class="error-message">{{ encodeError }}</div>

      <!-- 输出区域 -->
      <div class="tool-section">
        <div class="section-header">
          <h3>输出</h3>
          <button class="btn btn-sm btn-ghost" @click="copyToClipboard(encodeOutput)">📋 复制</button>
        </div>
        <pre class="code-output">{{ encodeOutput || '（输出将显示在这里）' }}</pre>
      </div>

      <!-- 说明 -->
      <div class="tool-section">
        <div class="section-header">
          <h3>📖 说明</h3>
        </div>
        <div class="encode-help">
          <div v-if="encodeMode === 'base64'">
            <p><strong>Base64</strong> 是一种将二进制数据编码为 ASCII 字符串的方法，常用于在文本协议中传输二进制数据。</p>
            <p class="example"><strong>示例：</strong>"Hello" → "SGVsbG8="</p>
          </div>
          <div v-if="encodeMode === 'url'">
            <p><strong>URL 编码</strong> 将特殊字符转换为 % 加十六进制数的格式，用于 URL 中传输参数。</p>
            <p class="example"><strong>示例：</strong>"你好" → "%E4%BD%A0%E5%A5%BD"</p>
          </div>
          <div v-if="encodeMode === 'hex'">
            <p><strong>Hex 编码</strong> 将每个字节转换为两位十六进制数表示。</p>
            <p class="example"><strong>示例：</strong>"AB" → "4142"</p>
          </div>
          <div v-if="encodeMode === 'unicode'">
            <p><strong>Unicode 编码</strong> 将字符转换为 \uXXXX 格式的 Unicode 转义序列。</p>
            <p class="example"><strong>示例：</strong>"中" → "中"</p>
          </div>
        </div>
      </div>
    </div>

    <!-- 时间戳转换工具 -->
    <div v-if="toolId === 'timestamp'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>转换方向</h3>
        </div>
        <div class="encode-options">
          <div class="option-buttons">
            <button class="btn btn-sm" :class="{ 'btn-primary': tsMode === 'tsToDate', 'btn-ghost': tsMode !== 'tsToDate' }" @click="tsMode = 'tsToDate'">时间戳 → 日期</button>
            <button class="btn btn-sm" :class="{ 'btn-primary': tsMode === 'dateToTs', 'btn-ghost': tsMode !== 'dateToTs' }" @click="tsMode = 'dateToTs'">日期 → 时间戳</button>
          </div>
        </div>
      </div>

      <!-- 时间戳转日期 -->
      <template v-if="tsMode === 'tsToDate'">
        <div class="tool-section">
          <div class="section-header">
            <h3>时间戳</h3>
            <div class="section-actions">
              <button class="btn btn-sm btn-ghost" @click="setCurrentTimestamp">🕐 当前</button>
            </div>
          </div>
          <div class="encode-options">
            <div class="option-group">
              <div class="option-buttons">
                <button class="btn btn-sm" :class="{ 'btn-primary': tsUnit === 's', 'btn-ghost': tsUnit !== 's' }" @click="tsUnit = 's'">秒 (s)</button>
                <button class="btn btn-sm" :class="{ 'btn-primary': tsUnit === 'ms', 'btn-ghost': tsUnit !== 'ms' }" @click="tsUnit = 'ms'">毫秒 (ms)</button>
              </div>
            </div>
          </div>
          <input v-model="tsInput" type="text" class="code-input" style="margin-top: 12px;" placeholder="输入时间戳..." />
        </div>

        <div v-if="tsResult.error" class="error-message">{{ tsResult.error }}</div>

        <div v-if="!tsResult.error && tsResult.local" class="tool-section">
          <div class="section-header">
            <h3>转换结果</h3>
          </div>
          <div class="ts-result-grid">
            <div class="ts-result-item">
              <span class="ts-label">本地时间</span>
              <span class="ts-value highlight">{{ tsResult.local }}</span>
            </div>
            <div class="ts-result-item">
              <span class="ts-label">ISO 8601</span>
              <span class="ts-value mono">{{ tsResult.iso }}</span>
            </div>
            <div class="ts-result-item">
              <span class="ts-label">UTC</span>
              <span class="ts-value mono">{{ tsResult.utc }}</span>
            </div>
            <div class="ts-result-item">
              <span class="ts-label">日期</span>
              <span class="ts-value">{{ tsResult.date }}</span>
            </div>
            <div class="ts-result-item">
              <span class="ts-label">时间</span>
              <span class="ts-value">{{ tsResult.time }}</span>
            </div>
            <div class="ts-result-item">
              <span class="ts-label">星期</span>
              <span class="ts-value">{{ tsResult.dayOfWeek }}</span>
            </div>
            <div class="ts-result-item">
              <span class="ts-label">年/月/日</span>
              <span class="ts-value">{{ tsResult.year }} / {{ tsResult.month }} / {{ tsResult.day }}</span>
            </div>
            <div class="ts-result-item">
              <span class="ts-label">时:分:秒</span>
              <span class="ts-value">{{ tsResult.hour }} : {{ tsResult.minute }} : {{ tsResult.second }}</span>
            </div>
          </div>
        </div>
      </template>

      <!-- 日期转时间戳 -->
      <template v-if="tsMode === 'dateToTs'">
        <div class="tool-section">
          <div class="section-header">
            <h3>日期时间</h3>
            <div class="section-actions">
              <button class="btn btn-sm btn-ghost" @click="setCurrentDate">🕐 当前</button>
            </div>
          </div>
          <input v-model="tsDateInput" type="datetime-local" step="1" class="code-input" style="margin-top: 4px;" />
        </div>

        <div v-if="tsResult.error" class="error-message">{{ tsResult.error }}</div>

        <div v-if="!tsResult.error && tsResult.timestampS" class="tool-section">
          <div class="section-header">
            <h3>转换结果</h3>
          </div>
          <div class="ts-result-grid">
            <div class="ts-result-item">
              <span class="ts-label">时间戳 (秒)</span>
              <span class="ts-value highlight mono">{{ tsResult.timestampS }}</span>
            </div>
            <div class="ts-result-item">
              <span class="ts-label">时间戳 (毫秒)</span>
              <span class="ts-value mono">{{ tsResult.timestampMs }}</span>
            </div>
            <div class="ts-result-item">
              <span class="ts-label">ISO 8601</span>
              <span class="ts-value mono">{{ tsResult.iso }}</span>
            </div>
          </div>
        </div>
      </template>
    </div>

    <!-- 进制转换工具 -->
    <div v-if="toolId === 'base-convert'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>进制选项</h3>
        </div>
        <div class="encode-options">
          <div class="option-group">
            <label>从</label>
            <select v-model.number="baseFrom" class="code-input" style="width: auto; min-width: 140px; padding: 6px 10px;">
              <option :value="2">2 进制 (Binary)</option>
              <option :value="3">3 进制</option>
              <option :value="8">8 进制 (Octal)</option>
              <option :value="10">10 进制 (Decimal)</option>
              <option :value="16">16 进制 (Hex)</option>
              <option :value="32">32 进制</option>
              <option :value="36">36 进制</option>
            </select>
          </div>
          <div class="option-group">
            <label>转换到</label>
            <select v-model.number="baseTo" class="code-input" style="width: auto; min-width: 140px; padding: 6px 10px;">
              <option :value="2">2 进制 (Binary)</option>
              <option :value="3">3 进制</option>
              <option :value="8">8 进制 (Octal)</option>
              <option :value="10">10 进制 (Decimal)</option>
              <option :value="16">16 进制 (Hex)</option>
              <option :value="32">32 进制</option>
              <option :value="36">36 进制</option>
            </select>
          </div>
        </div>
      </div>

      <div class="tool-section">
        <div class="section-header">
          <h3>输入 ({{ baseFrom }} 进制)</h3>
          <button class="btn btn-sm btn-ghost" @click="baseInput = ''">清空</button>
        </div>
        <input v-model="baseInput" type="text" class="code-input" placeholder="输入要转换的数字..." />
      </div>

      <div v-if="baseError" class="error-message">{{ baseError }}</div>

      <div class="tool-section">
        <div class="section-header">
          <h3>输出 ({{ baseTo }} 进制)</h3>
          <button class="btn btn-sm btn-ghost" @click="copyToClipboard(baseResult)">📋 复制</button>
        </div>
        <pre class="code-output">{{ baseResult || '（结果将显示在这里）' }}</pre>
      </div>

      <!-- 常用转换示例 -->
      <div class="tool-section">
        <div class="section-header"><h3>⚡ 快捷输入</h3></div>
        <div style="display: flex; gap: 6px; flex-wrap: wrap;">
          <button v-if="baseFrom === 2" class="btn btn-sm btn-ghost" @click="baseInput = '1010'">1010</button>
          <button v-if="baseFrom === 2" class="btn btn-sm btn-ghost" @click="baseInput = '11111111'">11111111</button>
          <button v-if="baseFrom === 8" class="btn btn-sm btn-ghost" @click="baseInput = '777'">777</button>
          <button v-if="baseFrom === 10" class="btn btn-sm btn-ghost" @click="baseInput = '255'">255</button>
          <button v-if="baseFrom === 10" class="btn btn-sm btn-ghost" @click="baseInput = '1024'">1024</button>
          <button v-if="baseFrom === 16" class="btn btn-sm btn-ghost" @click="baseInput = 'FF'">FF</button>
          <button v-if="baseFrom === 16" class="btn btn-sm btn-ghost" @click="baseInput = 'DEADBEEF'">DEADBEEF</button>
        </div>
      </div>
    </div>

    <!-- UUID 生成器 -->
    <div v-if="toolId === 'uuid'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>生成选项</h3>
        </div>
        <div class="encode-options">
          <div class="option-group">
            <label>数量</label>
            <input v-model.number="uuidCount" type="number" min="1" max="100" style="width: 80px; padding: 6px 10px; background: var(--ink-2); border: 1px solid var(--line); border-radius: 6px; color: var(--paper); font-size: 12px;" />
          </div>
          <div class="option-group">
            <label class="checkbox-label">
              <input type="checkbox" v-model="uuidUppercase" /> 大写
            </label>
          </div>
          <div class="option-group">
            <label class="checkbox-label">
              <input type="checkbox" v-model="uuidWithHyphen" /> 带连字符
            </label>
          </div>
          <button class="btn btn-primary btn-sm" @click="generateUUID">🔄 重新生成</button>
        </div>
      </div>

      <div class="tool-section">
        <div class="section-header">
          <h3>生成结果 ({{ uuidResults.length }} 个)</h3>
          <button class="btn btn-sm btn-ghost" @click="copyToClipboard(uuidResults.join('\n'))">📋 复制全部</button>
        </div>
        <div class="uuid-list">
          <div v-for="(uuid, idx) in uuidResults" :key="idx" class="uuid-item">
            <span class="uuid-index">{{ idx + 1 }}</span>
            <code class="uuid-value">{{ uuid }}</code>
            <button class="btn btn-sm btn-ghost" @click="copyToClipboard(uuid)">📋</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 密码生成器 -->
    <div v-if="toolId === 'password'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>密码选项</h3>
        </div>
        <div class="pw-options">
          <div class="option-group">
            <label>长度</label>
            <input v-model.number="pwLength" type="number" min="4" max="128" style="width: 80px; padding: 6px 10px; background: var(--ink-2); border: 1px solid var(--line); border-radius: 6px; color: var(--paper); font-size: 12px;" />
          </div>
          <div class="option-group">
            <label>数量</label>
            <input v-model.number="pwCount" type="number" min="1" max="100" style="width: 80px; padding: 6px 10px; background: var(--ink-2); border: 1px solid var(--line); border-radius: 6px; color: var(--paper); font-size: 12px;" />
          </div>
        </div>
        <div class="pw-checks">
          <label class="checkbox-label"><input type="checkbox" v-model="pwUppercase" /> 大写字母 (A-Z)</label>
          <label class="checkbox-label"><input type="checkbox" v-model="pwLowercase" /> 小写字母 (a-z)</label>
          <label class="checkbox-label"><input type="checkbox" v-model="pwNumbers" /> 数字 (0-9)</label>
          <label class="checkbox-label"><input type="checkbox" v-model="pwSymbols" /> 特殊符号 (!@#$...)</label>
          <label class="checkbox-label"><input type="checkbox" v-model="pwExcludeAmbiguous" /> 排除易混淆字符 (I,l,1,O,0)</label>
        </div>
        <div style="margin-top: 12px;">
          <button class="btn btn-primary btn-sm" @click="generatePassword">🔄 重新生成</button>
        </div>
      </div>

      <div class="tool-section">
        <div class="section-header">
          <h3>生成结果 ({{ pwResults.length }} 个)</h3>
          <button class="btn btn-sm btn-ghost" @click="copyToClipboard(pwResults.join('\n'))">📋 复制全部</button>
        </div>
        <div class="uuid-list">
          <div v-for="(pw, idx) in pwResults" :key="idx" class="uuid-item">
            <span class="uuid-index">{{ idx + 1 }}</span>
            <code class="uuid-value">{{ pw }}</code>
            <span class="pw-strength">长度: {{ pw.length }}</span>
            <button class="btn btn-sm btn-ghost" @click="copyToClipboard(pw)">📋</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 存储单位转换 -->
    <div v-if="toolId === 'storage-unit'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>输入数值</h3>
          <button class="btn btn-sm btn-ghost" @click="storageInput = ''">清空</button>
        </div>
        <div class="storage-input-row">
          <input v-model="storageInput" type="number" class="code-input storage-num-input" placeholder="输入数值..." />
          <select v-model="storageUnit" class="code-input storage-unit-select">
            <option v-for="u in storageUnits" :key="u" :value="u">{{ u }}</option>
          </select>
        </div>
      </div>

      <div v-if="storageResults.length > 0" class="tool-section">
        <div class="section-header">
          <h3>转换结果</h3>
        </div>
        <div class="ts-result-grid">
          <div v-for="r in storageResults" :key="r.unit" class="ts-result-item">
            <span class="ts-label">{{ r.unit }}</span>
            <span class="ts-value highlight mono">{{ r.value }}</span>
          </div>
        </div>
      </div>

      <div class="tool-section">
        <div class="section-header"><h3>⚡ 常用换算</h3></div>
        <div class="encode-help">
          <p>1 KB = 1,024 B</p>
          <p>1 MB = 1,024 KB = 1,048,576 B</p>
          <p>1 GB = 1,024 MB = 1,073,741,824 B</p>
          <p>1 TB = 1,024 GB = 1,099,511,627,776 B</p>
          <p>1 PB = 1,024 TB = 1,125,899,906,842,624 B</p>
        </div>
      </div>
    </div>

    <!-- 颜色转换工具 -->
    <div v-if="toolId === 'color'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>颜色预览</h3>
        </div>
        <div class="color-preview-area">
          <div class="color-preview-block" :style="{ backgroundColor: colorPreview }"></div>
          <div class="color-preview-info">
            <div class="color-value-row">
              <span class="color-value-label">HEX</span>
              <code class="color-value-code">{{ colorHex.toUpperCase() }}</code>
              <button class="btn btn-sm btn-ghost" @click="copyToClipboard(colorHex)">📋</button>
            </div>
            <div class="color-value-row">
              <span class="color-value-label">RGB</span>
              <code class="color-value-code">rgb({{ colorRgb.r }}, {{ colorRgb.g }}, {{ colorRgb.b }})</code>
              <button class="btn btn-sm btn-ghost" @click="copyToClipboard(`rgb(${colorRgb.r}, ${colorRgb.g}, ${colorRgb.b})`)">📋</button>
            </div>
            <div class="color-value-row">
              <span class="color-value-label">HSL</span>
              <code class="color-value-code">hsl({{ colorHsl.h }}, {{ colorHsl.s }}%, {{ colorHsl.l }}%)</code>
              <button class="btn btn-sm btn-ghost" @click="copyToClipboard(`hsl(${colorHsl.h}, ${colorHsl.s}%, ${colorHsl.l}%)`)">📋</button>
            </div>
          </div>
        </div>
      </div>

      <div class="color-inputs-grid">
        <!-- HEX 输入 -->
        <div class="tool-section">
          <div class="section-header">
            <h3>HEX</h3>
          </div>
          <div class="color-input-row">
            <span class="color-prefix">#</span>
            <input v-model="colorHex" type="text" class="code-input" placeholder="4A90D9"
              maxlength="7" @input="colorHex = colorHex.replace(/[^0-9a-fA-F#]/g, '')" />
          </div>
          <input v-model="colorHex" type="color" class="color-native-picker" />
        </div>

        <!-- RGB 输入 -->
        <div class="tool-section">
          <div class="section-header">
            <h3>RGB</h3>
          </div>
          <div class="color-rgb-inputs">
            <div class="color-channel">
              <label>R</label>
              <input v-model.number="colorRgb.r" type="number" min="0" max="255" class="code-input" />
            </div>
            <div class="color-channel">
              <label>G</label>
              <input v-model.number="colorRgb.g" type="number" min="0" max="255" class="code-input" />
            </div>
            <div class="color-channel">
              <label>B</label>
              <input v-model.number="colorRgb.b" type="number" min="0" max="255" class="code-input" />
            </div>
          </div>
        </div>

        <!-- HSL 输入 -->
        <div class="tool-section">
          <div class="section-header">
            <h3>HSL</h3>
          </div>
          <div class="color-rgb-inputs">
            <div class="color-channel">
              <label>H</label>
              <input v-model.number="colorHsl.h" type="number" min="0" max="360" class="code-input" />
            </div>
            <div class="color-channel">
              <label>S</label>
              <input v-model.number="colorHsl.s" type="number" min="0" max="100" class="code-input" />
            </div>
            <div class="color-channel">
              <label>L</label>
              <input v-model.number="colorHsl.l" type="number" min="0" max="100" class="code-input" />
            </div>
          </div>
        </div>
      </div>

      <!-- 预设颜色 -->
      <div class="tool-section">
        <div class="section-header"><h3>🎨 预设颜色</h3></div>
        <div class="color-presets">
          <div v-for="preset in ['#FF0000','#FF6600','#FFCC00','#33CC00','#0099FF','#6633CC','#FF3399','#000000','#666666','#999999','#CCCCCC','#FFFFFF']"
            :key="preset" class="color-preset" :style="{ backgroundColor: preset }"
            @click="colorHex = preset">
          </div>
        </div>
      </div>
    </div>

    <!-- 图片转 Base64 -->
    <div v-if="toolId === 'image-base64'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>上传图片</h3>
          <button class="btn btn-sm btn-ghost" @click="clearImageBase64">清空</button>
        </div>
        <div
          class="image-drop-zone"
          :class="{ 'dragging': imageBase64Dragging }"
          @dragover.prevent="imageBase64Dragging = true"
          @dragleave.prevent="imageBase64Dragging = false"
          @drop.prevent="handleImageDrop"
          @click="$refs.imageFileInput.click()"
        >
          <div class="drop-zone-content">
            <div class="drop-icon">📁</div>
            <p>拖拽图片到此处，或点击选择文件</p>
            <p class="drop-hint">支持 PNG, JPG, GIF, SVG, WebP 等格式</p>
          </div>
          <input ref="imageFileInput" type="file" accept="image/*" style="display:none" @change="handleImageSelect" />
        </div>
      </div>

      <div v-if="imageBase64Info.name" class="tool-section">
        <div class="section-header">
          <h3>文件信息</h3>
        </div>
        <div class="ts-result-grid">
          <div class="ts-result-item">
            <span class="ts-label">文件名</span>
            <span class="ts-value">{{ imageBase64Info.name }}</span>
          </div>
          <div class="ts-result-item">
            <span class="ts-label">文件大小</span>
            <span class="ts-value">{{ imageBase64Info.size }}</span>
          </div>
          <div class="ts-result-item">
            <span class="ts-label">类型</span>
            <span class="ts-value">{{ imageBase64Info.type }}</span>
          </div>
        </div>
      </div>

      <div v-if="imageBase64Preview" class="tool-section">
        <div class="section-header">
          <h3>图片预览</h3>
        </div>
        <div class="image-preview-container">
          <img :src="imageBase64Preview" class="image-preview" alt="preview" />
        </div>
      </div>

      <div v-if="imageBase64Result" class="tool-section">
        <div class="section-header">
          <h3>Base64 编码</h3>
          <div class="section-actions">
            <button class="btn btn-sm btn-ghost" @click="copyToClipboard(imageBase64Result)">📋 复制 DataURL</button>
            <button class="btn btn-sm btn-ghost" @click="copyToClipboard(imageBase64Result.split(',')[1])">📋 复制纯 Base64</button>
          </div>
        </div>
        <textarea class="code-output image-base64-output" readonly :value="imageBase64Result" rows="8"></textarea>
      </div>
    </div>

    <!-- Markdown 转换 -->
    <div v-if="toolId === 'markdown'" class="tool-container">
      <div class="markdown-layout">
        <div class="markdown-pane">
          <div class="section-header">
            <h3>Markdown 编辑</h3>
            <button class="btn btn-sm btn-ghost" @click="markdownInput = ''">清空</button>
          </div>
          <textarea
            v-model="markdownInput"
            class="code-input markdown-editor"
            placeholder="输入 Markdown 内容..."
            rows="25"
          ></textarea>
        </div>
        <div class="markdown-pane">
          <div class="section-header">
            <h3>预览</h3>
            <button class="btn btn-sm btn-ghost" @click="copyToClipboard(markdownHtml)">📋 复制 HTML</button>
          </div>
          <div class="markdown-preview" v-html="markdownHtml"></div>
        </div>
      </div>
    </div>

    <!-- Crontab 工具 -->
    <div v-if="toolId === 'crontab'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>⚡ 常用表达式</h3>
        </div>
        <div class="cron-presets">
          <button v-for="p in cronPresets" :key="p.expr" class="btn btn-sm btn-ghost" @click="applyCronPreset(p)">
            {{ p.label }}
          </button>
        </div>
      </div>

      <div class="tool-section">
        <div class="section-header">
          <h3>Crontab 表达式</h3>
        </div>
        <div class="cron-fields">
          <div class="cron-field">
            <label>分钟</label>
            <input v-model="cronMinute" type="text" class="code-input" placeholder="*" />
            <span class="cron-hint">0-59</span>
          </div>
          <div class="cron-field">
            <label>小时</label>
            <input v-model="cronHour" type="text" class="code-input" placeholder="*" />
            <span class="cron-hint">0-23</span>
          </div>
          <div class="cron-field">
            <label>日</label>
            <input v-model="cronDay" type="text" class="code-input" placeholder="*" />
            <span class="cron-hint">1-31</span>
          </div>
          <div class="cron-field">
            <label>月</label>
            <input v-model="cronMonth" type="text" class="code-input" placeholder="*" />
            <span class="cron-hint">1-12</span>
          </div>
          <div class="cron-field">
            <label>星期</label>
            <input v-model="cronWeekday" type="text" class="code-input" placeholder="*" />
            <span class="cron-hint">0-7</span>
          </div>
        </div>
      </div>

      <div class="tool-section">
        <div class="section-header">
          <h3>表达式预览</h3>
          <button class="btn btn-sm btn-ghost" @click="copyToClipboard(cronExpression)">📋 复制</button>
        </div>
        <pre class="code-output cron-expression-preview">{{ cronExpression }}</pre>
      </div>

      <div v-if="cronNextRuns.length > 0" class="tool-section">
        <div class="section-header">
          <h3>下次执行时间</h3>
        </div>
        <div class="cron-next-list">
          <div v-for="(time, idx) in cronNextRuns" :key="idx" class="cron-next-item">
            <span class="cron-next-index">{{ idx + 1 }}</span>
            <span class="cron-next-time">{{ time }}</span>
          </div>
        </div>
      </div>

      <div class="tool-section">
        <div class="section-header"><h3>📖 语法说明</h3></div>
        <div class="encode-help">
          <p><strong>* </strong> 每个（所有）</p>
          <p><strong>, </strong> 列表 (1,3,5)</p>
          <p><strong>- </strong> 范围 (1-5)</p>
          <p><strong>/ </strong> 步长 (*/5 表示每 5 个)</p>
          <p class="example"><strong>示例：</strong>*/15 9-17 * * 1-5 = 工作日 9-17 点每 15 分钟</p>
        </div>
      </div>
    </div>

    <!-- ==================== 正则公式速查工具 ==================== -->
    <div v-if="toolId === 'regex'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>正则表达式</h3>
          <div class="section-actions">
            <button class="btn btn-sm btn-ghost" @click="regexInput = ''; regexTestText = ''">清空</button>
          </div>
        </div>
        <div style="display: flex; gap: 8px; margin-bottom: 8px;">
          <span style="font-size: 12px; color: var(--paper-dim); line-height: 36px;">/</span>
          <input v-model="regexInput" type="text" class="code-input" style="flex: 1;" placeholder="输入正则表达式，如 \\d+" />
          <span style="font-size: 12px; color: var(--paper-dim); line-height: 36px;">/</span>
          <input v-model="regexFlags" type="text" class="code-input" style="width: 60px;" placeholder="gi" />
        </div>
        <div class="regex-flags-row">
          <label class="checkbox-label" v-for="f in ['g','i','m','s','u']" :key="f">
            <input type="checkbox" :checked="regexFlags.includes(f)" @change="toggleRegexFlag(f)" />
            <code>{{ f }}</code>
            <span class="flag-desc">{{ { g: '全局', i: '忽略大小写', m: '多行', s: '点号匹配换行', u: 'Unicode' }[f] }}</span>
          </label>
        </div>
      </div>

      <div class="tool-section">
        <div class="section-header">
          <h3>测试文本</h3>
        </div>
        <textarea v-model="regexTestText" class="code-input" placeholder="输入要测试的文本..." rows="6"></textarea>
        <div v-if="regexTestText" class="regex-highlight-area" v-html="regexHighlightedHtml"></div>
      </div>

      <div v-if="regexError" class="error-message">{{ regexError }}</div>

      <div v-if="regexResults.length > 0" class="tool-section">
        <div class="section-header">
          <h3>匹配结果 ({{ regexResults.length }} 个匹配)</h3>
        </div>
        <div class="regex-match-list">
          <div v-for="(r, idx) in regexResults" :key="idx" class="regex-match-item">
            <div class="regex-match-index">#{{ idx + 1 }}</div>
            <div class="regex-match-content">
              <code class="regex-match-text">{{ r.match }}</code>
              <span class="regex-match-pos">位置: {{ r.index }}-{{ r.end }}</span>
            </div>
            <div v-if="r.hasGroups && Object.keys(r.groups).length > 0" class="regex-match-groups">
              <span v-for="(v, k) in r.groups" :key="k" class="regex-group-tag">
                <span class="group-key">{{ k }}</span>: <span class="group-val">{{ v }}</span>
              </span>
            </div>
          </div>
        </div>
      </div>

      <div class="tool-section">
        <div class="section-header">
          <h3>📖 常用正则表达式速查</h3>
        </div>
        <div class="regex-preset-grid">
          <div v-for="p in regexPresetList" :key="p.name" class="regex-preset-card" @click="applyRegexPreset(p)">
            <div class="preset-name">{{ p.name }}</div>
            <code class="preset-pattern">{{ p.pattern }}</code>
            <div class="preset-desc">{{ p.desc }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- ==================== 文本/JSON Diff 工具 ==================== -->
    <div v-if="toolId === 'text-diff'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>对比模式</h3>
          <div class="section-actions">
            <button class="btn btn-sm btn-ghost" @click="diffLeft = ''; diffRight = ''">清空</button>
          </div>
        </div>
        <div class="option-buttons">
          <button class="btn btn-sm" :class="{ 'btn-primary': diffMode === 'text', 'btn-ghost': diffMode !== 'text' }" @click="diffMode = 'text'">纯文本</button>
          <button class="btn btn-sm" :class="{ 'btn-primary': diffMode === 'json', 'btn-ghost': diffMode !== 'json' }" @click="diffMode = 'json'">JSON</button>
        </div>
      </div>

      <div class="diff-inputs">
        <div class="tool-section diff-side">
          <div class="section-header"><h3>左侧文本</h3></div>
          <textarea v-model="diffLeft" class="code-input" placeholder="粘贴左侧内容..." rows="14"></textarea>
        </div>
        <div class="tool-section diff-side">
          <div class="section-header"><h3>右侧文本</h3></div>
          <textarea v-model="diffRight" class="code-input" placeholder="粘贴右侧内容..." rows="14"></textarea>
        </div>
      </div>

      <div v-if="diffError" class="error-message">{{ diffError }}</div>

      <div v-if="diffResult.length > 0" class="tool-section">
        <div class="section-header">
          <h3>对比结果</h3>
          <button class="btn btn-sm btn-ghost" @click="computeDiff">🔄 重新对比</button>
        </div>
        <div class="diff-result-table">
          <div v-for="(row, idx) in diffResult" :key="idx" class="diff-row" :class="'diff-' + row.type">
            <div class="diff-line-num">{{ idx + 1 }}</div>
            <div class="diff-type-badge">{{ { equal: '=', removed: '-', added: '+', modified: '~' }[row.type] }}</div>
            <div class="diff-content">
              <code v-if="row.left" class="diff-left-text">{{ row.left }}</code>
              <code v-if="row.right" class="diff-right-text">{{ row.right }}</code>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ==================== 代码美化工具 ==================== -->
    <div v-if="toolId === 'code-beautify'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>语言选择</h3>
          <div class="section-actions">
            <button class="btn btn-sm btn-ghost" @click="codeBeautifyInput = ''">清空</button>
          </div>
        </div>
        <div class="option-buttons">
          <button v-for="lang in ['html','css','js','sql']" :key="lang" class="btn btn-sm" :class="{ 'btn-primary': codeBeautifyLang === lang, 'btn-ghost': codeBeautifyLang !== lang }" @click="codeBeautifyLang = lang">{{ lang.toUpperCase() }}</button>
        </div>
      </div>

      <div class="tool-section">
        <div class="section-header">
          <h3>输入代码 ({{ codeBeautifyLang.toUpperCase() }})</h3>
          <button class="btn btn-sm btn-primary" @click="beautifyCode">🎨 美化</button>
        </div>
        <textarea v-model="codeBeautifyInput" class="code-input" :placeholder="'粘贴 ' + codeBeautifyLang.toUpperCase() + ' 代码...'" rows="12"></textarea>
      </div>

      <div v-if="codeBeautifyError" class="error-message">{{ codeBeautifyError }}</div>

      <div v-if="codeBeautifyOutput" class="tool-section">
        <div class="section-header">
          <h3>美化结果</h3>
          <button class="btn btn-sm btn-ghost" @click="copyToClipboard(codeBeautifyOutput)">📋 复制</button>
        </div>
        <pre class="code-output">{{ codeBeautifyOutput }}</pre>
      </div>
    </div>

    <!-- ==================== 代码压缩工具 ==================== -->
    <div v-if="toolId === 'code-minify'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>语言选择</h3>
          <div class="section-actions">
            <button class="btn btn-sm btn-ghost" @click="codeMinifyInput = ''">清空</button>
          </div>
        </div>
        <div class="option-buttons">
          <button v-for="lang in ['html','js','css']" :key="lang" class="btn btn-sm" :class="{ 'btn-primary': codeMinifyLang === lang, 'btn-ghost': codeMinifyLang !== lang }" @click="codeMinifyLang = lang">{{ lang.toUpperCase() }}</button>
        </div>
      </div>

      <div class="tool-section">
        <div class="section-header">
          <h3>输入代码 ({{ codeMinifyLang.toUpperCase() }})</h3>
          <button class="btn btn-sm btn-primary" @click="minifyCode">📦 压缩</button>
        </div>
        <textarea v-model="codeMinifyInput" class="code-input" :placeholder="'粘贴 ' + codeMinifyLang.toUpperCase() + ' 代码...'" rows="12"></textarea>
      </div>

      <div v-if="codeMinifyError" class="error-message">{{ codeMinifyError }}</div>

      <div v-if="codeMinifyOutput" class="tool-section">
        <div class="section-header">
          <h3>压缩结果</h3>
          <button class="btn btn-sm btn-ghost" @click="copyToClipboard(codeMinifyOutput)">📋 复制</button>
        </div>
        <pre class="code-output code-minify-output">{{ codeMinifyOutput }}</pre>
        <div v-if="codeMinifySizeBefore > 0" class="minify-stats">
          <div class="minify-stat">
            <span class="stat-label">原始大小</span>
            <span class="stat-value">{{ codeMinifySizeBefore }} B</span>
          </div>
          <div class="minify-stat">
            <span class="stat-label">压缩后</span>
            <span class="stat-value">{{ codeMinifySizeAfter }} B</span>
          </div>
          <div class="minify-stat">
            <span class="stat-label">压缩率</span>
            <span class="stat-value highlight">{{ codeMinifySizeBefore > 0 ? ((1 - codeMinifySizeAfter / codeMinifySizeBefore) * 100).toFixed(1) : 0 }}%</span>
          </div>
          <div class="minify-stat">
            <span class="stat-label">节省</span>
            <span class="stat-value">{{ codeMinifySizeBefore - codeMinifySizeAfter }} B</span>
          </div>
        </div>
      </div>
    </div>

    <!-- ==================== 简易 Postman ==================== -->
    <div v-if="toolId === 'postman'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>请求配置</h3>
        </div>
        <div class="postman-url-row">
          <select v-model="postmanMethod" class="code-input postman-method">
            <option v-for="m in ['GET','POST','PUT','DELETE','PATCH','HEAD','OPTIONS']" :key="m" :value="m">{{ m }}</option>
          </select>
          <input v-model="postmanUrl" type="text" class="code-input postman-url" placeholder="https://api.example.com/endpoint" />
          <button class="btn btn-primary btn-sm" @click="sendPostmanRequest" :disabled="postmanLoading">
            {{ postmanLoading ? '发送中...' : '发送' }}
          </button>
        </div>
      </div>

      <div class="tool-section">
        <div class="section-header">
          <h3>Headers</h3>
          <button class="btn btn-sm btn-ghost" @click="addPostmanHeader">+ 添加</button>
        </div>
        <div class="postman-headers">
          <div v-for="(h, idx) in postmanHeaders" :key="idx" class="postman-header-row">
            <input v-model="h.key" type="text" class="code-input postman-header-key" placeholder="Key" />
            <input v-model="h.value" type="text" class="code-input postman-header-val" placeholder="Value" />
            <button class="btn btn-sm btn-ghost" @click="removePostmanHeader(idx)">✕</button>
          </div>
        </div>
      </div>

      <div v-if="['POST','PUT','PATCH'].includes(postmanMethod)" class="tool-section">
        <div class="section-header">
          <h3>Body</h3>
          <div class="option-buttons">
            <button class="btn btn-sm" :class="{ 'btn-primary': postmanBodyType === 'json', 'btn-ghost': postmanBodyType !== 'json' }" @click="postmanBodyType = 'json'">JSON</button>
            <button class="btn btn-sm" :class="{ 'btn-primary': postmanBodyType === 'form', 'btn-ghost': postmanBodyType !== 'form' }" @click="postmanBodyType = 'form'">Form</button>
          </div>
        </div>
        <textarea v-model="postmanBody" class="code-input" placeholder="输入请求内容..." rows="8"></textarea>
      </div>

      <div v-if="postmanError" class="error-message">{{ postmanError }}</div>

      <div v-if="postmanResponse" class="tool-section">
        <div class="section-header">
          <h3>响应</h3>
          <button class="btn btn-sm btn-ghost" @click="copyToClipboard(postmanResponse.body)">📋 复制 Body</button>
        </div>
        <div class="postman-response-summary">
          <div class="response-stat" :class="{ 'success': postmanResponse.status < 400, 'error': postmanResponse.status >= 400 }">
            <span class="resp-label">状态</span>
            <span class="resp-value">{{ postmanResponse.status }} {{ postmanResponse.statusText }}</span>
          </div>
          <div class="response-stat">
            <span class="resp-label">耗时</span>
            <span class="resp-value">{{ postmanResponse.time }} ms</span>
          </div>
          <div class="response-stat">
            <span class="resp-label">大小</span>
            <span class="resp-value">{{ postmanResponse.size }} B</span>
          </div>
          <div class="response-stat">
            <span class="resp-label">类型</span>
            <span class="resp-value">{{ postmanResponse.contentType }}</span>
          </div>
        </div>
        <div class="section-header" style="margin-top: 12px;">
          <h3>Response Headers</h3>
        </div>
        <pre class="code-output postman-headers-output">{{ Object.entries(postmanResponse.headers).map(([k,v]) => `${k}: ${v}`).join('\n') }}</pre>
        <div class="section-header" style="margin-top: 12px;">
          <h3>Body</h3>
        </div>
        <pre class="code-output postman-body-output">{{ postmanResponse.body }}</pre>
      </div>
    </div>

    <!-- ==================== WebSocket 工具 ==================== -->
    <div v-if="toolId === 'websocket'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>连接配置</h3>
          <div class="ws-status" :class="'ws-status-' + wsStatus">
            <span class="ws-dot"></span>
            <span class="ws-label">{{ { disconnected: '未连接', connecting: '连接中...', connected: '已连接', error: '错误' }[wsStatus] }}</span>
          </div>
        </div>
        <div class="ws-url-row">
          <input v-model="wsUrl" type="text" class="code-input ws-url" placeholder="ws://localhost:8080 or wss://..." :disabled="wsConnected" />
          <button v-if="!wsConnected" class="btn btn-primary btn-sm" @click="wsConnect">连接</button>
          <button v-else class="btn btn-sm" style="background: var(--seal); color: white; border-color: var(--seal);" @click="wsDisconnect">断开</button>
        </div>
      </div>

      <div v-if="wsConnected" class="tool-section">
        <div class="section-header">
          <h3>发送消息</h3>
        </div>
        <div class="ws-send-row">
          <textarea v-model="wsSendMsg" class="code-input ws-send-input" placeholder="输入要发送的消息..." rows="3"></textarea>
          <button class="btn btn-primary btn-sm" @click="wsSend">发送</button>
        </div>
      </div>

      <div class="tool-section">
        <div class="section-header">
          <h3>消息记录 ({{ wsMessages.length }})</h3>
          <button class="btn btn-sm btn-ghost" @click="wsClearMessages">清空</button>
        </div>
        <div v-if="wsMessages.length === 0" class="ws-empty">暂无消息</div>
        <div v-else class="ws-message-list">
          <div v-for="(msg, idx) in wsMessages" :key="idx" class="ws-message-item" :class="'ws-msg-' + msg.type">
            <div class="ws-msg-header">
              <span class="ws-msg-type">{{ { sent: '↑ 发送', received: '↓ 接收', system: 'ⓘ 系统' }[msg.type] }}</span>
              <span class="ws-msg-time">{{ msg.time }}</span>
            </div>
            <pre class="ws-msg-content">{{ msg.content }}</pre>
          </div>
        </div>
      </div>
    </div>

    <!-- ==================== 二维码生成/解码 ==================== -->
    <div v-if="toolId === 'qrcode'" class="tool-container">
      <div class="tool-section">
        <div class="section-header">
          <h3>生成二维码</h3>
        </div>
        <textarea v-model="qrcodeText" class="code-input" placeholder="输入要生成二维码的文本或 URL..." rows="4"></textarea>
        <div style="margin-top: 10px;">
          <button class="btn btn-primary btn-sm" @click="generateQrcode">生成二维码</button>
        </div>
        <div v-if="qrcodeImageUrl" class="qrcode-result">
          <img :src="qrcodeImageUrl" alt="QR Code" class="qrcode-image" />
          <div style="margin-top: 8px;">
            <button class="btn btn-sm btn-ghost" @click="copyToClipboard(qrcodeImageUrl)">📋 复制图片链接</button>
          </div>
        </div>
      </div>

      <div v-if="qrcodeError" class="error-message">{{ qrcodeError }}</div>

      <div class="tool-section">
        <div class="section-header">
          <h3>解码二维码</h3>
        </div>
        <p style="font-size: 12px; color: var(--paper-dim); margin: 0 0 10px 0;">
          上传包含二维码的图片，使用浏览器 BarcodeDetector API 进行解码（推荐 Chrome/Edge）。
        </p>
        <input type="file" accept="image/*" @change="decodeQrcodeFromFile" class="code-input" style="padding: 8px;" />
        <div v-if="qrcodeDecodeResult" class="qrcode-decode-result">
          <div class="section-header" style="margin-top: 12px;">
            <h3>解码结果</h3>
            <button class="btn btn-sm btn-ghost" @click="copyToClipboard(qrcodeDecodeResult)">📋 复制</button>
          </div>
          <pre class="code-output">{{ qrcodeDecodeResult }}</pre>
        </div>
      </div>

      <div class="tool-section">
        <div class="section-header">
          <h3>📖 说明</h3>
        </div>
        <div class="encode-help">
          <p><strong>生成二维码：</strong>输入文本或 URL，点击生成按钮即可。如已加载 qrcode.js (CDN)，则在本地生成；否则使用在线 API。</p>
          <p><strong>解码二维码：</strong>使用浏览器原生 BarcodeDetector API（需要 Chrome 83+ 或 Edge 83+），上传图片后自动识别。</p>
        </div>
      </div>
    </div>

    <!-- 未选择工具 -->
    <div v-if="!currentTool" class="empty-state">
      <p>工具不存在或未选择</p>
      <button class="btn btn-primary" @click="router.push('/toolbox')">返回工具箱</button>
    </div>
  </div>
</template>

<style scoped>
.tool-detail-page {
  max-width: 1200px;
  margin: 0 auto;
}

.tool-container {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.tool-section {
  background: var(--ink-1);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 16px;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.section-header h3 {
  font-size: 13px;
  font-weight: 600;
  color: var(--paper);
  margin: 0;
}

.section-actions {
  display: flex;
  gap: 8px;
}

.code-input {
  width: 100%;
  padding: 12px;
  background: var(--ink-2);
  border: 1px solid var(--line);
  border-radius: 6px;
  color: var(--paper);
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
  resize: vertical;
  outline: none;
}

.code-input:focus {
  border-color: var(--kraft);
}

.code-output {
  width: 100%;
  padding: 12px;
  background: var(--ink-2);
  border: 1px solid var(--line);
  border-radius: 6px;
  color: var(--paper);
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
  overflow-x: auto;
  white-space: pre-wrap;
  word-break: break-all;
  margin: 0;
}

.error-message {
  padding: 12px;
  background: rgba(220, 38, 38, 0.1);
  border: 1px solid var(--seal);
  border-radius: 6px;
  color: var(--seal);
  font-size: 12px;
}

/* JWT 特定样式 */
.jwt-input {
  font-size: 11px;
  line-height: 1.5;
}

.jwt-sections {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.jwt-part {
  background: var(--ink-1);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 16px;
}

.jwt-label {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 10px;
  font-weight: 700;
  margin-right: 8px;
}

.header-label {
  background: #fb015b;
  color: white;
}

.payload-label {
  background: #60a5fa;
  color: white;
}

.signature-label {
  background: #f59e0b;
  color: white;
}

.header-part {
  border-left: 3px solid #fb015b;
}

.payload-part {
  border-left: 3px solid #60a5fa;
}

.signature-part {
  border-left: 3px solid #f59e0b;
}

.signature-output {
  word-break: break-all;
}

/* 时间信息样式 */
.time-part {
  border-left: 3px solid #10b981;
}

.time-label {
  background: #10b981;
  color: white;
}

.time-info-grid {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.time-info-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 10px 12px;
  background: var(--ink-2);
  border-radius: 6px;
}

.time-info-label {
  font-size: 11px;
  font-weight: 600;
  color: var(--paper-dim);
  min-width: 140px;
}

.time-info-value {
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex: 1;
}

.time-timestamp {
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
  color: var(--paper);
}

.time-datetime {
  font-size: 11px;
  color: var(--paper-dim);
}

.time-status {
  font-size: 11px;
  font-weight: 600;
  padding: 4px 10px;
  border-radius: 4px;
  white-space: nowrap;
}

.time-status.valid {
  background: rgba(16, 185, 129, 0.15);
  color: #10b981;
}

.time-status.invalid {
  background: rgba(239, 68, 68, 0.15);
  color: #ef4444;
}

.time-status.pending {
  background: rgba(245, 158, 11, 0.15);
  color: #f59e0b;
}

.empty-state {
  text-align: center;
  padding: 60px 20px;
  color: var(--paper-dim);
}

.btn {
  padding: 8px 16px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s ease;
  border: 1px solid transparent;
}

.btn-sm {
  padding: 6px 12px;
  font-size: 11px;
}

.btn-primary {
  background: var(--kraft);
  color: var(--ink);
  border-color: var(--kraft);
}

.btn-primary:hover {
  background: var(--kraft-dark);
}

.btn-ghost {
  background: transparent;
  color: var(--paper-dim);
  border-color: var(--line);
}

.btn-ghost:hover {
  background: var(--ink-2);
  color: var(--paper);
}

/* 编码转换工具样式 */
.encode-options {
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
}

.option-group {
  display: flex;
  align-items: center;
  gap: 12px;
}

.option-group label {
  font-size: 12px;
  color: var(--paper-dim);
  font-weight: 500;
}

.option-buttons {
  display: flex;
  gap: 6px;
}

.encode-help {
  font-size: 12px;
  color: var(--paper-dim);
  line-height: 1.6;
}

.encode-help p {
  margin: 0 0 8px 0;
}

.encode-help .example {
  padding: 8px 12px;
  background: var(--ink-2);
  border-radius: 4px;
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 11px;
  color: var(--paper);
}

/* 时间戳转换样式 */
.ts-result-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 10px;
}

.ts-result-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 10px 12px;
  background: var(--ink-2);
  border-radius: 6px;
  border: 1px solid var(--line);
}

.ts-label {
  font-size: 10px;
  color: var(--paper-dim);
  text-transform: uppercase;
  letter-spacing: 0.1em;
}

.ts-value {
  font-size: 13px;
  color: var(--paper);
}

.ts-value.highlight {
  color: var(--kraft);
  font-weight: 600;
}

.ts-value.mono {
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
}

/* UUID/密码列表 */
.uuid-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.uuid-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  background: var(--ink-2);
  border: 1px solid var(--line);
  border-radius: 6px;
}

.uuid-index {
  font-size: 10px;
  color: var(--paper-dim);
  font-family: 'SFMono-Regular', Consolas, monospace;
  min-width: 24px;
}

.uuid-value {
  flex: 1;
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
  color: var(--paper);
  word-break: break-all;
}

.pw-strength {
  font-size: 10px;
  color: var(--paper-dim);
  font-family: 'SFMono-Regular', Consolas, monospace;
}

/* 密码生成器选项 */
.pw-options {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 14px;
}

.pw-checks {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 20px;
}

.checkbox-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--paper-dim);
  cursor: pointer;
  user-select: none;
}

.checkbox-label input[type="checkbox"] {
  accent-color: var(--kraft);
  width: 14px;
  height: 14px;
  cursor: pointer;
}

/* 存储单位转换样式 */
.storage-input-row {
  display: flex;
  gap: 10px;
}

.storage-num-input {
  flex: 1;
  resize: none;
}

.storage-unit-select {
  width: auto;
  min-width: 100px;
  padding: 8px 12px;
  resize: none;
}

/* 颜色转换样式 */
.color-preview-area {
  display: flex;
  gap: 20px;
  align-items: stretch;
}

.color-preview-block {
  width: 160px;
  min-height: 140px;
  border-radius: 8px;
  border: 2px solid var(--line);
  flex-shrink: 0;
  transition: background-color 0.2s;
}

.color-preview-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 12px;
  justify-content: center;
}

.color-value-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  background: var(--ink-2);
  border-radius: 6px;
  border: 1px solid var(--line);
}

.color-value-label {
  font-size: 10px;
  font-weight: 700;
  color: var(--paper-dim);
  text-transform: uppercase;
  letter-spacing: 0.1em;
  min-width: 30px;
}

.color-value-code {
  flex: 1;
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
  color: var(--paper);
}

.color-inputs-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 16px;
}

.color-input-row {
  display: flex;
  align-items: center;
  gap: 4px;
}

.color-prefix {
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 14px;
  font-weight: 700;
  color: var(--paper-dim);
}

.color-native-picker {
  width: 100%;
  height: 36px;
  margin-top: 10px;
  border: 1px solid var(--line);
  border-radius: 6px;
  cursor: pointer;
  background: var(--ink-2);
}

.color-rgb-inputs {
  display: flex;
  gap: 8px;
}

.color-channel {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.color-channel label {
  font-size: 10px;
  font-weight: 700;
  color: var(--paper-dim);
  text-transform: uppercase;
  letter-spacing: 0.1em;
}

.color-channel .code-input {
  padding: 8px;
  text-align: center;
  resize: none;
}

.color-presets {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.color-preset {
  width: 32px;
  height: 32px;
  border-radius: 6px;
  border: 2px solid var(--line);
  cursor: pointer;
  transition: transform 0.15s;
}

.color-preset:hover {
  transform: scale(1.15);
  border-color: var(--kraft);
}

/* 图片转 Base64 样式 */
.image-drop-zone {
  border: 2px dashed var(--line);
  border-radius: 8px;
  padding: 40px 20px;
  text-align: center;
  cursor: pointer;
  transition: all 0.2s;
}

.image-drop-zone:hover,
.image-drop-zone.dragging {
  border-color: var(--kraft);
  background: rgba(184, 149, 90, 0.05);
}

.drop-zone-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.drop-icon {
  font-size: 32px;
}

.drop-zone-content p {
  margin: 0;
  font-size: 13px;
  color: var(--paper-dim);
}

.drop-hint {
  font-size: 11px !important;
  color: var(--paper-faint, var(--paper-dim)) !important;
}

.image-preview-container {
  display: flex;
  justify-content: center;
  padding: 8px;
  background: var(--ink-2);
  border-radius: 6px;
  border: 1px solid var(--line);
  overflow: hidden;
}

.image-preview {
  max-width: 100%;
  max-height: 400px;
  border-radius: 4px;
}

.image-base64-output {
  min-height: 120px;
  resize: vertical;
}

/* Markdown 样式 */
.markdown-layout {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  min-height: 500px;
}

.markdown-pane {
  display: flex;
  flex-direction: column;
  background: var(--ink-1);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 16px;
}

.markdown-editor {
  flex: 1;
  resize: none;
  min-height: 450px;
}

.markdown-preview {
  flex: 1;
  padding: 12px;
  background: var(--ink-2);
  border: 1px solid var(--line);
  border-radius: 6px;
  overflow-y: auto;
  font-size: 13px;
  line-height: 1.7;
  color: var(--paper);
  min-height: 450px;
}

.markdown-preview :deep(h1),
.markdown-preview :deep(h2),
.markdown-preview :deep(h3),
.markdown-preview :deep(h4),
.markdown-preview :deep(h5),
.markdown-preview :deep(h6) {
  color: var(--paper);
  margin: 16px 0 8px;
  font-weight: 600;
}

.markdown-preview :deep(h1) { font-size: 24px; border-bottom: 1px solid var(--line); padding-bottom: 6px; }
.markdown-preview :deep(h2) { font-size: 20px; }
.markdown-preview :deep(h3) { font-size: 16px; }

.markdown-preview :deep(p) {
  margin: 8px 0;
}

.markdown-preview :deep(ul),
.markdown-preview :deep(ol) {
  padding-left: 24px;
  margin: 8px 0;
}

.markdown-preview :deep(li) {
  margin: 4px 0;
}

.markdown-preview :deep(code) {
  background: var(--ink-3, rgba(255,255,255,0.06));
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
  color: var(--kraft);
}

.markdown-preview :deep(pre) {
  background: var(--ink-3, rgba(255,255,255,0.06));
  padding: 12px;
  border-radius: 6px;
  overflow-x: auto;
  margin: 12px 0;
}

.markdown-preview :deep(pre code) {
  background: transparent;
  padding: 0;
  color: var(--paper);
}

.markdown-preview :deep(a) {
  color: var(--kraft);
  text-decoration: underline;
}

.markdown-preview :deep(blockquote) {
  border-left: 3px solid var(--kraft);
  padding-left: 12px;
  color: var(--paper-dim);
  margin: 12px 0;
}

.markdown-preview :deep(table) {
  border-collapse: collapse;
  margin: 12px 0;
  width: 100%;
}

.markdown-preview :deep(th),
.markdown-preview :deep(td) {
  border: 1px solid var(--line);
  padding: 8px 12px;
  text-align: left;
}

.markdown-preview :deep(th) {
  background: var(--ink-3, rgba(255,255,255,0.06));
  font-weight: 600;
}

.markdown-preview :deep(hr) {
  border: none;
  border-top: 1px solid var(--line);
  margin: 16px 0;
}

.markdown-preview :deep(img) {
  max-width: 100%;
  border-radius: 6px;
}

/* Crontab 样式 */
.cron-presets {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.cron-fields {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 10px;
}

.cron-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.cron-field label {
  font-size: 11px;
  font-weight: 600;
  color: var(--paper-dim);
}

.cron-field .code-input {
  padding: 8px 10px;
  text-align: center;
  resize: none;
}

.cron-hint {
  font-size: 10px;
  color: var(--paper-faint, var(--paper-dim));
  text-align: center;
}

.cron-expression-preview {
  font-size: 18px;
  text-align: center;
  padding: 16px;
  letter-spacing: 4px;
  font-weight: 600;
  color: var(--kraft);
}

.cron-next-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.cron-next-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 12px;
  background: var(--ink-2);
  border: 1px solid var(--line);
  border-radius: 6px;
}

.cron-next-index {
  font-size: 10px;
  color: var(--paper-dim);
  font-family: 'SFMono-Regular', Consolas, monospace;
  min-width: 20px;
}

.cron-next-time {
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
  color: var(--paper);
}

/* 响应式 */
@media (max-width: 768px) {
  .markdown-layout {
    grid-template-columns: 1fr;
  }

  .cron-fields {
    grid-template-columns: 1fr;
  }

  .color-preview-area {
    flex-direction: column;
  }

  .color-preview-block {
    width: 100%;
    min-height: 100px;
  }
}

/* ==================== 正则公式速查样式 ==================== */
.regex-flags-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 18px;
  margin-top: 8px;
}

.regex-flags-row code {
  font-family: 'SFMono-Regular', Consolas, monospace;
  background: var(--ink-2);
  padding: 1px 6px;
  border-radius: 3px;
  font-size: 11px;
  color: var(--kraft);
}

.flag-desc {
  font-size: 10px;
  color: var(--paper-dim);
}

.regex-highlight-area {
  margin-top: 10px;
  padding: 12px;
  background: var(--ink-2);
  border: 1px solid var(--line);
  border-radius: 6px;
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
  color: var(--paper);
  white-space: pre-wrap;
  word-break: break-all;
  line-height: 1.6;
}

.regex-highlight-area :deep(.regex-highlight) {
  background: rgba(201, 144, 62, 0.35);
  color: var(--kraft);
  padding: 1px 2px;
  border-radius: 2px;
  border-bottom: 2px solid var(--kraft);
}

.regex-match-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 400px;
  overflow-y: auto;
}

.regex-match-item {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  background: var(--ink-2);
  border: 1px solid var(--line);
  border-radius: 6px;
}

.regex-match-index {
  font-size: 10px;
  color: var(--paper-dim);
  font-family: 'SFMono-Regular', Consolas, monospace;
  min-width: 28px;
}

.regex-match-content {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  min-width: 0;
}

.regex-match-text {
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
  color: var(--kraft);
  background: rgba(201, 144, 62, 0.12);
  padding: 2px 6px;
  border-radius: 3px;
  word-break: break-all;
}

.regex-match-pos {
  font-size: 10px;
  color: var(--paper-dim);
  font-family: 'SFMono-Regular', Consolas, monospace;
  white-space: nowrap;
}

.regex-match-groups {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  width: 100%;
}

.regex-group-tag {
  font-size: 10px;
  padding: 2px 8px;
  background: var(--ink-3);
  border-radius: 4px;
  font-family: 'SFMono-Regular', Consolas, monospace;
}

.regex-group-tag .group-key {
  color: var(--kraft);
}

.regex-group-tag .group-val {
  color: var(--paper);
}

.regex-preset-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 10px;
}

.regex-preset-card {
  padding: 10px 12px;
  background: var(--ink-2);
  border: 1px solid var(--line);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.regex-preset-card:hover {
  border-color: var(--kraft);
  background: var(--ink-3);
}

.preset-name {
  font-size: 12px;
  font-weight: 600;
  color: var(--paper);
  margin-bottom: 4px;
}

.preset-pattern {
  display: block;
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 10px;
  color: var(--kraft);
  word-break: break-all;
  margin-bottom: 4px;
}

.preset-desc {
  font-size: 10px;
  color: var(--paper-dim);
}

/* ==================== 文本 Diff 样式 ==================== */
.diff-inputs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.diff-side {
  min-height: 0;
}

.diff-result-table {
  display: flex;
  flex-direction: column;
  gap: 2px;
  max-height: 600px;
  overflow-y: auto;
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
}

.diff-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 4px 10px;
  border-radius: 3px;
}

.diff-row.diff-equal {
  background: transparent;
}

.diff-row.diff-removed {
  background: rgba(239, 68, 68, 0.12);
}

.diff-row.diff-added {
  background: rgba(16, 185, 129, 0.12);
}

.diff-row.diff-modified {
  background: rgba(245, 158, 11, 0.12);
}

.diff-line-num {
  color: var(--paper-dim);
  min-width: 30px;
  text-align: right;
  font-size: 10px;
  user-select: none;
}

.diff-type-badge {
  min-width: 16px;
  font-weight: 700;
  color: var(--paper-dim);
  user-select: none;
}

.diff-removed .diff-type-badge { color: #ef4444; }
.diff-added .diff-type-badge { color: #10b981; }
.diff-modified .diff-type-badge { color: #f59e0b; }

.diff-content {
  flex: 1;
  min-width: 0;
  display: flex;
  gap: 10px;
}

.diff-left-text {
  color: #fca5a5;
  flex: 1;
  word-break: break-all;
  white-space: pre-wrap;
}

.diff-right-text {
  color: #6ee7b7;
  flex: 1;
  word-break: break-all;
  white-space: pre-wrap;
}

/* ==================== 代码压缩样式 ==================== */
.code-minify-output {
  word-break: break-all;
  max-height: 300px;
  overflow-y: auto;
}

.minify-stats {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--line);
}

.minify-stat {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 8px 14px;
  background: var(--ink-2);
  border-radius: 6px;
  border: 1px solid var(--line);
  min-width: 100px;
}

.stat-label {
  font-size: 10px;
  color: var(--paper-dim);
  text-transform: uppercase;
  letter-spacing: 0.1em;
}

.stat-value {
  font-size: 13px;
  color: var(--paper);
  font-family: 'SFMono-Regular', Consolas, monospace;
}

.stat-value.highlight {
  color: var(--kraft);
  font-weight: 600;
}

/* ==================== 简易 Postman 样式 ==================== */
.postman-url-row {
  display: flex;
  gap: 8px;
}

.postman-method {
  width: 110px;
  flex-shrink: 0;
  padding: 8px 10px;
}

.postman-url {
  flex: 1;
}

.postman-headers {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.postman-header-row {
  display: flex;
  gap: 8px;
  align-items: center;
}

.postman-header-key, .postman-header-val {
  flex: 1;
}

.postman-response-summary {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.response-stat {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 8px 14px;
  background: var(--ink-2);
  border-radius: 6px;
  border: 1px solid var(--line);
  min-width: 100px;
}

.response-stat.success {
  border-color: var(--sage);
}

.response-stat.error {
  border-color: var(--seal);
}

.resp-label {
  font-size: 10px;
  color: var(--paper-dim);
  text-transform: uppercase;
  letter-spacing: 0.1em;
}

.resp-value {
  font-size: 12px;
  color: var(--paper);
  font-family: 'SFMono-Regular', Consolas, monospace;
}

.postman-headers-output, .postman-body-output {
  max-height: 250px;
  overflow-y: auto;
}

/* ==================== WebSocket 样式 ==================== */
.ws-status {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 11px;
  font-weight: 500;
}

.ws-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--paper-dim);
}

.ws-status-disconnected {
  background: var(--ink-2);
  color: var(--paper-dim);
}

.ws-status-connecting {
  background: rgba(245, 158, 11, 0.15);
  color: #f59e0b;
}

.ws-status-connecting .ws-dot {
  background: #f59e0b;
  animation: wsPulse 1s infinite;
}

.ws-status-connected {
  background: rgba(16, 185, 129, 0.15);
  color: #10b981;
}

.ws-status-connected .ws-dot {
  background: #10b981;
}

.ws-status-error {
  background: rgba(239, 68, 68, 0.15);
  color: #ef4444;
}

.ws-status-error .ws-dot {
  background: #ef4444;
}

@keyframes wsPulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.ws-url-row {
  display: flex;
  gap: 8px;
}

.ws-url {
  flex: 1;
}

.ws-send-row {
  display: flex;
  gap: 8px;
  align-items: flex-end;
}

.ws-send-input {
  flex: 1;
  resize: none;
}

.ws-empty {
  text-align: center;
  padding: 24px;
  color: var(--paper-dim);
  font-size: 12px;
}

.ws-message-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 500px;
  overflow-y: auto;
}

.ws-message-item {
  padding: 8px 12px;
  background: var(--ink-2);
  border-radius: 6px;
  border-left: 3px solid var(--line);
}

.ws-msg-sent {
  border-left-color: var(--kraft);
}

.ws-msg-received {
  border-left-color: #10b981;
}

.ws-msg-system {
  border-left-color: var(--paper-dim);
  opacity: 0.7;
}

.ws-msg-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 4px;
}

.ws-msg-type {
  font-size: 10px;
  font-weight: 600;
  color: var(--paper-dim);
  text-transform: uppercase;
}

.ws-msg-sent .ws-msg-type { color: var(--kraft); }
.ws-msg-received .ws-msg-type { color: #10b981; }

.ws-msg-time {
  font-size: 10px;
  color: var(--paper-dim);
  font-family: 'SFMono-Regular', Consolas, monospace;
}

.ws-msg-content {
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
  color: var(--paper);
  white-space: pre-wrap;
  word-break: break-all;
  margin: 0;
}

/* ==================== 二维码样式 ==================== */
.qrcode-result {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-top: 16px;
  padding: 16px;
  background: var(--ink-2);
  border-radius: 8px;
}

.qrcode-image {
  max-width: 256px;
  border-radius: 8px;
  background: white;
  padding: 8px;
}

.qrcode-decode-result {
  margin-top: 12px;
}

/* ==================== 响应式补充 ==================== */
@media (max-width: 768px) {
  .diff-inputs {
    grid-template-columns: 1fr;
  }

  .postman-url-row {
    flex-direction: column;
  }

  .postman-method {
    width: 100%;
  }

  .ws-url-row {
    flex-direction: column;
  }

  .regex-preset-grid {
    grid-template-columns: 1fr;
  }
}
</style>
