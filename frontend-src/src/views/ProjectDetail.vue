<script setup>
import { reactive, ref, onMounted, onUnmounted, computed, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import PageHead from "../components/PageHead.vue";
import CaseCard from "../components/CaseCard.vue";
import Stamp from "../components/Stamp.vue";
import CopyBtn from "../components/CopyBtn.vue";
import Modal from "../components/Modal.vue";
import PulsePlot from "../components/PulsePlot.vue";
import ProjectConfigs from "./project/ProjectConfigs.vue";
import { projectsApi } from "../lib/api.js";
import { num, rel, hhmmss } from "../lib/format.js";
import { toast } from "../store.js";
import { ExportTask, addExportTask } from "../lib/exportManager.js";

const route = useRoute();
const router = useRouter();
const projectId = route.params.id;

const project = ref(null);
// rules - 已移除
// records - 已移除，使用 history.records
const loading = ref(true);
const activeTab = ref("overview");

// 配置
const config = reactive({
  sm4_key: "0123456789ABCDEF0123456789ABCDEF",
  sm4_mode: "ECB",
  sm4_iv: "",
  sm2_public_key: "",
});
const showConfigModal = ref(false);
const showExportMenu = ref(false);
const exportMenuRef = ref(null);

function handleExportClickOutside(e) {
  if (exportMenuRef.value && !exportMenuRef.value.contains(e.target)) {
    showExportMenu.value = false;
  }
}

import { marked } from 'marked';
import { jsPDF } from 'jspdf';
import 'jspdf-autotable';

async function exportAs(format) {
  showExportMenu.value = false;
  const projectName = project.value?.name || 'project';
  const timestamp = new Date().toISOString().slice(0, 10);
  const filename = `${projectName}_${timestamp}`;

  // 先加载所有历史记录（导出需要完整数据）
  let allHistory = [];
  try {
    const params = new URLSearchParams({ page: 1, per_page: 10000, project_id: projectId });
    const res = await fetch(`/api/history?${params}`);
    const data = await res.json();
    if (data.success) {
      allHistory = data.records || [];
    }
  } catch (e) {
    console.warn('加载完整历史记录失败', e);
    allHistory = history.records; // 降级使用当前页数据
  }

  // 收集导出数据
  const exportData = {
    project: project.value,
    configs: configs.value,
    stats: projectStats,
    history: allHistory,
  };

  // 创建导出任务
  const task = new ExportTask({
    projectId: project.value?.id,
    projectName: projectName,
    format: format,
    exportFn: async (onProgress) => {
      onProgress(10, '准备导出数据...');
      await sleep(200);

      onProgress(30, '生成文件内容...');
      await sleep(200);

      let result;
      switch (format) {
        case 'zip':
        case 'md':
          onProgress(60, '创建 ZIP 压缩包...');
          await sleep(300);
          result = await exportToZip(filename, exportData);
          onProgress(100, '导出完成');
          break;
        case 'json':
          onProgress(60, '生成 JSON 文件...');
          await sleep(300);
          result = await exportToJson(filename, exportData);
          onProgress(100, '导出完成');
          break;
        case 'pdf':
          onProgress(60, '生成 PDF 文档...');
          await sleep(300);
          result = await exportToPdf(filename, exportData);
          onProgress(100, '导出完成');
          break;
        case 'excel':
          onProgress(60, '生成 CSV 文件...');
          await sleep(300);
          result = await exportToExcel(filename, exportData);
          onProgress(100, '导出完成');
          break;
        case 'word':
          toast('Word 导出功能开发中');
          break;
      }
      return result;
    }
  });

  addExportTask(task);
  toast('导出任务已添加到队列');
}

// JSON 导出
async function exportToJson(filename, data) {
  const jsonData = {
    version: '1.0',
    exportTime: new Date().toISOString(),
    project: data.project,
    configs: data.configs,
    stats: data.stats,
    history: data.history,
  };

  const jsonStr = JSON.stringify(jsonData, null, 2);
  const blob = new Blob([jsonStr], { type: 'application/json;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${filename}.json`;
  a.click();
  URL.revokeObjectURL(url);

  return { blob, filename: `${filename}.json` };
}

// 辅助函数：延时
function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

// PDF 导出
async function exportToPdf(filename, data) {
  const doc = new jsPDF({
    orientation: 'portrait',
    unit: 'mm',
    format: 'a4',
  });

  // 添加标题
  doc.setFontSize(18);
  doc.text(data.project?.name || 'Project Report', 20, 20);

  // 添加项目信息
  doc.setFontSize(10);
  let y = 35;
  doc.text(`Project Code: ${data.project?.code || '-'}`, 20, y); y += 6;
  doc.text(`Owner: ${data.project?.owner || '-'}`, 20, y); y += 6;
  doc.text(`Export Time: ${new Date().toLocaleString()}`, 20, y); y += 10;

  // 添加统计信息
  doc.setFontSize(12);
  doc.text('Statistics', 20, y); y += 8;
  doc.setFontSize(10);
  doc.text(`Total Requests: ${data.stats?.totalRequests || 0}`, 20, y); y += 6;
  doc.text(`Encrypt Count: ${data.stats?.encryptCount || 0}`, 20, y); y += 6;
  doc.text(`Decrypt Count: ${data.stats?.decryptCount || 0}`, 20, y); y += 10;

  // 添加历史记录表格
  if (data.history?.length) {
    doc.setFontSize(12);
    doc.text('Operation History', 20, y); y += 5;

    const tableData = data.history.map(r => [
      r[0],
      r[1] === 'encrypt' ? 'Encrypt' : r[1] === 'decrypt' ? 'Decrypt' : r[1],
      r[4] || '-',
      r[10] || '-',
    ]);

    doc.autoTable({
      startY: y,
      head: [['ID', 'Type', 'Mode', 'Time']],
      body: tableData,
      theme: 'striped',
      headStyles: { fillColor: [100, 100, 100] },
    });
  }

  // 保存 PDF
  doc.save(`${filename}.pdf`);
  return { filename: `${filename}.pdf` };
}

// Excel 导出（简化版，使用 CSV）
async function exportToExcel(filename, data) {
  let csv = '﻿'; // BOM for UTF-8
  csv += 'ID,Type,Mode,Time,API Name,API Path,Description\n';

  if (data.history?.length) {
    for (const r of data.history) {
      const type = r[1] === 'encrypt' ? 'Encrypt' : r[1] === 'decrypt' ? 'Decrypt' : r[1];
      const row = [
        r[0],
        type,
        r[4] || '',
        r[10] || '',
        (r[15] || '').replace(/,/g, ';'),
        (r[16] || '').replace(/,/g, ';'),
        (r[17] || '').replace(/,/g, ';'),
      ];
      csv += row.join(',') + '\n';
    }
  }

  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${filename}.csv`;
  a.click();
  URL.revokeObjectURL(url);

  return { blob, filename: `${filename}.csv` };
}

// 简易 ZIP 创建器（不依赖外部库）
function createZip(files) {
  const encoder = new TextEncoder();
  const localHeaders = [];
  const centralHeaders = [];
  let offset = 0;

  for (const [filename, content] of Object.entries(files)) {
    const nameBytes = encoder.encode(filename);
    const contentBytes = encoder.encode(content);
    const crc = crc32(contentBytes);

    // Local file header
    const local = new Uint8Array(30 + nameBytes.length + contentBytes.length);
    const localView = new DataView(local.buffer);
    localView.setUint32(0, 0x04034b50, true); // signature
    localView.setUint16(4, 20, true); // version needed
    localView.setUint16(6, 0x0800, true); // flags - bit 11 = UTF-8 filename
    localView.setUint16(8, 0, true); // compression (none)
    localView.setUint16(10, 0, true); // mod time
    localView.setUint16(12, 0, true); // mod date
    localView.setUint32(14, crc, true); // crc32
    localView.setUint32(18, contentBytes.length, true); // compressed size
    localView.setUint32(22, contentBytes.length, true); // uncompressed size
    localView.setUint16(26, nameBytes.length, true); // filename length
    localView.setUint16(28, 0, true); // extra field length
    local.set(nameBytes, 30);
    local.set(contentBytes, 30 + nameBytes.length);
    localHeaders.push(local);

    // Central directory header
    const central = new Uint8Array(46 + nameBytes.length);
    const centralView = new DataView(central.buffer);
    centralView.setUint32(0, 0x02014b50, true); // signature
    centralView.setUint16(4, 20, true); // version made by
    centralView.setUint16(6, 20, true); // version needed
    centralView.setUint16(8, 0x0800, true); // flags - bit 11 = UTF-8 filename
    centralView.setUint16(10, 0, true); // compression
    centralView.setUint16(12, 0, true); // mod time
    centralView.setUint16(14, 0, true); // mod date
    centralView.setUint32(16, crc, true); // crc32
    centralView.setUint32(20, contentBytes.length, true); // compressed size
    centralView.setUint32(24, contentBytes.length, true); // uncompressed size
    centralView.setUint16(28, nameBytes.length, true); // filename length
    centralView.setUint16(30, 0, true); // extra length
    centralView.setUint16(32, 0, true); // comment length
    centralView.setUint16(34, 0, true); // disk number
    centralView.setUint16(36, 0, true); // internal attrs
    centralView.setUint32(38, 0, true); // external attrs
    centralView.setUint32(42, offset, true); // local header offset
    central.set(nameBytes, 46);
    centralHeaders.push(central);

    offset += local.length;
  }

  // End of central directory
  const centralSize = centralHeaders.reduce((sum, h) => sum + h.length, 0);
  const end = new Uint8Array(22);
  const endView = new DataView(end.buffer);
  endView.setUint32(0, 0x06054b50, true); // signature
  endView.setUint16(4, 0, true); // disk number
  endView.setUint16(6, 0, true); // disk with central dir
  endView.setUint16(8, centralHeaders.length, true); // entries on disk
  endView.setUint16(10, centralHeaders.length, true); // total entries
  endView.setUint32(12, centralSize, true); // central dir size
  endView.setUint32(16, offset, true); // central dir offset
  endView.setUint16(20, 0, true); // comment length

  // Combine all parts
  const totalSize = offset + centralSize + 22;
  const zip = new Uint8Array(totalSize);
  let pos = 0;
  for (const local of localHeaders) {
    zip.set(local, pos);
    pos += local.length;
  }
  for (const central of centralHeaders) {
    zip.set(central, pos);
    pos += central.length;
  }
  zip.set(end, pos);

  return new Blob([zip], { type: 'application/zip' });
}

// CRC32 计算
function crc32(bytes) {
  let crc = 0xFFFFFFFF;
  const table = crc32.table || (crc32.table = new Uint32Array(256));
  if (!table[1]) {
    for (let i = 0; i < 256; i++) {
      let c = i;
      for (let j = 0; j < 8; j++) {
        c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
      }
      table[i] = c;
    }
  }
  for (let i = 0; i < bytes.length; i++) {
    crc = table[(crc ^ bytes[i]) & 0xFF] ^ (crc >>> 8);
  }
  return (crc ^ 0xFFFFFFFF) >>> 0;
}

async function exportToZip(filename, data) {
  const files = {};

  // 生成增强版项目总览 MD（带目录）
  let summaryContent = `# ${data.project?.name || 'Project'} - 项目报告\n\n`;
  summaryContent += `> 导出时间: ${new Date().toLocaleString('zh-CN')}\n\n`;

  // 📋 基本信息
  summaryContent += `## 📋 基本信息\n\n`;
  summaryContent += `| 属性 | 值 |\n`;
  summaryContent += `|------|----|\n`;
  summaryContent += `| **项目名称** | ${data.project?.name || '-'} |\n`;
  summaryContent += `| **项目代号** | ${data.project?.code || '-'} |\n`;
  summaryContent += `| **负责人** | ${data.project?.owner || '-'} |\n`;
  summaryContent += `| **描述** | ${data.project?.description || '-'} |\n`;
  summaryContent += `| **创建时间** | ${data.project?.created_at || '-'} |\n\n`;

  // 📊 统计信息
  summaryContent += `## 📊 统计信息\n\n`;
  summaryContent += `### 总体统计\n\n`;
  summaryContent += `- **总请求数**: ${data.stats?.totalRequests || 0}\n`;
  summaryContent += `- **加密次数**: ${data.stats?.encryptCount || 0}\n`;
  summaryContent += `- **解密次数**: ${data.stats?.decryptCount || 0}\n`;
  summaryContent += `- **接口数量**: ${data.stats?.apiCount || 0}\n`;
  summaryContent += `- **加密算法**: ${data.stats?.algoCount || 0} 种\n`;
  summaryContent += `- **密钥数量**: ${data.stats?.keyCount || 0} 个\n\n`;

  // 算法使用统计
  const algoStats = {};
  if (data.history?.length) {
    data.history.forEach(r => {
      const algo = r[4] || 'Unknown';
      algoStats[algo] = (algoStats[algo] || 0) + 1;
    });
  }

  if (Object.keys(algoStats).length > 0) {
    summaryContent += `### 算法使用分布\n\n`;
    summaryContent += `| 算法 | 使用次数 | 占比 |\n`;
    summaryContent += `|------|----------|------|\n`;
    const total = Object.values(algoStats).reduce((a, b) => a + b, 0);
    Object.entries(algoStats).forEach(([algo, count]) => {
      const percent = (count / total * 100).toFixed(1);
      summaryContent += `| ${algo} | ${count} | ${percent}% |\n`;
    });
    summaryContent += `\n`;
  }

  // 📦 配置方案
  summaryContent += `## 📦 配置方案\n\n`;
  if (data.configs?.length) {
    data.configs.forEach((cfg, idx) => {
      summaryContent += `### 配置 ${idx + 1}: ${cfg.name || '未命名'}\n\n`;
      summaryContent += `- **配置ID**: ${cfg.id || '-'}\n`;
      summaryContent += `- **算法组合**: ${cfg.algorithms?.join(', ') || '-'}\n`;
      summaryContent += `- **编码方式**: ${cfg.encodings?.join(', ') || '-'}\n`;
      summaryContent += `- **SM4 模式**: ${cfg.sm4_mode || '-'}\n`;
      if (cfg.sm4_key) summaryContent += `- **SM4 密钥**: \`${cfg.sm4_key}\`\n`;
      if (cfg.sm4_iv) summaryContent += `- **SM4 IV**: \`${cfg.sm4_iv}\`\n`;
      if (cfg.sm2_public_key) summaryContent += `- **SM2 公钥**: \`${cfg.sm2_public_key.substring(0, 50)}...\`\n`;
      if (cfg.sm2_private_key) summaryContent += `- **SM2 私钥**: \`${cfg.sm2_private_key.substring(0, 50)}...\`\n`;
      summaryContent += `\n`;
    });
  } else {
    summaryContent += `暂无配置方案\n\n`;
  }

  // 📜 操作历史
  summaryContent += `## 📜 操作历史\n\n`;
  summaryContent += `### 历史概览\n\n`;
  summaryContent += `共 ${data.history?.length || 0} 条操作记录\n\n`;

  if (data.history?.length) {
    // 分离加密和解密记录
    const encryptRecords = data.history.filter(r => r[1] === 'encrypt');
    const decryptRecords = data.history.filter(r => r[1] === 'decrypt');
    const otherRecords = data.history.filter(r => r[1] !== 'encrypt' && r[1] !== 'decrypt');

    // 加密记录详细列表
    if (encryptRecords.length > 0) {
      summaryContent += `### 🔒 加密记录 (${encryptRecords.length} 条)\n\n`;
      for (const r of encryptRecords) {
        const mode = getAlgoMode(r);
        const time = r[10] || '-';
        const apiName = r[15] || '-';
        const apiPath = r[16] || '-';
        summaryContent += `#### #${r[0]} ${time}\n\n`;
        summaryContent += `- **加密模式**: ${mode}\n`;
        summaryContent += `- **接口名称**: ${apiName}\n`;
        summaryContent += `- **接口地址**: ${apiPath}\n`;
        summaryContent += `- **输入数据**:\n\`\`\`\n${r[2] || '-'}\n\`\`\`\n`;
        summaryContent += `- **输出数据**:\n\`\`\`\n${r[3] || '-'}\n\`\`\`\n`;
        if (r[5]) summaryContent += `- **SM4 密钥**: \`${r[5]}\`\n`;
        if (r[6]) summaryContent += `- **SM2 公钥**: \`${r[6]}\`\n`;
        if (r[8]) summaryContent += `- **请求报文**:\n\`\`\`\n${r[8]}\n\`\`\`\n`;
        if (r[9]) summaryContent += `- **响应报文**:\n\`\`\`\n${r[9]}\n\`\`\`\n`;
        summaryContent += `\n`;
      }
    }

    // 解密记录详细列表
    if (decryptRecords.length > 0) {
      summaryContent += `### 🔓 解密记录 (${decryptRecords.length} 条)\n\n`;
      for (const r of decryptRecords) {
        const mode = getAlgoMode(r);
        const time = r[10] || '-';
        const apiName = r[15] || '-';
        const apiPath = r[16] || '-';
        summaryContent += `#### #${r[0]} ${time}\n\n`;
        summaryContent += `- **加密模式**: ${mode}\n`;
        summaryContent += `- **接口名称**: ${apiName}\n`;
        summaryContent += `- **接口地址**: ${apiPath}\n`;
        summaryContent += `- **输入数据**:\n\`\`\`\n${r[2] || '-'}\n\`\`\`\n`;
        summaryContent += `- **输出数据**:\n\`\`\`\n${r[3] || '-'}\n\`\`\`\n`;
        if (r[5]) summaryContent += `- **SM4 密钥**: \`${r[5]}\`\n`;
        if (r[6]) summaryContent += `- **SM2 公钥**: \`${r[6]}\`\n`;
        if (r[8]) summaryContent += `- **请求报文**:\n\`\`\`\n${r[8]}\n\`\`\`\n`;
        if (r[9]) summaryContent += `- **响应报文**:\n\`\`\`\n${r[9]}\n\`\`\`\n`;
        summaryContent += `\n`;
      }
    }

    // 其他类型记录
    if (otherRecords.length > 0) {
      summaryContent += `### 📋 其他记录 (${otherRecords.length} 条)\n\n`;
      summaryContent += `| ID | 类型 | 算法模式 | 时间 | 输入长度 | 输出长度 |\n`;
      summaryContent += `|---|---|---|---|---|---|\n`;
      otherRecords.forEach(r => {
        const type = r[1];
        const mode = getAlgoMode(r);
        const inputLen = r[2]?.length || 0;
        const outputLen = r[3]?.length || 0;
        summaryContent += `| ${r[0]} | ${type} | ${mode} | ${r[10] || '-'} | ${inputLen} | ${outputLen} |\n`;
      });
      summaryContent += `\n`;
    }

    // 高频接口统计
    const apiStats = {};
    data.history.forEach(r => {
      if (r[15]) { // api_name
        apiStats[r[15]] = (apiStats[r[15]] || 0) + 1;
      }
    });

    if (Object.keys(apiStats).length > 0) {
      summaryContent += `### 高频接口 TOP 5\n\n`;
      summaryContent += `| 接口名称 | 调用次数 |\n`;
      summaryContent += `|----------|----------|\n`;
      Object.entries(apiStats)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 5)
        .forEach(([api, count]) => {
          summaryContent += `| ${api} | ${count} |\n`;
        });
      summaryContent += `\n`;
    }
  } else {
    summaryContent += `暂无操作历史\n\n`;
  }

  // 📎 附件说明
  summaryContent += `## 📎 附件说明\n\n`;
  summaryContent += `本次导出包含以下内容：\n\n`;
  summaryContent += `1. **项目总览.md** - 本文件，包含项目完整信息和所有操作记录详情\n`;
  summaryContent += `2. **加密数据请求/** - 每条加密操作的独立详细记录\n`;
  summaryContent += `3. **解密数据请求/** - 每条解密操作的独立详细记录\n`;
  summaryContent += `4. **project_data.json** - 项目完整数据（JSON格式，可导入）\n\n`;

  summaryContent += `---\n\n`;
  summaryContent += `*本报告由 CIPHERDESK 密钥台自动生成*\n`;

  // 提取标题生成目录
  const headings = [];
  const lines = summaryContent.split('\n');
  for (const line of lines) {
    const match = line.match(/^(#{1,6})\s+(.+)$/);
    if (match) {
      const level = match[1].length;
      const title = match[2];
      const anchor = title.toLowerCase().replace(/[^\w一-龥]+/g, '-').replace(/^-+|-+$/g, '');
      headings.push({ level, title, anchor });
    }
  }

  // 生成目录
  let toc = `## 📑 目录\n\n`;
  for (const h of headings) {
    if (h.level === 1) continue;
    const indent = '  '.repeat(h.level - 2);
    toc += `${indent}- [${h.title}](#${h.anchor})\n`;
  }
  toc += `\n---\n\n`;

  // 插入目录到第一个二级标题前
  const firstH2Index = summaryContent.indexOf('\n## ');
  let summaryMd;
  if (firstH2Index !== -1) {
    summaryMd = summaryContent.substring(0, firstH2Index) + '\n' + toc + summaryContent.substring(firstH2Index + 1);
  } else {
    summaryMd = summaryContent;
  }

  files['项目总览.md'] = summaryMd;

  // 生成 JSON 格式的项目数据
  const jsonData = {
    version: '1.0',
    exportTime: new Date().toISOString(),
    project: data.project,
    configs: data.configs,
    stats: data.stats,
    history: data.history,
  };
  files['project_data.json'] = JSON.stringify(jsonData, null, 2);

  // 为每条历史记录生成独立 MD
  if (data.history?.length) {
    for (const r of data.history) {
      const recordMd = generateRecordMd(r, data.project);
      const type = r[1];
      const id = r[0];
      const time = r[10] ? r[10].replace(/[\/:\s]/g, '-') : id;
      const folder = type === 'encrypt' ? '加密数据请求' : '解密数据请求';
      const fileName = `${folder}/${type === 'encrypt' ? '加密' : '解密'}_${id}_${time}.md`;
      files[fileName] = recordMd;
    }
  }

  // 生成并下载 ZIP
  const blob = createZip(files);
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${filename}.zip`;
  a.click();
  URL.revokeObjectURL(url);

  // 返回 blob 供任务管理使用
  return { blob, filename: `${filename}.zip` };
}

function generateRecordMd(record, project) {
  const type = record[1] === 'encrypt' ? '加密数据请求' : '解密数据请求';
  const mode = getAlgoMode(record);
  const time = record[10] || '-';

  // 先构建内容部分
  let content = `# ${type}\n\n`;
  content += `**项目**: ${project?.name || '-'}\n`;
  content += `**操作时间**: ${time}\n`;
  content += `**加密模式**: ${mode}\n\n`;

  // 密钥/编码信息
  content += `## 密钥/编码信息\n\n`;
  content += `- **SM4 密钥**: ${record[5] || '-'}\n`;
  content += `- **SM2 公钥**: ${record[6] ? (record[6].length > 50 ? record[6].substring(0, 50) + '...' : record[6]) : '-'}\n`;
  content += `- **标签**: ${record[7] || '-'}\n\n`;

  // 接口信息
  content += `## 接口信息\n\n`;
  content += `- **接口名称**: ${record[15] || '-'}\n`;
  content += `- **接口地址**: ${record[16] || '-'}\n`;
  content += `- **接口请求方式**: ${record[12] || '-'}\n`;
  content += `- **URL地址**: ${record[11] || '-'}\n`;
  content += `- **接口描述**: ${record[17] || '-'}\n\n`;

  // 请求报文
  if (record[8]) {
    content += `## 请求报文\n\n\`\`\`\n${record[8]}\n\`\`\`\n\n`;
  }

  // 响应报文
  if (record[9]) {
    content += `## 响应报文\n\n\`\`\`\n${record[9]}\n\`\`\`\n\n`;
  }

  // 输入
  content += `## 输入数据\n\n\`\`\`\n${record[2] || '-'}\n\`\`\`\n\n`;

  // 输出
  content += `## 输出数据\n\n\`\`\`\n${record[3] || '-'}\n\`\`\`\n\n`;

  // HTTP 请求详情
  if (record[13]) {
    content += `## 请求头\n\n\`\`\`json\n${record[13]}\n\`\`\`\n\n`;
  }
  if (record[14]) {
    content += `## 请求体\n\n\`\`\`\n${record[14]}\n\`\`\`\n\n`;
  }

  // 提取标题生成目录
  const headings = [];
  const lines = content.split('\n');
  for (const line of lines) {
    const match = line.match(/^(#{1,6})\s+(.+)$/);
    if (match) {
      const level = match[1].length;
      const title = match[2];
      const anchor = title.toLowerCase().replace(/[^\w一-龥]+/g, '-').replace(/^-+|-+$/g, '');
      headings.push({ level, title, anchor });
    }
  }

  // 生成目录
  let toc = `## 📑 目录\n\n`;
  for (const h of headings) {
    if (h.level === 1) continue; // 跳过一级标题（文档标题本身）
    const indent = '  '.repeat(h.level - 2);
    toc += `${indent}- [${h.title}](#${h.anchor})\n`;
  }
  toc += `\n---\n\n`;

  // 组合最终 Markdown：标题 + 目录 + 内容（去掉内容中的第一个标题）
  let md = content;
  // 在第一个二级标题前插入目录
  const firstH2Index = md.indexOf('\n## ');
  if (firstH2Index !== -1) {
    md = md.substring(0, firstH2Index) + '\n' + toc + md.substring(firstH2Index + 1);
  }

  return md;
}

function printRecord() {
  if (!detailRecord.value) return;
  const md = generateRecordMd(detailRecord.value, project.value);
  const printWindow = window.open('', '_blank');
  printWindow.document.write(`
    <html>
    <head>
      <title>打印 - ${project.value?.name || 'Record'}</title>
      <style>
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; padding: 20px; line-height: 1.6; }
        h1 { color: #333; border-bottom: 2px solid #333; padding-bottom: 10px; }
        h2 { color: #555; margin-top: 20px; }
        pre { background: #f5f5f5; padding: 12px; border-radius: 4px; overflow-x: auto; }
        code { font-family: 'Courier New', monospace; }
        p { margin: 8px 0; }
        strong { color: #333; }
      </style>
    </head>
    <body>
      <pre style="white-space: pre-wrap;">${md.replace(/</g, '&lt;').replace(/>/g, '&gt;')}</pre>
    </body>
    </html>
  `);
  printWindow.document.close();
  printWindow.print();
}

function previewRecord() {
  if (!detailRecord.value) return;
  const md = generateRecordMd(detailRecord.value, project.value);

  // 配置 marked 给标题添加 id (新版本 API)
  const renderer = new marked.Renderer();
  const originalHeading = renderer.heading.bind(renderer);
  renderer.heading = function({ text, level, raw }) {
    const anchor = raw.toLowerCase().replace(/[^\w一-龥]+/g, '-').replace(/^-+|-+$/g, '');
    return `<h${level} id="${anchor}">${text}</h${level}>`;
  };

  const html = marked.parse(md, { renderer });
  const previewWindow = window.open('', '_blank');
  previewWindow.document.write(`
    <html>
    <head>
      <title>预览 - ${project.value?.name || 'Record'}</title>
      <style>
        * { scroll-behavior: smooth; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; padding: 20px; max-width: 800px; margin: 0 auto; line-height: 1.6; color: #333; }
        h1 { color: #1a1a1a; border-bottom: 2px solid #1a1a1a; padding-bottom: 10px; }
        h2 { color: #444; margin-top: 24px; border-bottom: 1px solid #ddd; padding-bottom: 6px; }
        h3 { color: #555; margin-top: 18px; }
        pre { background: #f6f8fa; padding: 16px; border-radius: 6px; overflow-x: auto; border: 1px solid #e1e4e8; }
        code { font-family: 'SFMono-Regular', Consolas, monospace; font-size: 13px; }
        p { margin: 8px 0; }
        strong { color: #1a1a1a; }
        ul { padding-left: 20px; }
        li { margin: 4px 0; }
        a { color: #0366d6; text-decoration: none; }
        a:hover { text-decoration: underline; }
        /* 目录样式 */
        h2#-目录 { background: #f0f4f8; padding: 12px 16px; border-radius: 6px; border-left: 4px solid #0366d6; }
        h2#-目录 + ul { background: #fafbfc; padding: 16px 20px; border-radius: 0 0 6px 6px; margin-top: -8px; border: 1px solid #e1e4e8; border-top: none; }
        h2#-目录 + ul li { list-style: none; margin: 6px 0; }
        h2#-目录 + ul ul { margin-top: 4px; margin-bottom: 4px; }
        hr { margin: 20px 0; border: none; border-top: 1px solid #e1e4e8; }
      </style>
    </head>
    <body>
      ${html}
      <script>
        // 目录点击平滑滚动
        document.querySelectorAll('a[href^="#"]').forEach(anchor => {
          anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
              target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
          });
        });
      <\/script>
    </body>
    </html>
  `);
  previewWindow.document.close();
}

function exportRecord() {
  if (!detailRecord.value) return;
  const md = generateRecordMd(detailRecord.value, project.value);
  const type = detailRecord.value[1] === 'encrypt' ? '加密' : '解密';
  const id = detailRecord.value[0];
  const time = detailRecord.value[10] ? detailRecord.value[10].replace(/[\/:\s]/g, '-') : id;
  const filename = `${type}_${id}_${time}.md`;

  const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
  toast('记录导出成功');
}
const configDraft = reactive({ sm4_key: "", sm4_mode: "ECB", sm4_iv: "", sm2_public_key: "", sm2_private_key: "" });
const selectedConfigId = ref(null); // 当前选择的配置方案 ID

// 多配置方案
const configs = ref([]);
const showConfigSchemeModal = ref(false);
const editingConfigId = ref(null);
const configSchemeDraft = reactive({
  name: "",
  is_default: false,
  algorithms: ["SM4"],
  sm4_key: "", sm4_mode: "ECB", sm4_iv: "",
  sm2_public_key: "", sm2_private_key: "",
  sm3_salt: "",
  aes_key: "", aes_mode: "ECB", aes_iv: "",
});

// SM4 加解密
const sm4 = reactive({
  operation: "decrypt",
  input: "",
  output: "",
  loading: false,
});

// 执行确认弹窗 - 录入请求报文/响应报文/接口信息
const showSm4ConfirmModal = ref(false);
const sm4Confirm = reactive({
  httpUrl: "",
  httpMethod: "",
  httpHeaders: "",
  httpBody: "",
  rawRequest: "",
  rawResponse: "",
  apiName: "",
  apiPath: "",
  apiDescription: "",
});

// 加解密操作模块状态
const cryptoMode = ref("encrypt");
const selectedCryptoConfigId = ref("");
const cryptoInput = ref("");
const cryptoOutput = ref("");
const cryptoLoading = ref(false);
const showCryptoConfirmModal = ref(false);
const cryptoConfirm = reactive({
  rawRequest: "",
  rawResponse: "",
  apiName: "",
  apiPath: "",
  apiDescription: "",
  httpUrl: "",
});

const selectedCryptoConfig = computed(() => {
  if (!selectedCryptoConfigId.value) return null;
  return configs.value.find(c => c.id === parseInt(selectedCryptoConfigId.value));
});

function onCryptoConfigChange() {
  cryptoInput.value = "";
  cryptoOutput.value = "";
}

function openCryptoConfirm() {
  if (!cryptoInput.value.trim()) { toast("请输入数据", "bad"); return; }
  cryptoConfirm.rawRequest = "";
  cryptoConfirm.rawResponse = "";
  cryptoConfirm.apiName = "";
  cryptoConfirm.apiPath = "";
  cryptoConfirm.apiDescription = "";
  cryptoConfirm.httpUrl = "";
  showCryptoConfirmModal.value = true;
}

// 根据算法名称获取加解密 API 端点
function getCryptoApiUrls(algorithm, mode) {
  const algo = algorithm.toUpperCase();
  const op = mode === 'encrypt' ? 'encrypt' : 'decrypt';

  // Hash-only 算法
  if (['SM3', 'MD5', 'SHA1', 'SHA256', 'SHA512'].includes(algo)) {
    return { url: '/api/sm3-hash', isHash: true };
  }

  const apiMap = {
    'SM4': { url: `/api/${op}`, usePlaintextCipher: true },
    'AES': { url: `/api/aes-${op}`, usePlaintextCipher: true },
    'DES': { url: `/api/des-${op}`, usePlaintextCipher: true },
    '3DES': { url: `/api/3des-${op}`, usePlaintextCipher: true },
    'SM2': { url: `/api/sm2-${op}`, usePlaintextCipher: true },
    'RSA': { url: `/api/rsa-${op}`, usePlaintextCipher: true },
    'RC4': { url: `/api/rc4-${op}`, usePlaintextCipher: true },
    'BLOWFISH': { url: `/api/blowfish-${op}`, usePlaintextCipher: true },
  };

  return apiMap[algo] || { url: `/api/${op}`, usePlaintextCipher: true };
}

// 从配置方案中获取对应算法的密钥参数
function buildCryptoKeyBody(cfg, algorithm) {
  const algo = algorithm.toUpperCase();
  const body = {};

  if (['SM4', 'AES', 'DES', '3DES', 'RC4', 'BLOWFISH'].includes(algo)) {
    // 对称加密：使用对应密钥，没有则回退到 sm4_key
    const keyMap = { 'SM4': 'sm4_key', 'AES': 'aes_key' };
    const keyField = keyMap[algo] || 'sm4_key';
    const modeMap = { 'SM4': 'sm4_mode', 'AES': 'aes_mode' };
    const modeField = modeMap[algo] || 'sm4_mode';
    const ivMap = { 'SM4': 'sm4_iv', 'AES': 'aes_iv' };
    const ivField = ivMap[algo] || 'sm4_iv';

    body.key = cfg[keyField] || cfg.sm4_key || '';
    body.mode = cfg[modeField] || cfg.sm4_mode || 'ECB';
    if (body.mode === 'CBC') {
      body.iv = cfg[ivField] || cfg.sm4_iv || '';
    }
  } else if (algo === 'SM2') {
    body.public_key = cfg.sm2_public_key || '';
    body.private_key = cfg.sm2_private_key || '';
  } else if (algo === 'RSA') {
    body.public_key = cfg.rsa_public_key || cfg.sm2_public_key || '';
    body.private_key = cfg.rsa_private_key || cfg.sm2_private_key || '';
  } else if (['SM3', 'MD5', 'SHA1', 'SHA256', 'SHA512'].includes(algo)) {
    body.salt = cfg.sm3_salt || '';
    body.algorithm = algo;
  }

  return body;
}

// 从 API 响应中提取结果
function extractCryptoResult(data, algorithm, mode) {
  const algo = algorithm.toUpperCase();

  // Hash 算法
  if (['SM3', 'MD5', 'SHA1', 'SHA256', 'SHA512'].includes(algo)) {
    return data.hash || data.ciphertext || data.result || '';
  }

  // 加密操作
  if (mode === 'encrypt') {
    return data.ciphertext || data.encrypted_data || data.encrypted || data.result || data.data || '';
  }

  // 解密操作
  return data.plaintext || data.decrypted_data || data.decrypted || data.result || data.data || '';
}

async function confirmCrypto() {
  showCryptoConfirmModal.value = false;
  cryptoLoading.value = true;
  cryptoOutput.value = "";
  try {
    const cfg = selectedCryptoConfig.value;
    if (!cfg) { toast("请选择配置方案", "bad"); return; }

    // 从配置方案的 algorithms 字段确定算法路由
    const algorithms = cfg.algorithms || ['SM4'];
    const primaryAlgo = algorithms[0] || 'SM4';
    const mode = cryptoMode.value;

    // SM3/MD5/SHA 等只支持哈希
    const hashAlgos = ['SM3', 'MD5', 'SHA1', 'SHA256', 'SHA512'];
    if (hashAlgos.includes(primaryAlgo.toUpperCase()) && mode === 'decrypt') {
      toast(`${primaryAlgo} 只支持哈希运算，不支持解密`, "bad");
      cryptoLoading.value = false;
      return;
    }

    const apiInfo = getCryptoApiUrls(primaryAlgo, mode);
    const keyBody = buildCryptoKeyBody(cfg, primaryAlgo);

    // 构造请求体
    let baseBody;
    if (apiInfo.isHash) {
      baseBody = { data: cryptoInput.value };
    } else if (mode === "encrypt") {
      baseBody = { plaintext: cryptoInput.value };
    } else {
      baseBody = { cipher: cryptoInput.value };
    }

    const body = {
      ...baseBody,
      ...keyBody,
      raw_request: cryptoConfirm.rawRequest || null,
      raw_response: cryptoConfirm.rawResponse || null,
      api_name: cryptoConfirm.apiName || null,
      api_path: cryptoConfirm.apiPath || null,
      api_description: cryptoConfirm.apiDescription || null,
      http_url: cryptoConfirm.httpUrl || null,
      project_id: projectId,
    };

    const res = await fetch(apiInfo.url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (data.success) {
      cryptoOutput.value = extractCryptoResult(data, primaryAlgo, mode);
      const opLabel = apiInfo.isHash ? '哈希' : (mode === "encrypt" ? "加密" : "解密");
      toast(`${opLabel}成功`);
      loadHistory(1);
    } else {
      toast(data.error || "操作失败", "bad");
    }
  } catch (e) {
    toast("请求失败", "bad");
  } finally {
    cryptoLoading.value = false;
  }
}

function clearSm4Form() {
  sm4.input = "";
  sm4.output = "";
}

function clearSm4Confirm() {
  sm4Confirm.httpUrl = "";
  sm4Confirm.httpMethod = "";
  sm4Confirm.httpHeaders = "";
  sm4Confirm.httpBody = "";
  sm4Confirm.rawRequest = "";
  sm4Confirm.rawResponse = "";
  sm4Confirm.apiName = "";
  sm4Confirm.apiPath = "";
  sm4Confirm.apiDescription = "";
}

// 点击执行 -> 弹窗
function openSm4Confirm() {
  if (!sm4.input.trim()) { toast("请输入数据", "bad"); return; }
  clearSm4Confirm();
  showSm4ConfirmModal.value = true;
}

// 弹窗确认后执行加解密
async function confirmSm4() {
  showSm4ConfirmModal.value = false;
  sm4.loading = true;
  sm4.output = "";
  try {
    const url = sm4.operation === "encrypt" ? "/api/encrypt" : "/api/decrypt";
    const baseBody = sm4.operation === "encrypt"
      ? { plaintext: sm4.input, sm4_mode: config.sm4_mode, iv: config.sm4_mode === "CBC" ? config.sm4_iv : undefined }
      : { cipher: sm4.input, sm4_mode: config.sm4_mode, iv: config.sm4_mode === "CBC" ? config.sm4_iv : undefined };

    const body = {
      ...baseBody,
      http_url: sm4Confirm.httpUrl || null,
      http_method: sm4Confirm.httpMethod || null,
      http_headers: sm4Confirm.httpHeaders || null,
      http_body: sm4Confirm.httpBody || null,
      raw_request: sm4Confirm.rawRequest || null,
      raw_response: sm4Confirm.rawResponse || null,
      api_name: sm4Confirm.apiName || null,
      api_path: sm4Confirm.apiPath || null,
      api_description: sm4Confirm.apiDescription || null,
      project_id: projectId,
    };

    const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const data = await res.json();
    if (data.success) {
      sm4.output = sm4.operation === "encrypt" ? data.ciphertext : data.plaintext;
      toast(`${sm4.operation === "encrypt" ? "加密" : "解密"}成功`);
      loadHistory(1);
    } else {
      toast(data.error || "操作失败", "bad");
    }
  } catch (e) {
    toast("请求失败", "bad");
  } finally {
    sm4.loading = false;
  }
}

// SM2 解密
const sm2 = reactive({ ciphertext: "", privateKey: "", output: "", loading: false });

// 构造请求
const build = reactive({ plaintext: "", output: null, loading: false });

// 批量处理
const batch = reactive({ operation: "encrypt", inputs: "", results: [], loading: false });

// 历史记录
const history = reactive({ records: [], total: 0, page: 1, totalPages: 0, loading: false });
const historyFilter = reactive({ type: "all", keyword: "" });
const selectedIds = ref(new Set());
const showDetailModal = ref(false);
const detailRecord = ref(null);

// 表格列宽调整
const columnWidths = reactive({
  checkbox: 30,
  id: 50,
  type: 60,
  mode: 85,
  apiName: 120,
  apiDesc: 150,
  apiPath: 150,
  input: 150,
  time: 140,
});
const resizingColumn = ref(null);
const resizeStartX = ref(0);
const resizeStartWidth = ref(0);

function startResize(column, event) {
  resizingColumn.value = column;
  resizeStartX.value = event.clientX;
  resizeStartWidth.value = columnWidths[column];
  document.addEventListener('mousemove', handleResize);
  document.addEventListener('mouseup', stopResize);
  event.preventDefault();
}

function handleResize(event) {
  if (!resizingColumn.value) return;
  const diff = event.clientX - resizeStartX.value;
  const newWidth = Math.max(40, resizeStartWidth.value + diff);
  columnWidths[resizingColumn.value] = newWidth;
}

function stopResize() {
  resizingColumn.value = null;
  document.removeEventListener('mousemove', handleResize);
  document.removeEventListener('mouseup', stopResize);
}

onUnmounted(() => {
  document.removeEventListener('mousemove', handleResize);
  document.removeEventListener('mouseup', stopResize);
  document.removeEventListener('click', handleExportClickOutside);
});

// 项目统计和图表数据
const projectStats = reactive({
  totalRequests: 0,
  encryptCount: 0,
  decryptCount: 0,
  apiCount: 0,
  algoCount: 0,
  keyCount: 0,
});
const projectThroughput = ref([]);

async function loadProjectStats() {
  try {
    const res = await fetch(`/api/cd/projects/${projectId}/stats`);
    const data = await res.json();
    if (data.success) {
      Object.assign(projectStats, {
        totalRequests: data.total_requests || 0,
        encryptCount: data.encrypt_count || 0,
        decryptCount: data.decrypt_count || 0,
        apiCount: data.api_count || 0,
        algoCount: data.algo_count || 0,
        keyCount: data.key_count || 0,
      });
      projectThroughput.value = data.throughput || [];
    }
  } catch (e) {
    console.warn("加载项目统计失败", e);
  }
}

async function loadHistory(page = 1) {
  history.loading = true;
  try {
    const params = new URLSearchParams({ page, type: historyFilter.type, keyword: historyFilter.keyword, project_id: projectId });
    const res = await fetch(`/api/history?${params}`);
    const data = await res.json();
    if (data.success) {
      history.records = data.records;
      history.total = data.total;
      history.page = data.page;
      history.totalPages = data.total_pages;
    }
  } catch (e) {
    console.warn("加载历史记录失败", e);
  } finally {
    history.loading = false;
  }
}

async function showDetail(id) {
  try {
    const res = await fetch(`/api/history/${id}`);
    const data = await res.json();
    if (data.success) {
      detailRecord.value = data.record;
      showDetailModal.value = true;
    }
  } catch (e) {
    toast("加载详情失败", "bad");
  }
}

async function clearHistory() {
  if (!confirm("确定要清空所有历史记录吗？")) return;
  try {
    const res = await fetch("/api/history/clear", { method: "POST" });
    const data = await res.json();
    if (data.success) { toast("历史记录已清空"); loadHistory(1); }
  } catch (e) { toast("操作失败", "bad"); }
}

function toggleSelect(id) {
  if (selectedIds.value.has(id)) selectedIds.value.delete(id);
  else selectedIds.value.add(id);
}

function toggleSelectAll() {
  if (selectedIds.value.size === history.records.length) selectedIds.value.clear();
  else history.records.forEach(r => selectedIds.value.add(r[0]));
}

async function batchDelete() {
  if (!selectedIds.value.size) { toast("请先选择记录", "bad"); return; }
  if (!confirm(`确定删除选中的 ${selectedIds.value.size} 条记录吗？`)) return;
  try {
    const res = await fetch("/api/history/batch-delete", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ids: Array.from(selectedIds.value) }),
    });
    const data = await res.json();
    if (data.success) { toast(data.message); selectedIds.value.clear(); loadHistory(history.page); }
  } catch (e) { toast("删除失败", "bad"); }
}

const typeLabels = { encrypt: "加密", decrypt: "解密", "build-request": "构造请求" };

const detailModalTitle = computed(() => {
  if (!detailRecord.value) return '操作详情';
  const type = detailRecord.value[1];
  const time = detailRecord.value[10] ? formatTime(detailRecord.value[10]) : '';
  const mode = detailRecord.value[4] ? (detailRecord.value[4] === 'ECB' ? 'SM4-ECB' : detailRecord.value[4]) : '';
  const baseTitle = type === 'encrypt' ? '加密数据请求' : type === 'decrypt' ? '解密数据请求' : '操作详情';
  const parts = [baseTitle];
  if (time) parts.push(time);
  if (mode) parts.push(mode);
  return parts.join(' · ');
});

// 接口信息格式化文本（用于一键复制）
const detailApiInfoText = computed(() => {
  if (!detailRecord.value) return '';
  const r = detailRecord.value;
  const lines = [];
  if (r[15]) lines.push(`接口名称: ${r[15]}`);
  if (r[16]) lines.push(`接口地址: ${r[16]}`);
  if (r[12]) lines.push(`接口请求方式: ${r[12]}`);
  if (r[11]) lines.push(`URL地址: ${r[11]}`);
  if (r[17]) lines.push(`接口描述: ${r[17]}`);
  return lines.join('\n');
});

// 密钥/编码信息格式化文本（用于一键复制）
const detailKeyInfoText = computed(() => {
  if (!detailRecord.value) return '';
  const r = detailRecord.value;
  const lines = [];
  if (r[5]) lines.push(`SM4 密钥: ${r[5]}`);
  if (r[6]) lines.push(`SM2 公钥: ${r[6]}`);
  if (r[7]) lines.push(`标签: ${r[7]}`);
  return lines.join('\n');
});

// 规则编辑
// 规则编辑 - 已移除

async function loadProject() {
  loading.value = true;
  try {
    // 从 API 加载
    const res = await fetch(`/api/cd/projects`);
    const data = await res.json();
    if (data.success && data.projects) {
      const apiProj = data.projects.find(p => p.project_id === projectId || p.id === projectId);
      if (apiProj) {
        project.value = { ...apiProj };
      }
    }

    if (project.value) {
      // 加载项目配置
      await loadConfig();

      // 加载项目统计
      await loadProjectStats();

      // 加载操作历史（概览页需要）
      await loadHistory(1);
    }
  } catch (e) {
    toast("加载项目失败", "bad");
  } finally {
    loading.value = false;
  }
}

async function loadConfig() {
  try {
    const res = await fetch(`/api/config?project=${projectId}`);
    const data = await res.json();
    if (data.success && data.config) {
      Object.assign(config, data.config);
    }
    // 加载配置方案列表
    await loadConfigs();
  } catch (e) {
    console.warn("使用默认配置");
  }
}

async function loadConfigs() {
  try {
    const res = await fetch(`/api/cd/projects/${projectId}/configs`);
    const data = await res.json();
    if (data.success) {
      configs.value = data.configs || [];
    }
  } catch (e) {
    console.warn("加载配置方案失败");
  }
}

function openCreateConfig() {
  editingConfigId.value = null;
  Object.assign(configSchemeDraft, {
    name: "",
    is_default: false,
    algorithms: ["SM4"],
    sm4_key: "", sm4_mode: "ECB", sm4_iv: "",
    sm2_public_key: "", sm2_private_key: "",
    sm3_salt: "",
    aes_key: "", aes_mode: "ECB", aes_iv: "",
  });
  showConfigSchemeModal.value = true;
}

async function editConfigScheme(cfg) {
  editingConfigId.value = cfg.id;
  Object.assign(configSchemeDraft, {
    name: cfg.name,
    is_default: cfg.is_default,
    algorithms: [...cfg.algorithms],
    sm4_key: cfg.sm4_key || "",
    sm4_mode: cfg.sm4_mode || "ECB",
    sm4_iv: cfg.sm4_iv || "",
    sm2_public_key: cfg.sm2_public_key || "",
    sm2_private_key: cfg.sm2_private_key || "",
    sm3_salt: cfg.sm3_salt || "",
    aes_key: cfg.aes_key || "",
    aes_mode: cfg.aes_mode || "ECB",
    aes_iv: cfg.aes_iv || "",
  });
  showConfigSchemeModal.value = true;
}

async function saveConfigScheme() {
  if (!configSchemeDraft.name.trim()) {
    toast("请输入配置名称", "bad");
    return;
  }
  if (!configSchemeDraft.algorithms.length) {
    toast("请至少选择一个算法", "bad");
    return;
  }

  const data = {
    name: configSchemeDraft.name,
    is_default: configSchemeDraft.is_default,
    algorithms: configSchemeDraft.algorithms,
    sm4_key: configSchemeDraft.sm4_key,
    sm4_mode: configSchemeDraft.sm4_mode,
    sm4_iv: configSchemeDraft.sm4_iv,
    sm2_public_key: configSchemeDraft.sm2_public_key,
    sm2_private_key: configSchemeDraft.sm2_private_key,
    sm3_salt: configSchemeDraft.sm3_salt,
    aes_key: configSchemeDraft.aes_key,
    aes_mode: configSchemeDraft.aes_mode,
    aes_iv: configSchemeDraft.aes_iv,
  };

  try {
    let url, method;
    if (editingConfigId.value) {
      url = `/api/cd/configs/${editingConfigId.value}`;
      method = "PUT";
    } else {
      url = `/api/cd/projects/${projectId}/configs`;
      method = "POST";
    }

    const res = await fetch(url, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    const result = await res.json();
    if (result.success) {
      toast(editingConfigId.value ? "配置已更新" : "配置已创建");
      showConfigSchemeModal.value = false;
      await loadConfigs();
    } else {
      toast(result.error || "保存失败", "bad");
    }
  } catch (e) {
    toast("请求失败", "bad");
  }
}

async function deleteConfigScheme(cfgId, cfgName) {
  if (!confirm(`确定删除配置"${cfgName}"吗？`)) return;
  try {
    const res = await fetch(`/api/cd/configs/${cfgId}`, { method: "DELETE" });
    const data = await res.json();
    if (data.success) {
      toast("配置已删除");
      await loadConfigs();
    } else {
      toast(data.error || "删除失败", "bad");
    }
  } catch (e) {
    toast("请求失败", "bad");
  }
}

function toggleAlgo(algo) {
  const idx = configSchemeDraft.algorithms.indexOf(algo);
  if (idx >= 0) {
    configSchemeDraft.algorithms.splice(idx, 1);
  } else {
    configSchemeDraft.algorithms.push(algo);
  }
}

function openConfig() {
  // 如果有配置方案，显示选择器
  if (configs.value && configs.value.length > 0) {
    // 默认选择第一个或标记为默认的
    const defaultConfig = configs.value.find(c => c.is_default) || configs.value[0];
    selectedConfigId.value = defaultConfig.id;
    loadConfigDraftFromScheme(defaultConfig);
  } else {
    selectedConfigId.value = null;
    Object.assign(configDraft, config);
  }
  showConfigModal.value = true;
}

function loadConfigDraftFromScheme(cfg) {
  Object.assign(configDraft, {
    sm4_key: cfg.sm4_key || "",
    sm4_mode: cfg.sm4_mode || "ECB",
    sm4_iv: cfg.sm4_iv || "",
    sm2_public_key: cfg.sm2_public_key || "",
    sm2_private_key: cfg.sm2_private_key || "",
  });
}

function onConfigSchemeChange() {
  const cfg = configs.value.find(c => c.id === selectedConfigId.value);
  if (cfg) {
    loadConfigDraftFromScheme(cfg);
  }
}

function purposeLabel(purpose) {
  const labels = {
    'general': '通用',
    'encrypt': '加密',
    'decrypt': '解密',
    'sign': '签名',
    'verify': '验签',
  };
  return labels[purpose] || '通用';
}

// ===== 编辑项目功能 =====
const showEditModal = ref(false);
const editDraft = reactive({
  name: "",
  owner: "",
  description: "",
  status: "",
  environment: "",
  owner_contact: "",
  test_type: "",
  remark: "",
  testDate: "",
});

function openEditProject() {
  if (!project.value) return;
  const p = project.value;
  Object.assign(editDraft, {
    name: p.name || "",
    owner: p.owner || "",
    description: p.description || "",
    status: p.status || "运行中",
    environment: p.environment || "",
    owner_contact: p.owner_contact || "",
    test_type: p.test_type || "",
    remark: p.remark || "",
    testDate: p.test_date ? (typeof p.test_date === 'string' ? p.test_date.slice(0, 10) : new Date(p.test_date).toISOString().slice(0, 10)) : "",
  });
  showEditModal.value = true;
}

async function saveEditProject() {
  if (!editDraft.name.trim()) {
    toast("请输入项目名称", "bad");
    return;
  }
  try {
    const res = await fetch(`/api/cd/projects/${projectId}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: editDraft.name,
        owner: editDraft.owner,
        description: editDraft.description,
        status: editDraft.status,
        environment: editDraft.environment,
        owner_contact: editDraft.owner_contact,
        test_type: editDraft.test_type,
        remark: editDraft.remark,
        testDate: editDraft.testDate || null,
      }),
    });
    const data = await res.json();
    if (data.success) {
      Object.assign(project.value, data.project);
      showEditModal.value = false;
      toast("项目已更新");
    } else {
      toast(data.error || "保存失败", "bad");
    }
  } catch (e) {
    toast("请求失败", "bad");
  }
}

async function confirmDeleteProject() {
  const name = project.value?.name || projectId;
  if (!confirm(`确定要删除项目「${name}」吗？\n\n此操作将同时删除该项目的所有操作历史记录，且不可恢复。`)) return;
  try {
    // 先删除该项目的操作历史
    await fetch(`/api/history?project_id=${projectId}`, { method: 'DELETE' });
    // 再删除项目本身
    const res = await fetch(`/api/cd/projects/${projectId}`, { method: 'DELETE' });
    const data = await res.json();
    if (data.success) {
      toast('项目已删除');
      router.push('/cipherdesk');
    } else {
      toast(data.error || '删除失败', 'bad');
    }
  } catch (e) {
    toast('删除请求失败', 'bad');
  }
}

async function saveConfig() {
  try {
    // 如果选择了配置方案，更新该方案
    if (selectedConfigId.value) {
      const res = await fetch(`/api/cd/projects/${projectId}/configs/${selectedConfigId.value}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sm4_key: configDraft.sm4_key,
          sm4_mode: configDraft.sm4_mode,
          sm4_iv: configDraft.sm4_iv,
          sm2_public_key: configDraft.sm2_public_key,
        }),
      });
      const data = await res.json();
      if (data.success) {
        await loadConfigs();
        showConfigModal.value = false;
        toast("配置已保存");
      } else {
        toast(data.error || "保存失败", "bad");
      }
    } else {
      // 没有配置方案时保存到旧配置
      const res = await fetch("/api/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...configDraft, project: projectId }),
      });
      const data = await res.json();
      if (data.success) {
        Object.assign(config, configDraft);
        showConfigModal.value = false;
        toast("配置已保存");
      } else {
        toast("保存失败", "bad");
      }
    }
  } catch (e) {
    toast("请求失败", "bad");
  }
}

