import { defineConfig } from "vitepress";
import { domain, siteName, faq } from "./theme/site-data.js";
const description =
  "An independent Sugargoo 2027 journal on silhouette, fabric and colour, with practical design notes and clear routes to browse the product catalog.";
export const routePath = (relative) =>
  relative === "index.md"
    ? "/"
    : "/" + relative.replace(/(?:\/index)?\.md$/, "").replace(/\/$/, "");
export default defineConfig({
  title: "Sugargoo Spreadsheet 2027 — Design Notes & Finds",
  titleTemplate: false,
  description,
  lang: "en",
  cleanUrls: true,
  appearance: false,
  lastUpdated: false,
  srcExclude: [
    "README.md",
    "plan.md",
    "TODO.md",
    "research-notes.md",
    "ASSET-SOURCES.md",
    "scripts/**",
  ],
  head: [
    ["link", { rel: "icon", type: "image/png", href: "/favicon.png" }],
    ["link", { rel: "apple-touch-icon", href: "/favicon.png" }],
    [
      "link",
      {
        rel: "preload",
        href: "/fonts/manrope-400.ttf",
        as: "font",
        type: "font/ttf",
        crossorigin: "",
      },
    ],
    ["meta", { name: "theme-color", content: "#101b31" }],
    [
      "meta",
      {
        name: "keywords",
        content:
          "Sugargoo Spreadsheet 2027, Sugargoo finds, silhouette, fabric, colour, design journal",
      },
    ],
    ["meta", { property: "og:site_name", content: siteName }],
    ["meta", { property: "og:locale", content: "en_GB" }],
    [
      "meta",
      { property: "og:image", content: domain + "/images/journal-mark.png" },
    ],
    [
      "meta",
      {
        property: "og:image:alt",
        content:
          "Independent Sugargoo Spreadsheet 2027 three-strip journal mark",
      },
    ],
    ["meta", { name: "twitter:card", content: "summary" }],
    [
      "meta",
      { name: "twitter:image", content: domain + "/images/journal-mark.png" },
    ],
  ],
  transformHead({ pageData, title, description: fallback }) {
    if (pageData.isNotFound || pageData.relativePath === "404.md")
      return [["meta", { name: "robots", content: "noindex, follow" }]];
    const path = routePath(pageData.relativePath),
      url = domain + path,
      desc = pageData.frontmatter.description || fallback || description;
    const head = [
      ["link", { rel: "canonical", href: url }],
      [
        "meta",
        { property: "og:type", content: path === "/" ? "website" : "article" },
      ],
      ["meta", { property: "og:title", content: title }],
      ["meta", { property: "og:description", content: desc }],
      ["meta", { property: "og:url", content: url }],
      ["meta", { name: "twitter:title", content: title }],
      ["meta", { name: "twitter:description", content: desc }],
    ];
    if (path === "/") {
      head.push([
        "meta",
        {
          name: "google-site-verification",
          content: "7a3E-SOTCWDOclRmexuS0R0ESuO57eoLfc9DrK-4GRM",
        },
      ]);
    }
    const schema =
      path === "/"
        ? {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            mainEntity: faq.map(({ question, answer }) => ({
              "@type": "Question",
              name: question,
              acceptedAnswer: { "@type": "Answer", text: answer },
            })),
          }
        : {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            itemListElement: [
              {
                "@type": "ListItem",
                position: 1,
                name: siteName,
                item: domain + "/",
              },
              {
                "@type": "ListItem",
                position: 2,
                name: pageData.frontmatter.breadcrumb || pageData.title,
                item: url,
              },
            ],
          };
    head.push([
      "script",
      { type: "application/ld+json" },
      JSON.stringify(schema).replace(/</g, "\\u003c"),
    ]);
    return head;
  },
  transformHtml(html, id) {
    if (!id.endsWith("404.html")) return html;
    return html.replace(
      "</body>",
      '<noscript><main><h1>Page not found</h1><p>This page does not exist. Browse the journal from the homepage.</p><a href="/">Return home</a></main></noscript></body>',
    );
  },
  sitemap: { hostname: domain },
  markdown: { externalLinks: { target: "_blank", rel: "noopener noreferrer" } },
  vite: {
    server: {
      host: "0.0.0.0",
      port: 3000,
      strictPort: true,
      allowedHosts: true,
    },
  },
});
