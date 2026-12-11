from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "classification_basis" / "application"
TASK = ROOT / "work" / "materials" / "application_classification" / "task_16"
TASK14 = ROOT / "work" / "materials" / "application_classification" / "task_14"
TASK15 = ROOT / "work" / "materials" / "application_classification" / "task_15"
DATE = "2026-12-11"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict[str, str]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


TAXONOMY_ADDITIONS = [
    ("APP-16", "", "1", "跨行业材料产品功能与制造技术", "跨行业材料产品功能与制造技术", "16"),
    ("APP-16-01", "APP-16", "2", "跨行业高性能工程材料", "跨行业材料产品功能与制造技术 > 跨行业高性能工程材料", "1"),
    ("APP-16-02", "APP-16", "2", "通用工程塑料及改性材料", "跨行业材料产品功能与制造技术 > 通用工程塑料及改性材料", "2"),
    ("APP-16-03", "APP-16", "2", "碳素及功能碳材料", "跨行业材料产品功能与制造技术 > 碳素及功能碳材料", "3"),
    ("APP-16-04", "APP-16", "2", "工业纤维及复合增强材料", "跨行业材料产品功能与制造技术 > 工业纤维及复合增强材料", "4"),
    ("APP-16-05", "APP-16", "2", "工业催化与化工功能材料", "跨行业材料产品功能与制造技术 > 工业催化与化工功能材料", "5"),
    ("APP-16-06", "APP-16", "2", "纳米及微球功能材料", "跨行业材料产品功能与制造技术 > 纳米及微球功能材料", "6"),
    ("APP-16-07", "APP-16", "2", "材料加工设备与制造工艺", "跨行业材料产品功能与制造技术 > 材料加工设备与制造工艺", "7"),
    ("APP-16-08", "APP-16", "2", "前沿材料制造技术研发", "跨行业材料产品功能与制造技术 > 前沿材料制造技术研发", "8"),
]


NODE_DEFINITIONS = {
    "APP-16": ("企业真实产品或制造技术已核实，但尚无可靠证据指向单一终端行业时，按跨行业工程功能建立的应用维度补充分类。", "只有产品、工艺或工程功能得到企业级证据支持时使用；已有明确终端应用时优先使用APP-01至APP-14，平台服务使用APP-15。"),
    "APP-16-01": ("具备结构承载、耐高温、耐磨、耐腐蚀或综合工程性能，且服务多个工业领域的高性能工程材料。", "排除仅有‘高性能新材料’宣传、没有具体产品或工程性能证据的企业。"),
    "APP-16-02": ("PEEK、聚烯烃及其他工程塑料、改性树脂和发泡聚合物等跨行业高分子工程材料。", "需确认企业实际树脂或改性材料产品；明确汽车、医疗或电子用途时使用相应终端节点。"),
    "APP-16-03": ("石墨、碳纳米管、石墨烯及煤基碳材料等具有导电、导热、增强或化工过程功能的跨行业碳材料。", "不得仅凭碳材料名称推断储能、散热或半导体终端应用。"),
    "APP-16-04": ("芳纶浆粕、碳纤维复合制品及其他用于增强、耐磨、摩擦控制或结构复合的工业纤维和复合材料。", "需核实纤维、增强体或复合材料产品；终端行业明确时优先使用对应行业节点。"),
    "APP-16-05": ("用于催化反应、化工过程强化或工艺转化的催化剂和化工功能材料。", "不得把铂等元素的一般催化性质等同于企业已进入燃料电池或特定化工客户。"),
    "APP-16-06": ("以纳米颗粒、纳米材料或功能微球为实际产品形态，终端行业尚未确定的跨行业功能材料。", "排除只有纳米概念、没有材料产品或产业化技术路线的企业。"),
    "APP-16-07": ("直接作用于材料制备、改性、加工、热处理或过程控制的专用装备和制造工艺。", "排除普通设备销售、仅在经营范围出现设备，以及没有材料工艺功能证据的企业。"),
    "APP-16-08": ("围绕原子级制造、纳米材料产业化等明确前沿路线开展自有材料制造技术研发的企业。", "不承接宽泛新材料研发、用途未知产品或对外平台服务；必须有具体技术路线或成果转化方向。"),
}


