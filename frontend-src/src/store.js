import { reactive } from "vue";
import { currentUser } from "./lib/mock.js";

const savedTheme = typeof localStorage !== "undefined" ? localStorage.getItem("cd.theme") : null;

export const store = reactive({
  theme: savedTheme || "dark",
  env: "prod",
  authed: localStorage.getItem("cd.authed") === "1",
  user: currentUser,
  toasts: [],
  search: "",
  navOpen: false,
});

let toastId = 0;

export function applyTheme() {
  document.documentElement.dataset.theme = store.theme;
  localStorage.setItem("cd.theme", store.theme);
}

export function toggleTheme() {
  store.theme = store.theme === "dark" ? "light" : "dark";
  applyTheme();
}

export function toast(message, tone = "ok", ttl = 3200) {
  const id = ++toastId;
  store.toasts.push({ id, message, tone });
  setTimeout(() => {
    const i = store.toasts.findIndex((t) => t.id === id);
    if (i > -1) store.toasts.splice(i, 1);
  }, ttl);
}

export function login() {
  store.authed = true;
  localStorage.setItem("cd.authed", "1");
}

export function logout() {
  store.authed = false;
  localStorage.removeItem("cd.authed");
}
