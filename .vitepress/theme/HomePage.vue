<script setup>
import CatalogLink from "./CatalogLink.vue";
import DimensionLens from "./DimensionLens.vue";
import Counterpoint from "./Counterpoint.vue";
import {
  artworks,
  categories,
  notes,
  faq,
  discord,
  communityRel,
} from "./site-data.js";
</script>

<template>
  <main id="main-content" class="journal-home">
    <section class="journal-cover wrap" aria-labelledby="cover-title">
      <div class="cover-masthead">
        <p class="eyebrow">An independent design journal</p>
        <p class="cover-year">Looking towards 2027 / staying curious</p>
      </div>

      <div class="cover-grid">
        <div class="cover-copy">
          <h1 id="cover-title" class="cover-title">
            <span>Sugargoo </span>
            <span>Spreadsheet </span>
            <span class="cover-title-last">
              <span class="cover-title-year">2027 </span>
              <span class="cover-title-hook">Read the shift.</span>
            </span>
          </h1>
          <p class="cover-deck">Find your next by looking a little closer.</p>
          <p class="cover-intro">
            Shape, surface, colour. Three ways into a more considered shortlist,
            with room to disagree. Start with an idea here, then compare the
            actual listings in the Sugargoo-selected catalog.
          </p>
          <div class="cover-actions">
            <CatalogLink class="button" campaign="hero"
              >Explore the catalog
              <span aria-hidden="true">↗</span></CatalogLink
            >
            <a class="text-link" href="#journal"
              >Read the notes <span aria-hidden="true">↓</span></a
            >
          </div>
          <p class="watchlist-note">
            <span aria-hidden="true"></span>Editorial watchlist, not a trend
            guarantee
          </p>
        </div>

        <figure class="cover-artwork">
          <div class="cover-image-frame">
            <img
              :src="artworks.cover"
              width="800"
              height="1000"
              alt="Conceptual editorial still life exploring sculptural blue fabric, texture and drape"
              fetchpriority="high"
              decoding="async"
            />
            <span class="cover-image-label" aria-hidden="true"
              >A study in<br />shape &amp; surface</span
            >
          </div>
          <figcaption>
            <span class="cover-caption-label">Image note</span> Original
            conceptual imagery here and in the notes below illustrates ideas,
            not items for sale or warehouse QC.
          </figcaption>
        </figure>
      </div>
    </section>

    <section class="category-rail wrap" aria-labelledby="category-title">
      <div class="category-heading">
        <h2 id="category-title" class="eyebrow">Have something in mind?</h2>
        <p>Go straight to a category.</p>
      </div>
      <div class="category-links">
        <CatalogLink
          v-for="category in categories"
          :key="category.value"
          :filters="{ category: category.value }"
          campaign="category"
        >
          {{ category.label }} <span aria-hidden="true">↗</span>
        </CatalogLink>
      </div>
    </section>

    <div class="home-lens-section wrap">
      <DimensionLens />
    </div>

    <section
      id="journal"
      class="field-notes wrap"
      aria-labelledby="notes-title"
    >
      <div class="section-heading notes-heading">
        <div>
          <p class="eyebrow">The reading room</p>
          <h2 id="notes-title">Three ways to<br />look closer.</h2>
        </div>
        <p>
          Not a list of must-haves. These are starting points for noticing a
          proportion, questioning a material claim or deciding how much contrast
          feels right to you.
        </p>
      </div>
      <p class="notes-image-note">
        Conceptual studies, not product listings or warehouse QC.
      </p>
      <div class="note-grid">
        <article v-for="note in notes" :key="note.id" class="note-card">
          <a
            class="note-image-link"
            :href="note.href"
            :aria-label="`Read ${note.title}`"
          >
            <img
              :src="note.image"
              :alt="note.alt"
              width="800"
              height="600"
              loading="lazy"
              decoding="async"
            />
            <span class="note-image-arrow" aria-hidden="true">↗</span>
          </a>
          <div class="note-copy">
            <p class="note-kicker">{{ note.kicker }}</p>
            <h3>
              <a :href="note.href">{{ note.title }}</a>
            </h3>
            <p class="note-description">{{ note.description }}</p>
            <a class="text-link" :href="note.href"
              >Read the note <span aria-hidden="true">↗</span></a
            >
          </div>
        </article>
      </div>
    </section>

    <div id="perspectives" class="home-counterpoint-section wrap">
      <Counterpoint />
    </div>

    <section class="reading-strip wrap" aria-labelledby="reading-title">
      <div class="reading-marker" aria-hidden="true">↘</div>
      <div class="reading-copy">
        <p class="eyebrow">From inspiration to a shortlist</p>
        <h2 id="reading-title">Pause before you browse.</h2>
        <p>
          A compelling image is a starting point, not evidence of fit or finish.
          Check measurements, selected options and the full cost; keep listing
          photos separate from the QC for your own order.
        </p>
      </div>
      <a class="button secondary" href="/before-you-browse"
        >Read the practical guide <span aria-hidden="true">↗</span></a
      >
    </section>

    <section class="home-community-faq wrap" aria-labelledby="community-title">
      <div class="community-note">
        <p class="eyebrow">Keep the conversation open</p>
        <h2 id="community-title">Another eye<br />can help.</h2>
        <p>
          A second opinion can reveal a detail you missed. Join the community
          for product-finding and discussion of after-sales experiences, not a
          promise that every choice will work.
        </p>
        <a class="text-link" :href="discord" target="_blank" :rel="communityRel"
          >Join the Discord discussion <span aria-hidden="true">↗</span
          ><span class="home-sr-only"> (opens in a new tab)</span></a
        >
        <p class="community-boundary">
          Independent community, not official Sugargoo support. For refunds or
          order-specific action, use your agent’s account support. Keep personal
          and payment details private.
        </p>
      </div>
      <div id="faq" class="home-faq" aria-labelledby="faq-title">
        <p class="eyebrow">A few useful distinctions</p>
        <h2 id="faq-title">Before you go.</h2>
        <details v-for="item in faq" :key="item.question" class="faq-item">
          <summary>
            {{ item.question
            }}<span class="faq-indicator" aria-hidden="true"></span>
          </summary>
          <p>{{ item.answer }}</p>
        </details>
      </div>
    </section>
  </main>
</template>
