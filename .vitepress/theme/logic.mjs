const supportedCategories = new Set([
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
]);
const allowedCampaign = /^[a-z][a-z0-9_]{0,48}$/;
export function buildCatalogUrl(filters = {}, campaign = "article") {
  const url = new URL("https://productsite-8wf.pages.dev/");
  url.searchParams.set("view", "styles");
  url.searchParams.set("platform", "sugargoo");
  if (filters && typeof filters === "object") {
    if (supportedCategories.has(filters.category))
      url.searchParams.set("category", filters.category);
    if (
      typeof filters.brand === "string" &&
      filters.brand.length > 0 &&
      filters.brand.length < 80
    )
      url.searchParams.set("brand", filters.brand);
  }
  url.searchParams.set("utm_source", "sugargoo_2027_journal");
  url.searchParams.set("utm_medium", "referral");
  url.searchParams.set(
    "utm_campaign",
    typeof campaign === "string" && allowedCampaign.test(campaign)
      ? campaign
      : "article",
  );
  return url.href;
}
export function normalizeDimension(value) {
  return ["shape", "material", "colour"].includes(value) ? value : "shape";
}
export function normalizeView(value) {
  return ["both", "case", "counterpoint"].includes(value) ? value : "both";
}