// SM2 解密
async function doSm2Decrypt() {
  if (!sm2.ciphertext.trim()) { toast("请输入密文", "bad"); return; }
  if (!sm2.privateKey.trim()) { toast("请输入私钥", "bad"); return; }
  sm2.loading = true;
  sm2.output = "";
  try {
    const res = await fetch("/api/sm2-decrypt", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ciphertext: sm2.ciphertext, private_key: sm2.privateKey }),
    });
    const data = await res.json();
    if (data.success) {
      sm2.output = data.plaintext;
      toast("SM2 解密成功");
      loadHistory(1);
    } else {
      toast(data.error || "解密失败", "bad");
    }
  } catch (e) {
    toast("请求失败", "bad");
  } finally {
    sm2.loading = false;
  }
}

// 构造请求
async function doBuild() {
  if (!build.plaintext.trim()) { toast("请输入 JSON 明文", "bad"); return; }
  build.loading = true;
  build.output = null;
  try {
    const res = await fetch("/api/build-request", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ plaintext: build.plaintext }),
    });
    const data = await res.json();
    if (data.success) {
      build.output = data.request;
      toast("请求构造成功");
      loadHistory(1);
    } else {
      toast(data.error || "构造失败", "bad");
    }
  } catch (e) {
    toast("请求失败", "bad");
  } finally {
    build.loading = false;
  }
}

