<script setup>
import { reactive, ref, onMounted, computed } from "vue";
import { useRouter } from "vue-router";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import Stamp from "../components/Stamp.vue";
import Modal from "../components/Modal.vue";
import { toast } from "../store.js";

const router = useRouter();
const loading = ref(false);
const templates = reactive([]);
const showCreateModal = ref(false);
const showEditModal = ref(false);
const showPreviewModal = ref(false);
const showGenerateModal = ref(false);

const draft = reactive({
  name: "",
  description: "",
  template_type: "custom",
  default_format: "md",
  config: {
    sections: ["summary", "history"],
    date_range: "all",
    include_private_keys: false,
    history_limit: 100
  }
});

const editingTemplate = ref(null);
const previewTemplate = ref(null);
const generateTemplate = ref(null);

const generateDraft = reactive({
  project_id: "",
  format: "md",
  date_from: "",
  date_to: ""
});

const projects = reactive([]);

const sectionLabels = {
  summary: "📊 概览统计",
  history: "📋 操作历史",
  statistics: "📈 数据分析",
  api_analysis: "🔗 接口分析",
  api_list: "📑 接口列表",
  api_frequency: "📊 调用频次",
  api_details: "📝 接口详情",
  encryption_distribution: "🔐 加密分布",
  configs: "🔐 配置方案",
  keys: "🔑 密钥清单",
  key_info: "🔑 密钥信息",
  algorithms: "🧮 算法信息",
  algorithm_summary: "📊 算法汇总",
  mode_distribution: "📈 模式分布",
  key_usage: "🔑 密钥使用",
  project_info: "📁 项目信息",
  recent_history: "🕐 最近记录"
};

const formatLabels = {
  md: "Markdown",
  pdf: "PDF",
  zip: "ZIP 压缩包",
  excel: "Excel"
};

async function loadTemplates() {
  loading.value = true;
  try {
    const res = await fetch("/api/cd/report-templates");
    const data = await res.json();
    if (data.success) {
      templates.splice(0, templates.length, ...data.templates);
    }
  } catch (e) {
    console.warn("加载模板失败", e);
  } finally {
    loading.value = false;
  }
}

async function loadProjects() {
  try {
    const res = await fetch("/api/cd/projects");
    const data = await res.json();
    if (data.success) {
      projects.splice(0, projects.length, ...data.projects);
    }
  } catch (e) {
    console.warn("加载项目失败", e);
  }
}

async function initBuiltinTemplates() {
  try {
    const res = await fetch("/api/cd/report-templates/init-builtins", { method: "POST" });
    const data = await res.json();
    if (data.success) {
      if (data.created > 0) {
        toast(`已初始化 ${data.created} 个内置模板`);
        loadTemplates();
      }
    }
  } catch (e) {
    console.warn("初始化内置模板失败", e);
  }
}

function openCreateModal() {
  draft.name = "";
  draft.description = "";
  draft.template_type = "custom";
  draft.default_format = "md";
  draft.config = {
    sections: ["summary", "history"],
    date_range: "all",
    include_private_keys: false,
    history_limit: 100
  };
  showCreateModal.value = true;
}

async function createTemplate() {
  if (!draft.name.trim()) {
    toast("请输入模板名称", "bad");
    return;
  }
  try {
    const res = await fetch("/api/cd/report-templates", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(draft)
    });
    const data = await res.json();
    if (data.success) {
      templates.push(data.template);
      showCreateModal.value = false;
      toast("模板创建成功");
    } else {
      toast(data.error || "创建失败", "bad");
    }
  } catch (e) {
    toast("请求失败", "bad");
  }
}

function openEditModal(template) {
  if (template.is_builtin) {
    toast("内置模板不可编辑", "bad");
    return;
  }
  editingTemplate.value = { ...template, config: { ...template.config } };
  showEditModal.value = true;
}

