<script setup>
import { computed, ref, useId } from "vue";
import CatalogLink from "./CatalogLink.vue";
import { dimensions } from "./site-data.js";

const props = defineProps({
  initialDimension: { type: String, default: "shape" },
});

const defaultDimension =
  dimensions.find((dimension) => dimension.id === "shape") || dimensions[0];
const initialDimension = dimensions.find(
  (dimension) => dimension.id === props.initialDimension,
);
const activeId = ref(initialDimension?.id || defaultDimension.id);
const activeDimension = computed(
  () =>
    dimensions.find((dimension) => dimension.id === activeId.value) ||
    defaultDimension,
);
const instanceId = useId();
const titleId = `lens-title-${instanceId}`;
const panelId = `lens-panel-${instanceId}`;

function selectDimension(id) {
  if (dimensions.some((dimension) => dimension.id === id)) activeId.value = id;
}

function resetDimension() {
  activeId.value = defaultDimension.id;
}
</script>

<template>
  <section class="dimension-lens" :aria-labelledby="titleId">
    <div class="lens-heading">
      <div>
        <p class="eyebrow">The observation desk</p>
        <h2 :id="titleId">
          Change the lens.<br />Keep your own point of view.
        </h2>
      </div>
      <p>
        Start with what catches your eye. Then ask what the image leaves
        unanswered. These controls change the reading prompt, not a live product
        selection.
      </p>
    </div>

    <div class="lens-toolbar">
      <div
        class="lens-controls"
        role="group"
        aria-label="Choose a design dimension"
      >
        <button
          v-for="dimension in dimensions"
          :key="dimension.id"
          type="button"
          :aria-pressed="activeId === dimension.id"
          :aria-controls="panelId"
          @click="selectDimension(dimension.id)"
        >
          <span class="lens-control-number" aria-hidden="true">{{
            dimension.number
          }}</span>
          {{ dimension.label }}
          <span class="lens-control-arrow" aria-hidden="true">↗</span>
        </button>
      </div>
      <button class="lens-reset" type="button" @click="resetDimension">
        Reset to silhouette <span aria-hidden="true">↺</span>
      </button>
    </div>

    <div
      :id="panelId"
      class="lens-panel"
      role="region"
      :aria-label="`${activeDimension.label} reading lens`"
    >
      <div class="lens-observation">
        <p class="lens-panel-label" aria-live="polite" aria-atomic="true">
          {{ activeDimension.number }} / {{ activeDimension.label }} observation
        </p>
        <h3>{{ activeDimension.title }}</h3>
        <p class="lens-description">{{ activeDimension.description }}</p>
        <div class="lens-cue">
          <h4>A detail to notice</h4>
          <p>{{ activeDimension.cue }}</p>
        </div>
        <div class="lens-links">
          <CatalogLink
            class="button"
            :filters="{ category: activeDimension.category }"
            campaign="lens"
            >{{ activeDimension.linkLabel }}
            <span aria-hidden="true">↗</span></CatalogLink
          >
          <a class="text-link" :href="activeDimension.href"
            >Read the full note <span aria-hidden="true">↗</span></a
          >
        </div>
      </div>
      <aside class="lens-question">
        <p class="lens-question-label">Take this question with you</p>
        <p class="lens-question-text">{{ activeDimension.question }}</p>
        <div class="lens-tradeoff">
          <h4>The trade-off</h4>
          <p>{{ activeDimension.tradeoff }}</p>
        </div>
        <span class="lens-question-mark" aria-hidden="true">?</span>
      </aside>
    </div>
  </section>
</template>