// 批量处理
async function doBatch() {
  const items = batch.inputs.split("\n").map(s => s.trim()).filter(Boolean);
  if (!items.length) { toast("请输入数据", "bad"); return; }
  batch.loading = true;
  batch.results = [];
  try {
    const url = batch.operation === "encrypt" ? "/api/batch-encrypt" : "/api/batch-decrypt";
    const key = batch.operation === "encrypt" ? "plaintexts" : "ciphertexts";
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ [key]: items }),
    });
    const data = await res.json();
    if (data.success) {
      batch.results = data.results;
      toast(`批量处理完成 · ${data.total} 条`);
      loadHistory(1);
    } else {
      toast(data.error || "处理失败", "bad");
    }
  } catch (e) {
    toast("请求失败", "bad");
  } finally {
    batch.loading = false;
  }
}

// 规则管理 - 已移除

const stats = computed(() => {
  if (!project.value) return [];
  return [
    { k: "24h 调用", v: num(project.value.records24h || 0), unit: "次" },
    { k: "负责人", v: project.value.owner || "-", unit: "" },
    { k: "状态", v: project.value.status || "运行中", unit: "" },
  ];
});

function switchTab(tab) {
  activeTab.value = tab;
  // 更新 URL query
  router.replace({ query: { ...route.query, tab } });
}

