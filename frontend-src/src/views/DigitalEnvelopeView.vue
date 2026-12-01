<template>
  <div class="digital-envelope-workbench">
    <div class="workbench-header">
      <h2>🔐 数字信封工作台</h2>
      <p class="subtitle">银行级加密传输方案 | SM4+SM2 / AES+RSA</p>
    </div>

    <!-- 功能标签页 -->
    <div class="tabs">
      <button
        v-for="tab in tabs"
        :key="tab.id"
        :class="['tab-btn', { active: activeTab === tab.id }]"
        @click="activeTab = tab.id"
      >
        {{ tab.icon }} {{ tab.name }}
      </button>
    </div>

    <!-- 创建数字信封 -->
    <div v-if="activeTab === 'create'" class="tab-content">
      <div class="config-section">
        <h3>📮 创建数字信封</h3>
        <div class="form-group">
          <label>算法组合</label>
          <select v-model="envelopeType">
            <option value="sm4-sm2">SM4 + SM2 (国密标准)</option>
            <option value="aes-rsa">AES + RSA (国际标准)</option>
            <option value="auto">自动 (根据公钥类型)</option>
          </select>
        </div>

        <div class="form-group">
          <label>加密模式</label>
          <select v-model="encryptMode">
            <option value="ECB">ECB</option>
            <option value="CBC">CBC</option>
            <option value="CTR">CTR</option>
            <option value="GCM">GCM (仅 AES)</option>
          </select>
        </div>

        <div class="form-group" v-if="encryptMode !== 'ECB'">
          <label>IV (初始化向量)</label>
          <input
            v-model="envelopeIv"
            type="text"
            placeholder="留空自动生成"
            class="input-field"
          />
        </div>

        <div class="form-row">
          <div class="form-group half">
            <label>
              <input type="checkbox" v-model="enableHmac" />
              启用 HMAC 完整性校验
            </label>
          </div>
          <div class="form-group half">
            <label>信封有效期</label>
            <select v-model="expireHours">
              <option :value="null">永不过期</option>
              <option :value="1">1 小时</option>
              <option :value="24">24 小时</option>
              <option :value="72">3 天</option>
              <option :value="168">7 天</option>
              <option :value="720">30 天</option>
            </select>
          </div>
        </div>
      </div>

      <div class="key-section">
        <h3>🔑 密钥配置</h3>
        <div class="form-group">
          <label>接收方公钥</label>
          <textarea
            v-model="recipientPublicKey"
            class="textarea-field"
            placeholder="粘贴接收方公钥 (SM2 或 RSA PEM 格式)"
            rows="4"
          ></textarea>
        </div>

        <div class="key-actions">
          <button class="btn-secondary" @click="generateSessionKey">
            🎲 生成随机会话密钥
          </button>
          <span v-if="generatedKey" class="key-display">
            会话密钥: <code>{{ generatedKey }}</code>
          </span>
        </div>
      </div>

      <div class="data-section">
        <h3>📄 明文数据</h3>
        <textarea
          v-model="plaintext"
          class="textarea-field large"
          placeholder="输入需要加密的明文数据..."
          rows="6"
        ></textarea>
      </div>

      <div class="action-section">
        <button class="btn-primary" @click="createEnvelope" :disabled="loading">
          {{ loading ? '处理中...' : '🔒 创建数字信封' }}
        </button>
        <button class="btn-secondary" @click="resetCreateForm">清空</button>
      </div>

      <!-- 信封结果 -->
      <div v-if="envelopeResult" class="result-section">
        <h3>📦 生成的数字信封</h3>
        <div class="envelope-display">
          <div class="envelope-field">
            <label>算法</label>
            <code>{{ envelopeResult.algorithm }}</code>
          </div>
          <div class="envelope-field">
            <label>模式</label>
            <code>{{ envelopeResult.mode }}</code>
          </div>
          <div class="envelope-field">
            <label>加密密钥</label>
            <div class="copy-container">
              <code class="scroll-code">{{ envelopeResult.encryptedKey }}</code>
              <button class="btn-copy" @click="copyToClipboard(envelopeResult.encryptedKey)">复制</button>
            </div>
          </div>
          <div class="envelope-field">
            <label>加密数据</label>
            <div class="copy-container">
              <code class="scroll-code">{{ envelopeResult.encryptedData }}</code>
              <button class="btn-copy" @click="copyToClipboard(envelopeResult.encryptedData)">复制</button>
            </div>
          </div>
          <div class="envelope-field" v-if="envelopeResult.nonce">
            <label>随机数 (Nonce)</label>
            <code>{{ envelopeResult.nonce }}</code>
          </div>
          <div class="envelope-field" v-if="envelopeResult.hmac">
            <label>HMAC 校验值</label>
            <div class="copy-container">
              <code class="scroll-code">{{ envelopeResult.hmac }}</code>
              <button class="btn-copy" @click="copyToClipboard(envelopeResult.hmac)">复制</button>
            </div>
          </div>
          <div class="envelope-field" v-if="envelopeResult.expireTime">
            <label>过期时间</label>
            <code>{{ new Date(Number(envelopeResult.expireTime) * 1000).toLocaleString() }}</code>
          </div>
          <div class="envelope-field">
            <label>创建时间</label>
            <code>{{ new Date(Number(envelopeResult.timestamp) * 1000).toLocaleString() }}</code>
          </div>
        </div>
        <button class="btn-secondary" @click="copyFullEnvelope">📋 复制完整信封 JSON</button>
      </div>
    </div>

    <!-- 解析数字信封 -->
    <div v-if="activeTab === 'parse'" class="tab-content">
      <div class="config-section">
        <h3>📂 解析数字信封</h3>
        <div class="form-group">
          <label>信封数据 (JSON)</label>
          <textarea
            v-model="envelopeJson"
            class="textarea-field large"
            placeholder="粘贴数字信封的 JSON 数据..."
            rows="8"
          ></textarea>
        </div>

        <div class="form-group">
          <label>接收方私钥</label>
          <textarea
            v-model="recipientPrivateKey"
            class="textarea-field"
            placeholder="粘贴你的私钥用于解密..."
            rows="4"
          ></textarea>
        </div>

        <div class="action-section">
          <button class="btn-primary" @click="parseEnvelope" :disabled="loading">
            {{ loading ? '处理中...' : '🔓 解析数字信封' }}
          </button>
          <button class="btn-secondary" @click="resetParseForm">清空</button>
        </div>
      </div>

      <!-- 解析结果 -->
      <div v-if="parseResult" class="result-section">
        <div :class="['result-box', { success: parseResult.success, error: !parseResult.success }]">
          <div v-if="parseResult.success">
            <h3>✅ 解析成功</h3>
            <div class="result-field">
              <label>解密后的明文</label>
              <div class="copy-container">
                <code class="scroll-code">{{ parseResult.plaintext }}</code>
                <button class="btn-copy" @click="copyToClipboard(parseResult.plaintext)">复制</button>
              </div>
            </div>
            <div class="result-field">
              <label>会话密钥</label>
              <code>{{ parseResult.sessionKey || parseResult.sm4Key || parseResult.aesKey }}</code>
            </div>
            <div class="result-field">
              <label>算法</label>
              <code>{{ parseResult.algorithm }}</code>
            </div>
            <div class="result-field" v-if="parseResult.hmacValid !== undefined">
              <label>HMAC 完整性校验</label>
              <code :class="{ 'text-success': parseResult.hmacValid, 'text-error': !parseResult.hmacValid }">
                {{ parseResult.hmacValid ? '✅ 校验通过' : '❌ 校验失败' }}
              </code>
            </div>
            <div class="result-field" v-if="parseResult.signatureValid !== undefined">
              <label>数字签名验证</label>
              <code :class="{ 'text-success': parseResult.signatureValid, 'text-error': !parseResult.signatureValid }">
                {{ parseResult.signatureValid ? '✅ 签名有效' : '❌ 签名无效' }}
              </code>
            </div>
          </div>
          <div v-else>
            <h3>{{ parseResult.expired ? '⏰ 信封已过期' : '❌ 解析失败' }}</h3>
            <p class="error-message">{{ parseResult.error }}</p>
            <div v-if="parseResult.expired" class="expire-info">
              <p>信封过期时间：{{ new Date(Number(parseResult.expireTime) * 1000).toLocaleString() }}</p>
              <p>当前时间：{{ new Date(Number(parseResult.currentTime) * 1000).toLocaleString() }}</p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 数字签名 -->
    <div v-if="activeTab === 'sign'" class="tab-content">
      <div class="config-section">
        <h3>✍️ 数字签名</h3>
        <div class="form-group">
          <label>签名算法</label>
          <select v-model="signAlgorithm">
            <option value="sm3">SM3 (国密)</option>
            <option value="rsa">RSA-SHA256</option>
          </select>
        </div>

        <div class="form-group">
          <label>签名内容</label>
          <textarea
            v-model="signContent"
            class="textarea-field"
            placeholder="输入需要签名的内容..."
            rows="4"
          ></textarea>
        </div>

        <div class="form-group">
          <label>私钥</label>
          <textarea
            v-model="signPrivateKey"
            class="textarea-field"
            placeholder="粘贴签名私钥..."
            rows="4"
          ></textarea>
        </div>

        <div class="action-section">
          <button class="btn-primary" @click="createSignature" :disabled="loading">
            {{ loading ? '处理中...' : '✍️ 生成签名' }}
          </button>
        </div>
      </div>

      <!-- 签名结果 -->
      <div v-if="signatureResult" class="result-section">
        <div :class="['result-box', { success: signatureResult.success, error: !signatureResult.success }]">
          <div v-if="signatureResult.success">
            <h3>✅ 签名生成成功</h3>
            <div class="result-field">
              <label>签名值</label>
              <div class="copy-container">
                <code class="scroll-code">{{ signatureResult.signature }}</code>
                <button class="btn-copy" @click="copyToClipboard(signatureResult.signature)">复制</button>
              </div>
            </div>
          </div>
          <div v-else>
            <h3>❌ 签名失败</h3>
            <p class="error-message">{{ signatureResult.error }}</p>
          </div>
        </div>
      </div>

      <!-- 验证签名 -->
      <h3 class="section-divider">🔍 验证签名</h3>
      <div class="form-group">
        <label>原始内容</label>
        <textarea
          v-model="verifyContent"
          class="textarea-field"
          placeholder="输入原始内容..."
          rows="4"
        ></textarea>
      </div>

      <div class="form-group">
        <label>签名值</label>
        <textarea
          v-model="verifySignature"
          class="textarea-field"
          placeholder="粘贴签名值..."
          rows="3"
        ></textarea>
      </div>

      <div class="form-group">
        <label>公钥</label>
        <textarea
          v-model="verifyPublicKey"
          class="textarea-field"
          placeholder="粘贴公钥..."
          rows="4"
        ></textarea>
      </div>

      <div class="action-section">
        <button class="btn-primary" @click="verifySignatureFn" :disabled="loading">
          {{ loading ? '处理中...' : '🔍 验证签名' }}
        </button>
      </div>

      <div v-if="verifyResult" class="result-section">
        <div :class="['result-box', { success: verifyResult.valid, error: !verifyResult.valid }]">
          <h3>{{ verifyResult.valid ? '✅ 签名有效' : '❌ 签名无效' }}</h3>
          <p>{{ verifyResult.message }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'DigitalEnvelopeWorkbench',
  data() {
    return {
      activeTab: 'create',
      tabs: [
        { id: 'create', name: '创建信封', icon: '🔒' },
        { id: 'parse', name: '解析信封', icon: '🔓' },
        { id: 'sign', name: '数字签名', icon: '✍️' }
      ],

      // 创建信封
      envelopeType: 'sm4-sm2',
      encryptMode: 'ECB',
      envelopeIv: '',
      enableHmac: true,
      expireHours: null,
      recipientPublicKey: '',
      plaintext: '',
      generatedKey: '',
      envelopeResult: null,

      // 解析信封
      envelopeJson: '',
      recipientPrivateKey: '',
      parseResult: null,

      // 签名
      signAlgorithm: 'sm3',
      signContent: '',
      signPrivateKey: '',
      signatureResult: null,

      // 验证签名
      verifyContent: '',
      verifySignature: '',
      verifyPublicKey: '',
      verifyResult: null,

      loading: false
    }
  },
  methods: {
    async createEnvelope() {
      if (!this.plaintext || !this.recipientPublicKey) {
        alert('请填写明文数据和接收方公钥')
        return
      }

      this.loading = true
      try {
        const response = await fetch('/api/digital-envelope/create', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            plaintext: this.plaintext,
            public_key: this.recipientPublicKey,
            key_type: this.envelopeType === 'aes-rsa' ? 'aes' : 'sm4',
            mode: this.encryptMode,
            iv: this.envelopeIv || undefined,
            enable_hmac: this.enableHmac,
            expire_hours: this.expireHours
          })
        })
        const data = await response.json()
        if (data.success) {
          this.envelopeResult = data.envelope
        } else {
          alert('创建失败: ' + data.error)
        }
      } catch (error) {
        alert('请求失败: ' + error.message)
      } finally {
        this.loading = false
      }
    },

    async parseEnvelope() {
      if (!this.envelopeJson || !this.recipientPrivateKey) {
        alert('请填写信封数据和接收方私钥')
        return
      }

      this.loading = true
      try {
        let envelope = this.envelopeJson
        try {
          envelope = JSON.parse(this.envelopeJson)
        } catch (e) {
          alert('信封 JSON 格式错误')
          return
        }

        const response = await fetch('/api/digital-envelope/parse', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            envelope: envelope,
            private_key: this.recipientPrivateKey
          })
        })
        this.parseResult = await response.json()
      } catch (error) {
        alert('请求失败: ' + error.message)
      } finally {
        this.loading = false
      }
    },

    async generateSessionKey() {
      try {
        const keyType = this.envelopeType === 'aes-rsa' ? 'aes256' : 'sm4'
        const response = await fetch('/api/digital-envelope/generate-key', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ key_type: keyType })
        })
        const data = await response.json()
        if (data.success) {
          this.generatedKey = data.key
          alert(`已生成 ${data.length} 位${keyType.toUpperCase()}会话密钥`)
        }
      } catch (error) {
        alert('生成密钥失败: ' + error.message)
      }
    },

    async createSignature() {
      if (!this.signContent || !this.signPrivateKey) {
        alert('请填写签名内容和私钥')
        return
      }

      this.loading = true
      try {
        const response = await fetch('/api/digital-envelope/sign', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            content: this.signContent,
            private_key: this.signPrivateKey,
            algorithm: this.signAlgorithm
          })
        })
        this.signatureResult = await response.json()
      } catch (error) {
        alert('请求失败: ' + error.message)
      } finally {
        this.loading = false
      }
    },

    async verifySignatureFn() {
      if (!this.verifyContent || !this.verifySignature || !this.verifyPublicKey) {
        alert('请填写完整验证信息')
        return
      }

      this.loading = true
      try {
        const response = await fetch('/api/digital-envelope/verify', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            content: this.verifyContent,
            signature: this.verifySignature,
            public_key: this.verifyPublicKey,
            algorithm: this.signAlgorithm
          })
        })
        this.verifyResult = await response.json()
      } catch (error) {
        alert('请求失败: ' + error.message)
      } finally {
        this.loading = false
      }
    },

    copyToClipboard(text) {
      navigator.clipboard.writeText(text).then(() => {
        alert('已复制到剪贴板')
      })
    },

    copyFullEnvelope() {
      if (this.envelopeResult) {
        this.copyToClipboard(JSON.stringify(this.envelopeResult, null, 2))
      }
    },

    resetCreateForm() {
      this.plaintext = ''
      this.recipientPublicKey = ''
      this.envelopeIv = ''
      this.generatedKey = ''
      this.envelopeResult = null
    },

    resetParseForm() {
      this.envelopeJson = ''
      this.recipientPrivateKey = ''
      this.parseResult = null
    }
  }
}
</script>

