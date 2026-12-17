# 材料融资分类依据库

本目录是 `china-frontier-tech-funding-radar` 后续材料融资事件分类的统一依据。新增融资事件、修订企业分类或更新网站统计时，必须先读取本目录，不得另建一套不一致的分类口径。

当前正式基准：**V7 365天滚动事件主表，2026-12-17**。V5及此前版本继续保留为历史基准。

## 目录

- `taxonomy/`：1207-V2正式分类节点、稳定分类ID、别名和新增节点记录。
- `rules/`：分类边界以及新增事件必须遵循的执行标准。
- `evidence/`：企业主营材料、经营范围、产品、政府资料及外部证据。
- `mappings/`：事件与分类节点的正式映射，包含primary和secondary映射。
- `datasets/`：网站当前读取的V7滚动365天事件主表及历史版本。
- `reviews/`：仍待分类、分类缺口及人工审核事项。
- `reports/`：历次调查、重新分类及多标签纠偏报告。
- `scripts/`：可重复生成V4、V5数据的脚本。

## 当前正式文件

- 事件主表：`datasets/MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V7.csv`
- 分类映射：`mappings/MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V7.csv`
- 完整分类库：`taxonomy/MATERIALS_TAXONOMY_1207_V2_FULL.csv`
- 材料分类树：`taxonomy/MATERIALS_TAXONOMY_1207_V2_MATERIAL.json`
- 企业调查证据：`evidence/MATERIALS_58_COMPANY_RESEARCH_EVIDENCE.csv`
- V5多标签审核：`evidence/MATERIALS_V5_MULTILABEL_CLASSIFICATION_AUDIT.csv`
- 剩余未分类：`reviews/MATERIALS_V5_REMAINING_UNCLASSIFIED.csv`
- 后续执行标准：`rules/FUTURE_EVENT_CLASSIFICATION_STANDARD.md`

## 当前口径

- 当前窗口为2025-12-18至2026-12-17，来源融资事件550起，按`stable_event_id`保持唯一。
- 材料维度已分类独立事件526起，待分类及边界待核验22起，明确排除2起。
- 图表事件分母548起；本轮新增21起事件已完成应用分类，其中18起同时完成材料家族分类。
- 材料维度允许多标签：同一事件涉及多个明确材料类别时，每个对应类别分别计1次。
- 多标签不会增加来源事件数、独立融资事件数或企业数，因此六大类别计数之和允许大于独立分类事件数。
- primary表示事件的主要材料路径；secondary表示同时成立、并计入对应类别统计的其他材料路径。

## 更新要求

每次新增融资事件后必须同步更新事件主表、映射表、证据表、待分类表和统计测试。不得只修改网页显示数字，不得修改已有`stable_event_id`、`company_id`或稳定`category_id`。

正式更新应生成新版本文件，不覆盖历史版本；网站数据源切换后必须运行材料页面测试和全站回归测试。
