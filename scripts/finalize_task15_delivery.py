from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "classification_basis" / "application"
TASK14 = ROOT / "work" / "materials" / "application_classification" / "task_14"
TASK = ROOT / "work" / "materials" / "application_classification" / "task_15"
DATE = "2026-12-11"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict[str, str]], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0])
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


TAXONOMY_ADDITIONS = [
    {
        "taxonomy_dimension": "application", "category_id": "APP-15", "parent_id": "",
        "category_level": "1", "category_name": "跨领域材料研发与产业技术服务",
        "category_path": "跨领域材料研发与产业技术服务", "display_order": "15",
        "source_version": "task15_v4", "website_status": "formal", "approval_status": "approved",
    },
    {
        "taxonomy_dimension": "application", "category_id": "APP-15-01", "parent_id": "APP-15",
        "category_level": "2", "category_name": "通用材料研发平台",
        "category_path": "跨领域材料研发与产业技术服务 > 通用材料研发平台", "display_order": "1",
        "source_version": "task15_v4", "website_status": "formal", "approval_status": "approved",
    },
    {
        "taxonomy_dimension": "application", "category_id": "APP-15-02", "parent_id": "APP-15",
        "category_level": "2", "category_name": "材料中试与产业化服务",
        "category_path": "跨领域材料研发与产业技术服务 > 材料中试与产业化服务", "display_order": "2",
        "source_version": "task15_v4", "website_status": "formal", "approval_status": "approved",
    },
    {
        "taxonomy_dimension": "application", "category_id": "APP-15-03", "parent_id": "APP-15",
        "category_level": "2", "category_name": "材料检测与表征",
        "category_path": "跨领域材料研发与产业技术服务 > 材料检测与表征", "display_order": "3",
        "source_version": "task15_v4", "website_status": "formal", "approval_status": "approved",
    },
    {
        "taxonomy_dimension": "application", "category_id": "APP-15-04", "parent_id": "APP-15",
        "category_level": "2", "category_name": "材料技术开发与解决方案",
        "category_path": "跨领域材料研发与产业技术服务 > 材料技术开发与解决方案", "display_order": "4",
        "source_version": "task15_v4", "website_status": "formal", "approval_status": "approved",
    },
    {
        "taxonomy_dimension": "application", "category_id": "APP-12-05", "parent_id": "APP-12",
        "category_level": "2", "category_name": "涂料、油墨与颜料应用材料",
        "category_path": "功能薄膜与表面工程材料 > 涂料、油墨与颜料应用材料", "display_order": "5",
        "source_version": "task15_v4", "website_status": "formal", "approval_status": "approved",
    },
]


APPROVAL_DEFINITIONS = {
    "APP-15": (
        "面向多个材料门类、且无法由单一终端应用节点承接的独立研发、中试、检测与技术解决方案业务。",
        "仅承接已核实的跨领域平台或服务业务；有明确下游行业时使用行业节点，不承接用途未知的材料制造企业。",
    ),
    "APP-15-01": (
        "跨材料体系开展研发或成果转化、无单一主导终端行业，并对外提供平台能力的机构。",
        "排除只研发或制造自有单一材料、只具宽泛经营范围、没有对外平台服务证据的企业。",
    ),
    "APP-15-02": (
        "提供概念验证、中试熟化、原型制造和成果产业化的材料服务平台。",
        "需有中试设施或公开服务内容；排除只拥有自用试验线的制造企业。",
    ),
    "APP-15-03": (
        "跨行业提供材料性能检测、表征和验证服务。",
        "需证明对外检测或表征服务；排除只销售仪器、加工设备或仅在经营范围出现检测的企业。",
    ),
    "APP-15-04": (
        "跨行业提供材料配方、工艺开发、技术推广与综合解决方案。",
        "需有可核实的技术开发或解决方案交付；有明确下游行业时使用该行业节点。",
    ),
    "APP-12-05": (
        "服务涂料、油墨、塑料着色与颜料体系的功能粉体和配方材料。",
        "承接颜填料及配方材料；排除APP-12-04所承接的成品涂层、镀层与表面处理工程。",
    ),
}


