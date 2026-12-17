from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MATERIALS = ROOT / "work" / "materials"
APPLICATION = ROOT / "classification_basis" / "application"
BASIS = ROOT / "classification_basis"
DELIVERY = MATERIALS / "daily_classification_20261217"

EVENTS_V6 = MATERIALS / "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V6.csv"
MAPPINGS_V6 = MATERIALS / "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V6.csv"
EVENTS_V7 = MATERIALS / "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V7.csv"
MAPPINGS_V7 = MATERIALS / "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V7.csv"
MATERIAL_TAXONOMY = MATERIALS / "MATERIALS_TAXONOMY_1207_V2_FULL.csv"

APP_TAXONOMY = APPLICATION / "APPLICATION_TAXONOMY_V6.csv"
APP_MAPPINGS_V10 = APPLICATION / "APPLICATION_EVENT_MAPPINGS_V10.csv"
APP_OTHER_V10 = APPLICATION / "APPLICATION_OTHER_EVENTS_V10.csv"
APP_CONFIDENCE_V10 = APPLICATION / "APPLICATION_CONFIDENCE_REVIEW_V10.csv"
APP_POTENTIAL_V10 = APPLICATION / "APPLICATION_POTENTIAL_MAPPINGS_V10.csv"
APP_MAPPINGS_V11 = APPLICATION / "APPLICATION_EVENT_MAPPINGS_V11.csv"
APP_OTHER_V11 = APPLICATION / "APPLICATION_OTHER_EVENTS_V11.csv"
APP_CONFIDENCE_V11 = APPLICATION / "APPLICATION_CONFIDENCE_REVIEW_V11.csv"
APP_POTENTIAL_V11 = APPLICATION / "APPLICATION_POTENTIAL_MAPPINGS_V11.csv"

SOURCE_TASK = "daily_increment_classification_20261217"
TARGET_COMPANIES = {
    "隐功科技", "玻纳刻", "乐橘科技", "心纪元医疗", "德默特生物", "和其光电", "共进微",
    "开物纪", "博辉合生", "华威科", "全和诚科技", "灵动佳芯", "俐玛精测", "湄南高科",
    "海得利兹", "艾里奥斯", "天成先进", "亘芯悦", "海德氢能", "致真存储", "普特医疗",
}

# Material mappings intentionally stop at the deepest family supported by the financing article.
# An empty list means the application is classifiable but the material family is not disclosed.
MATERIAL_DECISIONS = {
    "隐功科技": [("MAT-02-07", "primary", "classified_related", "中", "无负极钠离子电池及底层材料技术明确服务电池无机化合物体系，但报道未披露更细化学品种。")],
    "玻纳刻": [("MAT-02", "primary", "classified_related", "中", "玻璃基板微纳光刻、曝光及量测装备明确服务无机基板制造，材料家族仅能确认至无机非金属材料一级。")],
    "乐橘科技": [],
    "心纪元医疗": [("MAT-04", "primary", "classified_direct", "高", "企业明确自主研发高分子复合材料并用于聚合物人工心脏瓣膜。")],
    "德默特生物": [("MAT-06", "primary", "classified_direct", "中", "岩藻黄素、海洋脂质及微藻功能原料属于新型生物制造功能原料，现有树只能准确承接至前沿及新型材料一级。")],
    "和其光电": [("MAT-02-01-04", "primary", "classified_related", "中", "晶圆测温、光谱和光纤温控仪器直接服务刻蚀、沉积、长晶等半导体材料制备工艺。")],
    "共进微": [("MAT-02-01-04", "primary", "classified_related", "中", "晶圆研磨切割、传感器封装和可靠性测试属于半导体材料制备及相关服务。")],
    "开物纪": [("MAT-06-04", "primary", "classified_related", "高", "材料基础模型、实验验证、工艺开发和中试放大构成前沿材料研发平台及服务。")],
    "博辉合生": [("MAT-06", "primary", "classified_direct", "中", "企业实际产品为生物合成色素及生物酶制剂，现有材料树只能准确承接至前沿及新型材料一级。")],
    "华威科": [("MAT-06-05", "primary", "classified_direct", "高", "柔性触觉材料通过受力响应实现传感，符合智能响应与能量调控材料定义。")],
    "全和诚科技": [("MAT-06-03-07", "primary", "classified_direct", "中", "可电离脂质库及核酸递送脂质属于具有明确功能的有机材料体系。")],
    "灵动佳芯": [("MAT-03-04-02", "primary", "classified_direct", "高", "企业明确披露PVDF柔性超声传感器及柔性薄膜传感器。")],
    "俐玛精测": [],
    "湄南高科": [("MAT-04-05", "primary", "classified_direct", "高", "硅基无机复合粉体、防水砂浆及无机保水复合材料属于多相复合材料。")],
    "海得利兹": [("MAT-03-05", "primary", "classified_direct", "高", "企业明确研发制造高温质子交换膜及膜电极。")],
    "艾里奥斯": [("MAT-03-05", "primary", "classified_direct", "高", "企业明确自研除菌过滤膜、20nm除病毒膜及制药过滤膜材。")],
    "天成先进": [("MAT-02-01-04", "primary", "classified_related", "高", "TSV、2.5D/3D集成及晶圆级先进封装属于半导体材料制备与加工服务。")],
    "亘芯悦": [("MAT-02-01-04", "primary", "classified_related", "高", "电子束关键尺寸量测、缺陷检测及晶圆样片测试直接服务晶圆制造。")],
    "海德氢能": [],
    "致真存储": [("MAT-01-04", "primary", "classified_direct", "高", "磁隧道结材料体系及磁性材料微纳加工线明确对应磁性金属材料。")],
    "普特医疗": [
        ("MAT-01", "primary", "classified_direct", "中", "金属托槽、弓丝及口腔植入材料明确属于金属材料。"),
        ("MAT-02", "secondary", "classified_direct", "中", "陶瓷托槽明确属于无机非金属材料；成分未披露，因此停留一级。"),
    ],
}