function formatTime(t) {
  if (!t) return "";
  return new Date(t).toLocaleString("zh-CN");
}

// 截断长文本，超过 len 显示前 len 个字符 + ...
function truncate(str, len = 30) {
  if (!str) return '-';
  return str.length > len ? str.slice(0, len) + '…' : str;
}

// 根据 operation_type 和密钥字段判断算法类型，组合显示完整加密方式
function getAlgoMode(record) {
  const operationType = record[1] || ''; // encrypt, decrypt, aes-encrypt, sm3-hash, etc.
  const mode = record[4]; // mode field (reused for all algorithms)
  const sm4Key = record[5]; // key field (reused for all algorithms)
  const sm2Key = record[6]; // sm2_public_key

  // 从 operation_type 解析算法名称
  let algo = '';
  if (operationType.includes('-')) {
    // 如 'aes-encrypt', 'aes-decrypt', 'sm3-hash'
    const parts = operationType.split('-');
    algo = parts[0].toUpperCase();
  } else if (operationType === 'encrypt' || operationType === 'decrypt') {
    // 主 API 使用 SM4
    algo = 'SM4';
  } else if (operationType === 'build-request') {
    return '构造请求';
  }

  // SM2 特殊处理（非对称加密，没有 mode）
  if (sm2Key && !algo) {
    return 'SM2';
  }

  // 组合算法和模式
  if (algo && mode) {
    return `${algo}-${mode}`;
  }
  if (algo) {
    return algo;
  }
  if (mode) {
    return mode;
  }
  return '-';
}

