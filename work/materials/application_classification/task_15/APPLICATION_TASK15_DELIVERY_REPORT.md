# APPLICATION TASK 15 DELIVERY REPORT

## Scope and result

Task 15 used `APPLICATION_OTHER_EVENTS_V6.csv` as a closed workset: 25 events, no new financing events and no re-review of the 533 already classified events.

- Newly confirmed: 2 events. 安蒙微球 is mapped to APP-15-02 with confidence B; 佰利联新材料 is mapped to APP-12-05 with confidence A.
- Newly provisional: 0 events.
- Remaining Other: 23 events, including 17 application-evidence gaps and 6 material-boundary cases.
- Final reconciliation: 506 confirmed + 29 provisional + 23 Other = 558.
- Active mappings: 601; multi-application events: 58.

## Taxonomy approval

Only the six nodes explicitly authorized in Task 15 were approved: APP-15, APP-15-01 through APP-15-04, and APP-12-05. The V4 taxonomy contains 316 nodes: 15 first-level, 64 second-level and 237 third-level; 304 nodes are approved. All prior V3 rows, including other historical pending nodes, remain byte-equivalent at the row level.

Approval did not create automatic event mappings. 卓微制造、国纳纳能、易飞得材料、上超材料 and 中科元贞 remain Other because current evidence does not prove the external platform or service behavior required by their proposed APP-15 nodes. This prevents APP-15 from becoming a renamed Other category.

## Remaining Other decisions

|Company|Status|Specific missing information or limitation|
|---|---|---|
|卓微制造|insufficient_evidence|APP-15-01已批准，但现有资料只证明企业自身开展原子级制造和新材料研发，未证明其为跨材料体系对外提供研发平台能力。|
|新泽熔创|pending_boundary|通讯设备、金属制品和机械研发经营范围并存，但未找到实际材料产品、牌号、项目或客户，证据仍不足。|
|燕源纳碳|insufficient_evidence|已核实石墨及碳素制品与碳纳米管提纯专利，但未披露产品面向电池、热管理、工业或其他具体应用。|
|国纳纳能|insufficient_evidence|中科院成果转化背景证明企业来源，但企业是开展纳米材料产业化的初创公司，未证明其对外提供通用研发平台服务。|
|湘潭众创智联|pending_boundary|公开资料以软件、智能硬件、可穿戴设备及电子专用材料研发经营范围为主，未证明实际材料业务，证据仍不足。|
|熵铜新材料|pending_boundary|经营范围覆盖大量材料类别但没有具体产品、产线、专利或客户项目，无法排除宽泛登记信息，证据仍不足。|
|乾丰新|pending_boundary|已确认专业技术服务及催化材料销售经营范围，但未找到实际材料服务项目或产品交付，证据仍不足。|
|乐禾医药|pending_boundary|企业名称指向医药，但公开材料仅有新材料研发等宽泛经营范围，未找到医药或材料产品，证据仍不足。|
|卓微制造|insufficient_evidence|同一企业另一轮融资；APP-15-01已批准，但仍缺少对外平台服务对象、项目或成果转化服务证据。|
|电创新材料|insufficient_evidence|此前碳纳米管资料属于其他企业，本次已明确排除该错误引用；仍未取得电创新材料自身产品、技术路线或客户行业证据。|
|帕若德|insufficient_evidence|已核实芳纶浆粕及预分散专利，但专利资料未明确其摩擦、密封、防护或其他终端应用，不能按材料通用途径推断。|
|易飞得材料|insufficient_evidence|企业专利证明多场耦合材料处理设备和加工技术，但尚未证明对外提供材料性能检测、表征或验证服务，不满足APP-15-03。|
|奥科丽新材|insufficient_evidence|仅确认高性能新材料研发定位，未取得具体材料产品、规格、专利用途或客户行业。|
|卓润新材料|insufficient_evidence|已核实PEEK产品，但PEEK同时覆盖汽车、医疗、增材制造和工业装备；缺少企业目标市场证据，不能选择节点。|
|上超材料|insufficient_evidence|公开资料仅有新材料技术研发和推广经营描述，未找到配方、工艺开发或解决方案交付项目，不满足APP-15-04。|
|中阜材料|insufficient_evidence|仅确认复合材料研发生产，未取得树脂体系、增强体、牌号或航空汽车等下游证据。|
|创益合盛|insufficient_evidence|已确认洁净煤转化和新型碳材料研发，但未证明产品是能源转换催化材料、储能材料或工业碳材料。|
|聚科优选|insufficient_evidence|已确认高熔体强度聚烯烃改性材料专利，但未披露汽车、包装、发泡或其他目标市场。|
|堇天材料|insufficient_evidence|已确认石墨烯材料销售，但未取得导热、导电、储能、涂层或复合增强等企业实际用途。|
|中科赛高|insufficient_evidence|已确认铂金催化剂研发制造，但铂金催化剂可服务多类化学反应；未取得企业具体目标工艺或客户行业。|
|中科元贞|insufficient_evidence|企业仅被核实为纳米微球材料研发主体；没有跨材料平台或对外研发服务证据，不能因终端用途未知归入APP-15-01。|
|航聚新材料|pending_boundary|仅取得出资设立和新材料行业记录，未找到实际产品、技术路线或客户，证据仍不足。|
|中科博能|insufficient_evidence|已确认碳纤维复合材料制品，但未取得航空、汽车、风电、增材制造或工业装备等具体终端证据。|

## Generic-material taxonomy review

No additional generic-material application node was proposed for approval. “Cross-industry theoretical use” and “unknown terminal use” are not application categories. A future proposal requires verifiable cross-industry sales, target-market product documentation, customer projects or a genuinely independent service business.

## Data and website

The website now reads V7 mappings and Other data plus the V4 taxonomy. Existing visual design, 30/90/365-day filters, application drill-down, provisional markers and event-level de-duplication remain unchanged. Material-dimension V5 data is byte-identical to the canonical files.

## Verification

- Materials-focused tests: 124 passed.
- Full test suite: 229 passed, with one existing Starlette deprecation warning.
- Closed-workset, taxonomy approval, set reconciliation, mapping, duplicate-pair, APP-15 boundary, V6 immutability and material-dimension checks passed.