MAPPING_DECISIONS = {
    "31acd606-3103-5be4-9a7e-9e060fc9b1fc": {
        "category_id": "APP-15-02", "confidence": "B", "basis": "industry_chain_application",
        "stage": "R&D", "role": "material_research", "evidence_level": "B",
        "url": "https://m.pedaily.cn/vc/company/904881.html",
        "excerpt": "四川微流控科技有限公司即成都高新区先进微球材料中试平台，公开提供概念验证、技术二次开发、原型制造、产品性能测评、中试熟化和成果转化服务。",
        "reason": "企业身份、平台设施定位和对外中试服务内容均已核实，符合APP-15-02的纳入条件。",
    },
    "c48804c9-62f8-51f7-a6b3-29ddd46b60bd": {
        "category_id": "APP-12-05", "confidence": "A", "basis": "direct_application",
        "stage": "commercialized_application", "role": "material_manufacturer", "evidence_level": "A",
        "url": "https://www.lomonbillions.com/product",
        "excerpt": "龙佰集团官方产品页明确说明钛白粉广泛用于涂料、塑料、油墨等，并列出氯化法钛白粉牌号及室内外建筑涂料、工业涂料、工程塑料、表印和里印油墨等应用。",
        "reason": "历史资料已核实河南佰利联新材料的氯化法钛白粉产线；集团官方产品页直接披露钛白粉牌号和目标应用，符合APP-12-05。",
    },
}


REVIEW_OVERRIDES = {
    "c53af44c-d99c-5c71-8336-2fc272f31cf8": (
        "insufficient_evidence", "D", "APP-15-01已批准，但现有资料只证明企业自身开展原子级制造和新材料研发，未证明其为跨材料体系对外提供研发平台能力。",
    ),
    "d71b071d-8be4-52d8-954d-6efb96132549": (
        "insufficient_evidence", "D", "同一企业另一轮融资；APP-15-01已批准，但仍缺少对外平台服务对象、项目或成果转化服务证据。",
    ),
    "f1f759e0-b202-5de6-bef4-7f19d46203cf": (
        "insufficient_evidence", "D", "中科院成果转化背景证明企业来源，但企业是开展纳米材料产业化的初创公司，未证明其对外提供通用研发平台服务。",
    ),
    "de12cf6c-9259-5457-871f-214a4965a5bb": (
        "insufficient_evidence", "D", "企业专利证明多场耦合材料处理设备和加工技术，但尚未证明对外提供材料性能检测、表征或验证服务，不满足APP-15-03。",
    ),
    "0a85aae3-b0c5-53b3-b525-983375f1ab19": (
        "insufficient_evidence", "D", "公开资料仅有新材料技术研发和推广经营描述，未找到配方、工艺开发或解决方案交付项目，不满足APP-15-04。",
    ),
    "389194c8-fde3-51c4-9d2c-888d347b804f": (
        "insufficient_evidence", "D", "企业仅被核实为纳米微球材料研发主体；没有跨材料平台或对外研发服务证据，不能因终端用途未知归入APP-15-01。",
    ),
    "9a0e713a-fad6-5314-9617-b941c55cfa2c": (
        "insufficient_evidence", "D", "此前碳纳米管资料属于其他企业，本次已明确排除该错误引用；仍未取得电创新材料自身产品、技术路线或客户行业证据。",
    ),
}