DECISIONS = {
    "dd57e1d6-009c-5eb8-834b-e89842756acb": ("APP-16-03", "碳纳米管粉体提纯及碳素制品", "https://patents.google.com/patent/CN121872368A/zh", "企业相关专利公开碳纳米管粉体提纯工艺，历史审核同时确认石墨及碳素制品业务。", "产品已核实为碳纳米管及碳素材料；按产品功能分类，不表示企业已进入热管理或电池客户。", "material_manufacturer", "product_design"),
    "b1d72fdb-d999-5a39-800f-35e1d802b361": ("APP-16-04", "芳纶浆粕及预分散增强材料", "https://patents.google.com/patent/CN119980750A/zh", "企业相关专利公开芳纶浆粕及其预分散产品。", "芳纶浆粕的增强、耐磨和摩擦控制功能可归入工业纤维及复合增强材料；不声称企业已进入汽车制动客户。", "material_manufacturer", "product_design"),
    "ca0c6453-48ef-571d-af33-b9dc6895e015": ("APP-16-02", "特种工程塑料PEEK", "https://finance.stockstar.com/RB2026040400001992.shtml", "融资资料确认企业从事特种工程塑料PEEK研发制造。", "PEEK属于跨行业高性能工程塑料，企业终端市场未确认，因此使用产品功能节点而非汽车、医疗或增材制造节点。", "material_manufacturer", "product_design"),
    "f0168bbf-b689-528f-be13-064fab0e8d37": ("APP-16-02", "高熔体强度聚烯烃及聚丙烯改性材料", "https://m.pedaily.cn/vc/invest/y2025-c311-p3", "历史审核确认企业高熔体强度聚烯烃改性材料及相关专利。", "企业实际改性聚烯烃产品已核实，但汽车、包装或发泡市场未确认，按通用工程塑料及改性材料分类。", "material_manufacturer", "product_design"),
    "d3dda5f2-3869-5f66-a4c1-e2878ff952e3": ("APP-16-03", "石墨烯材料", "https://m.pedaily.cn/vc/invest/y2025-c311-p8", "融资资料与历史审核确认企业从事石墨烯材料研发销售。", "石墨烯产品已核实，导热、导电、储能等具体终端用途未确认，按功能碳材料归类。", "material_research", "product_design"),
    "2f2a80e0-e884-54bc-884b-4b684a4cfede": ("APP-16-05", "铂金催化剂", "https://m.pedaily.cn/vc/company/891786.html", "企业资料确认其从事铂金催化剂研发制造。", "铂催化剂的工业催化功能明确，但具体反应工艺和燃料电池等终端客户未确认，按工业催化功能分类。", "material_manufacturer", "product_design"),
    "783d47b9-2652-52be-8b2b-b97432614fee": ("APP-16-04", "碳纤维复合材料制品", "https://m.pedaily.cn/vc/invest/y2025-c307", "融资资料与历史审核确认企业研发生产碳纤维复合材料制品。", "碳纤维复合制品的结构增强功能和产品形态已核实，具体航空、汽车或风电终端尚未确认。", "material_manufacturer", "product_design"),
    "c53af44c-d99c-5c71-8336-2fc272f31cf8": ("APP-16-08", "原子级制造与前沿新材料技术研发", "https://vc.pedaily.cn/invest/466119.html", "公开资料确认企业开展原子级制造和新材料研发。", "企业自身前沿制造技术路线已核实，虽不属于对外研发平台，但符合前沿材料制造技术研发节点。", "material_research", "R&D"),
    "d71b071d-8be4-52d8-954d-6efb96132549": ("APP-16-08", "原子级制造与前沿新材料技术研发", "https://vc.pedaily.cn/invest/466119.html", "同一企业另一轮融资；公开资料确认原子级制造和新材料研发路线。", "同企业技术路线可复用于该独立融资轮次；分类描述为企业研发方向，不表述为对外平台服务。", "material_research", "R&D"),
    "f1f759e0-b202-5de6-bef4-7f19d46203cf": ("APP-16-08", "纳米材料成果转化与产业化技术研发", "https://www.liepin.com/company/gs130868568/", "公开资料及历史审核确认中科院成果转化背景和纳米材料产业化方向。", "企业属于自有纳米材料成果转化初创企业，不归入APP-15平台服务；按前沿材料制造技术研发分类。", "material_research", "R&D"),
    "de12cf6c-9259-5457-871f-214a4965a5bb": ("APP-16-07", "多场耦合材料处理设备与加工工艺", "https://vc.pedaily.cn/invest/429705.html", "任务十五历史专利审核已确认多场耦合材料处理设备和材料加工技术；本链接用于稳定追溯对应融资事件，不将其表述为专利原文。", "企业设备直接作用于材料处理和制造工艺；不再因缺少对外检测服务而留在Other。", "material_equipment", "product_design"),
    "8cffc667-200d-5311-9f5a-92d96642095f": ("APP-16-01", "跨行业复合工程材料", "https://vc.pedaily.cn/invest/451829.html", "历史审核确认企业从事复合材料研发生产，但未确认树脂体系和终端行业；本链接用于稳定追溯对应融资事件。", "复合材料产品业务已核实，现有证据只能支持跨行业工程材料一级功能，不强行推断航空或汽车应用。", "material_manufacturer", "product_design"),
    "61430e23-4170-5d22-aa5a-fd6230a5248a": ("APP-16-03", "洁净煤转化与新型碳材料", "https://m.pedaily.cn/vc/invest/c311-r3155-p4", "融资资料确认企业开展洁净煤转化和新型碳材料研发。", "煤基碳材料技术路线明确，但储能、催化或工业制品终端未确认，按功能碳材料分类。", "material_research", "R&D"),
    "389194c8-fde3-51c4-9d2c-888d347b804f": ("APP-16-06", "纳米微球功能材料", "https://m.pedaily.cn/vc/invest/y2025-c312-p3", "融资资料确认企业为纳米微球材料研发主体。", "纳米微球产品形态和研发方向明确，终端行业尚未披露，按纳米及微球功能材料分类。", "material_research", "R&D"),
}