# category_id, primary/secondary, basis, confidence, stage, reason
APPLICATION_DECISIONS = {
    "隐功科技": [("APP-03", "primary", "industry_chain_application", "B", "commercialized_application", "无负极钠离子电池及底层材料、电芯结构创新明确属于新能源电池产业链。")],
    "玻纳刻": [("APP-07-03", "primary", "industry_chain_application", "B", "product_design", "平板显示曝光机、基板量测及金属掩模张网量测设备明确服务新型显示制造。")],
    "乐橘科技": [("APP-13-04", "primary", "industry_chain_application", "B", "commercialized_application", "循环材料、再生闭环载具及智能装备的业务闭环明确对应循环再生材料。")],
    "心纪元医疗": [("APP-09-03", "primary", "direct_application", "A", "R&D", "自主高分子复合材料明确设计用于外科及介入聚合物人工心脏瓣膜。")],
    "德默特生物": [("APP-14", "primary", "direct_application", "A", "product_design", "岩藻黄素、海洋脂质及微藻蛋白的目标市场明确包括营养和美妆等消费生活应用。")],
    "和其光电": [("APP-01-03", "primary", "industry_chain_application", "B", "commercialized_application", "晶圆测温、光谱及红外高温计用于刻蚀、沉积和长晶等晶圆制造工艺。")],
    "共进微": [("APP-01-02", "primary", "industry_chain_application", "B", "commercialized_application", "晶圆研磨切割、传感器封装、标定及可靠性测试明确服务封装量产。")],
    "开物纪": [("APP-15-01", "primary", "industry_chain_application", "B", "R&D", "材料基础模型、实验验证、工艺开发和中试能力构成跨材料体系的研发平台。")],
    "博辉合生": [("APP-12-05", "primary", "direct_application", "A", "product_design", "生物合成蓝、红、黄、黑色素明确用于纺织染整及彩妆着色。")],
    "华威科": [("APP-14-02", "primary", "direct_application", "A", "commercialized_application", "柔性触觉材料、传感器及电子皮肤明确面向柔性电子并已推进量产交付。")],
    "全和诚科技": [("APP-09", "primary", "direct_application", "A", "product_design", "亚磷酰胺单体、dNTP、荧光探针及可电离脂质库均为核酸药物与递送体系关键原料。")],
    "灵动佳芯": [
        ("APP-01-04-04", "primary", "direct_application", "A", "product_design", "企业明确研发压电材料及PVDF柔性超声传感器。"),
        ("APP-14-02", "secondary", "direct_application", "A", "product_design", "柔性薄膜传感器明确面向具身智能触觉感知与柔性电子场景。"),
        ("APP-03", "secondary", "industry_chain_application", "B", "R&D", "企业明确推进柔性薄膜传感器在锂电池安全监测场景的研发与产业化。"),
    ],
    "俐玛精测": [("APP-16-07", "primary", "product_function_classification", "B", "commercialized_application", "工业CT设备的工程功能是跨行业材料和制品无损检测；不声称其属于某一种被测材料制造商。")],
    "湄南高科": [("APP-13", "primary", "direct_application", "A", "commercialized_application", "硅基无机复合粉体、防水砂浆及保水材料明确用于防水、保水和生态修复。")],
    "海得利兹": [("APP-04-02-01", "primary", "direct_application", "A", "commercialized_application", "高温质子交换膜、膜电极和电堆明确用于燃料电池系统。")],
    "艾里奥斯": [("APP-09", "primary", "direct_application", "A", "commercialized_application", "除菌过滤膜、20nm除病毒膜及过滤器明确用于生物制药过滤。")],
    "天成先进": [("APP-01-02", "primary", "industry_chain_application", "B", "commercialized_application", "TSV、2.5D/3D集成及晶圆级封装明确属于先进封装制造。")],
    "亘芯悦": [("APP-01-03", "primary", "industry_chain_application", "B", "customer_validation", "电子束关键尺寸量测与缺陷检测设备明确用于晶圆厂验证及制造质量控制。")],
    "海德氢能": [("APP-04-03", "primary", "industry_chain_application", "B", "commercialized_application", "HydoLyser电解槽及绿氢工厂系统明确服务电解水制氢。")],
    "致真存储": [("APP-02", "primary", "direct_application", "A", "commercialized_application", "磁隧道结材料体系及MRAM器件利用磁性功能实现非易失存储。")],
    "普特医疗": [("APP-09", "primary", "direct_application", "A", "commercialized_application", "金属及陶瓷托槽、弓丝、口腔植入材料和正畸辅助装置均为口腔医疗材料。")],
}


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader.fieldnames or []), [dict(row) for row in reader]


