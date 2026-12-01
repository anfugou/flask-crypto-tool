import { createRouter, createWebHashHistory } from "vue-router";
import { store } from "./store.js";
import LoginView from "./views/LoginView.vue";
import DashboardView from "./views/DashboardView.vue";
import StatsView from "./views/StatsView.vue";
import HttpRecordsView from "./views/HttpRecordsView.vue";
import CryptoConfigView from "./views/CryptoConfigView.vue";
import CryptoRecordsView from "./views/CryptoRecordsView.vue";
import ProjectsView from "./views/ProjectsView.vue";
import ProjectDetail from "./views/ProjectDetail.vue";
import DataView from "./views/DataView.vue";
import BackupView from "./views/BackupView.vue";
import ReportsView from "./views/Reports.vue";
import ReportTemplates from "./views/ReportTemplates.vue";
import ToolboxView from "./views/ToolboxView.vue";
import ToolDetailView from "./views/ToolDetailView.vue";
import QuickCrypto from "./views/QuickCrypto.vue";
import DbConfigView from "./views/DbConfigView.vue";
import LogsView from "./views/LogsView.vue";
import AccountsView from "./views/AccountsView.vue";
import ProfileView from "./views/ProfileView.vue";
import CryptoWorkbench from "./views/CryptoWorkbench.vue";
import DigitalEnvelopeView from "./views/DigitalEnvelopeView.vue";

const routes = [
  { path: "/login", name: "login", component: LoginView, meta: { bare: true, title: "登录" } },
  { path: "/", name: "dashboard", component: DashboardView, meta: { title: "首页记录", root: "观测台" } },
  { path: "/stats", name: "stats", component: StatsView, meta: { title: "数据统计", root: "观测台" } },
  { path: "/http", name: "http", component: HttpRecordsView, meta: { title: "HTTP 请求记录", root: "观测台" } },
  { path: "/crypto-workbench", name: "crypto-workbench", component: CryptoWorkbench, meta: { title: "国密加解密", root: "工作间" } },
  { path: "/digital-envelope", name: "digital-envelope", component: DigitalEnvelopeView, meta: { title: "数字信封", root: "工作间" } },
  { path: "/crypto-rules", name: "crypto-rules", component: CryptoConfigView, meta: { title: "加解密配置", root: "工作间" } },
  { path: "/records", name: "records", component: CryptoRecordsView, meta: { title: "加解密记录", root: "工作间" } },
  { path: "/projects", name: "projects", component: ProjectsView, meta: { title: "项目管理", root: "工作间" } },
  { path: "/projects/:id", name: "project-detail", component: ProjectDetail, meta: { title: "项目详情", root: "工作间" } },
  { path: "/data", name: "data", component: DataView, meta: { title: "数据管理", root: "工作间" } },
  { path: "/backup", name: "backup", component: BackupView, meta: { title: "数据备份", root: "工作间" } },
  { path: "/reports", name: "reports", component: ReportsView, meta: { title: "报告导出", root: "工作间" } },
  { path: "/report-templates", name: "report-templates", component: ReportTemplates, meta: { title: "报告模板", root: "工作间" } },
  { path: "/toolbox", name: "toolbox", component: ToolboxView, meta: { title: "工具箱", root: "工作间" } },
  { path: "/toolbox/:toolId", name: "tool-detail", component: ToolDetailView, meta: { title: "工具详情", root: "工作间" } },
  { path: "/quick-crypto", name: "quick-crypto", component: QuickCrypto, meta: { title: "加解密快速排查", root: "工作间" } },
  { path: "/database", name: "database", component: DbConfigView, meta: { title: "数据库配置", root: "控制室" } },
  { path: "/logs", name: "logs", component: LogsView, meta: { title: "日志记录", root: "控制室" } },
  { path: "/accounts", name: "accounts", component: AccountsView, meta: { title: "系统账户", root: "控制室" } },
  { path: "/profile", name: "profile", component: ProfileView, meta: { title: "个人信息", root: "控制室" } },
  { path: "/:pathMatch(.*)*", redirect: "/" },
];

const router = createRouter({
  history: createWebHashHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
});

router.beforeEach((to) => {
  if (!to.meta.bare && !store.authed) return { name: "login" };
  if (to.name === "login" && store.authed) return { name: "dashboard" };
  return true;
});

router.afterEach((to) => {
  document.title = `${to.meta.title ?? "密钥台"} · CIPHERDESK`;
});

export default router;
