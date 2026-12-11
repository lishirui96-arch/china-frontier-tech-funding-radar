# APPLICATION TASK 14 DELIVERY REPORT

## Scope and result

Task 14 used `APPLICATION_OTHER_EVENTS_V5.csv` as a closed workset: 29 events, 28 companies, no new financing events. All 29 events received an individual evidence and classification decision.

- Newly confirmed: 3 events — 第一元素 (APP-03), 中钢联新 (APP-11-03), 秦港智材 (APP-11-04-04).
- Newly provisional: 1 event — 多肯新 (APP-08-04), confidence C and visibly marked pending further verification.
- Remaining Other: 25 events — 12 insufficient evidence, 7 pending taxonomy, 6 pending material-boundary evidence.
- Final reconciliation: 504 confirmed + 29 provisional + 25 Other = 558.
- Active mappings: 599; multi-application events: 58.

## Evidence controls

The three confirmed mappings use enterprise patent records that directly connect the company's material product to batteries, high-performance metal composite plate processing, or anti-corrosion coatings. The provisional mapping uses a product/customer-industry profile that consistently links specialty rubber compounds to automotive customers, but no original named-customer project was found; it is therefore not presented as verified commercialization.

No mapping was created from a material's generic theoretical uses. PEEK, graphene, titanium dioxide, platinum catalyst, carbon fibre composites and other multi-purpose products remain Other where the company's own downstream application could not be established.

## Taxonomy proposals

The formal V3 taxonomy remains unchanged at 310 nodes. Six proposals remain pending human approval: APP-15 “跨领域材料研发与产业技术服务”, four APP-15 second-level service nodes, and APP-12-05 “涂料、油墨与颜料应用材料”. Seven events remain Other pending this decision; proposal nodes were not written into active mappings.

## Boundary review

新泽熔创、湘潭众创智联、熵铜新材料、乾丰新、乐禾医药、航聚新材料 were reviewed separately. For each, public evidence still does not establish an actual material product or material-chain delivery. All six remain pending boundary review; none was deleted or recommended for exclusion, and the 558-event denominator is unchanged.

## Data and website

V6 mappings, Other and confidence review were generated while V5 files and the material-dimension V5 data remained byte-identical. The website reads V6 application data and retains its existing design, filters, drill-down and evidence display. The unified classification standard is stored at `classification_basis/application/APPLICATION_MAPPING_CLASSIFICATION_STANDARD.md`.

## Verification

- Materials-focused tests: 121 passed.
- Full test suite: 226 passed (one existing deprecation warning).
- Event-set, mapping, duplicate-pair, taxonomy, boundary, V5 immutability and material-dimension checks passed.
