<script setup>
import { ref, useId } from "vue";

const props = defineProps({
  initialView: { type: String, default: "both" },
});

const views = [
  { id: "both", label: "Read together" },
  { id: "case", label: "Bigger silhouette" },
  { id: "counterpoint", label: "Keep it close" },
];
const activeView = ref(
  views.some((view) => view.id === props.initialView)
    ? props.initialView
    : "both",
);
const instanceId = useId();
const titleId = `counterpoint-title-${instanceId}`;
const panelId = `counterpoint-panel-${instanceId}`;

function selectView(id) {
  if (views.some((view) => view.id === id)) activeView.value = id;
}

function resetView() {
  activeView.value = "both";
}
</script>

<template>
  <section class="counterpoint" :aria-labelledby="titleId">
    <div class="counterpoint-heading">
      <div>
        <p class="eyebrow">The other side of the note</p>
        <h2 :id="titleId">A direction.<br />Not a dress code.</h2>
      </div>
      <p>
        Every watchlist deserves a counterpoint. Read these positions together,
        or give one your full attention. Neither is a verdict on what you should
        wear.
      </p>
    </div>

    <div class="counterpoint-toolbar">
      <div
        class="counterpoint-controls"
        role="group"
        aria-label="Choose which editorial views to read"
      >
        <button
          v-for="view in views"
          :key="view.id"
          type="button"
          :aria-pressed="activeView === view.id"
          :aria-controls="panelId"
          @click="selectView(view.id)"
        >
          {{ view.label }}
        </button>
      </div>
      <button class="counterpoint-reset" type="button" @click="resetView">
        Reset to both views <span aria-hidden="true">↺</span>
      </button>
    </div>

    <p class="counterpoint-status" aria-live="polite" aria-atomic="true">
      {{
        activeView === "both"
          ? "Reading both points of view"
          : activeView === "case"
            ? "Reading the case for a bigger silhouette"
            : "Reading the case for keeping it close"
      }}
    </p>
    <div
      :id="panelId"
      class="counterpoint-views"
      :class="{ 'is-single': activeView !== 'both' }"
      role="region"
      aria-label="Silhouette points of view"
    >
      <article
        v-if="activeView === 'both' || activeView === 'case'"
        class="counterpoint-view counterpoint-case"
      >
        <p class="counterpoint-label">
          <span aria-hidden="true">↗</span> The case
        </p>
        <h3>The case for a bigger silhouette</h3>
        <p>
          Extra space can make a shoulder line or curved sleeve legible. It
          earns its place when it gives you the movement you need and still
          works with the layers you actually wear. A generous cut is not the
          same decision as choosing a larger size in every garment.
        </p>
        <div class="counterpoint-condition">
          <h4>Worth considering when</h4>
          <p>
            You want room through the body and can check the shoulder, sleeve
            and hem measurements against something you already own. Notice
            whether the extra volume still works beneath your usual outer layer.
          </p>
        </div>
        <p class="counterpoint-takeaway">
          Keep the volume intentional. Let one proportion lead.
        </p>
      </article>
      <article
        v-if="activeView === 'both' || activeView === 'counterpoint'"
        class="counterpoint-view counterpoint-close"
      >
        <p class="counterpoint-label">
          <span aria-hidden="true">↘</span> The counterpoint
        </p>
        <h3>The case for keeping it close</h3>
        <p>
          A closer outline can make length, pocket placement and fabric
          character easier to read without asking volume to carry the idea.
          Keeping it close need not mean tight: comfort and useful movement
          still set the limit. Restraint is a design choice, not a failure to
          join in.
        </p>
        <div class="counterpoint-condition">
          <h4>Worth considering when</h4>
          <p>
            You prefer fewer layers, need a piece to sit beneath a coat or want
            texture to be the main detail. Compare the garment’s measurements
            with a comfortable reference; a neat photograph does not establish
            ease of movement.
          </p>
        </div>
        <p class="counterpoint-takeaway">
          Keep the room you need. Leave the extra volume if you like.
        </p>
      </article>
    </div>
  </section>
</template>

