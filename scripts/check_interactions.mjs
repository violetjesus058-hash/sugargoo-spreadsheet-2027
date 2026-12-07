import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { nextTick } from "vue";
import { parse, compileScript } from "vue/compiler-sfc";
import { mount, find, text, temps, cleanup } from "./vue-test-harness.mjs";
import {
  dimensions,
  categories,
  footerCategories,
  footerBrands,
  notes,
  faq,
  discord,
  productRel,
  communityRel,
} from "../.vitepress/theme/site-data.js";
import {
  buildCatalogUrl,
  normalizeDimension,
  normalizeView,
} from "../.vitepress/theme/logic.mjs";

// This is an inspectable Vue renderer test, not a browser/keyboard emulation.
// Native buttons, details toggling, layout, and real keyboard activation still
// belong to browser testing. Comments are deliberately excluded from visible text.
const theme = new URL("../.vitepress/theme/", import.meta.url);
const runId = `interactions-${process.pid}-${Date.now()}`;
const compiled = new Map();
const views = new Set();
const originalDocument = Object.getOwnPropertyDescriptor(
  globalThis,
  "document",
);
const listeners = new Map();
const listenerCalls = { added: [], removed: [] };
const documentStub = {
  addEventListener(type, handler) {
    if (!listeners.has(type)) listeners.set(type, new Set());
    listeners.get(type).add(handler);
    listenerCalls.added.push({ type, handler });
  },
  removeEventListener(type, handler) {
    listeners.get(type)?.delete(handler);
    listenerCalls.removed.push({ type, handler });
  },
};
Object.defineProperty(globalThis, "document", {
  configurable: true,
  writable: true,
  value: documentStub,
});

const compact = (value) =>
  String(value ?? "")
    .replace(/\s+/g, " ")
    .trim();
const visible = (node) => compact(text(node));
const all = (root, predicate) =>
  find(root, (node) => node.type !== "#comment" && predicate(node));
const tagged = (root, type) => all(root, (node) => node.type === type);
const hasClass = (node, name) =>
  compact(node.props.class).split(" ").includes(name);
const byClass = (root, name) => all(root, (node) => hasClass(node, name));
function one(nodes, label) {
  assert.equal(nodes.length, 1, `${label}: expected exactly one node`);
  return nodes[0];
}
const classNode = (root, name) => one(byClass(root, name), `.${name}`);
const directElements = (node, type) =>
  node.children.filter((child) => child.type === type);
const sameText = (node, expected, label) =>
  assert.equal(visible(node), compact(expected), label);
const pressed = (node) => String(node.props["aria-pressed"]);
const relTokens = (value) => compact(value).split(" ").filter(Boolean).sort();