def build_mapping(event: dict[str, str], node: dict[str, str], decision: dict[str, str], fields: list[str]) -> dict[str, str]:
    row = {field: "" for field in fields}
    row.update({
        "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
        "company": event["company"], "event_date": event["date"], "round": event["round"],
        "category_id": node["category_id"], "category_name": node["category_name"],
        "category_path": node["category_path"], "category_level": node["category_level"],
        "mapping_type": "primary", "primary_or_secondary": "primary",
        "mapping_status": "formal_classified", "display_active": "yes", "candidate_scope": "task_15",
        "source_task": "task_15", "application_stage": decision["stage"],
        "evidence_url": decision["url"], "evidence_title": "企业产品或服务应用证据",
        "evidence_excerpt": decision["excerpt"], "evidence_level": decision["evidence_level"],
        "review_decision": "approved", "audit_status": "approved", "audit_reason": decision["reason"],
        "primary_pending_confirmation": "no", "company_name": event["company"],
        "application_product": event["core_product"], "downstream_application": node["category_name"],
        "evidence_date": DATE, "review_status": "approved", "classification_reason": decision["reason"],
        "classification_confidence": decision["confidence"], "classification_basis_type": decision["basis"],
        "verification_status": "confirmed_classification", "provisional_classification": "no",
        "inference_reason": "", "business_role": decision["role"],
    })
    return row