<style scoped>
.dimension-lens {
  color: var(--ink);
  padding-block: 56px 64px;
  border-top: 1px solid var(--line);
}
.dimension-lens .lens-heading {
  display: grid;
  grid-template-columns: 1.2fr 0.8fr;
  align-items: end;
  gap: 64px;
  margin-bottom: 32px;
}
.dimension-lens h2 {
  margin: 12px 0 0;
  font-family: "Space Grotesk", sans-serif;
  font-size: clamp(1.9rem, 3.3vw, 2.75rem);
  font-weight: 500;
  line-height: 1.12;
  letter-spacing: -0.045em;
}
.dimension-lens .lens-heading > p {
  margin: 0;
  max-width: 39ch;
  color: var(--muted);
  font-size: 0.925rem;
  line-height: 1.75;
}
.dimension-lens .lens-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px 24px;
  margin-bottom: 24px;
}
.dimension-lens .lens-controls {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.dimension-lens button {
  min-height: 46px;
  border: 1px solid var(--line);
  border-radius: 0;
  padding: 11px 16px;
  background: transparent;
  color: var(--ink);
  font: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition:
    background-color 160ms ease,
    color 160ms ease,
    border-color 160ms ease;
}
.dimension-lens .lens-controls button {
  display: inline-flex;
  align-items: center;
  gap: 15px;
}
.dimension-lens .lens-control-number {
  font-size: 0.7rem;
  font-weight: 500;
}
.dimension-lens .lens-control-arrow {
  margin-left: 6px;
}
.dimension-lens .lens-controls button[aria-pressed="true"] {
  border-color: var(--ink);
  background: var(--ink);
  color: var(--paper);
}
.dimension-lens
  .lens-controls
  button[aria-pressed="true"]
  .lens-control-number {
  color: var(--lime);
}
.dimension-lens .lens-controls button:hover:not([aria-pressed="true"]) {
  background: var(--lime);
  border-color: var(--ink);
}
.dimension-lens .lens-reset {
  border-color: transparent;
  padding-inline: 0;
  text-decoration: underline;
  text-underline-offset: 5px;
  font-weight: 500;
}
.dimension-lens .lens-reset span {
  margin-left: 9px;
}
.dimension-lens .lens-panel {
  display: grid;
  grid-template-columns: 1.4fr 0.8fr;
  border: 1px solid var(--line);
}
.dimension-lens .lens-observation {
  padding: 36px;
}
.dimension-lens .lens-panel-label {
  margin: 0 0 20px;
  color: var(--blue);
  font-size: 0.7rem;
  line-height: 1.5;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.1em;
}
.dimension-lens h3 {
  max-width: 20ch;
  margin: 0 0 18px;
  font-family: "Space Grotesk", sans-serif;
  font-size: clamp(1.7rem, 2.6vw, 2.25rem);
  font-weight: 500;
  line-height: 1.15;
  letter-spacing: -0.035em;
}
.dimension-lens .lens-description,
.dimension-lens .lens-cue p,
.dimension-lens .lens-tradeoff p {
  margin: 0;
  font-size: 0.925rem;
  line-height: 1.75;
}
.dimension-lens .lens-description {
  max-width: 57ch;
  color: var(--muted);
}
.dimension-lens .lens-cue {
  border-left: 3px solid var(--lime);
  padding-left: 16px;
  margin-top: 26px;
}
.dimension-lens h4 {
  margin: 0 0 5px;
  font-size: 0.75rem;
  line-height: 1.5;
  font-weight: 700;
}
.dimension-lens .lens-links {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 14px 22px;
  margin-top: 30px;
}
.dimension-lens .lens-links a {
  min-height: 44px;
}
.dimension-lens .lens-question {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  background: var(--ink);
  color: var(--paper);
  padding: 36px 30px;
}
.dimension-lens .lens-question-label {
  margin: 0 0 24px;
  color: var(--lime);
  font-size: 0.7rem;
  line-height: 1.6;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.1em;
}
.dimension-lens .lens-question-text {
  position: relative;
  z-index: 1;
  margin: 0 0 36px;
  font-family: "Space Grotesk", sans-serif;
  font-size: clamp(1.4rem, 2.4vw, 1.9rem);
  line-height: 1.3;
  letter-spacing: -0.025em;
}
.dimension-lens .lens-tradeoff {
  position: relative;
  z-index: 1;
  border-top: 1px solid rgb(244 243 238 / 25%);
  padding-top: 20px;
  margin-top: auto;
}
.dimension-lens .lens-tradeoff p {
  color: #d7dbe4;
  font-size: 0.875rem;
}
.dimension-lens .lens-question-mark {
  position: absolute;
  bottom: 5px;
  right: 14px;
  color: rgb(244 243 238 / 5%);
  font-family: "Space Grotesk", sans-serif;
  font-size: 11rem;
  line-height: 1;
  pointer-events: none;
}
.dimension-lens :is(a, button):focus-visible {
  outline: 3px solid var(--blue);
  outline-offset: 5px;
}
@media (max-width: 800px) {
  .dimension-lens .lens-heading {
    grid-template-columns: 1fr;
    gap: 20px;
  }
  .dimension-lens .lens-heading > p {
    max-width: 60ch;
  }
  .dimension-lens .lens-panel {
    grid-template-columns: 1fr 0.85fr;
  }
  .dimension-lens .lens-observation,
  .dimension-lens .lens-question {
    padding: 26px;
  }
}
@media (max-width: 600px) {
  .dimension-lens {
    padding-block: 38px 44px;
  }
  .dimension-lens .lens-toolbar {
    gap: 6px;
    align-items: flex-start;
    flex-direction: column;
  }
  .dimension-lens .lens-controls {
    width: 100%;
    gap: 6px;
  }
  .dimension-lens .lens-controls button {
    flex: 1 1 auto;
    justify-content: center;
    gap: 8px;
    padding: 11px 10px;
  }
  .dimension-lens .lens-control-arrow {
    display: none;
  }
  .dimension-lens .lens-panel {
    grid-template-columns: 1fr;
  }
  .dimension-lens .lens-observation,
  .dimension-lens .lens-question {
    padding: 26px 22px;
  }
  .dimension-lens .lens-question-text {
    max-width: 28ch;
    margin-bottom: 26px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .dimension-lens button {
    transition: none;
  }
}
</style>