<style scoped>
.digital-envelope-workbench {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}

.workbench-header {
  text-align: center;
  margin-bottom: 30px;
}

.workbench-header h2 {
  font-size: 28px;
  color: #1a1a2e;
  margin-bottom: 8px;
}

.workbench-header .subtitle {
  color: #666;
  font-size: 14px;
}

.tabs {
  display: flex;
  gap: 10px;
  margin-bottom: 30px;
  border-bottom: 2px solid #e0e0e0;
  padding-bottom: 10px;
}

.tab-btn {
  padding: 10px 20px;
  border: none;
  background: #f5f5f5;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
}

.tab-btn:hover {
  background: #e0e0e0;
}

.tab-btn.active {
  background: #4a90d9;
  color: white;
}

.tab-content {
  background: white;
  border-radius: 8px;
  padding: 24px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}

.config-section, .key-section, .data-section {
  margin-bottom: 24px;
}

.config-section h3, .key-section h3, .data-section h3 {
  font-size: 18px;
  color: #333;
  margin-bottom: 16px;
  padding-bottom: 8px;
  border-bottom: 1px solid #eee;
}

.form-group {
  margin-bottom: 16px;
}

.form-row {
  display: flex;
  gap: 16px;
}

.form-row .form-group.half {
  flex: 1;
}

