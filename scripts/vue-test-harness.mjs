import { readFile, writeFile, unlink } from "node:fs/promises";
import { createRenderer } from "vue";
import { parse, compileScript } from "vue/compiler-sfc";
// Minimal DOM identities used by Vue's native v-model directive, not a browser.
globalThis.Document = class Document {};
globalThis.ShadowRoot = class ShadowRoot {};
function element(type) {
  return {
    type,
    props: {},
    style: {},
    children: [],
    parent: null,
    text: "",
    open: false,
    value: "",
    checked: false,
    get options() {
      return this.children.filter((n) => n.type === "option");
    },
    getRootNode() {
      return { activeElement: null };
    },
    addEventListener() {},
    removeEventListener() {},
    showModal() {
      this.open = true;
    },
    close() {
      this.open = false;
      this.props.onClose?.();
    },
    focus() {
      this.focused = true;
    },
  };
}
const renderer = createRenderer({
  createElement: element,
  createText: (text) => ({ ...element("#text"), text }),
  createComment: (text) => ({ ...element("#comment"), text }),
  setText: (node, text) => {
    node.text = text;
  },
  setElementText: (node, text) => {
    node.text = text;
    node.children = [];
    if (node.type === "option") node.value = text;
  },
  patchProp: (node, key, previous, next) => {
    node.props[key] = next;
    if (key === "value") {
      node.value = next;
      node._value = next;
    }
  },
  insert(node, parent, anchor = null) {
    if (node.parent)
      node.parent.children.splice(node.parent.children.indexOf(node), 1);
    node.parent = parent;
    const index = anchor ? parent.children.indexOf(anchor) : -1;
    if (index < 0) parent.children.push(node);
    else parent.children.splice(index, 0, node);
  },
  remove(node) {
    if (node.parent)
      node.parent.children.splice(node.parent.children.indexOf(node), 1);
  },
  parentNode: (node) => node.parent,
  nextSibling: (node) =>
    node.parent?.children[node.parent.children.indexOf(node) + 1] ?? null,
});
function find(node, predicate) {
  return [
    node,
    ...node.children.flatMap((child) => find(child, predicate)),
  ].filter(predicate);
}
function text(node) {
  // Vue's structural comments are not part of an element's visible text.
  if (node.type === "#comment") return "";
  return node.text + node.children.map(text).join(" ");
}
const temps = new Set();
async function compile(name) {
  const source = new URL(
    "../.vitepress/theme/" + name + ".vue",
    import.meta.url,
  );
  const temporary = new URL(
    "../.vitepress/theme/.check-" + name + ".mjs",
    import.meta.url,
  );
  if (temps.has(temporary.href)) return temporary;
  temps.add(temporary.href);
  const { descriptor } = parse(await readFile(source, "utf8"));
  let content = compileScript(descriptor, {
    id: "check-" + name,
    inlineTemplate: true,
    // Keep an inspectable node tree in this non-DOM renderer, including large
    // static homepage sections. Production compilation retains its optimizations.
    templateOptions: { compilerOptions: { hoistStatic: false } },
  }).content;
  const imports = [...content.matchAll(/from ["']\.\/([^"']+)\.vue["']/g)];
  for (const entry of imports) {
    await compile(entry[1]);
    content = content.replace(entry[0], `from './.check-${entry[1]}.mjs'`);
  }
  await writeFile(temporary, content);
  return temporary;
}
async function mount(name, props = {}) {
  const component = (await import((await compile(name)).href)).default;
  const root = element("root");
  const app = renderer.createApp(component, props);
  app.mount(root);
  return { root, app };
}
function buttons(view, predicate = () => true) {
  return find(view.root, (n) => n.type === "button" && predicate(n));
}
function inputs(view) {
  return find(view.root, (n) => n.type === "input");
}
function setInput(node, value) {
  node.props["onUpdate:modelValue"](value);
}

export { find, text, mount, buttons, inputs, setInput, temps };
export async function cleanup() {
  await Promise.all([...temps].map((path) => unlink(new URL(path))));
}
