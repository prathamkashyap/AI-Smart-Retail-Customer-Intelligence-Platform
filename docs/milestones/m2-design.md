# M2 design — genuine product vision and visual search (M2a output)

Status: **awaiting owner approval** of category mapping, split threshold/gates,
and target Render plan before M2b (Stage 4) begins. All M2 work remains
uncommitted.

Dataset: Amazon Berkeley Objects (ABO), CC BY 4.0 — attribution to Amazon.com
and the dataset authors required wherever images/metadata are displayed.
Listing metadata acquired 2026-12-06 outside Git at
`~/Library/Application Support/SmartRetail/abo-audit-20261206/`
(`abo-listings.tar`, 83 MiB, SHA-256
`b7f7ceacb328fa5ab6e143b88e1f948443a877cfc95b67ff09c8ebabd50644e3`, recorded in
`audit_results.json`;
16 `listings_*.json.gz` shards, 147,702 listings).

## 1. Category mapping (proposed)

ABO `product_type` is a controlled English vocabulary (576 values) but has
almost no apparel vocabulary; `node` hierarchies are localized per marketplace.
Mapping therefore uses `product_type` primarily and `node` paths secondarily.
Items matching no rule are excluded, never forced into a class.

| Target category | Inclusion rule (summary) | Listings | Variant groups | Groups w/ 2+ imgs |
|---|---|---|---|---|
| Shoes | `product_type` ∈ {SHOES, BOOT, SANDAL, TECHNICAL_SPORT_SHOE} | 16,856 | 4,889 | 4,791 |
| Clothes | apparel department root (Women/Men + localized) AND clothing node segment (Clothing/Ropa/Kleding + sportswear/ethnic/swimwear nodes), or apparel `product_type` (SALWAR_SUIT_SET, LEHENGA_CHOLI_SET, LEOTARD, OVERALLS, NECKTIE, TRACK_SUIT, SUSPENDER, WAIST_CINCHER) | 2,628 | 1,098 | 985 |
| Electronics | `product_type` in device set (phones, computers/components, audio, cameras/camcorders, TV/video, printers/scanners, networking, smart-home/security, wearables WATCH) — **devices only** | 1,355 | 934 | 790 |
| Groceries | `product_type` = GROCERY or food/beverage consumable types ( pantry, snacks, dairy, meat, produce, beverages, condiments, baking ) | 9,538 | 6,842 | 6,280 |
| Bags | `product_type` ∈ {HANDBAG, BACKPACK, LUGGAGE, SUITCASE, TOTE_BAG, BAG, CARRYING_CASE_OR_BAG, CE_CARRYING_CASE_OR_BAG, GOLF_CLUB_BAG} + bag-like nodes | 1,934 | 1,477 | 1,400 |

All five categories **exceed the proposed 300 distinct-group threshold**.
2,193 listings match more than one category (multi-label); for M2b each
listing is assigned to exactly one category by a deterministic precedence
order (documented in the split manifest) to keep classes disjoint.

### Ambiguous / excluded (do not force into a class)

- **CELLULAR_PHONE_CASE — 64,853 listings (43.9% of ABO).** Phone cases are
  accessories, not electronics devices. Excluded from Electronics; the largest
  single `product_type` in the dataset. Mapping "Mobiles & Accessories" nodes
  naively would produce a category that is ~99% cases — rejected.
- **Electronics accessories — 66,879 listings** excluded: cases, covers,
  mounts, stands, chargers, cables, adapters, batteries, power banks, printer
  ink, camera bags/lenses/tripods, remote controls, vehicle electronics
  accessories.
- **Bags ambiguous — 860 listings** excluded pending decision: WALLET (176),
  CAMERA_BAGS_AND_CASES (30), STORAGE_BAG (114), FOOD_STORAGE_BAG (28),
  WASTE_BAG (165), SLEEPING_BAG (9), PUNCHING_BAG (3), plus diaper/gym bags.
  Proposal: keep them out of "Bags" (retail-demo Bags = fashion/luggage bags);
  revisit if a category falls short — it does not.
- **Apparel coverage caveat:** ABO is furniture/home-skewed; apparel exists
  mainly under localized department nodes. Clothes = 1,098 groups clears the
  threshold but is the thinnest category; garment-level granularity (dresses
  vs tops) is not available as `product_type`, so Clothes stays a single class.
