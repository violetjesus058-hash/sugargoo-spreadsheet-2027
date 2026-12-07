import Layout from "./Layout.vue";
import CatalogLink from "./CatalogLink.vue";
import "./shell.css";
import "./home.css";
export default {
  Layout,
  enhanceApp({ app }) {
    app.component("CatalogLink", CatalogLink);
  },
};
