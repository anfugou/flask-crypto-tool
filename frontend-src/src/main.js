import { createApp } from "vue";
import App from "./App.vue";
import router from "./router.js";
import { applyTheme } from "./store.js";
import "./styles/tokens.css";
import "./styles/base.css";

applyTheme();

createApp(App).use(router).mount("#app");