async function saveEdit() {
  if (!editingTemplate.value.name.trim()) {
    toast("请输入模板名称", "bad");
    return;
  }
  try {
    const res = await fetch(`/api/cd/report-templates/${editingTemplate.value.id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: editingTemplate.value.name,
        description: editingTemplate.value.description,
        default_format: editingTemplate.value.default_format,
        config: editingTemplate.value.config
      })
    });
    const data = await res.json();
    if (data.success) {
      const idx = templates.findIndex(t => t.id === data.template.id);
      if (idx >= 0) templates[idx] = data.template;
      showEditModal.value = false;
      toast("模板更新成功");
    } else {
      toast(data.error || "更新失败", "bad");
    }
  } catch (e) {
    toast("请求失败", "bad");
  }
}

async function deleteTemplate(template) {
  if (template.is_builtin) {
    toast("内置模板不可删除", "bad");
    return;
  }
  if (!confirm(`确定要删除模板「${template.name}」吗？`)) return;
  try {
    const res = await fetch(`/api/cd/report-templates/${template.id}`, { method: "DELETE" });
    const data = await res.json();
    if (data.success) {
      const idx = templates.findIndex(t => t.id === template.id);
      if (idx >= 0) templates.splice(idx, 1);
      toast("模板已删除");
    }
  } catch (e) {
    toast("请求失败", "bad");
  }
}

function previewTemplateFn(template) {
  previewTemplate.value = template;
  showPreviewModal.value = true;
}

function openGenerateModal(template) {
  generateTemplate.value = template;
  generateDraft.format = template.default_format || "md";
  generateDraft.project_id = "";
  generateDraft.date_from = "";
  generateDraft.date_to = "";
  showGenerateModal.value = true;
}

async function generateReport() {
  if (!generateDraft.project_id) {
    toast("请选择项目", "bad");
    return;
  }
  try {
    const res = await fetch("/api/cd/reports/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        template_id: generateTemplate.value.id,
        project_id: generateDraft.project_id,
        format: generateDraft.format,
        date_from: generateDraft.date_from || null,
        date_to: generateDraft.date_to || null
      })
    });
    if (res.ok) {
      const blob = await res.blob();
      const disposition = res.headers.get('Content-Disposition') || '';
      let filename = `report_${Date.now()}`;
      const match = disposition.match(/filename="?(.+?)"?$/);
      if (match) filename = match[1];
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      showGenerateModal.value = false;
      toast("报告已生成并下载");
    } else {
      const errData = await res.json().catch(() => ({}));
      toast(errData.error || "生成失败", "bad");
    }
  } catch (e) {
    console.error("生成报告失败", e);
    toast("请求失败", "bad");
  }
}

function toggleSection(section) {
  const idx = draft.config.sections.indexOf(section);
  if (idx >= 0) {
    draft.config.sections.splice(idx, 1);
  } else {
    draft.config.sections.push(section);
  }
}

function toggleEditSection(section) {
  const idx = editingTemplate.value.config.sections.indexOf(section);
  if (idx >= 0) {
    editingTemplate.value.config.sections.splice(idx, 1);
  } else {
    editingTemplate.value.config.sections.push(section);
  }
}

const builtinTemplates = computed(() => templates.filter(t => t.is_builtin));
const customTemplates = computed(() => templates.filter(t => !t.is_builtin));

onMounted(() => {
  loadTemplates();
  loadProjects();
  initBuiltinTemplates();
});
</script>

<template>
  <div>
    <PageHead
      no="08"
      title="报告模板"
      lede="预设和自定义报告模板，快速生成审计汇报、密钥清单、项目总览等报告。"
    >
      <template #actions>
        <button class="btn primary" @click="openCreateModal">+ 新建模板</button>
      </template>
    </PageHead>

    <!-- 内置模板 -->
    <CaseCard no="TPL-A" title="预设模板" :sub="`${builtinTemplates.length} 个`">
      <div class="template-grid">
        <div v-for="t in builtinTemplates" :key="t.id" class="template-card builtin">
          <div class="template-header">
            <span class="template-icon">📋</span>
            <div>
              <div class="template-name">{{ t.name }}</div>
              <div class="template-desc">{{ t.description }}</div>
            </div>
          </div>
          <div class="template-meta">
            <span class="template-format">{{ formatLabels[t.default_format] }}</span>
            <Stamp tone="ok">内置</Stamp>
          </div>
          <div class="template-actions">
            <button class="btn ghost sm" @click="previewTemplateFn(t)">预览</button>
            <button class="btn primary sm" @click="openGenerateModal(t)">生成报告</button>
          </div>
        </div>
        <div v-if="!builtinTemplates.length" class="template-empty">
          暂无预设模板
        </div>
      </div>
    </CaseCard>

    <!-- 自定义模板 -->
    <CaseCard no="TPL-B" title="自定义模板" :sub="`${customTemplates.length} 个`" style="margin-top: 16px">
      <template #actions>
        <button class="btn ghost sm" @click="openCreateModal">+ 新建</button>
      </template>
      <div class="template-grid">
        <div v-for="t in customTemplates" :key="t.id" class="template-card">
          <div class="template-header">
            <span class="template-icon">📄</span>
            <div>
              <div class="template-name">{{ t.name }}</div>
              <div class="template-desc">{{ t.description || '无描述' }}</div>
            </div>
          </div>
          <div class="template-meta">
            <span class="template-format">{{ formatLabels[t.default_format] }}</span>
            <span class="template-sections">{{ t.config?.sections?.length || 0 }} 个内容块</span>
          </div>
          <div class="template-actions">
            <button class="btn ghost sm" @click="previewTemplateFn(t)">预览</button>
            <button class="btn ghost sm" @click="openEditModal(t)">编辑</button>
            <button class="btn primary sm" @click="openGenerateModal(t)">生成</button>
            <button class="btn ghost sm bad" @click="deleteTemplate(t)">删除</button>
          </div>
        </div>
        <div v-if="!customTemplates.length" class="template-empty">
          暂无自定义模板，点击「+ 新建」创建
        </div>
      </div>
    </CaseCard>

    <!-- 创建模板弹窗 -->
    <Modal :open="showCreateModal" no="TPL-N" title="新建报告模板" @close="showCreateModal = false">
      <div class="form-grid">
        <div class="field full">
          <label>模板名称 *</label>
          <input v-model="draft.name" class="input" placeholder="如：月度安全审计报告" />
        </div>
        <div class="field full">
          <label>模板描述</label>
          <textarea v-model="draft.description" class="textarea" rows="2" placeholder="模板用途说明..." />
        </div>
        <div class="field">
          <label>默认导出格式</label>
          <select v-model="draft.default_format" class="select">
            <option value="md">Markdown</option>
            <option value="pdf">PDF</option>
            <option value="zip">ZIP 压缩包</option>
            <option value="excel">Excel</option>
          </select>
        </div>
        <div class="field full">
          <label>包含内容</label>
          <div class="section-checkboxes">
            <label v-for="(label, key) in sectionLabels" :key="key" class="checkbox-label">
              <input type="checkbox" :checked="draft.config.sections.includes(key)" @change="toggleSection(key)" />
              <span>{{ label }}</span>
            </label>
          </div>
        </div>
        <div class="field">
          <label>日期范围</label>
          <select v-model="draft.config.date_range" class="select">
            <option value="all">全部</option>
            <option value="last_7_days">最近7天</option>
            <option value="last_30_days">最近30天</option>
            <option value="last_90_days">最近90天</option>
            <option value="this_month">本月</option>
            <option value="last_month">上月</option>
          </select>
        </div>
        <div class="field">
          <label>历史记录条数限制</label>
          <input v-model.number="draft.config.history_limit" type="number" class="input" min="10" max="10000" />
        </div>
      </div>
      <template #foot>
        <button class="btn" @click="showCreateModal = false">取消</button>
        <button class="btn primary" @click="createTemplate">创建模板</button>
      </template>
    </Modal>

    <!-- 编辑模板弹窗 -->
    <Modal :open="showEditModal" no="TPL-E" title="编辑报告模板" @close="showEditModal = false">
      <div v-if="editingTemplate" class="form-grid">
        <div class="field full">
          <label>模板名称 *</label>
          <input v-model="editingTemplate.name" class="input" />
        </div>
        <div class="field full">
          <label>模板描述</label>
          <textarea v-model="editingTemplate.description" class="textarea" rows="2" />
        </div>
        <div class="field">
          <label>默认导出格式</label>
          <select v-model="editingTemplate.default_format" class="select">
            <option value="md">Markdown</option>
            <option value="pdf">PDF</option>
            <option value="zip">ZIP 压缩包</option>
            <option value="excel">Excel</option>
          </select>
        </div>
        <div class="field full">
          <label>包含内容</label>
          <div class="section-checkboxes">
            <label v-for="(label, key) in sectionLabels" :key="key" class="checkbox-label">
              <input type="checkbox" :checked="editingTemplate.config.sections.includes(key)" @change="toggleEditSection(key)" />
              <span>{{ label }}</span>
            </label>
          </div>
        </div>
        <div class="field">
          <label>日期范围</label>
          <select v-model="editingTemplate.config.date_range" class="select">
            <option value="all">全部</option>
            <option value="last_7_days">最近7天</option>
            <option value="last_30_days">最近30天</option>
            <option value="last_90_days">最近90天</option>
            <option value="this_month">本月</option>
            <option value="last_month">上月</option>
          </select>
        </div>
        <div class="field">
          <label>历史记录条数限制</label>
          <input v-model.number="editingTemplate.config.history_limit" type="number" class="input" min="10" max="10000" />
        </div>
      </div>
      <template #foot>
        <button class="btn" @click="showEditModal = false">取消</button>
        <button class="btn primary" @click="saveEdit">保存</button>
      </template>
    </Modal>

    <!-- 预览模板弹窗 -->
    <Modal :open="showPreviewModal" no="TPL-P" title="模板预览" @close="showPreviewModal = false">
      <div v-if="previewTemplate" class="template-preview">
        <div class="preview-header">
          <h3>{{ previewTemplate.name }}</h3>
          <p>{{ previewTemplate.description }}</p>
        </div>
        <div class="preview-section">
          <div class="preview-label">导出格式</div>
          <div>{{ formatLabels[previewTemplate.default_format] }}</div>
        </div>
        <div class="preview-section">
          <div class="preview-label">包含内容</div>
          <div class="preview-sections">
            <span v-for="s in previewTemplate.config?.sections || []" :key="s" class="section-tag">
              {{ sectionLabels[s] || s }}
            </span>
          </div>
        </div>
        <div class="preview-section">
          <div class="preview-label">日期范围</div>
          <div>{{ previewTemplate.config?.date_range === 'all' ? '全部' : previewTemplate.config?.date_range }}</div>
        </div>
        <div v-if="previewTemplate.is_builtin" class="preview-notice">
          ⓘ 这是内置预设模板，不可编辑
        </div>
      </div>
      <template #foot>
        <button class="btn" @click="showPreviewModal = false">关闭</button>
        <button class="btn primary" @click="showPreviewModal = false; openGenerateModal(previewTemplate)">生成报告</button>
      </template>
    </Modal>

    <!-- 生成报告弹窗 -->
    <Modal :open="showGenerateModal" no="TPL-G" title="生成报告" @close="showGenerateModal = false">
      <div v-if="generateTemplate" class="form-grid">
        <div class="field full">
          <label>使用模板</label>
          <div class="template-info">
            <strong>{{ generateTemplate.name }}</strong>
            <span>{{ generateTemplate.description }}</span>
          </div>
        </div>
        <div class="field full">
          <label>选择项目 *</label>
          <select v-model="generateDraft.project_id" class="select">
            <option value="">-- 请选择项目 --</option>
            <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
        </div>
        <div class="field">
          <label>导出格式</label>
          <select v-model="generateDraft.format" class="select">
            <option value="md">Markdown</option>
            <option value="pdf">PDF</option>
            <option value="zip">ZIP 压缩包</option>
            <option value="excel">Excel</option>
          </select>
        </div>
        <div class="field">
          <label>开始日期</label>
          <input v-model="generateDraft.date_from" type="date" class="input" />
        </div>
        <div class="field">
          <label>结束日期</label>
          <input v-model="generateDraft.date_to" type="date" class="input" />
        </div>
      </div>
      <template #foot>
        <button class="btn" @click="showGenerateModal = false">取消</button>
        <button class="btn primary" @click="generateReport">生成报告</button>
      </template>
    </Modal>
  </div>
</template>

<style scoped>
.template-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 14px;
}
.template-card {
  border: 1px solid var(--line);
  padding: 14px;
  background: var(--paper);
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.template-card.builtin {
  border-left: 3px solid var(--kraft);
}
.template-header {
  display: flex;
  gap: 12px;
  align-items: flex-start;
}
.template-icon {
  font-size: 24px;
  line-height: 1;
}
.template-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--paper);
}
.template-desc {
  font-size: 12px;
  color: var(--paper-dim);
  margin-top: 4px;
  line-height: 1.4;
}
.template-meta {
  display: flex;
  gap: 10px;
  align-items: center;
  font-size: 12px;
}
.template-format {
  color: var(--kraft);
  font-family: var(--mono);
  font-size: 11px;
  padding: 2px 6px;
  background: var(--ink-2);
  border-radius: 3px;
}
.template-sections {
  color: var(--paper-faint);
  font-size: 11px;
}
.template-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: auto;
}
.template-actions .btn {
  font-size: 12px;
  padding: 5px 10px;
}
.template-actions .btn.bad {
  color: var(--bad);
  border-color: var(--bad);
}
.template-empty {
  grid-column: 1 / -1;
  padding: 30px;
  text-align: center;
  color: var(--paper-faint);
  font-size: 13px;
}
.section-checkboxes {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  gap: 8px;
}
.checkbox-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--paper-dim);
  cursor: pointer;
}
.checkbox-label input {
  cursor: pointer;
}
.template-preview {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.preview-header h3 {
  font-size: 16px;
  color: var(--paper);
  margin-bottom: 4px;
}
.preview-header p {
  font-size: 13px;
  color: var(--paper-dim);
}
.preview-section {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.preview-label {
  font-size: 11px;
  color: var(--paper-faint);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.preview-sections {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.section-tag {
  font-size: 11px;
  padding: 3px 8px;
  background: var(--ink-2);
  color: var(--paper-dim);
  border-radius: 3px;
}
.preview-notice {
  padding: 10px 14px;
  background: var(--ink-2);
  border: 1px dashed var(--line-2);
  font-size: 12px;
  color: var(--paper-faint);
}
.template-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 10px;
  background: var(--ink-1);
  border: 1px solid var(--line);
}
.template-info strong {
  font-size: 13px;
  color: var(--paper);
}
.template-info span {
  font-size: 12px;
  color: var(--paper-dim);
}
.btn.sm {
  padding: 5px 10px;
  font-size: 12px;
}
</style>
