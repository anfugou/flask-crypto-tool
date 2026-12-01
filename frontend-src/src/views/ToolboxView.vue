<script setup>
import { ref, computed } from 'vue';
import { useRouter } from 'vue-router';
import PageHead from '../components/PageHead.vue';

const router = useRouter();

// 工具分类
const categories = [
  { id: 'all', name: '全部工具', icon: '🛠️' },
  { id: 'dev', name: '开发工具', icon: '💻' },
  { id: 'encode', name: '编解码转换', icon: '🔄' },
  { id: 'image', name: '图像处理', icon: '🖼️' },
  { id: 'efficiency', name: '效率工具', icon: '⚡' },
  { id: 'calc', name: '计算工具', icon: '🔢' },
  { id: 'other', name: '其他工具', icon: '📦' },
];

// 工具列表
const tools = [
  // 开发工具类
  { id: 'js-beautify', name: 'JS 解码/美化', category: 'dev', icon: 'JS', desc: 'JavaScript 代码格式化、美化、压缩' },
  { id: 'text-diff', name: '文本/JSON Diff', category: 'dev', icon: '≠', desc: '文本对比、JSON 结构化比对' },
  { id: 'code-beautify', name: '代码美化工具', category: 'dev', icon: 'CB', desc: '多语言代码格式化美化' },
  { id: 'code-minify', name: '代码压缩工具', category: 'dev', icon: 'ZIP', desc: 'HTML/JS/CSS 代码压缩' },
  { id: 'postman', name: '简易 Postman', category: 'dev', icon: 'API', desc: 'HTTP 接口调试工具' },
  { id: 'websocket', name: 'WebSocket 工具', category: 'dev', icon: 'WS', desc: 'WebSocket 连接测试' },
  { id: 'regex', name: '正则公式速查', category: 'dev', icon: 'RE', desc: '正则表达式速查与测试' },

  // 编解码转换类
  { id: 'encode', name: '信息编码转换', category: 'encode', icon: 'EN', desc: 'Base64/URL/Hex/Unicode 编解码' },
  { id: 'base-convert', name: '进制转换工具', category: 'encode', icon: '36', desc: '2-36 进制互转' },
  { id: 'timestamp', name: '时间(戳)转换', category: 'encode', icon: 'TS', desc: '时间戳与日期互转' },
  { id: 'color', name: '颜色转换工具', category: 'encode', icon: 'RGB', desc: 'HEX/RGB/HSL 颜色互转' },
  { id: 'jwt', name: 'JWT 解码器', category: 'encode', icon: '🔐', desc: 'JWT Token 解码与验证 (jwt.io)' },

  // 图像处理类
  { id: 'qrcode', name: '二维码生成/解码', category: 'image', icon: 'QR', desc: '二维码生成与识别' },
  { id: 'image-base64', name: '图片转 Base64', category: 'image', icon: '64', desc: '图片与 Base64 互转' },

  // 效率工具类
  { id: 'markdown', name: 'Markdown 转换', category: 'efficiency', icon: 'MD', desc: 'Markdown 编写与预览' },
  { id: 'crontab', name: 'Crontab 工具', category: 'efficiency', icon: 'CR', desc: 'Crontab 表达式生成' },

  // 计算工具类
  { id: 'password', name: '随机密码生成', category: 'calc', icon: 'PW', desc: '安全密码随机生成' },
  { id: 'uuid', name: 'UUID/ID 生成器', category: 'calc', icon: 'ID', desc: 'UUID/Snowflake ID 生成' },

  // 其他工具
  { id: 'storage-unit', name: '存储单位转换', category: 'other', icon: 'BU', desc: 'B/KB/MB/GB/TB 换算' },
];

const selectedCategory = ref('all');
const searchQuery = ref('');

const filteredTools = computed(() => {
  let result = tools;
  if (selectedCategory.value !== 'all') {
    result = result.filter(t => t.category === selectedCategory.value);
  }
  if (searchQuery.value.trim()) {
    const query = searchQuery.value.toLowerCase();
    result = result.filter(t =>
      t.name.toLowerCase().includes(query) ||
      t.desc.toLowerCase().includes(query)
    );
  }
  return result;
});

const getCategoryName = (categoryId) => {
  return categories.find(c => c.id === categoryId)?.name || '其他';
};

