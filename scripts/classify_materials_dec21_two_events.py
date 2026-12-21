from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work" / "materials"
BASIS = ROOT / "classification_basis"
APPLICATION = BASIS / "application"
DELIVERY = WORK / "daily_classification_20261221"

EVENTS_IN = BASIS / "datasets" / "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V8.csv"
MAPPINGS_IN = BASIS / "mappings" / "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V8.csv"
EVENTS_OUT = BASIS / "datasets" / "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V9.csv"
MAPPINGS_OUT = BASIS / "mappings" / "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V9.csv"
WORK_EVENTS_OUT = WORK / EVENTS_OUT.name
WORK_MAPPINGS_OUT = WORK / MAPPINGS_OUT.name

TAXONOMY_IN = APPLICATION / "APPLICATION_TAXONOMY_V6.csv"
TAXONOMY_OUT = APPLICATION / "APPLICATION_TAXONOMY_V7.csv"
APP_MAPPINGS_IN = APPLICATION / "APPLICATION_EVENT_MAPPINGS_V12.csv"
APP_OTHER_IN = APPLICATION / "APPLICATION_OTHER_EVENTS_V12.csv"
APP_CONFIDENCE_IN = APPLICATION / "APPLICATION_CONFIDENCE_REVIEW_V12.csv"
APP_POTENTIAL_IN = APPLICATION / "APPLICATION_POTENTIAL_MAPPINGS_V12.csv"
APP_MAPPINGS_OUT = APPLICATION / "APPLICATION_EVENT_MAPPINGS_V13.csv"
APP_OTHER_OUT = APPLICATION / "APPLICATION_OTHER_EVENTS_V13.csv"
APP_CONFIDENCE_OUT = APPLICATION / "APPLICATION_CONFIDENCE_REVIEW_V13.csv"
APP_POTENTIAL_OUT = APPLICATION / "APPLICATION_POTENTIAL_MAPPINGS_V13.csv"
APP_VERSION_OUT = APPLICATION / "APPLICATION_DATA_VERSION_V13.json"

APPROVAL_IN = APPLICATION / "APPLICATION_TAXONOMY_APPROVAL_RECORD_V6.csv"
APPROVAL_OUT = APPLICATION / "APPLICATION_TAXONOMY_APPROVAL_RECORD_V7.csv"