- Grocery includes `amazon.in` pantry staples and fresh/primenow/Whole Foods
  domains; it is a general grocery class, not a produce-only class.

## 2. Variant grouping and split protocol

`item_id` is **not** unique across marketplaces: 1,932 IDs appear under >1 of
34 `domain_name` values (e.g. `amazon.ca` + `amazon.it`). Cross-marketplace
re-listings are the same product.

Variant group = union-find over listings merged by:

1. identical `item_id` (cross-marketplace duplicates);
2. identical image ID (`main_image_id` ∪ `other_image_id`) shared by ≤8
   listings (cap prevents placeholder-image over-merging);
3. identical normalized `model_number` (lowercased, whitespace-collapsed)
   when length ≥4, not in a generic-value blocklist, and shared by ≤60
   listings.

Result: 147,702 listings → **108,652 variant groups** overall. Per-category
group counts above. Near-duplicate *images* (different IDs, same photo) cannot
be detected from metadata alone; M2b adds a perceptual-hash (pHash) merge pass
on extracted `abo-images-small` images before finalizing groups, and the
manifest records both grouping stages.

Split (M2b, seeded): group-level train/validation/test (proposed 70/15/15,
seed recorded). Classification: test items are unseen groups, categories
known. Retrieval: for held-out groups with ≥2 distinct images, one image →
gallery, a different image → query; only identical image IDs are excluded,
never the whole group. Unknown detection: out-of-scope `product_type`s set
the rejection threshold on validation; different out-of-scope types test it.

## 3. Artifact storage and checksums

- All raw data and derived artifacts stay **outside Git** under
  `~/Library/Application Support/SmartRetail/` (0700 parent). The listings
  audit directory is `abo-audit-20261206/`; M2b will add `abo-images-small/`
  extraction limited to manifest-listed images only.
- Trained artifacts live under ignored `app/models/` with paths + SHA-256 in
  environment config (never `VITE_*`), per `docs/models/vision-m2.md`:
  MobileNetV3-Small backbone state dict, ONNX export, catalog index `.npz`,
  catalog manifest `.json` (`format_version: 1`, preprocessing
  `rgb-224-imagenet-v1`, model checksum).
- Split manifest (JSON) + its SHA-256 committed under `docs/` or recorded in
  `docs/milestones/`; it contains IDs and counts only, no images.
- PyTorch only in a training requirements file; serving is ONNX Runtime.
  torch/ONNX parity test required.

## 4. M2b gates (from roadmap, unchanged)

| Gate | Requirement |
|---|---|
| Baseline (primary) | Final macro-F1 above retrained HSV+logistic-regression baseline on the same test split |
| Guardrails (proposed) | Accuracy not lower; no class recall >5 pts below baseline |
| Latency | Image inference p95 < 500 ms, warmed end-to-end API, concurrency 1, under target plan limits (local ARM container approximates Render only) |
| Runtime | ONNX serving within 512 MB |
| Reproducibility | Clean env obtains exact model + index by checksum |
| Regression | Backend tests incl. PostgreSQL, lint, build, Playwright, M0/M1 security checks pass |
| Claims | README states only measured results; ABO attribution shown with images |

## 5. Runtime plan assumptions (Render)

- Target: **Render Free** (0.1 CPU / 512 MB) as default; **Starter**
  (0.5 CPU / 512 MB) is the fallback if Free cannot hold ONNX Runtime +
  catalog index in memory or misses the latency gate. Current plan figures
  must be re-confirmed on render.com before Stage 8 provisioning.
- Catalog index is file-based inside the service; images are never served
  from the backend — the UI shows ABO attribution text and links, matching
  CC BY 4.0.
- No Redis/Kafka/extra services. PostgreSQL only if M4 persistence requires
  it (separate decision at Stage 8).
- Cold start vs warmed latency reported separately; spin-down on Free tier
  means cold-start numbers will dominate — recorded, not hidden.

## 6. Open decisions for owner

1. Approve the five-category mapping above (incl. Electronics = devices only,
   Bags excludes wallets/storage bags, Clothes single class).
2. Approve 300 distinct groups/category threshold — all categories pass
   (min: Clothes 1,098).
3. Approve split protocol (group union-find rules, 70/15/15 seeded split,
   pHash second pass in M2b).
4. Choose target Render plan: Free vs Starter.
5. Confirm ~3 GiB `abo-images-small.tar` download in M2b is acceptable
   (disk: 37 GiB free at audit time).