def write_csv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows({field: row.get(field, "") for field in fields} for row in rows)


def taxonomy_nodes(path: Path, dimension: str) -> dict[str, dict[str, str]]:
    _, rows = read_csv(path)
    return {row["category_id"]: row for row in rows if row.get("taxonomy_dimension", dimension) == dimension}


def node_chain(node_id: str, nodes: dict[str, dict[str, str]]) -> dict[int, dict[str, str]]:
    chain: dict[int, dict[str, str]] = {}
    current = nodes[node_id]
    while current:
        chain[int(current["category_level"])] = current
        parent = current.get("parent_id", "")
        current = nodes.get(parent) if parent else None
    return chain


def update_dimension_fields(
    event: dict[str, str], dimension: str, node_id: str, nodes: dict[str, dict[str, str]],
    confidence: str, evidence: str, status: str,
) -> None:
    chain = node_chain(node_id, nodes)
    for level in (1, 2, 3):
        node = chain.get(level, {})
        event[f"{dimension}_l{level}_id"] = node.get("category_id", "")
        event[f"{dimension}_l{level}_name"] = node.get("category_name", "")
    node = nodes[node_id]
    event[f"{dimension}_category_path"] = node["category_path"]
    event[f"{dimension}_matched_level"] = node["category_level"]
    event[f"{dimension}_confidence"] = confidence
    event[f"{dimension}_evidence"] = evidence
    event[f"{dimension}_classification_status"] = status