// The shared harness intentionally exposes mount(name), not createApp(component).
// Register uniquely named compiled modules with its normal temporary-file cleanup.
// Wrapper SFCs exist only as strings; no application .vue file is written. CSS
// imports are omitted only here because Node cannot import HomePage's stylesheet.
async function compileForTest(name, virtualSource) {
  if (compiled.has(name)) return compiled.get(name);
  const alias = `${runId}-${name}`;
  const temporary = new URL(`.check-${alias}.mjs`, theme);
  compiled.set(name, alias);
  temps.add(temporary.href);
  const source =
    virtualSource ?? (await readFile(new URL(`${name}.vue`, theme), "utf8"));
  const { descriptor, errors } = parse(source, { filename: `${name}.vue` });
  assert.deepEqual(errors, [], `${name}: SFC parsing errors`);
  let content = compileScript(descriptor, {
    id: alias,
    inlineTemplate: true,
    templateOptions: { compilerOptions: { hoistStatic: false } },
  }).content;
  content = content.replace(/^\s*import\s+['"][^'"\n]+\.css['"];?\s*$/gm, "");
  for (const entry of [
    ...content.matchAll(/from\s+['"]\.\/([^'"]+)\.vue['"]/g),
  ]) {
    const dependency = await compileForTest(entry[1]);
    content = content.replace(entry[0], `from './.check-${dependency}.mjs'`);
  }
  await writeFile(temporary, content);
  return alias;
}
async function withView(name, props, callback, virtualSource) {
  const view = await mount(await compileForTest(name, virtualSource), props);
  views.add(view);
  try {
    await nextTick();
    return await callback(view);
  } finally {
    view.app.unmount();
    views.delete(view);
    await nextTick();
  }
}
async function click(node) {
  assert.equal(node.type, "button", "state controls must be native buttons");
  assert.equal(
    node.props.type,
    "button",
    "state controls must not submit a form",
  );
  assert.equal(
    typeof node.props.onClick,
    "function",
    "button has a click handler",
  );
  node.props.onClick();
  await nextTick();
}
function emitDocument(type, event) {
  for (const listener of [...(listeners.get(type) ?? [])]) listener(event);
}
function expectedCatalog(filters = {}, campaign = "article") {
  const url = new URL("https://productsite-8wf.pages.dev/");
  url.searchParams.set("view", "styles");
  url.searchParams.set("platform", "sugargoo");
  if (filters.category !== undefined)
    url.searchParams.set("category", filters.category);
  if (filters.brand !== undefined) url.searchParams.set("brand", filters.brand);
  url.searchParams.set("utm_source", "sugargoo_2027_journal");
  url.searchParams.set("utm_medium", "referral");
  url.searchParams.set("utm_campaign", campaign);
  return url.href;
}
function assertCatalog(anchor, filters, campaign) {
  assert.equal(anchor.type, "a");
  assert.equal(
    anchor.props.href,
    expectedCatalog(filters, campaign),
    "exact catalog URL/filter/attribution",
  );
  assert.equal(anchor.props.target, "_blank");
  assert.deepEqual(relTokens(anchor.props.rel), relTokens(productRel));
  assert.deepEqual(relTokens(anchor.props.rel), [
    "nofollow",
    "noopener",
    "noreferrer",
    "sponsored",
  ]);
}
function assertProductLinksSafe(root) {
  const productLinks = tagged(root, "a").filter(
    (anchor) =>
      typeof anchor.props.href === "string" &&
      anchor.props.href.includes("productsite-8wf.pages.dev"),
  );
  for (const anchor of productLinks) {
    const url = new URL(anchor.props.href);
    assert.equal(url.origin, "https://productsite-8wf.pages.dev");
    assert.equal(url.pathname, "/");
    assert.equal(url.hash, "");
    assert.equal(url.username + url.password, "");
    assert.equal(url.searchParams.get("view"), "styles");
    assert.equal(url.searchParams.get("platform"), "sugargoo");
    assert.equal(url.searchParams.get("utm_source"), "sugargoo_2027_journal");
    assert.equal(url.searchParams.get("utm_medium"), "referral");
    assert.match(
      url.searchParams.get("utm_campaign") ?? "",
      /^[a-z][a-z0-9_]{0,48}$/,
    );
    for (const key of url.searchParams.keys()) {
      assert.ok(
        [
          "view",
          "platform",
          "category",
          "brand",
          "utm_source",
          "utm_medium",
          "utm_campaign",
        ].includes(key),
      );
      assert.equal(
        url.searchParams.getAll(key).length,
        1,
        `no duplicate ${key} parameters`,
      );
    }
    assert.equal(anchor.props.target, "_blank");
    assert.deepEqual(relTokens(anchor.props.rel), [
      "nofollow",
      "noopener",
      "noreferrer",
      "sponsored",
    ]);
  }
  return productLinks;
}
function assertCommunity(anchor) {
  assert.equal(anchor.props.href, discord);
  assert.equal(anchor.props.target, "_blank");
  assert.deepEqual(relTokens(anchor.props.rel), relTokens(communityRel));
  assert.deepEqual(relTokens(anchor.props.rel), [
    "nofollow",
    "noopener",
    "noreferrer",
  ]);
}
function assertControls(root, controls, panel) {
  assert.ok(panel.props.id, "controlled panel has an ID");
  for (const button of controls) {
    assert.equal(button.type, "button");
    assert.equal(button.props.type, "button");
    assert.equal(button.props["aria-controls"], panel.props.id);
    assert.equal(
      all(root, (node) => node.props.id === button.props["aria-controls"])
        .length,
      1,
      "aria-controls resolves to exactly one existing panel in its view",
    );
  }
  assert.equal(panel.props.role, "region");
  const section =
    root.type === "section"
      ? root
      : one(tagged(root, "section"), "widget section");
  const titleId = section.props["aria-labelledby"];
  assert.ok(titleId, "section is labelled");
  one(
    all(root, (node) => node.props.id === titleId && node.type === "h2"),
    "labelled heading",
  );
}
function lensControls(root) {
  return tagged(classNode(root, "lens-controls"), "button");
}
function assertLens(root, id) {
  const dimension = dimensions.find((item) => item.id === id);
  assert.ok(dimension, `known dimension ${id}`);
  const controls = lensControls(root);
  assert.equal(controls.length, 3);
  controls.forEach((button, index) => {
    assert.ok(visible(button).includes(dimensions[index].label));
    assert.equal(pressed(button), String(dimensions[index].id === id));
  });
  const panel = classNode(root, "lens-panel");
  assertControls(root, controls, panel);
  assert.equal(panel.props["aria-label"], `${dimension.label} reading lens`);
  sameText(one(tagged(panel, "h3"), "lens title"), dimension.title);
  sameText(classNode(panel, "lens-description"), dimension.description);
  sameText(
    one(tagged(classNode(panel, "lens-cue"), "p"), "cue"),
    dimension.cue,
  );
  sameText(classNode(panel, "lens-question-text"), dimension.question);
  sameText(
    one(tagged(classNode(panel, "lens-tradeoff"), "p"), "tradeoff"),
    dimension.tradeoff,
  );
  const announcement = classNode(panel, "lens-panel-label");
  sameText(
    announcement,
    `${dimension.number} / ${dimension.label} observation`,
  );
  assert.equal(announcement.props["aria-live"], "polite");
  assert.equal(String(announcement.props["aria-atomic"]), "true");
  const anchors = tagged(classNode(panel, "lens-links"), "a");
  assert.equal(anchors.length, 2);
  assertCatalog(anchors[0], { category: dimension.category }, "lens");
  assert.ok(visible(anchors[0]).includes(dimension.linkLabel));
  assert.equal(
    anchors[1].props.href,
    dimension.href,
    "article link changes with lens",
  );
  assertProductLinksSafe(root);
}
const viewIds = ["both", "case", "counterpoint"];
const viewLabels = ["Read together", "Bigger silhouette", "Keep it close"];
const viewStatuses = {
  both: "Reading both points of view",
  case: "Reading the case for a bigger silhouette",
  counterpoint: "Reading the case for keeping it close",
};
function counterControls(root) {
  return tagged(classNode(root, "counterpoint-controls"), "button");
}
function assertCounterpoint(root, id) {
  const controls = counterControls(root);
  assert.equal(controls.length, 3);
  controls.forEach((button, index) => {
    sameText(button, viewLabels[index]);
    assert.equal(pressed(button), String(viewIds[index] === id));
  });
  const panel = classNode(root, "counterpoint-views");
  assertControls(root, controls, panel);
  assert.equal(hasClass(panel, "is-single"), id !== "both");
  const status = classNode(root, "counterpoint-status");
  sameText(status, viewStatuses[id]);
  assert.equal(status.props["aria-live"], "polite");
  assert.equal(String(status.props["aria-atomic"]), "true");
  assert.equal(
    byClass(panel, "counterpoint-case").length,
    id === "counterpoint" ? 0 : 1,
    "case article is actually mounted/unmounted",
  );
  assert.equal(
    byClass(panel, "counterpoint-close").length,
    id === "case" ? 0 : 1,
    "counterpoint article is actually mounted/unmounted",
  );
  const articles = tagged(panel, "article");
  assert.equal(articles.length, id === "both" ? 2 : 1);
  for (const article of articles) {
    assert.ok(
      visible(one(tagged(article, "h3"), "article heading")).length > 0,
    );
    const body = directElements(article, "p").filter(
      (node) =>
        !hasClass(node, "counterpoint-label") &&
        !hasClass(node, "counterpoint-takeaway"),
    );
    assert.equal(
      body.length,
      1,
      "article has an editorial body, not only a label",
    );
    assert.ok(
      visible(body[0]).split(" ").length >= 35,
      "substantive editorial argument remains rendered",
    );
    const condition = classNode(article, "counterpoint-condition");
    assert.ok(
      visible(one(tagged(condition, "p"), "condition")).split(" ").length >= 20,
    );
    assert.ok(visible(classNode(article, "counterpoint-takeaway")).length > 0);
  }
}
function mockDetails(root) {
  const details = one(tagged(root, "details"), "native category details");
  const summary = one(directElements(details, "summary"), "native summary");
  let focusCalls = 0;
  let queryCalls = 0;
  // Add only APIs used by this component, to these specific renderer nodes.
  details.contains = (candidate) => {
    for (let node = candidate; node; node = node.parent)
      if (node === details) return true;
    return false;
  };
  details.querySelector = (selector) => {
    assert.equal(selector, "summary");
    queryCalls += 1;
    return summary;
  };
  summary.focus = () => {
    summary.focused = true;
    focusCalls += 1;
  };
  return {
    details,
    summary,
    get focusCalls() {
      return focusCalls;
    },
    get queryCalls() {
      return queryCalls;
    },
  };
}
let passed = 0;
async function test(name, callback) {
  await callback();
  passed += 1;
  console.log(`PASS ${name}`);
}

