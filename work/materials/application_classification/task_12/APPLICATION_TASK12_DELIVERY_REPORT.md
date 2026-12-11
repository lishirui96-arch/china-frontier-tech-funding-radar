# 任务十二交付报告

交付日期：2026-12-11

## 全量复核与最终审核

- 任务十一剩余104起Other事件全部纳入真实工作母集，按stable_event_id逐一复核；4个内部批次各26起，无遗漏、无重复。
- 新增联网记录：Bing RSS检索832条、直达访问1809次；360中文检索416条、直达访问557次。成功打开正文页面1233个，但新增结果未形成可批准的主体—材料产品—下游应用直接证据。
- 结合任务一至十一历史证据复核，正式批准7起事件、7条映射，均按现有approved父级节点承接：一级5起、二级2起。
- 其余97起继续保留Other：应用证据不足94起，taxonomy pending 3起；来源无法访问0起。未达到Other=0，原因是严格保留证据与节点审批门槛，而不是降低标准。
- 任务十二没有采集新的融资事件，没有批准待审批节点，也没有修改310节点正式分类树。

## 正式数据与网站

网站现在直接读取GitHub仓库中的正式应用数据源：

- `classification_basis/application/APPLICATION_TAXONOMY_V2.csv`
- `classification_basis/application/APPLICATION_EVENT_MAPPINGS_V4.csv`
- `classification_basis/application/APPLICATION_OTHER_EVENTS_V4.csv`
- `classification_basis/application/APPLICATION_DATA_VERSION.json`

| 指标 | 更新前 | 更新后 | 变化 |
|---|---:|---:|---:|
| 有效融资事件 | 558 | 558 | 0 |
| 已分类独立事件 | 454 | 461 | +7 |
| Other事件 | 104 | 97 | -7 |
| 有效应用映射 | 516 | 523 | +7 |
| 多应用事件 | 55 | 55 | 0 |
| 正式分类节点 | 310 | 310 | 0 |

对账关系：461 + 97 = 558。历史3组重复事件—分类节点组合原样保留，任务十二未新增重复组合。材料维度V5三个窗口的完整运行时输出与接入前备份完全一致。

## 验收

- 材料页面与统计专项测试：107 passed。
- 全量回归：212 passed；仅1条既有Starlette弃用警告。
- 30/90/365天 × 材料/应用六种组合、分类下钻、Other页、7起新增事件详情、多应用去重和正式数据源一致性全部通过。
- 本地材料页面：`http://127.0.0.1:8511/materials?window=365&dimension=application`。
- GitHub commit SHA与提交链接在完成main分支推送后于最终交付消息中提供。

任务十二到此停止，不继续采集新融资事件。