def main() -> None:
    TASK.mkdir(parents=True, exist_ok=True)
    taxonomy_v3 = read_csv(APP / "APPLICATION_TAXONOMY_V3.csv")
    mappings_v6 = read_csv(APP / "APPLICATION_EVENT_MAPPINGS_V6.csv")
    other_v6 = read_csv(APP / "APPLICATION_OTHER_EVENTS_V6.csv")
    confidence_v6 = read_csv(APP / "APPLICATION_CONFIDENCE_REVIEW_V6.csv")
    task14_review = read_csv(TASK14 / "APPLICATION_TASK14_29_EVENT_REVIEW.csv")
    task14_by_id = {row["stable_event_id"]: row for row in task14_review}
    assert len(other_v6) == 25 and len({row["company_id"] for row in other_v6}) == 24

    taxonomy_v4 = taxonomy_v3 + TAXONOMY_ADDITIONS
    taxonomy_by_id = {row["category_id"]: row for row in taxonomy_v4}
    assert len(taxonomy_by_id) == 316
    assert Counter(row["category_level"] for row in taxonomy_v4) == {"1": 15, "2": 64, "3": 237}
    assert sum(row["approval_status"] == "approved" for row in taxonomy_v4) == 304

    mapping_fields = list(mappings_v6[0])
    other_by_id = {row["stable_event_id"]: row for row in other_v6}
    new_mappings = [
        build_mapping(other_by_id[event_id], taxonomy_by_id[decision["category_id"]], decision, mapping_fields)
        for event_id, decision in MAPPING_DECISIONS.items()
    ]
    mappings_v7 = mappings_v6 + new_mappings
    remaining = [row for row in other_v6 if row["stable_event_id"] not in MAPPING_DECISIONS]
    for row in remaining:
        override = REVIEW_OVERRIDES.get(row["stable_event_id"])
        if override:
            row["unclassified_reason_code"] = override[0].upper()
            row["unclassified_reason"] = override[2]

    review_rows: list[dict[str, str]] = []
    for sequence, event in enumerate(other_v6, 1):
        event_id = event["stable_event_id"]
        prior = task14_by_id[event_id]
        decision = MAPPING_DECISIONS.get(event_id)
        override = REVIEW_OVERRIDES.get(event_id)
        if decision:
            node = taxonomy_by_id[decision["category_id"]]
            status = "confirmed_classification"
            confidence = decision["confidence"]
            category_id = node["category_id"]
            category_path = node["category_path"]
            evidence_url = decision["url"]
            evidence_excerpt = decision["excerpt"]
            final_reason = decision["reason"]
            basis = decision["basis"]
        else:
            status = override[0] if override else prior["verification_status"]
            confidence = override[1] if override else "D"
            category_id = ""
            category_path = ""
            evidence_url = prior["evidence_url"]
            evidence_excerpt = prior["evidence_excerpt"]
            final_reason = override[2] if override else prior["final_reason"]
            basis = "insufficient"
        review_rows.append({
            "sequence": str(sequence), "stable_event_id": event_id, "company_id": event["company_id"],
            "company": event["company"], "company_full": event["company_full"], "event_date": event["date"],
            "prior_task14_status": prior["verification_status"], "known_product_or_service": event["core_product"],
            "targeted_review": "复用任务十四证据，按已批准节点的纳入与排除边界重新审核；仅在发现产品级原始证据时补证。",
            "evidence_url": evidence_url, "evidence_excerpt": evidence_excerpt,
            "approved_category_id": category_id, "approved_category_path": category_path,
            "classification_confidence": confidence, "classification_basis_type": basis,
            "verification_status": status, "business_role": (decision or {}).get("role") or prior["business_role"],
            "final_reason": final_reason, "completed_date": DATE,
        })

    confidence_by_id = {row["stable_event_id"]: dict(row) for row in confidence_v6}
    for event_id, decision in MAPPING_DECISIONS.items():
        confidence_by_id[event_id].update({
            "verification_status": "confirmed_classification", "classification_confidence": decision["confidence"],
            "category_ids": decision["category_id"], "mapping_count": "1",
            "classification_basis_types": decision["basis"], "business_role": decision["role"],
            "review_source": "task_15",
        })
    for row in remaining:
        review = next(item for item in review_rows if item["stable_event_id"] == row["stable_event_id"])
        confidence_by_id[row["stable_event_id"]].update({
            "verification_status": review["verification_status"], "classification_confidence": "D",
            "category_ids": "", "mapping_count": "0", "classification_basis_types": "insufficient",
            "business_role": review["business_role"], "review_source": "task_15",
        })
    confidence_v7 = list(confidence_by_id.values())

    active = [row for row in mappings_v7 if row["display_active"] == "yes"]
    counts = Counter(row["stable_event_id"] for row in active)
    confirmed_ids = {row["stable_event_id"] for row in active if row["verification_status"] == "confirmed_classification"}
    provisional_ids = {row["stable_event_id"] for row in active if row["verification_status"] == "provisional_classification"}
    other_ids = {row["stable_event_id"] for row in remaining}
    assert (len(confirmed_ids), len(provisional_ids), len(other_ids)) == (506, 29, 23)
    assert not (confirmed_ids & provisional_ids or confirmed_ids & other_ids or provisional_ids & other_ids)
    assert len(confirmed_ids | provisional_ids | other_ids) == 558
    assert len(active) == 601 and sum(value > 1 for value in counts.values()) == 58

    approval_rows = []
    for node in TAXONOMY_ADDITIONS:
        definition, boundary = APPROVAL_DEFINITIONS[node["category_id"]]
        approval_rows.append({
            "category_id": node["category_id"], "category_name": node["category_name"],
            "parent_id": node["parent_id"], "category_level": node["category_level"],
            "business_definition": definition, "inclusion_and_exclusion_boundary": boundary,
            "duplicate_review": "passed_no_duplicate_conflict",
            "approval_status": "approved", "approval_basis": "task_15_explicit_user_authorization",
            "approved_date": DATE, "other_historical_nodes_changed": "no",
        })

    write_csv(APP / "APPLICATION_TAXONOMY_V4.csv", taxonomy_v4, list(taxonomy_v3[0]))
    write_csv(APP / "APPLICATION_TAXONOMY_APPROVAL_RECORD.csv", approval_rows)
    write_csv(APP / "APPLICATION_EVENT_MAPPINGS_V7.csv", mappings_v7, mapping_fields)
    write_csv(APP / "APPLICATION_OTHER_EVENTS_V7.csv", remaining, list(other_v6[0]))
    write_csv(APP / "APPLICATION_CONFIDENCE_REVIEW_V7.csv", confidence_v7, list(confidence_v6[0]))
    write_csv(TASK / "APPLICATION_TASK15_25_EVENT_REVIEW.csv", review_rows)
    write_csv(TASK / "APPLICATION_TASK15_NEW_MAPPINGS.csv", new_mappings, mapping_fields)
    write_csv(TASK / "APPLICATION_TASK15_REMAINING_OTHER.csv", remaining, list(other_v6[0]))
    write_csv(TASK / "APPLICATION_TASK15_RECONCILIATION.csv", [
        {"metric": "effective_events", "before": "558", "after": "558", "delta": "0"},
        {"metric": "confirmed_classified_events", "before": "504", "after": "506", "delta": "2"},
        {"metric": "provisional_classified_events", "before": "29", "after": "29", "delta": "0"},
        {"metric": "other_events", "before": "25", "after": "23", "delta": "-2"},
        {"metric": "active_mappings", "before": "599", "after": "601", "delta": "2"},
        {"metric": "multi_application_events", "before": "58", "after": "58", "delta": "0"},
        {"metric": "taxonomy_nodes", "before": "310", "after": "316", "delta": "6"},
        {"metric": "approved_taxonomy_nodes", "before": "298", "after": "304", "delta": "6"},
    ])
    write_csv(TASK / "APPLICATION_TASK15_TAXONOMY_GAP_REVIEW.csv", [{
        "topic": "通用型材料应用类别", "decision": "not_proposed_for_approval",
        "reason": "仅知道材料跨行业可用或终端用途未知，不构成应用分类。只有企业公开证明跨行业平台或服务业务时才使用APP-15；通用材料制造企业继续等待企业目标市场证据。",
        "future_reconsideration_condition": "出现可验证的跨行业销售结构、产品目录目标市场、客户项目或独立产业服务业务后，再评估是否需要新增具有独立业务含义的节点。",
    }])

    version = {
        "version": "task15-v7", "published_date": DATE, "effective_events": 558,
        "confirmed_classified_events": 506, "provisional_classified_events": 29,
        "other_events": 23, "active_mappings": 601, "multi_application_events": 58,
        "taxonomy_nodes": 316, "approved_taxonomy_nodes": 304,
        "taxonomy_levels": {"level_1": 15, "level_2": 64, "level_3": 237},
        "source_task": "work/materials/application_classification/task_15",
        "confidence_policy": "S/A/B are confirmed; C is provisional; D remains Other.",
        "taxonomy_policy": "Only the six Task 15 explicitly authorized nodes were approved; all other historical pending nodes remain unchanged.",
    }
    version_text = json.dumps(version, ensure_ascii=False, indent=2) + "\n"
    (APP / "APPLICATION_DATA_VERSION.json").write_text(version_text, encoding="utf-8")
    (APP / "APPLICATION_DATA_VERSION_V7.json").write_text(version_text, encoding="utf-8")

    notes = """# APPLICATION VERSION NOTES V7

V7以任务十四V6为不可变历史基准，只处理`APPLICATION_OTHER_EVENTS_V6.csv`中的25起事件。

- 按任务十五专项授权批准APP-15、APP-15-01至APP-15-04和APP-12-05六个节点。分类树为316个节点，其中304个approved；其他历史待审批节点状态未变。
- 新增2起正式分类：安蒙微球归入APP-15-02，佰利联新材料归入APP-12-05。
- 没有新增暂定分类。其余23起继续保留Other，并逐项保留具体缺失信息。
- APP-15不承接用途未知的材料制造企业；节点获批不构成事件自动映射。
- 结果为506起正式分类、29起暂定分类、23起Other、601条有效映射和58起多应用事件。
- 材料维度V5文件和558起有效事件分母保持不变。
"""
    (APP / "APPLICATION_VERSION_NOTES_V7.md").write_text(notes, encoding="utf-8")

    print({
        "reviewed": len(review_rows), "new_confirmed": 2, "new_provisional": 0,
        "remaining_other": len(remaining), "active_mappings": len(active), "taxonomy_nodes": len(taxonomy_v4),
    })


if __name__ == "__main__":
    main()