SOURCE_TASK = "daily_increment_classification_20261221"
TARGETS = {
    "克洛诺斯": {
        "category_id": "APP-01",
        "basis": "industry_chain_application",
        "confidence": "B",
        "stage": "customer_validation",
        "reason": "企业超精密运动平台及核心部件明确覆盖晶圆检测、切割、光刻和先进封装，并持续配合半导体设备厂商开展工艺验证；按产业链服务对象归入半导体与先进封装一级节点，不将其描述为材料生产商。",
    },
    "唯铂莱": {
        "category_id": "APP-14-04",
        "basis": "direct_application",
        "confidence": "A",
        "stage": "commercialized_application",
        "reason": "企业已商业化100%生物基烟酰胺、榄青素和天然蓝色素，客户明确覆盖健康食品、美妆护肤等消费产业；归入食品、美妆与健康消费功能原料。",
    },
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


def node_chain(node_id: str, nodes: dict[str, dict[str, str]]) -> dict[int, dict[str, str]]:
    chain: dict[int, dict[str, str]] = {}
    current = nodes[node_id]
    while current:
        chain[int(current["category_level"])] = current
        current = nodes.get(current.get("parent_id", ""))
    return chain


def update_event(event: dict[str, str], decision: dict[str, str], nodes: dict[str, dict[str, str]]) -> None:
    node = nodes[decision["category_id"]]
    chain = node_chain(decision["category_id"], nodes)
    for level in (1, 2, 3):
        item = chain.get(level, {})
        event[f"application_l{level}_id"] = item.get("category_id", "")
        event[f"application_l{level}_name"] = item.get("category_name", "")
    event["actual_application"] = node["category_name"]
    event["application_category_path"] = node["category_path"]
    event["application_matched_level"] = node["category_level"]
    event["application_confidence"] = "高" if decision["confidence"] == "A" else "中"
    event["application_evidence"] = decision["reason"]
    event["application_classification_status"] = (
        "classified_related" if decision["basis"] == "industry_chain_application" else "classified_direct"
    )
    event["classification_processing_status"] = "classified"
    event["classification_basis_type"] = decision["basis"]
    event["taxonomy_version"] = "2026-12-21-classified-v13"


def app_mapping(event: dict[str, str], decision: dict[str, str], node: dict[str, str], fields: list[str]) -> dict[str, str]:
    values = {
        "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
        "company": event["company"], "company_name": event["company"], "event_date": event["date"],
        "round": event["round"], "category_id": node["category_id"], "category_name": node["category_name"],
        "category_path": node["category_path"], "category_level": node["category_level"],
        "mapping_type": "primary", "primary_or_secondary": "primary",
        "mapping_status": "formal_classified", "display_active": "yes",
        "candidate_scope": SOURCE_TASK, "source_task": SOURCE_TASK,
        "application_stage": decision["stage"], "evidence_url": event["source_url"],
        "evidence_title": "投资界融资报道与产品应用介绍", "evidence_excerpt": decision["reason"],
        "evidence_level": decision["confidence"], "review_decision": "confirmed_classification",
        "audit_status": "pass", "audit_reason": decision["reason"],
        "primary_pending_confirmation": "no", "application_product": event["core_product"],
        "downstream_application": node["category_name"], "evidence_date": event["date"],
        "review_status": "confirmed_classification", "classification_reason": decision["reason"],
        "classification_confidence": decision["confidence"],
        "classification_basis_type": decision["basis"],
        "verification_status": "confirmed_classification", "provisional_classification": "no",
        "inference_reason": "", "business_role": event["business_role"],
        "mapping_scope": "industry_chain_application" if decision["basis"] == "industry_chain_application" else "enterprise_application",
        "product_function": "", "terminal_application_status": "confirmed",
    }
    return {field: values.get(field, "") for field in fields}


def main() -> None:
    taxonomy_fields, taxonomy = read_csv(TAXONOMY_IN)
    if any(row["category_id"] == "APP-14-04" for row in taxonomy):
        raise RuntimeError("APP-14-04 already exists")
    taxonomy.append({
        "taxonomy_dimension": "application", "category_id": "APP-14-04", "parent_id": "APP-14",
        "category_level": "2", "category_name": "食品、美妆与健康消费功能原料",
        "category_path": "消费与生活应用材料 > 食品、美妆与健康消费功能原料",
        "display_order": "4", "source_version": "daily_classification_v13",
        "website_status": "formal", "approval_status": "approved",
    })
    nodes = {row["category_id"]: row for row in taxonomy}
    write_csv(TAXONOMY_OUT, taxonomy_fields, taxonomy)

    approval_fields, approvals = read_csv(APPROVAL_IN)
    approvals.append({
        "category_id": "APP-14-04", "category_name": "食品、美妆与健康消费功能原料",
        "parent_id": "APP-14", "category_level": "2",
        "business_definition": "面向食品、营养健康、美妆护肤及个人护理消费品的功能性原料，包括经核实的生物基活性原料、天然色素和功能配料。",
        "inclusion_and_exclusion_boundary": "必须有企业产品及食品、美妆或健康消费下游证据；不得仅凭烟酰胺、色素等材料名称的一般用途纳入，也不承接药品研发或无消费端证据的通用化工原料。",
        "duplicate_review": "passed; distinct from APP-09 biomedical materials and APP-12-05 coatings/inks/pigments",
        "approval_status": "approved", "approval_basis": "user_authorized_taxonomy_expansion_2026-12-21",
        "approved_date": "2026-12-21", "other_historical_nodes_changed": "no",
    })
    write_csv(APPROVAL_OUT, approval_fields, approvals)

    event_fields, events = read_csv(EVENTS_IN)
    target_events = {row["company"]: row for row in events if row["company"] in TARGETS}
    if set(target_events) != set(TARGETS):
        raise RuntimeError("target event set mismatch")
    target_ids = {row["stable_event_id"] for row in target_events.values()}
    for company, decision in TARGETS.items():
        update_event(target_events[company], decision, nodes)

    app_fields, app_rows = read_csv(APP_MAPPINGS_IN)
    if any(row["stable_event_id"] in target_ids and row.get("display_active") == "yes" for row in app_rows):
        raise RuntimeError("target already has active application mapping")
    new_app_rows = [app_mapping(target_events[name], TARGETS[name], nodes[TARGETS[name]["category_id"]], app_fields) for name in TARGETS]
    app_rows.extend(new_app_rows)
    app_rows.sort(key=lambda row: (row.get("event_date", ""), row.get("company", ""), row["stable_event_id"], row["category_id"]), reverse=True)

    other_fields, other_rows = read_csv(APP_OTHER_IN)
    other_rows = [row for row in other_rows if row["stable_event_id"] not in target_ids]
    confidence_fields, confidence_rows = read_csv(APP_CONFIDENCE_IN)
    confidence_rows = [row for row in confidence_rows if row["stable_event_id"] not in target_ids]
    for company, event in target_events.items():
        decision = TARGETS[company]
        confidence_rows.append({
            "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
            "company": company, "event_date": event["date"],
            "verification_status": "confirmed_classification",
            "classification_confidence": decision["confidence"], "category_ids": decision["category_id"],
            "mapping_count": "1", "classification_basis_types": decision["basis"],
            "business_role": event["business_role"], "review_source": SOURCE_TASK,
            "mapping_scope": "industry_chain_application" if decision["basis"] == "industry_chain_application" else "enterprise_application",
            "product_function": "", "final_application_state": "confirmed_classification",
            "state_reason": decision["reason"],
        })
    confidence_rows.sort(key=lambda row: (row.get("event_date", ""), row.get("company", ""), row["stable_event_id"]), reverse=True)
    potential_fields, potential_rows = read_csv(APP_POTENTIAL_IN)

    mapping_fields, combined = read_csv(MAPPINGS_IN)
    if any(row["stable_event_id"] in target_ids and row["taxonomy_dimension"] == "application" for row in combined):
        raise RuntimeError("target already has combined application mapping")
    for company, event in target_events.items():
        decision = TARGETS[company]
        node = nodes[decision["category_id"]]
        combined.append({
            "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
            "taxonomy_version": "application-v7", "taxonomy_dimension": "application",
            "category_id": node["category_id"], "category_path": node["category_path"],
            "matched_level": node["category_level"], "mapping_type": "primary",
            "confidence": "高" if decision["confidence"] == "A" else "中",
            "evidence_reference": f"source_record_id={event['source_record_id']}; {decision['reason']} 来源：{event['source_url']}",
            "mapping_status": f"classified_l{node['category_level']}",
        })
    combined.sort(key=lambda row: (row["stable_event_id"], row["taxonomy_dimension"], row["category_id"]))

    write_csv(EVENTS_OUT, event_fields, events)
    write_csv(MAPPINGS_OUT, mapping_fields, combined)
    write_csv(WORK_EVENTS_OUT, event_fields, events)
    write_csv(WORK_MAPPINGS_OUT, mapping_fields, combined)
    write_csv(APP_MAPPINGS_OUT, app_fields, app_rows)
    write_csv(APP_OTHER_OUT, other_fields, other_rows)
    write_csv(APP_CONFIDENCE_OUT, confidence_fields, confidence_rows)
    write_csv(APP_POTENTIAL_OUT, potential_fields, potential_rows)

    effective_ids = {row["stable_event_id"] for row in events if row["material_boundary_status"] != "out_of_scope"}
    active = [row for row in app_rows if row.get("display_active") == "yes" and row["stable_event_id"] in effective_ids]
    active_ids = {row["stable_event_id"] for row in active}
    other_ids = {row["stable_event_id"] for row in other_rows}
    if active_ids & other_ids or active_ids | other_ids != effective_ids:
        raise RuntimeError("application reconciliation failed")
    pairs = [(row["stable_event_id"], row["category_id"]) for row in active]
    historical_duplicates = len(pairs) - len(set(pairs))
    if historical_duplicates != 3:
        raise RuntimeError(f"historical duplicate count changed: {historical_duplicates}")
    confirmed = {row["stable_event_id"] for row in active if row.get("verification_status") != "provisional_classification"}
    provisional = active_ids - confirmed
    counts = Counter(row["stable_event_id"] for row in active)
    version = {
        "version": "materials-daily-20261221-v13", "published_date": "2026-12-21",
        "coverage_start": "2025-12-22", "coverage_end": "2026-12-21",
        "source_events": len(events), "effective_events": len(effective_ids),
        "confirmed_classified_events": len(confirmed), "provisional_classified_events": len(provisional),
        "product_function_classified_events": len({row["stable_event_id"] for row in active if row.get("classification_basis_type") == "product_function_classification"}),
        "other_events": len(other_ids), "active_mappings": len(active),
        "confirmed_material_application_unknown_events": sum(row.get("final_application_state") == "confirmed_material_application_unknown" for row in other_rows),
        "pending_material_boundary_events": sum(row.get("final_application_state") == "pending_material_boundary" for row in other_rows),
        "product_function_mappings": sum(row.get("classification_basis_type") == "product_function_classification" for row in active),
        "potential_mappings": len(potential_rows), "multi_application_events": sum(value > 1 for value in counts.values()),
        "taxonomy_nodes": len(taxonomy), "approved_taxonomy_nodes": sum(row["approval_status"] == "approved" for row in taxonomy),
        "taxonomy_levels": {f"level_{level}": sum(row["category_level"] == str(level) for row in taxonomy) for level in (1, 2, 3)},
        "newly_discovered_events": 2, "newly_classified_events": 2, "new_active_mappings": 2,
        "source_task": SOURCE_TASK,
        "classification_policy": "The two 2026-12-18 to 2026-12-21 increment events were classified after evidence review; APP-14-04 was approved as a reusable consumer functional-ingredient node.",
        "reconciliation": f"{len(confirmed)} confirmed + {len(provisional)} provisional + {len(other_ids)} Other = {len(effective_ids)} effective events.",
    }
    for path in (APPLICATION / "APPLICATION_DATA_VERSION.json", APP_VERSION_OUT):
        path.write_text(json.dumps(version, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    DELIVERY.mkdir(parents=True, exist_ok=True)
    audit_fields = ["stable_event_id", "company_id", "company", "event_date", "category_id", "category_path", "classification_confidence", "classification_basis_type", "application_stage", "review_decision", "classification_reason", "evidence_url"]
    audit_rows = []
    for company, event in target_events.items():
        decision = TARGETS[company]
        audit_rows.append({
            "stable_event_id": event["stable_event_id"], "company_id": event["company_id"], "company": company,
            "event_date": event["date"], "category_id": decision["category_id"],
            "category_path": nodes[decision["category_id"]]["category_path"],
            "classification_confidence": decision["confidence"], "classification_basis_type": decision["basis"],
            "application_stage": decision["stage"], "review_decision": "confirmed_classification",
            "classification_reason": decision["reason"], "evidence_url": event["source_url"],
        })
    write_csv(DELIVERY / "MATERIALS_20261221_TWO_EVENT_CLASSIFICATION_AUDIT.csv", audit_fields, audit_rows)
    report = (
        "# 2026-12-21两起新增事件分类报告\n\n"
        "- 克洛诺斯：APP-01 半导体与先进封装材料；B级产业链关联正式分类。\n"
        "- 唯铂莱：APP-14-04 食品、美妆与健康消费功能原料；A级直接应用正式分类。\n"
        "- 新增正式分类事件2起、新增有效映射2条，Other由9起降至7起。\n"
        f"- 应用对账：{version['reconciliation']}\n"
        f"- 分类树：{version['taxonomy_nodes']}个节点，其中已批准{version['approved_taxonomy_nodes']}个。\n"
    )
    (DELIVERY / "MATERIALS_20261221_TWO_EVENT_CLASSIFICATION_REPORT.md").write_text(report, encoding="utf-8")

    readme = (BASIS / "README.md").read_text(encoding="utf-8")
    readme = readme.replace("V8 365天滚动事件主表", "V9 365天滚动事件主表")
    readme = readme.replace("V8滚动365天事件主表", "V9滚动365天事件主表")
    readme = readme.replace("MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V8.csv", "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V9.csv")
    readme = readme.replace("MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V8.csv", "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V9.csv")
    readme = readme.replace("本轮新增2起事件已完成来源与材料边界核验，分类待后续处理。", "本轮新增2起事件已完成来源、材料边界及应用分类审核。")
    (BASIS / "README.md").write_text(readme, encoding="utf-8")

    standard = (APPLICATION / "APPLICATION_MAPPING_CLASSIFICATION_STANDARD.md").read_text(encoding="utf-8")
    section = (
        "\n## 14. APP-14-04食品、美妆与健康消费功能原料\n\n"
        "`APP-14-04`承接面向食品、营养健康、美妆护肤和个人护理消费品的功能性原料。纳入时必须同时核实企业实际产品以及消费端下游证据；烟酰胺、天然色素、生物基活性物等材料名称本身不能单独支持映射。药品研发归入医疗相关审核，涂料、油墨和工业颜料优先使用`APP-12-05`，无消费端证据的通用化工原料不得使用本节点。\n"
    )
    if "APP-14-04食品、美妆与健康消费功能原料" not in standard:
        (APPLICATION / "APPLICATION_MAPPING_CLASSIFICATION_STANDARD.md").write_text(standard.rstrip() + "\n" + section, encoding="utf-8")

    manifest_fields, manifest = read_csv(BASIS / "MANIFEST.csv")
    tracked = {f"datasets/{EVENTS_OUT.name}", f"mappings/{MAPPINGS_OUT.name}", "README.md"}
    manifest = [row for row in manifest if row["path"] not in tracked]
    for path in (EVENTS_OUT, MAPPINGS_OUT, BASIS / "README.md"):
        manifest.append({
            "path": path.relative_to(BASIS).as_posix(), "bytes": str(path.stat().st_size),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        })
    manifest.sort(key=lambda row: row["path"])
    write_csv(BASIS / "MANIFEST.csv", manifest_fields, manifest)

    manifest_targets = [EVENTS_OUT, MAPPINGS_OUT, TAXONOMY_OUT, APPROVAL_OUT, APP_MAPPINGS_OUT, APP_OTHER_OUT, APP_CONFIDENCE_OUT, APP_POTENTIAL_OUT, APP_VERSION_OUT]
    write_csv(
        DELIVERY / "MATERIALS_20261221_TWO_EVENT_CLASSIFICATION_SHA256_MANIFEST.csv",
        ["file", "sha256"],
        [{"file": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()} for path in manifest_targets],
    )
    print(json.dumps(version, ensure_ascii=False))


if __name__ == "__main__":
    main()
