<script setup>
import { ref, computed, onMounted } from 'vue';
import PageHead from '../components/PageHead.vue';
import Modal from '../components/Modal.vue';
import { exportManager, removeTask, clearCompletedTasks, downloadTask } from '../lib/exportManager.js';
import { toast } from '../store.js';

const showDeleteConfirm = ref(false);
const taskToDelete = ref(null);

const formatDate = (date) => {
  if (!date) return '-';
  return new Date(date).toLocaleString('zh-CN');
};

const formatSize = (bytes) => {
  if (!bytes) return '-';
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / 1024 / 1024).toFixed(1) + ' MB';
};

const getStatusClass = (status) => {
  switch (status) {
    case 'pending': return 'status-pending';
    case 'processing': return 'status-processing';
    case 'completed': return 'status-completed';
    case 'failed': return 'status-failed';
    default: return '';
  }
};

const getStatusText = (status) => {
  switch (status) {
    case 'pending': return '等待中';
    case 'processing': return '导出中';
    case 'completed': return '已完成';
    case 'failed': return '失败';
    default: return status;
  }
};

const confirmDelete = (task) => {
  taskToDelete.value = task;
  showDeleteConfirm.value = true;
};

const doDelete = async () => {
  if (taskToDelete.value) {
    await removeTask(taskToDelete.value.id);
    toast('任务已移除');
  }
  showDeleteConfirm.value = false;
  taskToDelete.value = null;
};

const handleClearCompleted = async () => {
  await clearCompletedTasks();
  toast('已清除所有已完成的任务');
};

const handleDownload = (task) => {
  downloadTask(task);
};

const sortedTasks = computed(() => {
  return [...exportManager.tasks].sort((a, b) => {
    // 正在处理的排前面，然后按创建时间倒序
    if (a.status === 'processing' && b.status !== 'processing') return -1;
    if (b.status === 'processing' && a.status !== 'processing') return 1;
    return new Date(b.createdAt) - new Date(a.createdAt);
  });
});
</script>

<template>
  <div class="page reports-page">
    <PageHead
      title="报告导出"
      subtitle="管理所有导出任务，查看导出进度和历史记录"
    />

    <div class="card reports-card">
      <div class="reports-header">
        <h3 class="reports-title">导出任务列表</h3>
        <button
          class="btn btn-sm btn-ghost"
          @click="handleClearCompleted"
          :disabled="exportManager.tasks.length === 0"
        >
          清除已完成
        </button>
      </div>

      <div v-if="sortedTasks.length === 0" class="reports-empty">
        <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
          <path d="M14 2v6h6M16 13H8M16 17H8M10 9H8" />
        </svg>
        <p>暂无导出任务</p>
        <p class="empty-sub">在项目管理页面点击导出按钮开始导出</p>
      </div>

      <div v-else class="reports-list">
        <div
          v-for="task in sortedTasks"
          :key="task.id"
          class="report-item"
          :class="{ 'is-processing': task.status === 'processing' }"
        >
          <div class="report-icon">
            <svg v-if="task.format === 'zip'" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <path d="M21 8v13H3V8M1 3h22v5H1zM10 12h4" />
            </svg>
            <svg v-else-if="task.format === 'md'" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <path d="M14 2v6h6" />
            </svg>
            <svg v-else width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <path d="M14 2v6h6" />
            </svg>
          </div>

          <div class="report-info">
            <div class="report-name">{{ task.projectName }}</div>
            <div class="report-meta">
              <span class="report-format">{{ task.format.toUpperCase() }}</span>
              <span class="report-time">{{ formatDate(task.createdAt) }}</span>
            </div>
            <div v-if="task.status === 'processing'" class="report-progress">
              <div class="progress-bar">
                <div class="progress-fill" :style="{ width: task.progress + '%' }"></div>
              </div>
              <span class="progress-text">{{ task.message }} {{ Math.round(task.progress) }}%</span>
            </div>
            <div v-else-if="task.status === 'pending'" class="report-status-text status-pending">
              等待中 ({{ task.message }})
            </div>
            <div v-else-if="task.status === 'completed'" class="report-status-text status-completed">
              导出完成
              <span v-if="task.result && task.result.fileSize" style="margin-left: 8px; opacity: 0.7; font-size: 10px;">
                ({{ formatSize(task.result.fileSize) }})
              </span>
            </div>
            <div v-else-if="task.status === 'failed'" class="report-status-text status-failed">
              {{ task.error || '导出失败' }}
            </div>
          </div>

          <div class="report-actions">
            <button
              v-if="task.status === 'completed' && task.result"
              class="btn btn-sm btn-primary"
              @click="handleDownload(task)"
            >
              下载
            </button>
            <button
              v-if="task.status !== 'processing'"
              class="btn btn-sm btn-ghost"
              @click="confirmDelete(task)"
            >
              删除
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 删除确认弹窗 -->
    <Modal :open="showDeleteConfirm" title="确认删除" @close="showDeleteConfirm = false">
      <p>确定要删除这个导出任务吗？</p>
      <template #foot>
        <button class="btn btn-ghost" @click="showDeleteConfirm = false">取消</button>
        <button class="btn btn-danger" @click="doDelete">删除</button>
      </template>
    </Modal>
  </div>
</template>

<style scoped>
.reports-page {
  max-width: 1200px;
  margin: 0 auto;
}

.reports-card {
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 20px;
}

.reports-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--line);
}

.reports-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--paper);
  margin: 0;
}

.reports-empty {
  text-align: center;
  padding: 60px 20px;
  color: var(--paper-dim);
}

.reports-empty svg {
  opacity: 0.3;
  margin-bottom: 16px;
}

.reports-empty p {
  margin: 8px 0;
  font-size: 13px;
}

.empty-sub {
  font-size: 11px !important;
  opacity: 0.7;
}

.reports-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.report-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: var(--ink-1);
  border: 1px solid var(--line);
  border-radius: 6px;
  transition: all 0.15s ease;
}

.report-item:hover {
  border-color: var(--kraft);
}

.report-item.is-processing {
  border-color: var(--sage);
  background: var(--ink-2);
}

.report-icon {
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--ink-3);
  border-radius: 6px;
  color: var(--paper-dim);
  flex-shrink: 0;
}

.report-info {
  flex: 1;
  min-width: 0;
}

.report-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--paper);
  margin-bottom: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.report-meta {
  display: flex;
  gap: 12px;
  font-size: 11px;
  color: var(--paper-dim);
}

.report-format {
  background: var(--ink-3);
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 10px;
  font-weight: 500;
}

.report-progress {
  margin-top: 8px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.progress-bar {
  flex: 1;
  height: 4px;
  background: var(--ink-3);
  border-radius: 2px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: var(--sage);
  border-radius: 2px;
  transition: width 0.3s ease;
}

.progress-text {
  font-size: 10px;
  color: var(--paper-dim);
  min-width: 80px;
}

.report-status-text {
  font-size: 11px;
  margin-top: 4px;
}

.status-pending {
  color: var(--paper-dim);
}

.status-completed {
  color: var(--sage);
}

.status-failed {
  color: var(--seal);
}

.report-actions {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
}

.btn {
  padding: 6px 12px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s ease;
  border: 1px solid transparent;
}

.btn-sm {
  padding: 4px 10px;
  font-size: 10.5px;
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

.btn-danger {
  background: var(--seal);
  color: white;
  border-color: var(--seal);
}

.btn-danger:hover {
  background: var(--seal-dark);
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