try {
  await test("catalog URL whitelist, invalid filters/campaigns, normalization", async () => {
    assert.equal(buildCatalogUrl(), expectedCatalog());
    assert.deepEqual(
      dimensions.map((dimension) => [
        dimension.id,
        dimension.category,
        dimension.href,
      ]),
      [
        ["shape", "jackets", "/notes/silhouette"],
        ["material", "hoodies,sweaters", "/notes/material"],
        ["colour", "accessories", "/notes/colour"],
      ],
    );
    for (const category of [
      "shoe",
      "jackets",
      "hoodies,sweaters",
      "hoodies",
      "sweaters",
      "tees",
      "shirts",
      "pants",
      "shorts",
      "bags",
      "accessories",
      "watches",
    ]) {
      assert.equal(
        buildCatalogUrl({ category }, "lens"),
        expectedCatalog({ category }, "lens"),
      );
    }
    for (const category of [
      "",
      "shoes",
      "invalid",
      "Jackets",
      " jackets",
      "jackets ",
      "jackets,tees",
      "jackets&platform=other",
      null,
      undefined,
      0,
      [],
      {},
    ]) {
      assert.equal(
        buildCatalogUrl({ category }),
        expectedCatalog(),
        `reject invalid category ${String(category)}`,
      );
    }
    for (const filters of [undefined, null, false, 42, "jackets", [], {}]) {
      assert.equal(buildCatalogUrl(filters), expectedCatalog());
    }
    assert.equal(
      buildCatalogUrl(
        {
          category: "jackets",
          brand: "arc'teryx",
          unknown: "x",
          search: "x",
          platform: "other",
          view: "other",
          utm_source: "spoofed",
          utm_campaign: "spoofed",
          target: "javascript:alert(1)",
          constructor: "x",
          toString: "x",
        },
        "lens",
      ),
      expectedCatalog({ category: "jackets", brand: "arc'teryx" }, "lens"),
      "unsupported filter keys never leak into URL",
    );
    for (const brand of footerBrands
      .map((item) => item.value)
      .concat("a".repeat(79), "brand & option/#?")) {
      assert.equal(
        buildCatalogUrl({ brand }, "footer_brand"),
        expectedCatalog({ brand }, "footer_brand"),
      );
    }
    for (const brand of [
      "",
      null,
      undefined,
      0,
      false,
      [],
      {},
      "a".repeat(80),
    ]) {
      assert.equal(buildCatalogUrl({ brand }), expectedCatalog());
    }
    for (const campaign of [
      "a",
      "lens",
      "footer_brand",
      "a0_1",
      "a".repeat(49),
    ]) {
      assert.equal(
        buildCatalogUrl({}, campaign),
        expectedCatalog({}, campaign),
      );
    }
    for (const campaign of [
      "",
      "Lens",
      "a-b",
      "a b",
      "0lens",
      "_lens",
      "lens&platform=other",
      "a".repeat(50),
      null,
      42,
      [],
      {},
    ]) {
      assert.equal(buildCatalogUrl({}, campaign), expectedCatalog());
    }
    for (const id of ["shape", "material", "colour"])
      assert.equal(normalizeDimension(id), id);
    for (const id of viewIds) assert.equal(normalizeView(id), id);
    for (const value of [
      undefined,
      null,
      "",
      false,
      true,
      0,
      1,
      [],
      {},
      "SHAPE",
      "Shape",
      "color",
      " shape",
      "shape ",
      "unknown",
      "both",
      "shape,material",
    ]) {
      assert.equal(normalizeDimension(value), "shape");
    }
    for (const value of [
      undefined,
      null,
      "",
      false,
      true,
      0,
      1,
      [],
      {},
      "Both",
      "CASE",
      " case",
      "case ",
      "unknown",
      "shape",
      "both,case",
    ]) {
      assert.equal(normalizeView(value), "both");
    }
  });

  await test("DimensionLens default content, all selections, ARIA, URL/article changes and reset", async () => {
    await withView("DimensionLens", {}, async ({ root }) => {
      assertLens(root, "shape");
      assert.ok(
        visible(root).includes(
          "These controls change the reading prompt, not a live product selection.",
        ),
      );
      sameText(
        one(tagged(classNode(root, "lens-cue"), "h4"), "cue heading"),
        "A detail to notice",
      );
      sameText(
        classNode(root, "lens-question-label"),
        "Take this question with you",
      );
      sameText(
        one(tagged(classNode(root, "lens-tradeoff"), "h4"), "tradeoff heading"),
        "The trade-off",
      );
      const panelId = classNode(root, "lens-panel").props.id;
      const seen = new Map();
      for (const id of ["material", "colour", "shape", "colour"]) {
        await click(
          lensControls(root)[dimensions.findIndex((item) => item.id === id)],
        );
        assertLens(root, id);
        assert.equal(
          classNode(root, "lens-panel").props.id,
          panelId,
          "stable controlled panel ID across selection",
        );
        seen.set(id, visible(classNode(root, "lens-panel")));
      }
      assert.equal(
        new Set(seen.values()).size,
        3,
        "the three rendered panels differ",
      );
      await click(classNode(root, "lens-reset"));
      assertLens(root, "shape");
      await click(classNode(root, "lens-reset"));
      assertLens(root, "shape");
    });
  });

  await test("DimensionLens every valid initialDimension and representative invalid values", async () => {
    for (const id of ["shape", "material", "colour"]) {
      await withView(
        "DimensionLens",
        { initialDimension: id },
        async ({ root }) => {
          assertLens(root, id);
          await click(classNode(root, "lens-reset"));
          assertLens(root, "shape");
        },
      );
    }
    for (const initialDimension of [
      undefined,
      null,
      "",
      "unknown",
      "Shape",
      "color",
      " shape",
      "shape ",
      "counterpoint",
      "shape,material",
    ]) {
      await withView("DimensionLens", { initialDimension }, ({ root }) =>
        assertLens(root, "shape"),
      );
    }
  });

  await test("Counterpoint substantive default articles, actual toggled existence, status/ARIA and reset", async () => {
    await withView("Counterpoint", {}, async ({ root }) => {
      assertCounterpoint(root, "both");
      const panelId = classNode(root, "counterpoint-views").props.id;
      for (const id of ["case", "counterpoint", "both", "counterpoint"]) {
        await click(counterControls(root)[viewIds.indexOf(id)]);
        assertCounterpoint(root, id);
        assert.equal(classNode(root, "counterpoint-views").props.id, panelId);
      }
      await click(classNode(root, "counterpoint-reset"));
      assertCounterpoint(root, "both");
      await click(classNode(root, "counterpoint-reset"));
      assertCounterpoint(root, "both");
    });
  });

  await test("Counterpoint every valid initialView and representative invalid values", async () => {
    for (const initialView of viewIds) {
      await withView("Counterpoint", { initialView }, async ({ root }) => {
        assertCounterpoint(root, initialView);
        await click(classNode(root, "counterpoint-reset"));
        assertCounterpoint(root, "both");
      });
    }
    for (const initialView of [
      undefined,
      null,
      "",
      "unknown",
      "Both",
      "CASE",
      " case",
      "case ",
      "shape",
      "both,case",
    ]) {
      await withView("Counterpoint", { initialView }, ({ root }) =>
        assertCounterpoint(root, "both"),
      );
    }
  });

  await test("two of each widget inside ONE Vue app: unique control IDs and independent state", async () => {
    const wrapper = `<script setup>
      import DimensionLens from './DimensionLens.vue';
      import Counterpoint from './Counterpoint.vue';
      </script><template><div>
      <DimensionLens /><DimensionLens initial-dimension="material" />
      <Counterpoint /><Counterpoint initial-view="case" />
      </div></template>`;
    await withView(
      "SiblingInstances",
      {},
      async ({ root }) => {
        const lenses = byClass(root, "dimension-lens");
        const counters = byClass(root, "counterpoint");
        assert.equal(lenses.length, 2);
        assert.equal(counters.length, 2);
        const ids = all(root, (node) => Boolean(node.props.id)).map(
          (node) => node.props.id,
        );
        assert.equal(
          new Set(ids).size,
          ids.length,
          "all heading/panel IDs are unique within this one app",
        );
        const controlledIds = tagged(root, "button")
          .map((node) => node.props["aria-controls"])
          .filter(Boolean);
        assert.equal(
          new Set(controlledIds).size,
          4,
          "each widget instance controls a different panel",
        );
        assertLens(lenses[0], "shape");
        assertLens(lenses[1], "material");
        assertCounterpoint(counters[0], "both");
        assertCounterpoint(counters[1], "case");
        await click(lensControls(lenses[0])[2]);
        assertLens(lenses[0], "colour");
        assertLens(lenses[1], "material");
        await click(lensControls(lenses[1])[0]);
        assertLens(lenses[0], "colour");
        assertLens(lenses[1], "shape");
        await click(classNode(lenses[0], "lens-reset"));
        assertLens(lenses[0], "shape");
        assertLens(lenses[1], "shape");
        await click(counterControls(counters[0])[2]);
        assertCounterpoint(counters[0], "counterpoint");
        assertCounterpoint(counters[1], "case");
        await click(counterControls(counters[1])[0]);
        assertCounterpoint(counters[0], "counterpoint");
        assertCounterpoint(counters[1], "both");
        await click(classNode(counters[0], "counterpoint-reset"));
        assertCounterpoint(counters[0], "both");
        assertCounterpoint(counters[1], "both");
        assertProductLinksSafe(root);
      },
      wrapper,
    );
    // Deliberately no uniqueness comparison between separately mounted Vue apps:
    // useId guarantees IDs within an app, not across independent applications.
  });

  await test("CatalogLink defaults, explicit filters/campaign and URL fallback", async () => {
    await withView("CatalogLink", {}, ({ root }) => {
      assertCatalog(
        one(tagged(root, "a"), "default CatalogLink"),
        {},
        "article",
      );
      assert.equal(assertProductLinksSafe(root).length, 1);
    });
    await withView(
      "CatalogLink",
      {
        filters: { category: "shoe", brand: "nike", ignored: "x" },
        campaign: "lens",
      },
      ({ root }) => {
        assertCatalog(
          one(tagged(root, "a"), "filtered CatalogLink"),
          { category: "shoe", brand: "nike" },
          "lens",
        );
        assertProductLinksSafe(root);
      },
    );
    await withView(
      "CatalogLink",
      {
        filters: { category: "invalid", platform: "other" },
        campaign: "INVALID CAMPAIGN",
      },
      ({ root }) => {
        assertCatalog(
          one(tagged(root, "a"), "fallback CatalogLink"),
          {},
          "article",
        );
        assertProductLinksSafe(root);
      },
    );
  });

  await test("HeaderNavigation native details, inside/outside pointers, Escape focus, links and listener cleanup", async () => {
    const addedBefore = listenerCalls.added.length;
    const removedBefore = listenerCalls.removed.length;
    let registered;
    await withView("HeaderNavigation", {}, async ({ root }) => {
      assert.equal(listeners.get("pointerdown")?.size, 1);
      registered = listenerCalls.added.at(-1).handler;
      const mocked = mockDetails(root);
      const { details, summary } = mocked;
      assert.equal(details.open, false);
      const categoryAnchors = tagged(classNode(root, "category-menu"), "a");
      assert.equal(categoryAnchors.length, 10);
      categoryAnchors.forEach((anchor, index) => {
        assertCatalog(
          anchor,
          { category: footerCategories[index].value },
          "nav_category",
        );
        assert.ok(visible(anchor).includes(footerCategories[index].label));
      });
      // Opening is native browser behavior; model its resulting open property,
      // not a fictitious summary click handler in the non-DOM renderer.
      details.open = true;
      for (const target of [
        details,
        summary,
        categoryAnchors[0],
        categoryAnchors[0].children[0],
      ]) {
        emitDocument("pointerdown", { target });
        assert.equal(details.open, true, "inside pointer does not dismiss");
      }
      emitDocument("pointerdown", { target: { type: "outside" } });
      assert.equal(details.open, false, "outside pointer dismisses");
      assert.equal(
        mocked.focusCalls,
        0,
        "outside dismissal does not steal focus",
      );
      details.open = true;
      emitDocument("pointerdown", { target: tagged(root, "a")[0] });
      assert.equal(
        details.open,
        false,
        "a nav link outside details is outside the menu",
      );
      details.open = true;
      categoryAnchors[0].props.onClick();
      await nextTick();
      assert.equal(details.open, false, "category selection closes details");
      details.open = true;
      const modifiers = { stopped: 0, prevented: 0 };
      details.props.onKeydown({
        key: "Escape",
        stopPropagation() {
          modifiers.stopped += 1;
        },
        preventDefault() {
          modifiers.prevented += 1;
        },
      });
      await nextTick();
      assert.equal(details.open, false);
      assert.equal(mocked.focusCalls, 1);
      assert.equal(mocked.queryCalls, 1);
      assert.equal(summary.focused, true);
      assert.deepEqual(modifiers, { stopped: 1, prevented: 1 });
      details.open = true;
      details.props.onKeydown({
        key: "Enter",
        stopPropagation() {
          assert.fail("non-Escape stopped");
        },
        preventDefault() {
          assert.fail("non-Escape prevented");
        },
      });
      assert.equal(details.open, true, "non-Escape is not handled as Escape");
      assert.equal(mocked.focusCalls, 1);
      assertProductLinksSafe(root);
    });
    assert.equal(
      listeners.get("pointerdown")?.size ?? 0,
      0,
      "document listener removed on unmount",
    );
    assert.equal(listenerCalls.added.length - addedBefore, 1);
    assert.equal(listenerCalls.removed.length - removedBefore, 1);
    assert.equal(
      listenerCalls.removed.at(-1).handler,
      registered,
      "cleanup removes the same registered function",
    );
  });

  await test("HeaderNavigation reactive route prop watch closes an open menu without focusing", async () => {
    const wrapper = `<script setup>
      import { ref } from 'vue';
      import HeaderNavigation from './HeaderNavigation.vue';
      const path = ref('/');
      </script><template><div><HeaderNavigation :current-path="path" />
      <button type="button" data-test="change-route" @click="path = '/notes/material'">Change route</button>
      <button type="button" data-test="change-again" @click="path = '/before-you-browse'">Change again</button>
      </div></template>`;
    await withView(
      "ReactiveNavigation",
      {},
      async ({ root }) => {
        const mocked = mockDetails(root);
        const { details } = mocked;
        for (const marker of ["change-route", "change-again"]) {
          details.open = true;
          await click(
            one(
              all(root, (node) => node.props["data-test"] === marker),
              marker,
            ),
          );
          assert.equal(details.open, false, "route prop update closes details");
          assert.equal(mocked.focusCalls, 0);
        }
        assert.equal(listeners.get("pointerdown")?.size, 1);
      },
      wrapper,
    );
    assert.equal(listeners.get("pointerdown")?.size ?? 0, 0);
  });

  await test("HomePage H1, exact six FAQ entries, three article images/anchors, ten categories and community boundary", async () => {
    await withView("HomePage", {}, ({ root }) => {
      const h1 = one(tagged(root, "h1"), "homepage H1");
      assert.match(visible(h1), /Sugargoo Spreadsheet 2027/);
      assert.equal(faq.length, 6);
      const entries = byClass(root, "faq-item");
      assert.equal(entries.length, 6);
      entries.forEach((entry, index) => {
        assert.equal(entry.type, "details");
        sameText(
          one(directElements(entry, "summary"), "FAQ question"),
          faq[index].question,
        );
        sameText(
          one(directElements(entry, "p"), "FAQ answer"),
          faq[index].answer,
        );
      });
      assert.equal(
        new Set(
          entries.map((entry) =>
            visible(one(tagged(entry, "summary"), "question")),
          ),
        ).size,
        6,
      );
      assert.equal(notes.length, 3);
      const cards = byClass(root, "note-card");
      assert.equal(cards.length, 3);
      cards.forEach((card, index) => {
        const note = notes[index];
        const anchors = tagged(card, "a");
        assert.equal(
          anchors.length,
          3,
          "image, heading and read links are rendered",
        );
        anchors.forEach((anchor) => assert.equal(anchor.props.href, note.href));
        const imageLink = classNode(card, "note-image-link");
        assert.equal(imageLink.props["aria-label"], `Read ${note.title}`);
        const image = one(tagged(imageLink, "img"), "article image");
        assert.equal(image.props.src, note.image);
        assert.equal(image.props.alt, note.alt);
        assert.ok(compact(image.props.alt));
        assert.equal(image.props.loading, "lazy");
        sameText(one(tagged(card, "h3"), "article title"), note.title);
        sameText(classNode(card, "note-description"), note.description);
      });
      assert.equal(categories.length, 10);
      const categoryLinks = tagged(classNode(root, "category-links"), "a");
      assert.equal(categoryLinks.length, 10);
      categoryLinks.forEach((anchor, index) => {
        assertCatalog(
          anchor,
          { category: categories[index].value },
          "category",
        );
        assert.ok(visible(anchor).includes(categories[index].label));
      });
      const discordLinks = tagged(root, "a").filter(
        (anchor) => anchor.props.href === discord,
      );
      assert.equal(discordLinks.length, 1);
      discordLinks.forEach(assertCommunity);
      const boundary = visible(classNode(root, "community-boundary"));
      assert.match(boundary, /not official Sugargoo support/i);
      assert.match(boundary, /refunds|order-specific/i);
      assert.match(boundary, /personal and payment details private/i);
      assertProductLinksSafe(root);
      assertLens(classNode(root, "dimension-lens"), "shape");
      assertCounterpoint(classNode(root, "counterpoint"), "both");
    });
  });

  await test("SiteFooter exact category/brand filters, two disclosures, safe Discord/community links", async () => {
    await withView("SiteFooter", {}, ({ root }) => {
      const categoryGroup = one(
        all(
          root,
          (node) =>
            node.type === "nav" &&
            node.props["aria-labelledby"] === "footer-categories",
        ),
        "footer category group",
      );
      const categoryLinks = tagged(categoryGroup, "a");
      assert.equal(categoryLinks.length, 10);
      categoryLinks.forEach((anchor, index) => {
        assertCatalog(
          anchor,
          { category: footerCategories[index].value },
          "footer_category",
        );
        assert.ok(visible(anchor).includes(footerCategories[index].label));
      });
      const brandLinks = tagged(classNode(root, "footer-brand-links"), "a");
      assert.equal(brandLinks.length, footerBrands.length);
      brandLinks.forEach((anchor, index) => {
        assertCatalog(
          anchor,
          { brand: footerBrands[index].value },
          "footer_brand",
        );
        assert.ok(visible(anchor).includes(footerBrands[index].label));
        assert.equal(
          new URL(anchor.props.href).searchParams.has("category"),
          false,
          "brand filter does not inherit a category",
        );
      });
      assertCatalog(classNode(root, "footer-cta"), {}, "footer_cta");
      const disclosures = directElements(
        classNode(root, "footer-disclosures"),
        "p",
      );
      assert.equal(disclosures.length, 2, "exactly two disclosure paragraphs");
      assert.equal(
        tagged(classNode(root, "footer-disclosures"), "p").length,
        2,
      );
      assert.match(visible(disclosures[0]), /independent, not a store/i);
      assert.match(visible(disclosures[0]), /not Sugargoo/i);
      assert.match(
        visible(disclosures[0]),
        /do not sell, take payments or approve refunds/i,
      );
      assert.match(
        visible(disclosures[0]),
        /conceptual, not products or order QC/i,
      );
      assert.match(
        visible(disclosures[1]),
        /links carry attribution and may benefit this site/i,
      );
      assert.match(
        visible(disclosures[1]),
        /Discord is for discussion, not official agent support/i,
      );
      const discordLinks = tagged(root, "a").filter(
        (anchor) => anchor.props.href === discord,
      );
      assert.equal(discordLinks.length, 2);
      discordLinks.forEach(assertCommunity);
      const safeLinks = assertProductLinksSafe(root);
      assert.equal(
        safeLinks.length,
        1 + footerCategories.length + footerBrands.length,
      );
    });
  });

  assert.equal(views.size, 0, "every mounted Vue app was unmounted");
  assert.equal(
    listeners.get("pointerdown")?.size ?? 0,
    0,
    "no document listener leaks",
  );
  assert.equal(listenerCalls.added.length, listenerCalls.removed.length);
  console.log(
    `\n${passed} interaction groups passed (real Vue renderer; no browser keyboard/layout claims).`,
  );
} finally {
  // Unmount even if an assertion or later setup fails, then remove all compiled
  // modules/wrappers through the shared harness's supported cleanup function.
  try {
    for (const view of views) {
      try {
        view.app.unmount();
      } finally {
        views.delete(view);
      }
    }
    await nextTick();
  } finally {
    try {
      await cleanup();
    } finally {
      if (originalDocument)
        Object.defineProperty(globalThis, "document", originalDocument);
      else delete globalThis.document;
    }
  }
}
