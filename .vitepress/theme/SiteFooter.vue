<script setup>
import {
  siteName,
  footerCategories,
  footerBrands,
  notes,
  discord,
  communityRel,
} from "./site-data.js";
import CatalogLink from "./CatalogLink.vue";
</script>
<template>
  <footer class="directory-footer">
    <div class="wrap">
      <div class="footer-top">
        <div class="footer-intro">
          <a href="/" class="footer-name">FIELDNOTES<span>.</span></a>
          <p class="footer-subtitle">{{ siteName }}</p>
          <p>
            Design observations. Useful questions. A clearer route from
            inspiration to the details that matter.
          </p>
          <CatalogLink class="button footer-cta" campaign="footer_cta"
            >Explore Sugargoo finds</CatalogLink
          >
        </div>
        <nav class="footer-group" aria-labelledby="footer-categories">
          <h2 id="footer-categories">Explore categories</h2>
          <CatalogLink
            v-for="item in footerCategories"
            :key="item.value"
            :filters="{ category: item.value }"
            campaign="footer_category"
            >{{ item.label }}</CatalogLink
          >
        </nav>
        <nav class="footer-group" aria-labelledby="footer-journal">
          <h2 id="footer-journal">Read the journal</h2>
          <a v-for="note in notes" :key="note.id" :href="note.href">{{
            note.id === "silhouette"
              ? "Silhouette notes"
              : note.id === "material"
                ? "Material stories"
                : "Colour observations"
          }}</a
          ><a href="/#perspectives">Trend counterpoints</a
          ><a href="/editorial-method">Editorial method</a>
        </nav>
        <nav class="footer-group" aria-labelledby="footer-help">
          <h2 id="footer-help">Help & context</h2>
          <a href="/before-you-browse">Before you browse</a
          ><a href="/#faq">Common questions</a
          ><a href="/about">About this journal</a
          ><a :href="discord" target="_blank" :rel="communityRel"
            >Find products & discuss after-sales ↗</a
          >
        </nav>
      </div>
      <section
        id="footer-brands"
        class="footer-brands"
        aria-labelledby="footer-brands-title"
      >
        <div class="footer-brand-heading">
          <h2 id="footer-brands-title">Browse by brand</h2>
          <p>Catalog labels, not endorsements.</p>
        </div>
        <nav class="footer-brand-links" aria-label="Catalog brand index">
          <CatalogLink
            v-for="brand in footerBrands"
            :key="brand.value"
            :filters="{ brand: brand.value }"
            campaign="footer_brand"
            >{{ brand.label }}</CatalogLink
          >
        </nav>
      </section>
      <div class="footer-disclosures">
        <p>
          <strong>Independent, not a store.</strong> We are not Sugargoo or an
          affiliated brand. We do not sell, take payments or approve refunds.
          Editorial images are conceptual, not products or order QC.
        </p>
        <p>
          <strong>Links & community.</strong> Catalog links carry attribution
          and may benefit this site. Listings and terms can change; verify them
          yourself. Discord is for discussion, not official agent support.
        </p>
      </div>
      <div class="footer-bottom">
        <p>© 2026 {{ siteName }}.</p>
        <nav aria-label="Legal and community">
          <a href="/about">About</a><a href="/privacy-policy">Privacy</a
          ><a :href="discord" target="_blank" :rel="communityRel">Discord ↗</a>
        </nav>
      </div>
    </div>
  </footer>
</template>