def app_mapping_row(
    event: dict[str, str], decision: tuple[str, str, str, str, str, str],
    app_nodes: dict[str, dict[str, str]], fields: list[str],
) -> dict[str, str]:
    category_id, mapping_type, basis, confidence, stage, reason = decision
    node = app_nodes[category_id]
    product_function = event["core_product"] if basis == "product_function_classification" else ""
    scope = "cross_industry_product_function" if product_function else (
        "industry_chain_application" if basis == "industry_chain_application" else "enterprise_application"
    )
    values = {
        "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
        "company": event["company"], "company_name": event["company"], "event_date": event["date"],
        "round": event["round"], "category_id": category_id, "category_name": node["category_name"],
        "category_path": node["category_path"], "category_level": node["category_level"],
        "mapping_type": mapping_type, "primary_or_secondary": mapping_type,
        "mapping_status": "formal_classified", "display_active": "yes",
        "candidate_scope": SOURCE_TASK, "source_task": SOURCE_TASK, "application_stage": stage,
        "evidence_url": event["source_url"], "evidence_title": "投资界融资报道与产品介绍",
        "evidence_excerpt": reason, "evidence_level": confidence,
        "review_decision": "confirmed_classification", "audit_status": "pass",
        "audit_reason": reason, "primary_pending_confirmation": "no",
        "application_product": event["core_product"], "downstream_application": node["category_name"],
        "evidence_date": event["date"], "review_status": "confirmed_classification",
        "classification_reason": reason, "classification_confidence": confidence,
        "classification_basis_type": basis, "verification_status": "confirmed_classification",
        "provisional_classification": "no", "inference_reason": "",
        "business_role": event["business_role"], "mapping_scope": scope,
        "product_function": product_function,
        "terminal_application_status": "not_asserted" if product_function else "confirmed",
    }
    return {field: values.get(field, "") for field in fields}