<style scoped>
.counterpoint {
  color: var(--ink);
  padding-block: 54px 64px;
  border-top: 1px solid var(--line);
}
.counterpoint .counterpoint-heading {
  display: grid;
  grid-template-columns: 1.2fr 0.8fr;
  align-items: end;
  gap: 64px;
  margin-bottom: 30px;
}
.counterpoint h2 {
  margin: 12px 0 0;
  font-family: "Space Grotesk", sans-serif;
  font-size: clamp(2rem, 3.7vw, 3.25rem);
  font-weight: 500;
  line-height: 1.08;
  letter-spacing: -0.045em;
}
.counterpoint .counterpoint-heading > p {
  max-width: 40ch;
  margin: 0;
  color: var(--muted);
  font-size: 0.925rem;
  line-height: 1.75;
}
.counterpoint .counterpoint-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px 24px;
  margin-bottom: 8px;
}
.counterpoint .counterpoint-controls {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.counterpoint button {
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
    border-color 160ms ease,
    color 160ms ease;
}
.counterpoint .counterpoint-controls button[aria-pressed="true"] {
  background: var(--ink);
  color: var(--paper);
  border-color: var(--ink);
}
.counterpoint .counterpoint-controls button:hover:not([aria-pressed="true"]) {
  background: var(--lime);
  border-color: var(--ink);
}
.counterpoint .counterpoint-reset {
  border-color: transparent;
  padding-inline: 0;
  font-weight: 500;
  text-decoration: underline;
  text-underline-offset: 5px;
}
.counterpoint .counterpoint-reset span {
  margin-left: 9px;
}
.counterpoint .counterpoint-status {
  margin: 4px 0 20px;
  color: var(--muted);
  font-size: 0.75rem;
  line-height: 1.6;
}
.counterpoint .counterpoint-views {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.counterpoint .counterpoint-views.is-single {
  grid-template-columns: 1fr;
}
.counterpoint .counterpoint-view {
  display: flex;
  flex-direction: column;
  padding: 34px 36px;
}
.counterpoint .counterpoint-case {
  background: var(--ink);
  color: var(--paper);
}
.counterpoint .counterpoint-close {
  background: #e8e9e2;
  color: var(--ink);
}
.counterpoint .counterpoint-label {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 0 0 34px;
  font-size: 0.7rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.12em;
}
.counterpoint .counterpoint-label span {
  font-size: 1.5rem;
  line-height: 1;
}
.counterpoint .counterpoint-case .counterpoint-label {
  color: var(--lime);
}
.counterpoint .counterpoint-close .counterpoint-label {
  color: var(--blue);
}
.counterpoint h3 {
  max-width: 19ch;
  margin: 0 0 22px;
  font-family: "Space Grotesk", sans-serif;
  font-size: clamp(1.6rem, 2.7vw, 2.3rem);
  font-weight: 500;
  line-height: 1.13;
  letter-spacing: -0.035em;
}
.counterpoint
  .counterpoint-view
  > p:not(.counterpoint-label, .counterpoint-takeaway),
.counterpoint .counterpoint-condition p {
  max-width: 64ch;
  margin: 0;
  font-size: 0.925rem;
  line-height: 1.8;
}
.counterpoint
  .counterpoint-case
  > p:not(.counterpoint-label, .counterpoint-takeaway),
.counterpoint .counterpoint-case .counterpoint-condition p {
  color: #d7dbe4;
}
.counterpoint .counterpoint-condition {
  max-width: 64ch;
  margin-top: 28px;
  margin-bottom: 30px;
  padding-top: 20px;
  border-top: 1px solid var(--line);
}
.counterpoint .counterpoint-case .counterpoint-condition {
  border-color: rgb(244 243 238 / 25%);
}
.counterpoint h4 {
  margin: 0 0 8px;
  font-size: 0.75rem;
  font-weight: 700;
  line-height: 1.5;
}
.counterpoint .counterpoint-takeaway {
  max-width: 48ch;
  margin: auto 0 0;
  font-size: 0.825rem;
  line-height: 1.6;
  font-weight: 700;
}
.counterpoint :is(a, button):focus-visible {
  outline: 3px solid var(--blue);
  outline-offset: 5px;
}
@media (max-width: 800px) {
  .counterpoint .counterpoint-heading {
    grid-template-columns: 1fr;
    gap: 20px;
  }
  .counterpoint .counterpoint-heading > p {
    max-width: 60ch;
  }
  .counterpoint .counterpoint-view {
    padding: 28px;
  }
}
@media (max-width: 600px) {
  .counterpoint {
    padding-block: 38px 44px;
  }
  .counterpoint .counterpoint-toolbar {
    align-items: flex-start;
    flex-direction: column;
    gap: 6px;
  }
  .counterpoint .counterpoint-controls {
    gap: 6px;
  }
  .counterpoint .counterpoint-controls button {
    padding-inline: 12px;
  }
  .counterpoint .counterpoint-views {
    grid-template-columns: 1fr;
  }
  .counterpoint .counterpoint-view {
    padding: 28px 22px;
  }
  .counterpoint .counterpoint-label {
    margin-bottom: 24px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .counterpoint button {
    transition: none;
  }
}
</style>
