import { buildCatalogUrl } from "./logic.mjs";

export const siteName = "Sugargoo Spreadsheet 2027";
export const domain = "https://sugargoo-spreadsheet-2027.com";
export const discord = "https://discord.gg/jtc399kUQV";
export const productRel = "nofollow sponsored noopener noreferrer";
export const communityRel = "nofollow noopener noreferrer";
export const catalog = buildCatalogUrl;
export const artworks = {
  cover: "/images/cover.webp",
  silhouette: "/images/silhouette.webp",
  material: "/images/material.webp",
  colour: "/images/colour.webp",
};
export const footerCategories = [
  { label: "Shoes", value: "shoe" },
  { label: "Jackets", value: "jackets" },
  { label: "Hoodies & knitwear", value: "hoodies,sweaters" },
  { label: "T-shirts", value: "tees" },
  { label: "Shirts", value: "shirts" },
  { label: "Pants", value: "pants" },
  { label: "Shorts", value: "shorts" },
  { label: "Bags", value: "bags" },
  { label: "Accessories", value: "accessories" },
  { label: "Watches", value: "watches" },
];
export const footerBrands = [
  { label: "Nike", value: "nike" },
  { label: "adidas", value: "adidas" },
  { label: "Jordan", value: "jordan" },
  { label: "Off-White", value: "off-white" },
  { label: "Yeezy", value: "yeezy" },
  { label: "Moncler", value: "moncler" },
  { label: "The North Face", value: "the-north-face" },
  { label: "Carhartt", value: "carhartt" },
  { label: "Stone Island", value: "stone-island" },
  { label: "Corteiz", value: "corteiz" },
  { label: "Arc'teryx", value: "arc'teryx" },
  { label: "Canada Goose", value: "canada-goose" },
  { label: "Ralph Lauren", value: "ralph-lauren" },
  { label: "Lacoste", value: "lacoste" },
  { label: "Stüssy", value: "stüssy" },
  { label: "Chrome Hearts", value: "chrome-hearts" },
  { label: "Palm Angels", value: "palm-angels" },
  { label: "A Bathing Ape", value: "a-bathing-ape" },
  { label: "Maison Margiela", value: "maison-margiela" },
  { label: "Acne Studios", value: "acne-studios" },
  { label: "AMIRI", value: "amiri" },
  { label: "Burberry", value: "burberry" },
  { label: "Dior", value: "dior" },
  { label: "Prada", value: "prada" },
];
export const categories = footerCategories;
export const notes = [
  {
    id: "silhouette",
    kicker: "01 / SILHOUETTE NOTES",
    title: "Room is a design choice.",
    description:
      "Read the shoulder, length and balance before reaching for a bigger size.",
    href: "/notes/silhouette",
    image: artworks.silhouette,
    alt: "Original conceptual editorial of a sculptural navy overshirt and cream trousers",
    category: "jackets",
  },
  {
    id: "material",
    kicker: "02 / MATERIAL STORIES",
    title: "Texture changes the conversation.",
    description:
      "A closer look at structure, surface and the claims a photograph cannot prove.",
    href: "/notes/material",
    image: artworks.material,
    alt: "Original editorial study of navy knit, cobalt ripstop and lime mesh fabric",
    category: "hoodies,sweaters",
  },
  {
    id: "colour",
    kicker: "03 / COLOUR OBSERVATIONS",
    title: "One bright note. Or none.",
    description:
      "Contrast can be a useful direction, not a rule that every wardrobe must follow.",
    href: "/notes/colour",
    image: artworks.colour,
    alt: "Original editorial still life of cobalt, navy, ivory and lime fabrics",
    category: "accessories",
  },
];
export const dimensions = [
  {
    id: "shape",
    label: "Silhouette",
    number: "01",
    title: "Volume, with a point of view.",
    description:
      "Our 2027 watchlist: a generous shoulder balanced by an intentional hem, rather than simply sizing everything up.",
    cue: "Look for shoulder width, body length and how a sleeve falls.",
    question:
      "Does the extra room serve movement, proportion or just the photograph?",
    tradeoff:
      "A sculptural outline may be harder to layer beneath a narrow coat.",
    category: "jackets",
    linkLabel: "Explore jackets",
    href: "/notes/silhouette",
  },
  {
    id: "material",
    label: "Material",
    number: "02",
    title: "Let the surface do some work.",
    description:
      "Our 2027 watchlist: quieter shapes with a visible change of texture. This is an editorial direction, not a fibre-quality ranking.",
    cue: "Separate the weave you can see from composition and performance you must verify.",
    question:
      "Would this still interest you without an impressive fabric name?",
    tradeoff:
      "An interesting surface can need more careful washing or snag more easily.",
    category: "hoodies,sweaters",
    linkLabel: "Explore knitwear & layers",
    href: "/notes/material",
  },
  {
    id: "colour",
    label: "Colour",
    number: "03",
    title: "A little contrast goes a long way.",
    description:
      "Our 2027 watchlist: an inky base interrupted by a single brighter note. Choosing no accent is equally valid.",
    cue: "Compare the selected colour option in more than one photograph.",
    question: "Do you like the colour, or only the lighting around it?",
    tradeoff:
      "Screens and lighting can shift colour; an exact match is not guaranteed.",
    category: "accessories",
    linkLabel: "Explore accessories",
    href: "/notes/colour",
  },
];
export const faq = [
  {
    question: "What is Sugargoo Spreadsheet 2027?",
    answer:
      "An independent English-language design journal and navigation site. We discuss silhouette, material and colour, then link to a third-party product catalog with Sugargoo selected. We are not Sugargoo, do not sell products and do not take payments.",
  },
  {
    question: "Are the 2027 directions proven trends?",
    answer:
      "No. Our watchlist is an editorial hypothesis, not a sales forecast or a claim that a trend is universal. The topic notes separate sourced design and material background from our own interpretation.",
  },
  {
    question: "Is this an actual downloadable spreadsheet?",
    answer:
      "No downloadable sheet is offered here. The site name describes its product-discovery context. Browse the linked catalog by category, or read a design note before comparing individual listings.",
  },
  {
    question: "Are the editorial images real products or QC photos?",
    answer:
      "No. Our original conceptual images illustrate design ideas; they are not stock, listing evidence or warehouse QC. Check the corresponding catalog images where available, then inspect your own order’s warehouse photos before international dispatch.",
  },
  {
    question: "Why can the final cost differ from a listing price?",
    answer:
      "Item price and domestic delivery are only part of the total. International shipping is usually arranged after warehouse arrival; packaging, service fees, destination taxes and optional services can add costs. Compare the current terms before paying.",
  },
  {
    question: "Can the Discord community resolve an order issue?",
    answer:
      "The community can help with product-finding and discussion of after-sales experiences. It is not official Sugargoo support and cannot authorize refunds. Use the agent’s account support for order-specific action and keep personal and payment information private.",
  },
];