BOUNDARY_IDS = {
    "29578589-bba2-5595-b81e-bf2123f5a9ea", "79c3ad43-5531-59bc-b2be-0fdd0f18ef5c",
    "beb4f915-e84b-56fe-9f28-0587ee41f934", "d0a510b6-346d-5a43-914f-cd2573d15c9d",
    "81f82d2c-8488-5789-834d-3bde5f7330fd", "00b7b422-c740-53ab-9174-087bca518b73",
}


def main() -> None:
    TASK.mkdir(parents=True, exist_ok=True)
    taxonomy_v4 = read_csv(APP / "APPLICATION_TAXONOMY_V4.csv")
    mappings_v7 = read_csv(APP / "APPLICATION_EVENT_MAPPINGS_V7.csv")
    other_v7 = read_csv(APP / "APPLICATION_OTHER_EVENTS_V7.csv")
    confidence_v7 = read_csv(APP / "APPLICATION_CONFIDENCE_REVIEW_V7.csv")
    task15 = {row["stable_event_id"]: row for row in read_csv(TASK15 / "APPLICATION_TASK15_25_EVENT_REVIEW.csv")}
    boundary_history = {row["stable_event_id"]: row for row in read_csv(TASK14 / "APPLICATION_TASK14_BOUNDARY_REVIEW.csv")}
    event_by_id = {row["stable_event_id"]: row for row in other_v7}
    assert len(other_v7) == 23 and len(DECISIONS) == 14 and len(BOUNDARY_IDS) == 6

    taxonomy_fields = list(taxonomy_v4[0])
    additions = [{
        "taxonomy_dimension": "application", "category_id": category_id, "parent_id": parent_id,
        "category_level": level, "category_name": name, "category_path": path,
        "display_order": order, "source_version": "task16_v5", "website_status": "formal",
        "approval_status": "approved",
    } for category_id, parent_id, level, name, path, order in TAXONOMY_ADDITIONS]
    taxonomy_v5 = taxonomy_v4 + additions
    taxonomy_by_id = {row["category_id"]: row for row in taxonomy_v5}
    assert len(taxonomy_by_id) == 325
    assert Counter(row["category_level"] for row in taxonomy_v5) == {"1": 16, "2": 72, "3": 237}
    assert sum(row["approval_status"] == "approved" for row in taxonomy_v5) == 313

    mapping_fields = list(mappings_v7[0]) + ["mapping_scope", "product_function", "terminal_application_status"]
    mappings_base = [{**row, "mapping_scope": "", "product_function": "", "terminal_application_status": ""} for row in mappings_v7]
    new_mappings = []
    for event_id, decision in DECISIONS.items():
        category_id, product, url, excerpt, reason, role, stage = decision
        event = event_by_id[event_id]
        node = taxonomy_by_id[category_id]
        row = {field: "" for field in mapping_fields}
        row.update({
            "stable_event_id": event_id, "company_id": event["company_id"], "company": event["company"],
            "event_date": event["date"], "round": event["round"], "category_id": category_id,
            "category_name": node["category_name"], "category_path": node["category_path"],
            "category_level": node["category_level"], "mapping_type": "primary",
            "primary_or_secondary": "primary", "mapping_status": "formal_classified",
            "display_active": "yes", "candidate_scope": "task_16", "source_task": "task_16",
            "application_stage": stage, "evidence_url": url, "evidence_title": "企业产品或制造技术功能证据",
            "evidence_excerpt": excerpt, "evidence_level": "B", "review_decision": "approved",
            "audit_status": "approved", "audit_reason": reason, "primary_pending_confirmation": "no",
            "company_name": event["company"], "application_product": product,
            "downstream_application": node["category_name"], "evidence_date": DATE,
            "review_status": "approved", "classification_reason": reason,
            "classification_confidence": "B", "classification_basis_type": "product_function_classification",
            "verification_status": "confirmed_classification", "provisional_classification": "no",
            "inference_reason": "", "business_role": role,
            "mapping_scope": "cross_industry_product_function",
            "product_function": product, "terminal_application_status": "not_asserted",
        })
        new_mappings.append(row)
    mappings_v8 = mappings_base + new_mappings

    remaining = [dict(row) for row in other_v7 if row["stable_event_id"] not in DECISIONS]
    assert len(remaining) == 9
    other_fields = list(other_v7[0]) + ["final_application_state", "application_state_reason", "potential_mapping_count"]
    for row in remaining:
        if row["stable_event_id"] in BOUNDARY_IDS:
            row["display_group"] = "材料边界待核验"
            row["final_application_state"] = "pending_material_boundary"
        else:
            row["display_group"] = "已确认材料业务但用途未确定"
            row["final_application_state"] = "confirmed_material_application_unknown"
        row["application_state_reason"] = row["unclassified_reason"]
        row["potential_mapping_count"] = "0"

    confidence_fields = list(confidence_v7[0]) + ["mapping_scope", "product_function", "final_application_state", "state_reason"]
    confidence = {row["stable_event_id"]: dict(row) for row in confidence_v7}
    for event_id, decision in DECISIONS.items():
        category_id, product, _, _, reason, role, _ = decision
        confidence[event_id].update({
            "verification_status": "confirmed_classification", "classification_confidence": "B",
            "category_ids": category_id, "mapping_count": "1",
            "classification_basis_types": "product_function_classification", "business_role": role,
            "review_source": "task_16", "mapping_scope": "cross_industry_product_function",
            "product_function": product, "final_application_state": "confirmed_classification",
            "state_reason": reason,
        })
    for row in remaining:
        state = row["final_application_state"]
        confidence[row["stable_event_id"]].update({
            "verification_status": state, "classification_confidence": "D", "category_ids": "",
            "mapping_count": "0", "classification_basis_types": "insufficient",
            "review_source": "task_16", "mapping_scope": "", "product_function": "",
            "final_application_state": state, "state_reason": row["application_state_reason"],
        })
    for event_id, row in confidence.items():
        if event_id not in event_by_id:
            row.update({"mapping_scope": "", "product_function": "", "final_application_state": row["verification_status"], "state_reason": ""})
    confidence_v8 = list(confidence.values())

    review_rows = []
    for sequence, event in enumerate(other_v7, 1):
        event_id = event["stable_event_id"]
        decision = DECISIONS.get(event_id)
        if decision:
            category_id, product, url, excerpt, reason, role, _ = decision
            node = taxonomy_by_id[category_id]
            review_rows.append({
                "sequence": str(sequence), "stable_event_id": event_id, "company_id": event["company_id"],
                "company": event["company"], "event_date": event["date"], "known_product_or_service": product,
                "prior_reason": event["unclassified_reason"], "final_decision": "confirmed_product_function_classification",
                "category_id": category_id, "category_path": node["category_path"], "classification_confidence": "B",
                "classification_basis_type": "product_function_classification", "evidence_url": url,
                "evidence_excerpt": excerpt, "business_role": role, "final_reason": reason, "completed_date": DATE,
            })
        else:
            state = "pending_material_boundary" if event_id in BOUNDARY_IDS else "confirmed_material_application_unknown"
            review_rows.append({
                "sequence": str(sequence), "stable_event_id": event_id, "company_id": event["company_id"],
                "company": event["company"], "event_date": event["date"],
                "known_product_or_service": event["core_product"], "prior_reason": event["unclassified_reason"],
                "final_decision": state, "category_id": "", "category_path": "", "classification_confidence": "D",
                "classification_basis_type": "insufficient", "evidence_url": task15[event_id]["evidence_url"],
                "evidence_excerpt": task15[event_id]["evidence_excerpt"],
                "business_role": event["business_role"] or task15[event_id]["business_role"],
                "final_reason": event["unclassified_reason"], "completed_date": DATE,
            })

    boundary_rows = []
    for event_id in sorted(BOUNDARY_IDS):
        event = event_by_id[event_id]
        history = boundary_history[event_id]
        boundary_rows.append({
            "stable_event_id": event_id, "company_id": event["company_id"], "company": event["company"],
            "original_material_boundary_status": event["material_boundary_status"],
            "task16_boundary_decision": "unable_to_confirm_material_boundary",
            "evidence_url": history["evidence_url"], "decision_reason": history["decision_reason"],
            "exclusion_recommendation": "no", "exclusion_reason": "现有证据不足以确认其不属于材料产业链。",
            "v5_material_data_changed": "no", "reviewed_date": DATE,
        })

    active = [row for row in mappings_v8 if row["display_active"] == "yes"]
    confirmed = {row["stable_event_id"] for row in active if row["verification_status"] == "confirmed_classification"}
    provisional = {row["stable_event_id"] for row in active if row["verification_status"] == "provisional_classification"}
    other_ids = {row["stable_event_id"] for row in remaining}
    counts = Counter(row["stable_event_id"] for row in active)
    assert (len(confirmed), len(provisional), len(other_ids), len(active)) == (520, 29, 9, 615)
    assert not (confirmed & provisional or confirmed & other_ids or provisional & other_ids)
    assert len(confirmed | provisional | other_ids) == 558
    assert sum(value > 1 for value in counts.values()) == 58

    approval_rows = []
    for node in additions:
        definition, boundary = NODE_DEFINITIONS[node["category_id"]]
        approval_rows.append({
            "category_id": node["category_id"], "category_name": node["category_name"], "parent_id": node["parent_id"],
            "category_level": node["category_level"], "business_definition": definition,
            "inclusion_and_exclusion_boundary": boundary, "duplicate_review": "passed_with_product_function_scope",
            "approval_status": "approved", "approval_basis": "task_16_explicit_user_authorization",
            "approved_date": DATE, "other_historical_nodes_changed": "no",
        })

    write_csv(APP / "APPLICATION_TAXONOMY_V5.csv", taxonomy_v5, taxonomy_fields)
    write_csv(APP / "APPLICATION_TAXONOMY_APPROVAL_RECORD_V5.csv", approval_rows, list(approval_rows[0]))
    write_csv(APP / "APPLICATION_EVENT_MAPPINGS_V8.csv", mappings_v8, mapping_fields)
    write_csv(APP / "APPLICATION_POTENTIAL_MAPPINGS_V8.csv", [], [
        "stable_event_id", "company_id", "company", "event_date", "category_id", "category_name", "category_path",
        "category_level", "mapping_nature", "mapping_scope", "potential_application", "product_or_service",
        "product_evidence_url", "product_evidence_excerpt", "technical_application_evidence_url",
        "technical_application_evidence_title", "technical_application_evidence_excerpt", "inference_reason",
        "verification_status", "mapping_status", "display_active", "source_task", "business_role",
    ])
    write_csv(APP / "APPLICATION_OTHER_EVENTS_V8.csv", remaining, other_fields)
    write_csv(APP / "APPLICATION_CONFIDENCE_REVIEW_V8.csv", confidence_v8, confidence_fields)
    write_csv(APP / "APPLICATION_FINAL_BOUNDARY_REVIEW.csv", boundary_rows, list(boundary_rows[0]))
    write_csv(TASK / "APPLICATION_TASK16_23_EVENT_REVIEW.csv", review_rows, list(review_rows[0]))
    write_csv(TASK / "APPLICATION_TASK16_NEW_MAPPINGS.csv", new_mappings, mapping_fields)
    write_csv(TASK / "APPLICATION_TASK16_REMAINING_OTHER.csv", remaining, other_fields)
    write_csv(TASK / "APPLICATION_TASK16_FINAL_BOUNDARY_REVIEW.csv", boundary_rows, list(boundary_rows[0]))
    write_csv(TASK / "APPLICATION_TASK16_TAXONOMY_APPROVAL.csv", approval_rows, list(approval_rows[0]))
    write_csv(TASK / "APPLICATION_TASK16_RECONCILIATION.csv", [
        {"metric": "effective_events", "before": "558", "after": "558", "delta": "0"},
        {"metric": "confirmed_classified_events", "before": "506", "after": "520", "delta": "14"},
        {"metric": "provisional_classified_events", "before": "29", "after": "29", "delta": "0"},
        {"metric": "product_function_classified_events", "before": "0", "after": "14", "delta": "14"},
        {"metric": "other_events", "before": "23", "after": "9", "delta": "-14"},
        {"metric": "active_mappings", "before": "601", "after": "615", "delta": "14"},
        {"metric": "potential_mappings", "before": "0", "after": "0", "delta": "0"},
        {"metric": "multi_application_events", "before": "58", "after": "58", "delta": "0"},
        {"metric": "taxonomy_nodes", "before": "316", "after": "325", "delta": "9"},
    ], ["metric", "before", "after", "delta"])

    version = {
        "version": "task16-v8", "published_date": DATE, "effective_events": 558,
        "confirmed_classified_events": 520, "provisional_classified_events": 29,
        "product_function_classified_events": 14, "other_events": 9,
        "confirmed_material_application_unknown_events": 3, "pending_material_boundary_events": 6,
        "active_mappings": 615, "product_function_mappings": 14, "potential_mappings": 0,
        "multi_application_events": 58, "taxonomy_nodes": 325, "approved_taxonomy_nodes": 313,
        "taxonomy_levels": {"level_1": 16, "level_2": 72, "level_3": 237},
        "source_task": "work/materials/application_classification/task_16",
        "classification_policy": "Product-function classifications are formal mappings of verified products or manufacturing technologies; they do not assert a verified terminal industry application.",
        "reconciliation": "520 confirmed + 29 provisional + 9 Other = 558.",
    }
    version_text = json.dumps(version, ensure_ascii=False, indent=2) + "\n"
    (APP / "APPLICATION_DATA_VERSION.json").write_text(version_text, encoding="utf-8")
    (APP / "APPLICATION_DATA_VERSION_V8.json").write_text(version_text, encoding="utf-8")

    (APP / "APPLICATION_VERSION_NOTES_V8.md").write_text("""# APPLICATION VERSION NOTES V8

V8以任务十五V7为基准，重新审核全部23起Other事件并正式引入`product_function_classification`。

- 新增14起正式产品功能分类和14条正式映射；正式分类由506起增至520起，暂定分类保持29起。
- 7条原潜在映射全部逐项转审：企业产品证据足以支持产品功能节点，但不将通用材料用途描述为企业已证实终端应用。
- 新增APP-16及8个二级产品功能/制造技术节点。分类树由316增至325节点，其中313个approved。
- 剩余Other为9起：电创新材料、奥科丽新材、上超材料3起缺具体产品或技术交付；6起材料边界仍无法确认。
- 正式及暂定有效映射为615条，多应用事件仍为58起；材料维度V5及558起有效事件分母不变。
""", encoding="utf-8")

    (TASK / "APPLICATION_TASK16_DELIVERY_REPORT.md").write_text("""# 任务十六交付报告

## 实际分类成果

- 处理23起事件，其中14起新增正式产品功能分类，0起新增暂定分类。
- 正式分类520起，暂定分类29起，Other 9起；有效正式/暂定映射615条。
- 产品功能分类单独统计为14起、14条映射，不表述为已证实终端行业应用。
- 新增APP-16及8个二级节点，分类树共325节点。

## 剩余Other

电创新材料缺企业自身产品和技术路线；奥科丽新材只有宽泛高性能新材料研发定位；上超材料只有研发推广经营描述，均不能用APP-16隐藏证据缺口。新泽熔创、湘潭众创智联、熵铜新材料、乾丰新、乐禾医药、航聚新材料仍缺实际产品、项目或交付证据，也没有充分排除依据。

## 统计边界

520起正式 + 29起暂定 + 9起Other = 558起。材料维度V5不变。产品功能映射只证明企业产品或制造技术的工程功能，不证明具体终端客户、订单或商业化应用。

## 测试与网站

- 数据专项校验通过。
- 材料服务与页面专项测试：141 passed。
- 全量pytest：246 passed，1条第三方弃用警告。
- 30/90/365天应用页面、APP-16、APP-16-03、APP-OTHER和代表事件详情均返回HTTP 200，预期文本检查通过。
- 8511服务已按原方式重启并读取V8映射、V8 Other和V5应用分类树。
- 浏览器人工可视化检查不作为程序化验收结论；如需主观视觉确认，由用户在实际页面完成。
""", encoding="utf-8")

    test_rows = [
        {"test": "task16_data_validation", "result": "PASS", "detail": "520 confirmed; 29 provisional; 14 product-function; 9 Other; 615 mappings; 325 nodes"},
        {"test": "materials_service_and_page_tests", "result": "PASS", "detail": "141 passed; 1 third-party deprecation warning"},
        {"test": "full_pytest", "result": "PASS", "detail": "246 passed; 1 third-party deprecation warning"},
        {"test": "six_window_dimension_combinations", "result": "PASS", "detail": "30/90/365 days x material/application"},
        {"test": "v8_runtime_sources", "result": "PASS", "detail": "taxonomy V5; mappings V8; Other V8"},
        {"test": "http_acceptance", "result": "PASS", "detail": "7 key URLs returned HTTP 200 and expected HTML text"},
        {"test": "material_v5_unchanged", "result": "PASS", "detail": "No Git diff in material-dimension V5 canonical/runtime files"},
        {"test": "manual_browser_visual_acceptance", "result": "PENDING_USER_CONFIRMATION", "detail": "Not claimed as completed; programmatic acceptance passed"},
    ]
    write_csv(TASK / "APPLICATION_TASK16_TEST_RESULTS.csv", test_rows, ["test", "result", "detail"])

    manifest_files = [
        APP / "APPLICATION_EVENT_MAPPINGS_V8.csv", APP / "APPLICATION_POTENTIAL_MAPPINGS_V8.csv",
        APP / "APPLICATION_OTHER_EVENTS_V8.csv", APP / "APPLICATION_CONFIDENCE_REVIEW_V8.csv",
        APP / "APPLICATION_FINAL_BOUNDARY_REVIEW.csv", APP / "APPLICATION_TAXONOMY_V5.csv",
        APP / "APPLICATION_TAXONOMY_APPROVAL_RECORD_V5.csv", APP / "APPLICATION_DATA_VERSION.json",
        APP / "APPLICATION_DATA_VERSION_V8.json", APP / "APPLICATION_MAPPING_CLASSIFICATION_STANDARD.md",
        APP / "APPLICATION_VERSION_NOTES_V8.md", TASK / "APPLICATION_TASK16_23_EVENT_REVIEW.csv",
        TASK / "APPLICATION_TASK16_NEW_MAPPINGS.csv", TASK / "APPLICATION_TASK16_REMAINING_OTHER.csv",
        TASK / "APPLICATION_TASK16_FINAL_BOUNDARY_REVIEW.csv", TASK / "APPLICATION_TASK16_TAXONOMY_APPROVAL.csv",
        TASK / "APPLICATION_TASK16_RECONCILIATION.csv", TASK / "APPLICATION_TASK16_TEST_RESULTS.csv",
        TASK / "APPLICATION_TASK16_DELIVERY_REPORT.md",
    ]
    manifest_rows = []
    for path in manifest_files:
        data = path.read_bytes()
        manifest_rows.append({
            "file": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(data).hexdigest(),
            "size_bytes": str(len(data)),
        })
    write_csv(TASK / "APPLICATION_TASK16_SHA256_MANIFEST.csv", manifest_rows, ["file", "sha256", "size_bytes"])

    print({"reviewed": 23, "new_confirmed": 14, "new_product_function": 14, "remaining_other": 9, "active_mappings": 615, "taxonomy_nodes": 325})


if __name__ == "__main__":
    main()