const groupedTools = computed(() => {
  const groups = {};
  filteredTools.value.forEach(tool => {
    if (!groups[tool.category]) {
      groups[tool.category] = [];
    }
    groups[tool.category].push(tool);
  });
  return groups;
});

const openTool = (tool) => {
  router.push(`/toolbox/${tool.id}`);
};
</script>

<template>
  <div class="page toolbox-page">
    <PageHead
      title="工具箱"
      subtitle="开发者常用工具集合，包含编解码、格式化、生成器等功能"
    />

    <!-- 分类导航 -->
    <div class="category-nav">
      <button
        v-for="cat in categories"
        :key="cat.id"
        class="category-btn"
        :class="{ active: selectedCategory === cat.id }"
        @click="selectedCategory = cat.id"
      >
        <span class="cat-icon">{{ cat.icon }}</span>
        <span class="cat-name">{{ cat.name }}</span>
      </button>
    </div>

    <!-- 搜索框 -->
    <div class="search-box">
      <input
        v-model="searchQuery"
        type="text"
        placeholder="搜索工具..."
        class="search-input"
      />
    </div>

    <!-- 工具网格 -->
    <div class="tools-grid">
      <div v-for="(group, categoryId) in groupedTools" :key="categoryId" class="tool-group">
        <h3 class="group-title">
          <span class="group-icon">{{ categories.find(c => c.id === categoryId)?.icon }}</span>
          {{ getCategoryName(categoryId) }}
        </h3>
        <div class="group-cards">
          <div
            v-for="tool in group"
            :key="tool.id"
            class="tool-card"
            @click="openTool(tool)"
          >
            <div class="tool-icon">{{ tool.icon }}</div>
            <div class="tool-info">
              <h4 class="tool-name">
                {{ tool.name }}
                <span class="tool-badge implemented">已实现</span>
              </h4>
              <p class="tool-desc">{{ tool.desc }}</p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-if="filteredTools.length === 0" class="empty-state">
      <p>没有找到匹配的工具</p>
    </div>
  </div>
</template>

<style scoped>
.toolbox-page {
  max-width: 1400px;
  margin: 0 auto;
}

.category-nav {
  display: flex;
  gap: 8px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

.category-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  background: var(--ink-1);
  border: 1px solid var(--line);
  border-radius: 6px;
  color: var(--paper-dim);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.category-btn:hover {
  background: var(--ink-2);
  color: var(--paper);
}

.category-btn.active {
  background: var(--kraft);
  color: var(--ink);
  border-color: var(--kraft);
}

.cat-icon {
  font-size: 14px;
}

.search-box {
  margin-bottom: 24px;
}

.search-input {
  width: 100%;
  max-width: 400px;
  padding: 10px 14px;
  background: var(--ink-1);
  border: 1px solid var(--line);
  border-radius: 6px;
  color: var(--paper);
  font-size: 13px;
  outline: none;
  transition: border-color 0.15s ease;
}

.search-input:focus {
  border-color: var(--kraft);
}

.search-input::placeholder {
  color: var(--paper-faint);
}

.tools-grid {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.tool-group {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.group-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  font-weight: 600;
  color: var(--paper);
  margin: 0;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--line);
}

.group-icon {
  font-size: 16px;
}

.group-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 12px;
}

.tool-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px;
  background: var(--ink-1);
  border: 1px solid var(--line);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.tool-card:hover {
  background: var(--ink-2);
  border-color: var(--kraft);
  transform: translateY(-2px);
}

.tool-icon {
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--ink-3);
  border-radius: 8px;
  font-size: 14px;
  font-weight: 700;
  color: var(--kraft);
  flex-shrink: 0;
}

.tool-info {
  flex: 1;
  min-width: 0;
}

.tool-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--paper);
  margin: 0 0 4px 0;
  display: flex;
  align-items: center;
  gap: 6px;
}

.tool-badge {
  font-size: 9px;
  padding: 2px 6px;
  border-radius: 3px;
  font-weight: 500;
}

.tool-badge.implemented {
  background: var(--sage);
  color: white;
}

.tool-desc {
  font-size: 11px;
  color: var(--paper-dim);
  margin: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.empty-state {
  text-align: center;
  padding: 60px 20px;
  color: var(--paper-dim);
  font-size: 13px;
}
</style>