.form-group label {
  display: block;
  margin-bottom: 6px;
  font-weight: 500;
  color: #555;
}

.form-group label input[type="checkbox"] {
  margin-right: 6px;
}

.text-success {
  color: #4caf50;
  font-weight: bold;
}

.text-error {
  color: #f44336;
  font-weight: bold;
}

.expire-info {
  margin-top: 12px;
  padding: 12px;
  background: #fff3e0;
  border: 1px solid #ff9800;
  border-radius: 4px;
  font-size: 13px;
}

.expire-info p {
  margin: 4px 0;
}

.form-group select,
.input-field,
.textarea-field {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 14px;
  font-family: inherit;
}

.textarea-field {
  resize: vertical;
  font-family: monospace;
}

.textarea-field.large {
  min-height: 120px;
}

.key-actions {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-top: 12px;
}

.key-display {
  font-size: 13px;
  color: #666;
}

.key-display code {
  background: #f0f0f0;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.action-section {
  display: flex;
  gap: 12px;
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #eee;
}

.btn-primary {
  padding: 12px 24px;
  background: #4a90d9;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 500;
  transition: background 0.3s;
}

.btn-primary:hover {
  background: #357abd;
}

.btn-primary:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.btn-secondary {
  padding: 12px 24px;
  background: #f5f5f5;
  color: #333;
  border: 1px solid #ddd;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
}

