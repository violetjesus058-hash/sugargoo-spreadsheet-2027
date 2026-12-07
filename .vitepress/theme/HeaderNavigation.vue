<script setup>
import { onMounted, onBeforeUnmount, ref, watch } from "vue";
import { footerCategories, catalog, productRel } from "./site-data.js";
const props = defineProps({ currentPath: { type: String, default: "/" } });
const group = ref(null);
function closeMenu(focus = false) {
  if (!group.value) return;
  group.value.open = false;
  if (focus) group.value.querySelector("summary")?.focus();
}
function outside(event) {
  if (group.value && !group.value.contains(event.target)) closeMenu();
}
watch(
  () => props.currentPath,
  () => closeMenu(),
);
onMounted(() => document.addEventListener("pointerdown", outside));
onBeforeUnmount(() => document.removeEventListener("pointerdown", outside));
</script>
<template>
  <nav class="journal-nav" aria-label="Main navigation">
    <a href="/#journal">The journal</a>
    <details
      ref="group"
      class="nav-categories"
      @keydown.esc.stop.prevent="closeMenu(true)"
    >
      <summary>Categories <span aria-hidden="true">⌄</span></summary>
      <div class="category-menu">
        <a
          v-for="item in footerCategories"
          :key="item.value"
          :href="catalog({ category: item.value }, 'nav_category')"
          target="_blank"
          :rel="productRel"
          @click="closeMenu()"
          >{{ item.label }} <span aria-hidden="true">↗</span></a
        >
      </div>
    </details>
    <a href="/before-you-browse">Before you browse</a>
  </nav>
</template>
