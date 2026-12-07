<script setup>
import { computed } from "vue";
import { useData, useRoute, Content } from "vitepress";
import HomePage from "./HomePage.vue";
import HeaderNavigation from "./HeaderNavigation.vue";
import SiteFooter from "./SiteFooter.vue";
import CatalogLink from "./CatalogLink.vue";
import { artworks, notes, siteName } from "./site-data.js";
const { page, frontmatter } = useData();
const route = useRoute();
const isHome = computed(() => route.path === "/");
const missing = computed(() => page.value.isNotFound);
const artwork = computed(() => artworks[frontmatter.value.art]);
const artAlt = computed(
  () =>
    notes.find((n) => n.id === frontmatter.value.art)?.alt ||
    "Original conceptual design editorial, not a product or QC photograph",
);
</script>
<template>
  <a class="skip-link" href="#main-content">Skip to content</a>
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="site-wordmark" href="/" :aria-label="siteName + ' home'"
        ><img
          src="/images/journal-mark.png"
          width="38"
          height="38"
          alt="Sugargoo Spreadsheet 2027 independent journal mark"
        /><span
          ><strong>FIELDNOTES<span class="wordmark-dot">.</span></strong
          ><small>SUGARGOO SPREADSHEET / 2027</small></span
        ></a
      >
      <HeaderNavigation :current-path="route.path" />
      <CatalogLink class="button header-catalog" campaign="nav"
        >Explore finds</CatalogLink
      >
    </div>
  </header>
  <main v-if="missing" id="main-content" class="wrap not-found">
    <p class="eyebrow">404 / OFF THE PAGE</p>
    <h1>Nothing at this address.</h1>
    <p>
      There is no journal page here. Start with a design note or browse the
      catalog from the homepage.
    </p>
    <a class="button" href="/"
      >Back to the journal <span aria-hidden="true">→</span></a
    >
  </main>
  <HomePage v-else-if="isHome" />
  <main v-else id="main-content" class="article-main wrap">
    <nav class="breadcrumbs" aria-label="Breadcrumb">
      <a href="/">Journal home</a><span aria-hidden="true">/</span
      ><span aria-current="page">{{
        frontmatter.breadcrumb || page.title
      }}</span>
    </nav>
    <div class="article-grid">
      <article class="article-body">
        <p v-if="frontmatter.eyebrow" class="eyebrow">
          {{ frontmatter.eyebrow }}
        </p>
        <Content />
        <p class="article-back">
          <a href="/#journal">← More from the journal</a>
        </p>
      </article>
      <aside class="article-aside">
        <figure v-if="artwork">
          <img :src="artwork" :alt="artAlt" width="800" height="600" />
          <figcaption>
            Original conceptual artwork. Not an actual listing or warehouse QC.
          </figcaption>
        </figure>
        <div class="article-aside-note">
          <p class="eyebrow">FROM IDEA TO DETAILS</p>
          <h2>A direction, not a guarantee.</h2>
          <p>
            Compare the exact listing, measurements and current seller terms.
            Editorial interest is not proof of quality or authenticity.
          </p>
          <CatalogLink class="button" campaign="article_sidebar"
            >Browse Sugargoo finds</CatalogLink
          ><a class="text-link" href="/before-you-browse"
            >Read before browsing →</a
          >
        </div>
      </aside>
    </div>
  </main>
  <SiteFooter />
</template>
