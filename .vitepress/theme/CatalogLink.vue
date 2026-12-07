<script setup>
import { catalog, productRel } from "./site-data.js";
defineProps({
  filters: { type: Object, default: () => ({}) },
  campaign: { type: String, default: "article" },
});
</script>
<template>
  <a :href="catalog(filters, campaign)" target="_blank" :rel="productRel"
    ><slot
  /></a>
</template>