.btn-secondary:hover {
  background: #e0e0e0;
}

.result-section {
  margin-top: 30px;
  padding-top: 24px;
  border-top: 2px solid #e0e0e0;
}

.result-section h3 {
  font-size: 18px;
  color: #333;
  margin-bottom: 16px;
}

.envelope-display {
  background: #f8f9fa;
  border-radius: 8px;
  padding: 20px;
  margin-bottom: 16px;
}

.envelope-field {
  margin-bottom: 16px;
}

.envelope-field label {
  display: block;
  font-size: 12px;
  color: #666;
  margin-bottom: 4px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.envelope-field code {
  display: block;
  background: white;
  padding: 10px;
  border-radius: 4px;
  font-size: 13px;
  word-break: break-all;
  border: 1px solid #e0e0e0;
}

.scroll-code {
  max-height: 100px;
  overflow-y: auto;
  display: block;
}

.copy-container {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.copy-container code {
  flex: 1;
}

.btn-copy {
  padding: 6px 12px;
  background: #e0e0e0;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  white-space: nowrap;
}

.btn-copy:hover {
  background: #d0d0d0;
}

.result-box {
  padding: 20px;
  border-radius: 8px;
  margin-bottom: 16px;
}

.result-box.success {
  background: #e8f5e9;
  border: 1px solid #4caf50;
}

.result-box.error {
  background: #ffebee;
  border: 1px solid #f44336;
}

.result-box h3 {
  margin-top: 0;
  margin-bottom: 12px;
}

.result-field {
  margin-bottom: 12px;
}

.result-field label {
  display: block;
  font-size: 12px;
  color: #666;
  margin-bottom: 4px;
}

.error-message {
  color: #f44336;
  font-size: 14px;
}

.section-divider {
  margin-top: 40px;
  margin-bottom: 20px;
  padding-top: 20px;
  border-top: 2px dashed #e0e0e0;
  font-size: 18px;
  color: #333;
}
</style>