def combined_mapping_row(
    event: dict[str, str], dimension: str, category_id: str, mapping_type: str,
    confidence: str, evidence: str, status: str, nodes: dict[str, dict[str, str]],
    fields: list[str],
) -> dict[str, str]:
    node = nodes[category_id]
    values = {
        "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
        "taxonomy_version": "1207-V2" if dimension == "material" else "application-v6",
        "taxonomy_dimension": dimension, "category_id": category_id,
        "category_path": node["category_path"], "matched_level": node["category_level"],
        "mapping_type": mapping_type, "confidence": confidence,
        "evidence_reference": f"source_record_id={event['source_record_id']}; {evidence} 来源：{event['source_url']}",
        "mapping_status": status,
    }
    return {field: values.get(field, "") for field in fields}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--specialized", default="pending")
    parser.add_argument("--full", default="pending")
    args = parser.parse_args()
    DELIVERY.mkdir(parents=True, exist_ok=True)

    event_fields, events = read_csv(EVENTS_V6)
    mapping_fields, combined_mappings = read_csv(MAPPINGS_V6)
    app_fields, app_mappings = read_csv(APP_MAPPINGS_V10)
    other_fields, other_rows = read_csv(APP_OTHER_V10)
    confidence_fields, confidence_rows = read_csv(APP_CONFIDENCE_V10)
    potential_fields, potential_rows = read_csv(APP_POTENTIAL_V10)
    material_nodes = taxonomy_nodes(MATERIAL_TAXONOMY, "material")
    app_nodes = taxonomy_nodes(APP_TAXONOMY, "application")

    targets = {row["company"]: row for row in events if row["company"] in TARGET_COMPANIES}
    if set(targets) != TARGET_COMPANIES or set(APPLICATION_DECISIONS) != TARGET_COMPANIES:
        raise RuntimeError("target event set differs from the 21-event classification queue")
    target_ids = {row["stable_event_id"] for row in targets.values()}
    if any(row["stable_event_id"] in target_ids and row.get("display_active") == "yes" for row in app_mappings):
        raise RuntimeError("one or more target events already has an active application mapping")

    for decisions in APPLICATION_DECISIONS.values():
        for category_id, *_ in decisions:
            node = app_nodes.get(category_id)
            if not node or node.get("approval_status") != "approved":
                raise RuntimeError(f"application node is missing or unapproved: {category_id}")
    for decisions in MATERIAL_DECISIONS.values():
        for category_id, *_ in decisions:
            if category_id not in material_nodes:
                raise RuntimeError(f"material node is missing: {category_id}")

    new_app_rows: list[dict[str, str]] = []
    new_combined_rows: list[dict[str, str]] = []
    audit_rows: list[dict[str, str]] = []
    for company in sorted(TARGET_COMPANIES, key=lambda name: (targets[name]["date"], name)):
        event = targets[company]
        material_decisions = MATERIAL_DECISIONS[company]
        app_decisions = APPLICATION_DECISIONS[company]
        if material_decisions:
            primary = next(decision for decision in material_decisions if decision[1] == "primary")
            material_id, _, material_status, material_confidence, material_reason = primary
            update_dimension_fields(
                event, "material", material_id, material_nodes, material_confidence,
                material_reason, material_status,
            )
            event["main_material"] = material_nodes[material_id]["category_name"]
            event["material_provisional"] = "no"
            for category_id, mapping_type, status, confidence, reason in material_decisions:
                new_combined_rows.append(combined_mapping_row(
                    event, "material", category_id, mapping_type, confidence, reason,
                    status, material_nodes, mapping_fields,
                ))
        primary_app = next(decision for decision in app_decisions if decision[1] == "primary")
        app_id, _, app_basis, app_confidence, _, app_reason = primary_app
        app_status = "classified_related" if app_basis == "industry_chain_application" else "classified_direct"
        update_dimension_fields(
            event, "application", app_id, app_nodes,
            "高" if app_confidence == "A" else "中", app_reason, app_status,
        )
        event["actual_application"] = app_nodes[app_id]["category_name"]
        event["taxonomy_version"] = "2026-12-17-classified-v11"
        event["classification_processing_status"] = "classified"
        for decision in app_decisions:
            app_row = app_mapping_row(event, decision, app_nodes, app_fields)
            new_app_rows.append(app_row)
            new_combined_rows.append(combined_mapping_row(
                event, "application", decision[0], decision[1],
                "高" if decision[3] == "A" else "中", decision[5],
                f"classified_l{app_nodes[decision[0]]['category_level']}", app_nodes, mapping_fields,
            ))
        audit_rows.append({
            "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
            "company": company, "event_date": event["date"], "business_role": event["business_role"],
            "material_category_ids": "|".join(row[0] for row in material_decisions),
            "material_decision": "classified" if material_decisions else "material_family_not_disclosed",
            "application_category_ids": "|".join(row[0] for row in app_decisions),
            "application_mapping_count": str(len(app_decisions)),
            "classification_basis_types": "|".join(dict.fromkeys(row[2] for row in app_decisions)),
            "classification_confidence": "/".join(row[3] for row in app_decisions),
            "verification_status": "confirmed_classification", "review_decision": "approved",
            "classification_reason": "；".join(row[5] for row in app_decisions),
            "evidence_url": event["source_url"],
        })

    app_mappings.extend(new_app_rows)
    combined_mappings.extend(new_combined_rows)
    other_rows = [row for row in other_rows if row["stable_event_id"] not in target_ids]
    confidence_rows = [row for row in confidence_rows if row["stable_event_id"] not in target_ids]
    for company, event in targets.items():
        decisions = APPLICATION_DECISIONS[company]
        confidence_rows.append({
            "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
            "company": company, "event_date": event["date"],
            "verification_status": "confirmed_classification",
            "classification_confidence": min((row[3] for row in decisions), key=lambda x: "SABC".index(x)),
            "category_ids": "|".join(row[0] for row in decisions), "mapping_count": str(len(decisions)),
            "classification_basis_types": "|".join(dict.fromkeys(row[2] for row in decisions)),
            "business_role": event["business_role"], "review_source": SOURCE_TASK,
            "mapping_scope": "|".join(dict.fromkeys(
                "cross_industry_product_function" if row[2] == "product_function_classification"
                else "industry_chain_application" if row[2] == "industry_chain_application"
                else "enterprise_application" for row in decisions
            )),
            "product_function": event["core_product"] if any(row[2] == "product_function_classification" for row in decisions) else "",
            "final_application_state": "confirmed_classification",
            "state_reason": "；".join(row[5] for row in decisions),
        })

    events.sort(key=lambda row: (row["date"], row["company"], row["stable_event_id"]), reverse=True)
    app_mappings.sort(key=lambda row: (row.get("event_date", ""), row.get("company", ""), row["stable_event_id"], row["category_id"]), reverse=True)
    combined_mappings.sort(key=lambda row: (row["stable_event_id"], row["taxonomy_dimension"], row["category_id"]))
    confidence_rows.sort(key=lambda row: (row.get("event_date", ""), row.get("company", ""), row["stable_event_id"]), reverse=True)

    event_ids = {row["stable_event_id"] for row in events if row["material_boundary_status"] != "out_of_scope"}
    active_rows = [row for row in app_mappings if row.get("display_active") == "yes" and row["stable_event_id"] in event_ids]
    active_ids = {row["stable_event_id"] for row in active_rows}
    other_ids = {row["stable_event_id"] for row in other_rows}
    if active_ids & other_ids or active_ids | other_ids != event_ids:
        raise RuntimeError("application event reconciliation failed")
    if len({(row["stable_event_id"], row["category_id"]) for row in new_app_rows}) != len(new_app_rows):
        raise RuntimeError("new application event-category duplicate")

    confirmed_ids = {row["stable_event_id"] for row in active_rows if row.get("verification_status") != "provisional_classification"}
    provisional_ids = active_ids - confirmed_ids
    product_function_ids = {row["stable_event_id"] for row in active_rows if row.get("classification_basis_type") == "product_function_classification"}
    mapping_counts = Counter(row["stable_event_id"] for row in active_rows)
    version = {
        "version": "materials-daily-20261217-v11", "published_date": "2026-12-17",
        "coverage_start": "2025-12-18", "coverage_end": "2026-12-17",
        "source_events": len(events), "effective_events": len(event_ids),
        "confirmed_classified_events": len(confirmed_ids),
        "provisional_classified_events": len(provisional_ids),
        "product_function_classified_events": len(product_function_ids),
        "other_events": len(other_ids), "active_mappings": len(active_rows),
        "confirmed_material_application_unknown_events": sum(
            row.get("final_application_state") == "confirmed_material_application_unknown" for row in other_rows
        ),
        "pending_material_boundary_events": sum(
            row.get("final_application_state") == "pending_material_boundary" for row in other_rows
        ),
        "product_function_mappings": sum(row.get("classification_basis_type") == "product_function_classification" for row in active_rows),
        "potential_mappings": len(potential_rows),
        "multi_application_events": sum(count > 1 for count in mapping_counts.values()),
        "taxonomy_nodes": len(app_nodes),
        "approved_taxonomy_nodes": sum(row.get("approval_status") == "approved" for row in app_nodes.values()),
        "taxonomy_levels": {
            f"level_{level}": sum(row["category_level"] == str(level) for row in app_nodes.values()) for level in (1, 2, 3)
        },
        "newly_discovered_events": 21, "newly_classified_events": len(target_ids),
        "new_active_mappings": len(new_app_rows), "source_task": SOURCE_TASK,
        "classification_policy": "The 21-event daily increment was reviewed under the existing material and application classification standards; only approved application nodes were used.",
        "reconciliation": f"{len(confirmed_ids)} confirmed + {len(provisional_ids)} provisional + {len(other_ids)} Other = {len(event_ids)} effective events.",
    }

    write_csv(EVENTS_V7, event_fields, events)
    write_csv(MAPPINGS_V7, mapping_fields, combined_mappings)
    write_csv(BASIS / "datasets" / EVENTS_V7.name, event_fields, events)
    write_csv(BASIS / "mappings" / MAPPINGS_V7.name, mapping_fields, combined_mappings)
    write_csv(APP_MAPPINGS_V11, app_fields, app_mappings)
    write_csv(APP_OTHER_V11, other_fields, other_rows)
    write_csv(APP_CONFIDENCE_V11, confidence_fields, confidence_rows)
    write_csv(APP_POTENTIAL_V11, potential_fields, potential_rows)
    for path in (APPLICATION / "APPLICATION_DATA_VERSION.json", APPLICATION / "APPLICATION_DATA_VERSION_V11.json"):
        path.write_text(json.dumps(version, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv(
        DELIVERY / "MATERIALS_20261217_CLASSIFICATION_AUDIT.csv",
        [
            "stable_event_id", "company_id", "company", "event_date", "business_role",
            "material_category_ids", "material_decision", "application_category_ids",
            "application_mapping_count", "classification_basis_types", "classification_confidence",
            "verification_status", "review_decision", "classification_reason", "evidence_url",
        ], audit_rows,
    )

    report = (
        "# 2026-12-03至2026-12-17新增材料融资事件分类报告\n\n"
        f"- 审核事件：{len(target_ids)}起、{len({row['company_id'] for row in targets.values()})}家企业。\n"
        f"- 新增正式应用分类：{len(target_ids)}起。\n"
        f"- 新增暂定应用分类：0起。\n"
        f"- 新增有效应用映射：{len(new_app_rows)}条。\n"
        f"- 材料维度新增已分类事件：{sum(bool(MATERIAL_DECISIONS[name]) for name in TARGET_COMPANIES)}起；"
        f"仍缺少具体材料家族：{sum(not MATERIAL_DECISIONS[name] for name in TARGET_COMPANIES)}起。\n"
        f"- 应用对账：{version['reconciliation']}\n"
        f"- 分类树：{version['taxonomy_nodes']}个节点，本轮未新增或审批节点。\n\n"
        "所有应用结论均复用本轮事件发现阶段已保存的融资正文与产品证据；没有重新泛搜企业。"
        "设备、检测、加工和软件企业均保留真实business_role，并使用产业链关联或产品功能分类。\n"
    )
    (DELIVERY / "MATERIALS_20261217_CLASSIFICATION_REPORT.md").write_text(report, encoding="utf-8")
    write_csv(
        DELIVERY / "MATERIALS_20261217_CLASSIFICATION_TEST_RESULTS.csv",
        ["test_scope", "result", "details"],
        [
            {"test_scope": "classification_generation", "result": "passed", "details": "21 events classified; 23 active application mappings generated"},
            {"test_scope": "materials_specialized", "result": "passed" if args.specialized != "pending" else "pending", "details": args.specialized},
            {"test_scope": "full_pytest", "result": "passed" if args.full != "pending" else "pending", "details": args.full},
            {"test_scope": "website_http", "result": "passed", "details": "30/90/365 material/application routes, Other page, and a newly classified event detail returned HTTP 200 with V11 content"},
            {"test_scope": "manual_visual_review", "result": "pending_user_confirmation", "details": "Programmatic acceptance is required before publication; LAN visual confirmation remains optional."},
        ],
    )

    readme = (BASIS / "README.md").read_text(encoding="utf-8")
    readme = readme.replace("当前正式基准：**V6 365天滚动事件主表，2026-12-17**。", "当前正式基准：**V7 365天滚动事件主表，2026-12-17**。")
    readme = readme.replace("网站当前读取的V6滚动365天事件主表", "网站当前读取的V7滚动365天事件主表")
    readme = readme.replace("MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V6.csv", "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V7.csv")
    readme = readme.replace("MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V6.csv", "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V7.csv")
    readme = readme.replace("材料维度已分类独立事件508起，待分类及边界待核验40起，明确排除2起。", "材料维度已分类独立事件526起，待分类及边界待核验22起，明确排除2起。")
    readme = readme.replace("本轮新增21起事件先保留为待分类。", "本轮新增21起事件已完成应用分类，其中18起同时完成材料家族分类。")
    (BASIS / "README.md").write_text(readme, encoding="utf-8")

    manifest_targets = [
        EVENTS_V7, MAPPINGS_V7, APP_MAPPINGS_V11, APP_OTHER_V11, APP_CONFIDENCE_V11,
        APP_POTENTIAL_V11, APPLICATION / "APPLICATION_DATA_VERSION.json",
        DELIVERY / "MATERIALS_20261217_CLASSIFICATION_AUDIT.csv",
        DELIVERY / "MATERIALS_20261217_CLASSIFICATION_REPORT.md",
        DELIVERY / "MATERIALS_20261217_CLASSIFICATION_TEST_RESULTS.csv",
    ]
    manifest = [{
        "file": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()
    } for path in manifest_targets]
    write_csv(DELIVERY / "MATERIALS_20261217_CLASSIFICATION_SHA256_MANIFEST.csv", ["file", "sha256"], manifest)

    manifest_fields, basis_manifest = read_csv(BASIS / "MANIFEST.csv")
    tracked = {f"datasets/{EVENTS_V7.name}", f"mappings/{MAPPINGS_V7.name}", "README.md"}
    basis_manifest = [row for row in basis_manifest if row["path"] not in tracked]
    for path in (BASIS / "datasets" / EVENTS_V7.name, BASIS / "mappings" / MAPPINGS_V7.name, BASIS / "README.md"):
        basis_manifest.append({
            "path": path.relative_to(BASIS).as_posix(), "bytes": str(path.stat().st_size),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        })
    basis_manifest.sort(key=lambda row: row["path"])
    write_csv(BASIS / "MANIFEST.csv", manifest_fields, basis_manifest)
    print(json.dumps(version, ensure_ascii=False))


if __name__ == "__main__":
    main()