onMounted(() => {
  // 从 URL query 读取初始标签
  if (route.query.tab) {
    activeTab.value = route.query.tab;
  }
  loadProject();
  // 点击外部关闭导出菜单
  document.addEventListener('click', handleExportClickOutside);
});

watch(activeTab, (val) => {
  if (val === "overview" || val === "crypto" || val === "records") loadHistory(1);
});

// 监听路由 query 变化
watch(() => route.query.tab, (val) => {
  if (val && val !== activeTab.value) {
    activeTab.value = val;
  }
});
</script>

<template>
  <div v-if="project">
    <PageHead
      :no="project.code"
      :title="project.name"
      :lede="`项目代号 ${project.code} · 负责人 ${project.owner}`"
    >
      <template #actions>
        <button class="btn" type="button" @click="router.back()">← 返回</button>
        <button class="btn" type="button" @click="openConfig">⚙️ 配置</button>
        <div class="export-dropdown" ref="exportMenuRef">
          <button class="btn" type="button" @click="showExportMenu = !showExportMenu">📥 导出 ▾</button>
          <div v-if="showExportMenu" class="export-menu">
            <button @click="exportAs('zip')">📦 完整报告 (ZIP)</button>
            <button @click="exportAs('json')">🔧 项目数据 (JSON)</button>
            <button @click="exportAs('md')">📄 Markdown (.md)</button>
            <button @click="exportAs('pdf')">📋 PDF (.pdf)</button>
            <button @click="exportAs('excel')">📊 CSV (.csv)</button>
            <button @click="exportAs('word')">📝 Word (.docx)</button>
          </div>
        </div>
        <button class="btn primary" type="button" @click="openEditProject">编辑项目</button>
        <button class="btn" type="button" style="color: #e74c3c; border-color: #e74c3c" @click="confirmDeleteProject">🗑️ 删除</button>
      </template>
    </PageHead>

    <!-- 测试数据提示 -->
    <div v-if="project.remark && project.remark.includes('测试数据')" class="seed-notice">
      <span class="seed-notice-icon">ⓘ</span>
      <span>{{ project.remark }}</span>
    </div>

    <!-- 项目标签 -->
    <div class="seg" style="margin-bottom: 16px">
      <button :class="{ on: activeTab === 'overview' }" @click="switchTab('overview')">项目详情</button>
      <button :class="{ on: activeTab === 'crypto' }" @click="switchTab('crypto')">加解密操作</button>
      <button :class="{ on: activeTab === 'records' }" @click="switchTab('records')">操作历史</button>
      <button :class="{ on: activeTab === 'config' }" @click="switchTab('config')">项目密钥配置</button>
    </div>

    <!-- 项目概览 -->
    <div v-if="activeTab === 'overview'">
      <!-- 统计卡片 -->
      <div class="stat-row">
        <div class="stat clickable" @click="switchTab('records')" title="点击查看操作记录">
          <div class="k">操作记录</div>
          <div class="v">{{ projectStats.totalRequests }}<small>条</small></div>
          <div class="d"><span>加密 {{ projectStats.encryptCount }} / 解密 {{ projectStats.decryptCount }}</span></div>
        </div>
        <div class="stat clickable" @click="switchTab('records')" title="点击查看接口记录">
          <div class="k">接口数量</div>
          <div class="v">{{ projectStats.apiCount }}<small>个</small></div>
          <div class="d"><span>项目中调用过的接口</span></div>
        </div>
        <div class="stat clickable" @click="switchTab('crypto')" title="点击进入加解密操作">
          <div class="k">加密算法</div>
          <div class="v">{{ projectStats.algoCount }}<small>种</small></div>
          <div class="d"><span>使用过的加密方式</span></div>
        </div>
        <div class="stat clickable" @click="switchTab('config')" title="点击查看密钥配置">
          <div class="k">密钥数量</div>
          <div class="v">{{ projectStats.keyCount }}<small>个</small></div>
          <div class="d"><span>SM4 密钥 + SM2 公钥</span></div>
        </div>
      </div>

      <!-- 操作历史（主区域） -->
      <CaseCard no="PJ-H" title="操作历史" :sub="`共 ${history.total} 条记录`" style="margin-top: 16px">
        <template #actions>
          <select v-model="historyFilter.type" class="select" style="width: auto; font-size: 12px" @change="loadHistory(1)">
            <option value="all">全部类型</option>
            <option value="encrypt">加密</option>
            <option value="decrypt">解密</option>
            <option value="build-request">构造请求</option>
          </select>
          <input v-model="historyFilter.keyword" class="input" style="width: 140px; font-size: 12px" placeholder="搜索..." @keyup.enter="loadHistory(1)" />
          <button class="btn ghost sm" @click="loadHistory(1)">搜索</button>
        </template>

        <div v-if="history.loading" class="tbl-empty" style="padding: 40px">加载中...</div>
        <div v-else-if="history.records.length === 0" class="tbl-empty" style="padding: 40px">
          暂无操作记录<br/>
          <span style="font-size: 11px; color: var(--paper-faint)">在「加解密操作」标签页执行加解密操作后，记录将在此显示</span>
        </div>
        <div v-else class="tbl-wrap" tabindex="0" style="margin: -18px">
          <table class="tbl resizable-table">
            <thead>
              <tr>
                <th :style="{ width: columnWidths.checkbox + 'px' }" class="resizable-th">
                  <input type="checkbox" @change="toggleSelectAll" :checked="selectedIds.size === history.records.length && history.records.length > 0" />
                </th>
                <th :style="{ width: columnWidths.id + 'px' }" class="resizable-th">
                  ID
                  <div class="resize-handle" @mousedown="startResize('id', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.type + 'px' }" class="resizable-th">
                  类型
                  <div class="resize-handle" @mousedown="startResize('type', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.mode + 'px' }" class="resizable-th">
                  加密模式
                  <div class="resize-handle" @mousedown="startResize('mode', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.apiName + 'px' }" class="resizable-th">
                  接口名称
                  <div class="resize-handle" @mousedown="startResize('apiName', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.apiDesc + 'px' }" class="resizable-th">
                  接口描述
                  <div class="resize-handle" @mousedown="startResize('apiDesc', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.apiPath + 'px' }" class="resizable-th">
                  接口地址
                  <div class="resize-handle" @mousedown="startResize('apiPath', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.input + 'px' }" class="resizable-th">
                  输入内容
                  <div class="resize-handle" @mousedown="startResize('input', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.time + 'px' }" class="resizable-th">
                  时间
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="record in history.records" :key="record[0]" @click="showDetail(record[0])" style="cursor: pointer">
                <td @click.stop><input type="checkbox" :checked="selectedIds.has(record[0])" @change="toggleSelect(record[0])" /></td>
                <td class="id">#{{ record[0] }}</td>
                <td><Stamp :tone="record[1] === 'encrypt' ? 'ok' : record[1] === 'decrypt' ? 'kraft' : 'sage'">{{ typeLabels[record[1]] || record[1] }}</Stamp></td>
                <td class="mono dim">{{ getAlgoMode(record) }}</td>
                <td class="dim" style="max-width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap" :title="record[15]">{{ record[15] || '-' }}</td>
                <td class="dim" style="max-width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap" :title="record[17]">{{ record[17] || '-' }}</td>
                <td class="mono dim" style="max-width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap">{{ record[16] || '-' }}</td>
                <td class="mono dim" style="max-width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap" :title="record[2]">{{ truncate(record[2], 20) }}</td>
                <td class="mono dim" style="font-size: 11px">{{ formatTime(record[10]) }}</td>
              </tr>
              <tr v-if="!history.records.length">
                <td colspan="9"><div class="tbl-empty">暂无历史记录</div></td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="history.totalPages > 1" class="row" style="justify-content: center; margin-top: 12px; gap: 8px">
          <button class="btn sm" :disabled="history.page <= 1" @click="loadHistory(history.page - 1)">上一页</button>
          <span class="mono dim" style="font-size: 12px; line-height: 28px">{{ history.page }} / {{ history.totalPages }}</span>
          <button class="btn sm" :disabled="history.page >= history.totalPages" @click="loadHistory(history.page + 1)">下一页</button>
        </div>
      </CaseCard>

      <!-- 概览页详情模态框 -->
      <Modal :open="showDetailModal" no="DTL" :title="detailModalTitle" :projectName="project ? project.name : ''" :fullscreenable="true" @close="showDetailModal = false">
        <div v-if="detailRecord" class="detail-content">
          <div class="detail-meta">
            <div class="detail-meta-item">
              <span class="detail-meta-label">ID</span>
              <span class="detail-meta-value">#{{ detailRecord[0] }}</span>
            </div>
            <div class="detail-meta-item">
              <span class="detail-meta-label">操作类型</span>
              <span class="detail-meta-value">{{ typeLabels[detailRecord[1]] || detailRecord[1] }}</span>
            </div>
            <div class="detail-meta-item">
              <span class="detail-meta-label">模式</span>
              <span class="detail-meta-value mono">{{ getAlgoMode(detailRecord) }}</span>
            </div>
            <div class="detail-meta-item">
              <span class="detail-meta-label">加密/解密操作时间</span>
              <span class="detail-meta-value">{{ formatTime(detailRecord[10]) }}</span>
            </div>
          </div>
          <!-- 接口信息 - 紧跟元数据 -->
          <div v-if="detailRecord[15] || detailRecord[16] || detailRecord[17] || detailRecord[12] || detailRecord[11]" class="detail-section">
            <div class="detail-section-header">
              <h4>📡 接口信息</h4>
              <CopyBtn :value="detailApiInfoText" />
            </div>
            <div class="api-info-grid">
              <div v-if="detailRecord[15]" class="api-info-item">
                <span class="api-info-label">接口名称:</span>
                <span class="api-info-value">{{ detailRecord[15] }}</span>
              </div>
              <div v-if="detailRecord[16]" class="api-info-item">
                <span class="api-info-label">接口地址:</span>
                <span class="api-info-value mono">{{ detailRecord[16] }}</span>
              </div>
              <div v-if="detailRecord[12]" class="api-info-item">
                <span class="api-info-label">接口请求方式:</span>
                <span class="api-info-value mono">{{ detailRecord[12] }}</span>
              </div>
              <div v-if="detailRecord[11]" class="api-info-item">
                <span class="api-info-label">URL地址:</span>
                <span class="api-info-value mono">{{ detailRecord[11] }}</span>
              </div>
              <div v-if="detailRecord[17]" class="api-info-item">
                <span class="api-info-label">接口描述:</span>
                <span class="api-info-value">{{ detailRecord[17] }}</span>
              </div>
            </div>
          </div>
          <!-- 密钥/编码信息 -->
          <div v-if="detailRecord[5] || detailRecord[6] || detailRecord[7]" class="detail-section">
            <div class="detail-section-header">
              <h4>🔑 密钥/编码信息</h4>
              <CopyBtn :value="detailKeyInfoText" />
            </div>
            <div class="api-info-grid">
              <div v-if="detailRecord[5]" class="api-info-item">
                <span class="api-info-label">SM4 密钥:</span>
                <span class="api-info-value mono">{{ detailRecord[5] }}</span>
              </div>
              <div v-if="detailRecord[6]" class="api-info-item">
                <span class="api-info-label">SM2 公钥:</span>
                <span class="api-info-value mono" style="word-break: break-all;">{{ detailRecord[6] }}</span>
              </div>
              <div v-if="detailRecord[7]" class="api-info-item">
                <span class="api-info-label">标签:</span>
                <span class="api-info-value">{{ detailRecord[7] }}</span>
              </div>
            </div>
          </div>
          <!-- HTTP 请求报文 (raw) -->
          <div v-if="detailRecord[8]" class="detail-section">
            <div class="detail-section-header">
              <h4>📦 请求报文</h4>
              <span class="detail-char-count">{{ (detailRecord[8] || '').length }} 字符</span>
              <CopyBtn :value="detailRecord[8]" />
            </div>
            <pre class="detail-pre" style="word-break: break-all">{{ detailRecord[8] }}</pre>
          </div>
          <!-- HTTP 响应报文 (raw) -->
          <div v-if="detailRecord[9]" class="detail-section">
            <div class="detail-section-header">
              <h4>📦 响应报文</h4>
              <span class="detail-char-count">{{ (detailRecord[9] || '').length }} 字符</span>
              <CopyBtn :value="detailRecord[9]" />
            </div>
            <pre class="detail-pre" style="word-break: break-all">{{ detailRecord[9] }}</pre>
          </div>
          <!-- HTTP 请求详情 -->
          <div v-if="detailRecord[13] || detailRecord[14]" class="detail-section">
            <h4>🌐 HTTP 请求详情</h4>
            <div v-if="detailRecord[13]" class="detail-field">
              <div class="detail-field-row">
                <span class="detail-field-label">请求头:</span>
                <span class="detail-char-count">{{ (detailRecord[13] || '').length }} 字符</span>
                <CopyBtn :value="detailRecord[13]" />
              </div>
              <pre class="detail-pre" style="max-height: 120px">{{ detailRecord[13] }}</pre>
            </div>
            <div v-if="detailRecord[14]" class="detail-field">
              <div class="detail-field-row">
                <span class="detail-field-label">请求体:</span>
                <span class="detail-char-count">{{ (detailRecord[14] || '').length }} 字符</span>
                <CopyBtn :value="detailRecord[14]" />
              </div>
              <pre class="detail-pre" style="max-height: 120px">{{ detailRecord[14] }}</pre>
            </div>
          </div>
          <div class="detail-section">
            <div class="detail-section-header">
              <h4>📥 输入</h4>
              <span class="detail-char-count">{{ (detailRecord[2] || '').length }} 字符</span>
              <CopyBtn :value="detailRecord[2]" />
            </div>
            <pre class="detail-pre">{{ detailRecord[2] }}</pre>
          </div>
          <div class="detail-section">
            <div class="detail-section-header">
              <h4>📤 输出</h4>
              <span class="detail-char-count">{{ (detailRecord[3] || '').length }} 字符</span>
              <CopyBtn :value="detailRecord[3]" />
            </div>
            <pre class="detail-pre">{{ detailRecord[3] }}</pre>
          </div>
        </div>
        <template #foot>
          <div style="display: flex; gap: 8px;">
            <button class="btn" @click="printRecord">🖨️ 打印</button>
            <button class="btn" @click="previewRecord">👁️ 预览</button>
            <button class="btn" @click="exportRecord">📥 导出</button>
            <div style="flex: 1;"></div>
            <button class="btn" @click="showDetailModal = false">关闭</button>
          </div>
        </template>
      </Modal>
    </div>

    <!-- 加解密操作 -->
    <div v-if="activeTab === 'crypto'">
      <!-- 加密/解密 标签切换 -->
      <div class="seg" style="margin-bottom: 16px">
        <button :class="{ on: cryptoMode === 'encrypt' }" @click="cryptoMode = 'encrypt'">🔒 加密</button>
        <button :class="{ on: cryptoMode === 'decrypt' }" @click="cryptoMode = 'decrypt'">🔓 解密</button>
      </div>

      <!-- 选择配置方案 -->
      <div class="config-select-section">
        <label>选择配置方案</label>
        <select v-model="selectedCryptoConfigId" class="select" @change="onCryptoConfigChange">
          <option value="">-- 请选择配置方案 --</option>
          <option v-for="cfg in configs.filter(c => !c.purpose || c.purpose === 'general' || c.purpose === cryptoMode)" :key="cfg.id" :value="cfg.id">
            {{ cfg.name }} ({{ purposeLabel(cfg.purpose) }})
          </option>
        </select>
      </div>

      <!-- 配置参数展示（只读） -->
      <div v-if="selectedCryptoConfig" class="config-bar">
        <div v-if="selectedCryptoConfig.sm4_key" class="config-bar-item">
          <span class="config-bar-label">SM4 模式</span>
          <span class="config-bar-value mono">{{ selectedCryptoConfig.sm4_mode }}</span>
        </div>
        <div v-if="selectedCryptoConfig.sm4_key" class="config-bar-item">
          <span class="config-bar-label">SM4 密钥</span>
          <span class="config-bar-value mono">{{ selectedCryptoConfig.sm4_key }}</span>
        </div>
        <div v-if="selectedCryptoConfig.sm2_public_key" class="config-bar-item">
          <span class="config-bar-label">SM2 公钥</span>
          <span class="config-bar-value mono" style="max-width: 200px; overflow: hidden; text-overflow: ellipsis">{{ selectedCryptoConfig.sm2_public_key }}</span>
        </div>
        <div v-if="selectedCryptoConfig.sm2_private_key" class="config-bar-item">
          <span class="config-bar-label">SM2 私钥</span>
          <span class="config-bar-value mono" style="max-width: 200px; overflow: hidden; text-overflow: ellipsis">{{ selectedCryptoConfig.sm2_private_key }}</span>
        </div>
      </div>

      <!-- 加解密操作区 -->
      <div v-if="selectedCryptoConfig" class="grid-2" style="align-items: start">
        <CaseCard :no="cryptoMode === 'encrypt' ? 'ENC' : 'DEC'" :title="cryptoMode === 'encrypt' ? '加密' : '解密'" :sub="selectedCryptoConfig.name">
          <div class="form-grid">
            <div class="field full">
              <label>{{ cryptoMode === 'encrypt' ? '明文' : '密文 (Hex)' }}</label>
              <textarea v-model="cryptoInput" class="textarea mono" rows="8" :placeholder="cryptoMode === 'encrypt' ? '输入明文...' : '输入密文 (Hex)...'" />
            </div>
          </div>

          <div class="row" style="margin-top: 12px">
            <button class="btn primary" @click="openCryptoConfirm" :disabled="cryptoLoading">{{ cryptoLoading ? '处理中...' : '执行' }}</button>
            <button class="btn" @click="cryptoInput = ''">清空</button>
          </div>
          <div v-if="cryptoOutput" class="out" style="margin-top: 14px">
            <div class="row" style="justify-content: space-between">
              <span class="caps">结果</span>
              <CopyBtn :value="cryptoOutput" />
            </div>
            <pre class="code" style="margin-top: 7px">{{ cryptoOutput }}</pre>
          </div>
        </CaseCard>
        <CaseCard no="INF" title="提示" sub="使用说明">
          <div class="info-box">
            <p>当前使用配置方案 <b>{{ selectedCryptoConfig.name }}</b>。</p>
            <p style="margin-top: 8px">如需修改配置，请点击「项目密钥配置」标签页。</p>
            <p style="margin-top: 8px; color: var(--paper-faint); font-size: 11px">
              点击「执行」后会弹出窗口，请录入对应的请求报文、响应报文及接口信息，方便后续在操作历史中查阅。
            </p>
          </div>
        </CaseCard>
      </div>

      <!-- 未选择配置时的提示 -->
      <div v-else class="crypto-empty">
        <p>请先选择配置方案，然后执行{{ cryptoMode === 'encrypt' ? '加密' : '解密' }}操作。</p>
        <p v-if="configs.length === 0" style="color: var(--paper-faint)">
          暂无配置方案，请先在「项目密钥配置」标签页中创建。
        </p>
      </div>

      <!-- 执行确认弹窗 -->
      <Modal :open="showCryptoConfirmModal" no="CFM" :title="`录入报文及接口信息 (${cryptoMode === 'encrypt' ? '加密' : '解密'})`" @close="showCryptoConfirmModal = false">
        <div class="form-grid">
          <div class="field full">
            <label>📤 请求报文</label>
            <textarea v-model="cryptoConfirm.rawRequest" class="textarea mono" rows="10" placeholder="粘贴原始 HTTP 请求报文..." />
          </div>
          <div class="field full">
            <label>📥 响应报文</label>
            <textarea v-model="cryptoConfirm.rawResponse" class="textarea mono" rows="10" placeholder="粘贴原始 HTTP 响应报文..." />
          </div>
        </div>

        <div class="section-divider">接口信息</div>
        <div class="form-grid">
          <div class="field full">
            <label>🔗 完整 URL</label>
            <input v-model="cryptoConfirm.httpUrl" class="input mono" placeholder="https://api.example.com/api/v1/user/login" />
          </div>
          <div class="field">
            <label>接口名称</label>
            <input v-model="cryptoConfirm.apiName" class="input" placeholder="如：用户登录接口" />
          </div>
          <div class="field">
            <label>接口路径</label>
            <input v-model="cryptoConfirm.apiPath" class="input mono" placeholder="/api/v1/user/login" />
          </div>
          <div class="field full">
            <label>接口描述</label>
            <input v-model="cryptoConfirm.apiDescription" class="input" placeholder="接口功能描述..." />
          </div>
        </div>

        <template #foot>
          <button class="btn" @click="showCryptoConfirmModal = false">取消</button>
          <button class="btn primary" @click="confirmCrypto">确认执行</button>
        </template>
      </Modal>
      <CaseCard no="HS" title="操作历史" :sub="`共 ${history.total} 条`" style="margin-top: 16px">
        <template #actions>
          <select v-model="historyFilter.type" class="select" style="width: auto; font-size: 12px" @change="loadHistory(1)">
            <option value="all">全部类型</option>
            <option value="encrypt">加密</option>
            <option value="decrypt">解密</option>
            <option value="build-request">构造请求</option>
          </select>
          <input v-model="historyFilter.keyword" class="input" style="width: 140px; font-size: 12px" placeholder="搜索..." @keyup.enter="loadHistory(1)" />
          <button v-if="selectedIds.size" class="btn ghost sm" @click="batchDelete">🗑️ 删除 ({{ selectedIds.size }})</button>
          <button class="btn ghost sm" @click="clearHistory">清空</button>
        </template>

        <div class="tbl-wrap" tabindex="0" style="margin: -18px">
          <table class="tbl resizable-table">
            <thead>
              <tr>
                <th :style="{ width: columnWidths.checkbox + 'px' }" class="resizable-th">
                  <input type="checkbox" @change="toggleSelectAll" :checked="selectedIds.size === history.records.length && history.records.length > 0" />
                </th>
                <th :style="{ width: columnWidths.id + 'px' }" class="resizable-th">
                  ID
                  <div class="resize-handle" @mousedown="startResize('id', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.type + 'px' }" class="resizable-th">
                  类型
                  <div class="resize-handle" @mousedown="startResize('type', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.mode + 'px' }" class="resizable-th">
                  加密模式
                  <div class="resize-handle" @mousedown="startResize('mode', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.apiName + 'px' }" class="resizable-th">
                  接口名称
                  <div class="resize-handle" @mousedown="startResize('apiName', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.apiDesc + 'px' }" class="resizable-th">
                  接口描述
                  <div class="resize-handle" @mousedown="startResize('apiDesc', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.apiPath + 'px' }" class="resizable-th">
                  接口地址
                  <div class="resize-handle" @mousedown="startResize('apiPath', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.input + 'px' }" class="resizable-th">
                  输入内容
                  <div class="resize-handle" @mousedown="startResize('input', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.time + 'px' }" class="resizable-th">
                  时间
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="record in history.records" :key="record[0]" @click="showDetail(record[0])" style="cursor: pointer">
                <td @click.stop><input type="checkbox" :checked="selectedIds.has(record[0])" @change="toggleSelect(record[0])" /></td>
                <td class="id">#{{ record[0] }}</td>
                <td><Stamp :tone="record[1] === 'encrypt' ? 'ok' : record[1] === 'decrypt' ? 'kraft' : 'sage'">{{ typeLabels[record[1]] || record[1] }}</Stamp></td>
                <td class="mono dim">{{ getAlgoMode(record) }}</td>
                <td class="dim" style="max-width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap" :title="record[15]">{{ record[15] || '-' }}</td>
                <td class="dim" style="max-width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap" :title="record[17]">{{ record[17] || '-' }}</td>
                <td class="mono dim" style="max-width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap">{{ record[16] || '-' }}</td>
                <td class="mono dim" style="max-width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap" :title="record[2]">{{ truncate(record[2], 20) }}</td>
                <td class="mono dim" style="font-size: 11px">{{ formatTime(record[10]) }}</td>
              </tr>
              <tr v-if="!history.records.length">
                <td colspan="9"><div class="tbl-empty">暂无历史记录</div></td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="history.totalPages > 1" class="row" style="justify-content: center; margin-top: 12px; gap: 8px">
          <button class="btn sm" :disabled="history.page <= 1" @click="loadHistory(history.page - 1)">上一页</button>
          <span class="mono dim" style="font-size: 12px; line-height: 28px">{{ history.page }} / {{ history.totalPages }}</span>
          <button class="btn sm" :disabled="history.page >= history.totalPages" @click="loadHistory(history.page + 1)">下一页</button>
        </div>
      </CaseCard>

      <!-- 详情模态框 -->
      <Modal :open="showDetailModal" no="DTL" :title="detailModalTitle" :projectName="project ? project.name : ''" :fullscreenable="true" @close="showDetailModal = false">
        <div v-if="detailRecord" class="detail-content">
          <div class="detail-meta">
            <div class="detail-meta-item">
              <span class="detail-meta-label">ID</span>
              <span class="detail-meta-value">#{{ detailRecord[0] }}</span>
            </div>
            <div class="detail-meta-item">
              <span class="detail-meta-label">操作类型</span>
              <span class="detail-meta-value">{{ typeLabels[detailRecord[1]] || detailRecord[1] }}</span>
            </div>
            <div class="detail-meta-item">
              <span class="detail-meta-label">模式</span>
              <span class="detail-meta-value mono">{{ getAlgoMode(detailRecord) }}</span>
            </div>
            <div class="detail-meta-item">
              <span class="detail-meta-label">加密/解密操作时间</span>
              <span class="detail-meta-value">{{ formatTime(detailRecord[10]) }}</span>
            </div>
          </div>
          <!-- 接口信息 - 紧跟元数据 -->
          <div v-if="detailRecord[15] || detailRecord[16] || detailRecord[17] || detailRecord[12] || detailRecord[11]" class="detail-section">
            <div class="detail-section-header">
              <h4>📡 接口信息</h4>
              <CopyBtn :value="detailApiInfoText" />
            </div>
            <div class="api-info-grid">
              <div v-if="detailRecord[15]" class="api-info-item">
                <span class="api-info-label">接口名称:</span>
                <span class="api-info-value">{{ detailRecord[15] }}</span>
              </div>
              <div v-if="detailRecord[16]" class="api-info-item">
                <span class="api-info-label">接口地址:</span>
                <span class="api-info-value mono">{{ detailRecord[16] }}</span>
              </div>
              <div v-if="detailRecord[12]" class="api-info-item">
                <span class="api-info-label">接口请求方式:</span>
                <span class="api-info-value mono">{{ detailRecord[12] }}</span>
              </div>
              <div v-if="detailRecord[11]" class="api-info-item">
                <span class="api-info-label">URL地址:</span>
                <span class="api-info-value mono">{{ detailRecord[11] }}</span>
              </div>
              <div v-if="detailRecord[17]" class="api-info-item">
                <span class="api-info-label">接口描述:</span>
                <span class="api-info-value">{{ detailRecord[17] }}</span>
              </div>
            </div>
          </div>
          <!-- 密钥/编码信息 -->
          <div v-if="detailRecord[5] || detailRecord[6] || detailRecord[7]" class="detail-section">
            <div class="detail-section-header">
              <h4>🔑 密钥/编码信息</h4>
              <CopyBtn :value="detailKeyInfoText" />
            </div>
            <div class="api-info-grid">
              <div v-if="detailRecord[5]" class="api-info-item">
                <span class="api-info-label">SM4 密钥:</span>
                <span class="api-info-value mono">{{ detailRecord[5] }}</span>
              </div>
              <div v-if="detailRecord[6]" class="api-info-item">
                <span class="api-info-label">SM2 公钥:</span>
                <span class="api-info-value mono" style="word-break: break-all;">{{ detailRecord[6] }}</span>
              </div>
              <div v-if="detailRecord[7]" class="api-info-item">
                <span class="api-info-label">标签:</span>
                <span class="api-info-value">{{ detailRecord[7] }}</span>
              </div>
            </div>
          </div>
          <!-- HTTP 请求报文 (raw) -->
          <div v-if="detailRecord[8]" class="detail-section">
            <div class="detail-section-header">
              <h4>📦 请求报文</h4>
              <span class="detail-char-count">{{ (detailRecord[8] || '').length }} 字符</span>
              <CopyBtn :value="detailRecord[8]" />
            </div>
            <pre class="detail-pre" style="word-break: break-all">{{ detailRecord[8] }}</pre>
          </div>
          <!-- HTTP 响应报文 (raw) -->
          <div v-if="detailRecord[9]" class="detail-section">
            <div class="detail-section-header">
              <h4>📦 响应报文</h4>
              <span class="detail-char-count">{{ (detailRecord[9] || '').length }} 字符</span>
              <CopyBtn :value="detailRecord[9]" />
            </div>
            <pre class="detail-pre" style="word-break: break-all">{{ detailRecord[9] }}</pre>
          </div>
          <!-- HTTP 请求详情 -->
          <div v-if="detailRecord[13] || detailRecord[14]" class="detail-section">
            <h4>🌐 HTTP 请求详情</h4>
            <div v-if="detailRecord[13]" class="detail-field">
              <div class="detail-field-row">
                <span class="detail-field-label">请求头:</span>
                <span class="detail-char-count">{{ (detailRecord[13] || '').length }} 字符</span>
                <CopyBtn :value="detailRecord[13]" />
              </div>
              <pre class="detail-pre" style="max-height: 120px">{{ detailRecord[13] }}</pre>
            </div>
            <div v-if="detailRecord[14]" class="detail-field">
              <div class="detail-field-row">
                <span class="detail-field-label">请求体:</span>
                <span class="detail-char-count">{{ (detailRecord[14] || '').length }} 字符</span>
                <CopyBtn :value="detailRecord[14]" />
              </div>
              <pre class="detail-pre" style="max-height: 120px">{{ detailRecord[14] }}</pre>
            </div>
          </div>
          <div class="detail-section">
            <div class="detail-section-header">
              <h4>📥 输入</h4>
              <span class="detail-char-count">{{ (detailRecord[2] || '').length }} 字符</span>
              <CopyBtn :value="detailRecord[2]" />
            </div>
            <pre class="detail-pre">{{ detailRecord[2] }}</pre>
          </div>
          <div class="detail-section">
            <div class="detail-section-header">
              <h4>📤 输出</h4>
              <span class="detail-char-count">{{ (detailRecord[3] || '').length }} 字符</span>
              <CopyBtn :value="detailRecord[3]" />
            </div>
            <pre class="detail-pre">{{ detailRecord[3] }}</pre>
          </div>
        </div>
        <template #foot>
          <div style="display: flex; gap: 8px;">
            <button class="btn" @click="printRecord">🖨️ 打印</button>
            <button class="btn" @click="previewRecord">👁️ 预览</button>
            <button class="btn" @click="exportRecord">📥 导出</button>
            <div style="flex: 1;"></div>
            <button class="btn" @click="showDetailModal = false">关闭</button>
          </div>
        </template>
      </Modal>
    </div>

    <!-- 加解密记录 -->
    <div v-if="activeTab === 'records'">
      <CaseCard no="RC" title="加解密记录" :sub="`共 ${history.total} 条`">
        <template #actions>
          <select v-model="historyFilter.type" class="select" style="width: auto; font-size: 12px" @change="loadHistory(1)">
            <option value="all">全部类型</option>
            <option value="encrypt">加密</option>
            <option value="decrypt">解密</option>
            <option value="build-request">构造请求</option>
          </select>
          <input v-model="historyFilter.keyword" class="input" style="width: 140px; font-size: 12px" placeholder="搜索..." @keyup.enter="loadHistory(1)" />
          <button class="btn ghost sm" @click="loadHistory(1)">搜索</button>
          <button v-if="selectedIds.size" class="btn ghost sm" style="color: var(--seal)" @click="batchDelete">🗑️ 删除 ({{ selectedIds.size }})</button>
          <button class="btn ghost sm" style="color: var(--seal)" @click="clearHistory">清空</button>
        </template>

        <div class="tbl-wrap" tabindex="0" style="margin: -18px">
          <table class="tbl resizable-table">
            <thead>
              <tr>
                <th :style="{ width: columnWidths.checkbox + 'px' }" class="resizable-th">
                  <input type="checkbox" @change="toggleSelectAll" :checked="selectedIds.size === history.records.length && history.records.length > 0" />
                </th>
                <th :style="{ width: columnWidths.id + 'px' }" class="resizable-th">
                  ID
                  <div class="resize-handle" @mousedown="startResize('id', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.type + 'px' }" class="resizable-th">
                  类型
                  <div class="resize-handle" @mousedown="startResize('type', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.mode + 'px' }" class="resizable-th">
                  加密模式
                  <div class="resize-handle" @mousedown="startResize('mode', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.apiName + 'px' }" class="resizable-th">
                  接口名称
                  <div class="resize-handle" @mousedown="startResize('apiName', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.apiDesc + 'px' }" class="resizable-th">
                  接口描述
                  <div class="resize-handle" @mousedown="startResize('apiDesc', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.apiPath + 'px' }" class="resizable-th">
                  接口地址
                  <div class="resize-handle" @mousedown="startResize('apiPath', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.input + 'px' }" class="resizable-th">
                  输入内容
                  <div class="resize-handle" @mousedown="startResize('input', $event)"></div>
                </th>
                <th :style="{ width: columnWidths.time + 'px' }" class="resizable-th">
                  时间
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="record in history.records" :key="record[0]" @click="showDetail(record[0])" style="cursor: pointer">
                <td @click.stop><input type="checkbox" :checked="selectedIds.has(record[0])" @change="toggleSelect(record[0])" /></td>
                <td class="id">#{{ record[0] }}</td>
                <td><Stamp :tone="record[1] === 'encrypt' ? 'ok' : record[1] === 'decrypt' ? 'kraft' : 'sage'">{{ typeLabels[record[1]] || record[1] }}</Stamp></td>
                <td class="mono dim">{{ getAlgoMode(record) }}</td>
                <td class="dim" style="max-width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap" :title="record[15]">{{ record[15] || '-' }}</td>
                <td class="dim" style="max-width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap" :title="record[17]">{{ record[17] || '-' }}</td>
                <td class="mono dim" style="max-width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap">{{ record[16] || '-' }}</td>
                <td class="mono dim" style="max-width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap" :title="record[2]">{{ truncate(record[2], 20) }}</td>
                <td class="mono dim" style="font-size: 11px">{{ formatTime(record[10]) }}</td>
              </tr>
              <tr v-if="!history.records.length">
                <td colspan="9"><div class="tbl-empty">暂无记录</div></td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="history.totalPages > 1" class="row" style="justify-content: center; margin-top: 12px; gap: 8px">
          <button class="btn sm" :disabled="history.page <= 1" @click="loadHistory(history.page - 1)">上一页</button>
          <span class="mono dim" style="font-size: 12px; line-height: 28px">{{ history.page }} / {{ history.totalPages }}</span>
          <button class="btn sm" :disabled="history.page >= history.totalPages" @click="loadHistory(history.page + 1)">下一页</button>
        </div>
      </CaseCard>

      <!-- 详情模态框（记录页共用） -->
      <Modal :open="showDetailModal" no="DTL" :title="detailModalTitle" :projectName="project ? project.name : ''" @close="showDetailModal = false">
        <div v-if="detailRecord" class="detail-content">
          <div class="detail-meta">
            <div class="detail-meta-item">
              <span class="detail-meta-label">ID</span>
              <span class="detail-meta-value">#{{ detailRecord[0] }}</span>
            </div>
            <div class="detail-meta-item">
              <span class="detail-meta-label">操作类型</span>
              <span class="detail-meta-value">{{ typeLabels[detailRecord[1]] || detailRecord[1] }}</span>
            </div>
            <div class="detail-meta-item">
              <span class="detail-meta-label">模式</span>
              <span class="detail-meta-value mono">{{ getAlgoMode(detailRecord) }}</span>
            </div>
            <div class="detail-meta-item">
              <span class="detail-meta-label">加密/解密操作时间</span>
              <span class="detail-meta-value">{{ formatTime(detailRecord[10]) }}</span>
            </div>
          </div>
          <!-- 接口信息 - 紧跟元数据 -->
          <div v-if="detailRecord[15] || detailRecord[16] || detailRecord[17] || detailRecord[12] || detailRecord[11]" class="detail-section">
            <div class="detail-section-header">
              <h4>📡 接口信息</h4>
              <CopyBtn :value="detailApiInfoText" />
            </div>
            <div class="api-info-grid">
              <div v-if="detailRecord[15]" class="api-info-item">
                <span class="api-info-label">接口名称:</span>
                <span class="api-info-value">{{ detailRecord[15] }}</span>
              </div>
              <div v-if="detailRecord[16]" class="api-info-item">
                <span class="api-info-label">接口地址:</span>
                <span class="api-info-value mono">{{ detailRecord[16] }}</span>
              </div>
              <div v-if="detailRecord[12]" class="api-info-item">
                <span class="api-info-label">接口请求方式:</span>
                <span class="api-info-value mono">{{ detailRecord[12] }}</span>
              </div>
              <div v-if="detailRecord[11]" class="api-info-item">
                <span class="api-info-label">URL地址:</span>
                <span class="api-info-value mono">{{ detailRecord[11] }}</span>
              </div>
              <div v-if="detailRecord[17]" class="api-info-item">
                <span class="api-info-label">接口描述:</span>
                <span class="api-info-value">{{ detailRecord[17] }}</span>
              </div>
            </div>
          </div>
          <!-- 密钥/编码信息 -->
          <div v-if="detailRecord[5] || detailRecord[6] || detailRecord[7]" class="detail-section">
            <div class="detail-section-header">
              <h4>🔑 密钥/编码信息</h4>
              <CopyBtn :value="detailKeyInfoText" />
            </div>
            <div class="api-info-grid">
              <div v-if="detailRecord[5]" class="api-info-item">
                <span class="api-info-label">SM4 密钥:</span>
                <span class="api-info-value mono">{{ detailRecord[5] }}</span>
              </div>
              <div v-if="detailRecord[6]" class="api-info-item">
                <span class="api-info-label">SM2 公钥:</span>
                <span class="api-info-value mono" style="word-break: break-all;">{{ detailRecord[6] }}</span>
              </div>
              <div v-if="detailRecord[7]" class="api-info-item">
                <span class="api-info-label">标签:</span>
                <span class="api-info-value">{{ detailRecord[7] }}</span>
              </div>
            </div>
          </div>
          <!-- HTTP 请求报文 (raw) -->
          <div v-if="detailRecord[8]" class="detail-section">
            <div class="detail-section-header">
              <h4>📦 请求报文</h4>
              <span class="detail-char-count">{{ (detailRecord[8] || '').length }} 字符</span>
              <CopyBtn :value="detailRecord[8]" />
            </div>
            <pre class="detail-pre" style="word-break: break-all">{{ detailRecord[8] }}</pre>
          </div>
          <!-- HTTP 响应报文 (raw) -->
          <div v-if="detailRecord[9]" class="detail-section">
            <div class="detail-section-header">
              <h4>📦 响应报文</h4>
              <span class="detail-char-count">{{ (detailRecord[9] || '').length }} 字符</span>
              <CopyBtn :value="detailRecord[9]" />
            </div>
            <pre class="detail-pre" style="word-break: break-all">{{ detailRecord[9] }}</pre>
          </div>
          <!-- HTTP 请求详情 -->
          <div v-if="detailRecord[13] || detailRecord[14]" class="detail-section">
            <h4>🌐 HTTP 请求详情</h4>
            <div v-if="detailRecord[13]" class="detail-field">
              <div class="detail-field-row">
                <span class="detail-field-label">请求头:</span>
                <span class="detail-char-count">{{ (detailRecord[13] || '').length }} 字符</span>
                <CopyBtn :value="detailRecord[13]" />
              </div>
              <pre class="detail-pre" style="max-height: 120px">{{ detailRecord[13] }}</pre>
            </div>
            <div v-if="detailRecord[14]" class="detail-field">
              <div class="detail-field-row">
                <span class="detail-field-label">请求体:</span>
                <span class="detail-char-count">{{ (detailRecord[14] || '').length }} 字符</span>
                <CopyBtn :value="detailRecord[14]" />
              </div>
              <pre class="detail-pre" style="max-height: 120px">{{ detailRecord[14] }}</pre>
            </div>
          </div>
          <div class="detail-section">
            <div class="detail-section-header">
              <h4>📥 输入</h4>
              <span class="detail-char-count">{{ (detailRecord[2] || '').length }} 字符</span>
              <CopyBtn :value="detailRecord[2]" />
            </div>
            <pre class="detail-pre">{{ detailRecord[2] }}</pre>
          </div>
          <div class="detail-section">
            <div class="detail-section-header">
              <h4>📤 输出</h4>
              <span class="detail-char-count">{{ (detailRecord[3] || '').length }} 字符</span>
              <CopyBtn :value="detailRecord[3]" />
            </div>
            <pre class="detail-pre">{{ detailRecord[3] }}</pre>
          </div>
        </div>
        <template #foot>
          <div style="display: flex; gap: 8px;">
            <button class="btn" @click="printRecord">🖨️ 打印</button>
            <button class="btn" @click="previewRecord">👁️ 预览</button>
            <button class="btn" @click="exportRecord">📥 导出</button>
            <div style="flex: 1;"></div>
            <button class="btn" @click="showDetailModal = false">关闭</button>
          </div>
        </template>
      </Modal>
    </div>

    <!-- 项目密钥配置 -->
    <div v-if="activeTab === 'config'">
      <ProjectConfigs :projectId="projectId" />
    </div>

    <!-- 编辑项目弹窗 -->
    <Modal :open="showEditModal" no="EDT" title="编辑项目" @close="showEditModal = false">
      <div class="form-grid">
        <div class="field full">
          <label>项目名称</label>
          <input v-model="editDraft.name" class="input" placeholder="请输入项目名称" />
        </div>
        <div class="field">
          <label>负责人</label>
          <input v-model="editDraft.owner" class="input" placeholder="请输入负责人" />
        </div>
        <div class="field">
          <label>状态</label>
          <select v-model="editDraft.status" class="select">
            <option>运行中</option>
            <option>已暂停</option>
            <option>已完成</option>
            <option>已废弃</option>
          </select>
        </div>
        <div class="field">
          <label>环境</label>
          <input v-model="editDraft.environment" class="input" placeholder="如：生产环境" />
        </div>
        <div class="field">
          <label>负责人联系方式</label>
          <input v-model="editDraft.owner_contact" class="input" placeholder="邮箱/电话" />
        </div>
        <div class="field full">
          <label>项目描述</label>
          <textarea v-model="editDraft.description" class="textarea" rows="3" placeholder="项目描述..." />
        </div>
        <div class="field">
          <label>测试类型</label>
          <input v-model="editDraft.test_type" class="input" placeholder="如：功能测试" />
        </div>
        <div class="field">
          <label>测试日期</label>
          <input v-model="editDraft.testDate" type="date" class="input" />
        </div>
        <div class="field full">
          <label>备注</label>
          <textarea v-model="editDraft.remark" class="textarea" rows="2" placeholder="备注信息..." />
        </div>
      </div>
      <template #foot>
        <button class="btn" @click="showEditModal = false">取消</button>
        <button class="btn primary" @click="saveEditProject">保存</button>
      </template>
    </Modal>

    <!-- 配置模态框 -->
    <Modal :open="showConfigModal" no="CFG" title="项目加密配置" @close="showConfigModal = false">
      <div class="form-grid">
        <!-- 配置方案选择：只有多个方案时才显示选择器 -->
        <div v-if="configs.length > 1" class="field full">
          <label>配置方案</label>
          <select v-model="selectedConfigId" class="select" @change="onConfigSchemeChange">
            <option v-for="cfg in configs" :key="cfg.id" :value="cfg.id">
              {{ cfg.name }} ({{ purposeLabel(cfg.purpose) }})
            </option>
          </select>
        </div>
        <!-- 显示当前方案名称（单个方案时） -->
        <div v-else-if="configs.length === 1" class="field full">
          <label>配置方案</label>
          <div class="config-name-display">{{ configs[0].name }} ({{ purposeLabel(configs[0].purpose) }})</div>
        </div>

        <!-- 展示已配置的密钥信息（只读，只显示已设置的） -->
        <template v-if="selectedConfigId || configs.length === 1">
          <div v-if="configDraft.sm4_key" class="field full">
            <label>SM4 加密模式</label>
            <div class="config-value-display">{{ configDraft.sm4_mode || 'ECB' }}</div>
          </div>
          <div v-if="configDraft.sm4_key" class="field full">
            <label>SM4 密钥</label>
            <div class="config-value-display mono">{{ configDraft.sm4_key }}</div>
          </div>
          <div v-if="configDraft.sm4_key && configDraft.sm4_mode === 'CBC' && configDraft.sm4_iv" class="field full">
            <label>SM4 IV</label>
            <div class="config-value-display mono">{{ configDraft.sm4_iv }}</div>
          </div>
          <div v-if="configDraft.sm2_public_key" class="field full">
            <label>SM2 公钥</label>
            <div class="config-value-display mono" style="word-break: break-all;">{{ configDraft.sm2_public_key }}</div>
          </div>
          <div v-if="configDraft.sm2_private_key" class="field full">
            <label>SM2 私钥</label>
            <div class="config-value-display mono" style="word-break: break-all;">{{ configDraft.sm2_private_key }}</div>
          </div>
          <!-- 如果什么都没设置 -->
          <div v-if="!configDraft.sm4_key && !configDraft.sm2_public_key && !configDraft.sm2_private_key" class="field full">
            <div class="config-empty-hint">该方案暂未配置任何密钥</div>
          </div>
        </template>

        <!-- 没有配置方案时的提示 -->
        <div v-else class="field full">
          <div class="config-empty-hint">
            暂无配置方案，请先在「项目密钥配置」标签页中创建。
          </div>
        </div>
      </div>
      <template #foot>
        <button class="btn" @click="showConfigModal = false">关闭</button>
      </template>
    </Modal>
  </div>
  <div v-else class="loading">加载中...</div>
</template>

<style scoped>
/* 可点击的统计卡片 */
.stat.clickable {
  cursor: pointer;
  transition: all 0.15s ease;
}

.stat.clickable:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
  border-color: var(--kraft);
}

.stat.clickable:active {
  transform: translateY(0);
}

/* 可调整列宽表格样式 */
.resizable-table {
  table-layout: fixed;
}

.resizable-th {
  position: relative;
  user-select: none;
}

.resize-handle {
  position: absolute;
  right: 0;
  top: 0;
  bottom: 0;
  width: 6px;
  cursor: col-resize;
  z-index: 1;
}

.resize-handle:hover {
  background: var(--kraft);
  opacity: 0.5;
}

.resize-handle:active {
  background: var(--kraft);
  opacity: 0.8;
}

.config-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 0;
  border: 1px solid var(--line);
  background: var(--ink-1);
  margin-bottom: 16px;
  padding: 10px 14px;
}
.config-bar-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 14px;
  border-right: 1px solid var(--line);
}
.config-bar-item:last-child { border-right: 0; }
.config-bar-label { font-size: 11px; color: var(--paper-faint); white-space: nowrap; }
.config-bar-value { font-size: 12px; color: var(--kraft); }
.config-select-section {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
  font-size: 12px;
  color: var(--paper-dim);
}
.config-select-section label { font-size: 12px; color: var(--paper-dim); }
.crypto-empty {
  padding: 30px 20px;
  text-align: center;
  color: var(--paper-dim);
  background: var(--ink-1);
  border: 1px dashed var(--line-2);
  font-size: 13px;
  line-height: 1.6;
}

.info-box {
  background: var(--ink-2);
  border: 1px solid var(--line);
  padding: 12px 14px;
  font-size: 12px;
  color: var(--paper-dim);
  line-height: 1.6;
}
.out {
  border: 1px solid var(--line);
  padding: 11px 12px;
  background: var(--ink-1);
}
.loading {
  padding: 40px;
  text-align: center;
  color: var(--paper-faint);
}
.detail-content { display: grid; gap: 14px; }
.detail-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  padding: 10px 12px;
  background: var(--ink-1);
  border: 1px solid var(--line);
}
.detail-meta-item { display: flex; flex-direction: column; gap: 2px; }
.detail-meta-label { font-size: 10px; color: var(--paper-faint); text-transform: uppercase; letter-spacing: 0.06em; }
.detail-meta-value { font-size: 13px; color: var(--paper); }
.config-name-display {
  padding: 8px 12px;
  background: var(--ink-2);
  border: 1px solid var(--line);
  border-radius: 6px;
  font-size: 13px;
  color: var(--paper);
}
.config-value-display {
  padding: 8px 12px;
  background: var(--ink-2);
  border: 1px solid var(--line);
  border-radius: 6px;
  font-size: 13px;
  color: var(--paper-dim);
}
.config-value-display.mono {
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 12px;
  word-break: break-all;
}
.config-empty-hint {
  padding: 16px;
  background: var(--ink-2);
  border: 1px dashed var(--line);
  border-radius: 6px;
  font-size: 12px;
  color: var(--paper-faint);
  text-align: center;
}
.detail-section { margin-top: 10px; }
.detail-section:first-child { margin-top: 0; }
.detail-section h4 { font-size: 12px; color: var(--paper); margin-bottom: 6px; font-weight: 700; }
.detail-section-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 6px;
}
.detail-section-header h4 { margin-bottom: 0; }
.export-dropdown {
  position: relative;
  display: inline-block;
}
.export-menu {
  position: absolute;
  top: 100%;
  right: 0;
  margin-top: 4px;
  background: var(--ink-1);
  border: 1px solid var(--line);
  min-width: 160px;
  z-index: 100;
  box-shadow: 0 4px 12px rgba(0,0,0,0.15);
}
.export-menu button {
  display: block;
  width: 100%;
  padding: 10px 14px;
  text-align: left;
  background: none;
  border: none;
  color: var(--paper);
  font-size: 12px;
  cursor: pointer;
  transition: background 0.15s;
}
.export-menu button:hover {
  background: var(--ink-2);
}
.export-menu button:not(:last-child) {
  border-bottom: 1px solid var(--line);
}
.detail-char-count {
  font-size: 10px;
  color: var(--paper-faint);
  font-family: var(--mono);
  white-space: nowrap;
}
.detail-field-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}
.detail-pre {
  background: var(--ink-1);
  border: 1px solid var(--line);
  padding: 10px;
  font-family: var(--mono);
  font-size: 12px;
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 200px;
  overflow-y: auto;
}
.detail-field {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 8px;
}
.detail-field-label {
  font-size: 11px;
  color: var(--paper);
  font-weight: 700;
  letter-spacing: 0.06em;
}
.api-info-grid {
  display: grid;
  gap: 6px;
  padding: 8px 10px;
  background: var(--ink-1);
  border: 1px solid var(--line);
  border-radius: 2px;
}
.api-info-item {
  display: flex;
  align-items: baseline;
  gap: 8px;
  font-size: 12px;
}
.api-info-label {
  font-weight: 700;
  color: var(--paper-dim);
  white-space: nowrap;
  min-width: 80px;
}
.api-info-value {
  color: var(--paper);
  word-break: break-all;
}
.detail-field-value {
  font-size: 12px;
  color: var(--paper-dim);
}
.section-divider {
  font-size: 11px;
  color: var(--paper-faint);
  text-transform: uppercase;
  letter-spacing: 0.06em;
  margin: 16px 0 8px 0;
  padding-bottom: 4px;
  border-bottom: 1px solid var(--line);
}
.config-display {
  background: var(--ink-2);
  border: 1px solid var(--line);
  padding: 10px 12px;
  font-size: 12px;
  color: var(--kraft);
  word-break: break-all;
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

/* 配置方案样式 */
.config-schemes {
  display: grid;
  gap: 12px;
  margin: -18px;
  padding: 0;
}
.config-scheme-card {
  border: 1px solid var(--line);
  background: var(--ink-1);
  overflow: hidden;
}
.config-scheme-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid var(--line);
  background: var(--ink-2);
}
.config-scheme-title {
  display: flex;
  align-items: center;
  gap: 8px;
}
.config-scheme-name {
  font-weight: 600;
  font-size: 14px;
  color: var(--paper);
}
.config-scheme-badge {
  font-size: 10px;
  padding: 2px 8px;
  background: var(--sage-soft, rgba(100, 180, 100, 0.15));
  color: var(--sage, #6ab04c);
  border-radius: 10px;
}
.config-scheme-actions {
  display: flex;
  gap: 4px;
}
.config-scheme-algos {
  display: flex;
  gap: 8px;
  padding: 10px 16px;
  border-bottom: 1px solid var(--line);
}
.config-scheme-detail {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 16px;
  border-bottom: 1px solid var(--line);
  font-size: 12px;
}
.config-scheme-detail:last-child {
  border-bottom: none;
}
.config-scheme-label {
  font-weight: 600;
  font-size: 11px;
  color: var(--kraft);
  min-width: 40px;
}

/* 算法选择框 */
.algo-checkboxes {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.algo-checkboxes label {
  padding: 8px 14px;
  border: 1px solid var(--line);
  cursor: pointer;
  font-size: 12px;
  transition: all 0.15s;
  user-select: none;
}
.algo-checkboxes label:hover {
  border-color: var(--kraft);
}
.algo-checkboxes label.checked {
  background: var(--kraft);
  color: var(--on-kraft, white);
  border-color: var(--kraft);
}

/* 配置方案列表 */
.config-list {
  display: grid;
  gap: 8px;
  margin: -18px;
  padding: 0;
}
.config-item {
  border-bottom: 1px solid var(--line);
  padding: 12px 16px;
}
.config-item:last-child {
  border-bottom: none;
}
.config-item-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}
.config-name {
  font-weight: 600;
  font-size: 13px;
  color: var(--paper);
}
.config-algos {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

/* 密钥梳理列表 */
.key-list {
  display: grid;
  gap: 0;
  margin: -18px;
}
.key-item {
  display: grid;
  grid-template-columns: 100px 1fr auto;
  align-items: center;
  gap: 10px;
  padding: 10px 16px;
  border-bottom: 1px solid var(--line);
  font-size: 12px;
}
.key-item:last-child {
  border-bottom: none;
}
.key-label {
  font-size: 11px;
  color: var(--paper-dim);
}
.key-value {
  font-size: 11px;
  color: var(--paper);
  overflow: hidden;
  text-overflow: ellipsis;
}
.key-mode {
  font-size: 10px;
  color: var(--paper-faint);
}
</style>
