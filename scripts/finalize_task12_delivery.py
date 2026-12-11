from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MATERIALS = ROOT / "work" / "materials"
TASKS = MATERIALS / "application_classification"
TASK09 = TASKS / "task_09"
TASK11 = TASKS / "task_11"
OUT = TASKS / "task_12"
CANONICAL = ROOT / "classification_basis" / "application"
COMPLETED_DATE = date(2026, 12, 11).isoformat()


APPROVALS = {
    "4a0248fb-a92a-5ca6-bca7-bb44f84a285f": {
        "category_id": "APP-11", "application_product": "PTFE绕包膜",
        "downstream_application": "电力传输电缆及射频信号电缆绝缘绕包",
        "application_stage": "product_design", "evidence_level": "C",
        "classification_reason": "企业材料产品与电缆用途同页明确；正式一级节点APP-11可准确承接工业功能材料应用，细分电缆节点继续保留待审批。",
    },
    "7df35225-3b79-5045-af2e-cfd7de619738": {
        "category_id": "APP-07", "application_product": "闪烁晶体",
        "downstream_application": "辐射探测器及辐射探测技术方案",
        "application_stage": "commercialized_application", "evidence_level": "C",
        "classification_reason": "企业向客户提供闪烁晶体和探测器模块；正式一级APP-07可承接光电探测材料，辐射探测晶体细分节点继续待审批。",
    },
    "70ad51de-5bdd-5f36-87d2-f37543df2132": {
        "category_id": "APP-01-04", "application_product": "电子专用材料及电容器材料",
        "downstream_application": "电容器及电子元器件",
        "application_stage": "product_design", "evidence_level": "C",
        "classification_reason": "企业主体同时聚焦电子专用材料、电容器和电子元器件；使用正式二级电子功能材料节点，不批准边界不清的待审电容器细分节点。",
    },
    "0725c663-2093-5f77-8248-a50617f10050": {
        "category_id": "APP-11", "application_product": "超分子弹性体",
        "downstream_application": "工业减振降噪",
        "application_stage": "commercialized_application", "evidence_level": "B",
        "classification_reason": "山东省科技奖项目明确企业参与超分子弹性体减振降噪关键技术与应用；正式一级APP-11可准确承接工业功能材料。",
    },
    "912a3cd1-4627-5c52-b02f-d0993ea889bc": {
        "category_id": "APP-09", "application_product": "高压液相色谱硅胶填料及树脂填料",
        "downstream_application": "生物制药分析检测与分离纯化",
        "application_stage": "commercialized_application", "evidence_level": "C",
        "classification_reason": "行业资料明确企业提供分析检测和分离纯化解决方案并已规模化生产色谱填料；正式一级APP-09可承接生物制药材料应用。",
    },
    "a7a155d2-0a08-5917-b660-3c3a7bb37b5d": {
        "category_id": "APP-01-04", "application_product": "高性能复合三维电极箔",
        "downstream_application": "铝电解电容器正极及化成箔",
        "application_stage": "commercialized_application", "evidence_level": "C",
        "classification_reason": "企业产品、生产销售状态和电容器/化成箔客户均明确；使用正式二级电子功能材料节点，不批准待审超级电容器细分节点。",
    },
    "9d36c8e7-27a1-5424-9ec2-5687038141e5": {
        "category_id": "APP-11", "application_product": "玄武岩纤维隔热保温材料",
        "downstream_application": "工业隔热保温及复合材料零部件",
        "application_stage": "commercialized_application", "evidence_level": "C",
        "classification_reason": "企业生产玄武岩纤维隔热保温材料并具备复合材料零部件量产能力；正式一级APP-11准确覆盖工业功能材料应用。",
    },
}

PENDING_TAXONOMY_IDS = {
    "6a5573bd-c68d-53ef-a1db-a7f900a978da",
    "7385c8d1-99f8-5649-8873-295d22ab7a44",
    "8ba7ce99-63ca-539c-bbab-14edd5cc0fc9",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return [dict(row) for row in csv.DictReader(stream)]


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def focused_excerpt(text: str, company: str, length: int = 1300) -> str:
    text = " ".join((text or "").split())
    anchors = {
        "微纯生物": "微纯生物科技荣获",
        "奥卓新材料": "基于超分子弹性体",
    }
    anchor = anchors.get(company, company)
    pos = text.find(anchor)
    start = max(0, pos - 100) if pos >= 0 else 0
    return text[start : start + length]


def main() -> None:
    queue = read_csv(OUT / "APPLICATION_TASK12_104_EVENT_MASTER_QUEUE.csv")
    search_logs = read_csv(OUT / "APPLICATION_TASK12_SEARCH_LOG.csv")
    task11_audit = read_csv(TASK11 / "APPLICATION_TASK11_EVIDENCE_AUDIT.csv")
    task11_audit_by_id = {row["stable_event_id"]: row for row in task11_audit}
    taxonomy = read_csv(TASK09 / "APPLICATION_TASK09_WEB_TAXONOMY_V2.csv")
    taxonomy_by_id = {row["category_id"]: row for row in taxonomy}
    events = read_csv(MATERIALS / "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V5.csv")
    event_by_id = {row["stable_event_id"]: row for row in events}
    task11_mappings = read_csv(TASK11 / "APPLICATION_TASK11_WEB_EVENT_MAPPINGS.csv")
    task11_other = read_csv(TASK11 / "APPLICATION_TASK11_REMAINING_OTHER.csv")
    task11_other_by_id = {row["stable_event_id"]: row for row in task11_other}
    queue_by_id = {row["stable_event_id"]: row for row in queue}
    assert len(queue) == len(queue_by_id) == len(task11_other_by_id) == 104
    assert set(queue_by_id) == set(task11_other_by_id)
    assert set(APPROVALS) <= set(queue_by_id)

    company_evidence: list[dict[str, object]] = []
    application_evidence: list[dict[str, object]] = []
    reviews: list[dict[str, object]] = []
    approved_rows: list[dict[str, object]] = []
    pending_rows: list[dict[str, object]] = []

    for item in queue:
        event_id = item["stable_event_id"]
        old = task11_audit_by_id[event_id]
        excerpt = focused_excerpt(old["evidence_excerpt"], item["company"])
        event_logs = [row for row in search_logs if row["stable_event_id"] == event_id]
        new_success = sum(
            row["record_kind"] in {"direct_access", "direct_access_360"}
            and row["access_status"] == "success" for row in event_logs
        )
        company_evidence.append({
            "stable_event_id": event_id, "company_id": item["company_id"], "company_name": item["company"],
            "company_full_name": item["company_full"], "entity_verified": "yes",
            "product_verified": old["material_product_verified"], "application_product": item["core_product"],
            "main_material": item["main_material"], "business_role": item["business_role"],
            "evidence_level": old["evidence_level"], "evidence_url": old["evidence_url"],
            "evidence_title": old["source_name"], "evidence_date": old["publication_date"],
            "evidence_excerpt": excerpt, "new_search_queries": sum("search" in row["record_kind"] for row in event_logs),
            "new_successful_pages": new_success, "source_task": "task_11_history_plus_task_12_recheck",
            "review_note": "任务十二复核企业主体、产品证据及新增搜索结果；新增搜索噪声不作为批准依据。",
        })

        if event_id in APPROVALS:
            approval = APPROVALS[event_id]
            node = taxonomy_by_id[approval["category_id"]]
            assert node["approval_status"] == "approved"
            status = "mapped_parent_level"
            application_verified = "yes"
            taxonomy_verified = "yes"
            final_reason = approval["classification_reason"]
            mapping = {
                "stable_event_id": event_id, "company_id": item["company_id"], "company_name": item["company"],
                "company": item["company"], "event_date": item["date"], "round": item["round"],
                "category_id": node["category_id"], "category_name": node["category_name"],
                "category_level": node["category_level"], "category_path": node["category_path"],
                "application_product": approval["application_product"],
                "downstream_application": approval["downstream_application"],
                "application_stage": approval["application_stage"], "evidence_level": approval["evidence_level"],
                "evidence_url": old["evidence_url"], "evidence_title": old["source_name"],
                "evidence_date": old["publication_date"], "evidence_excerpt": excerpt,
                "primary_or_secondary": "primary", "review_status": status,
                "classification_reason": final_reason, "source_task": "task_12",
                "mapping_type": "primary", "mapping_status": "formal_classified", "display_active": "yes",
                "candidate_scope": "task12_final_closeout", "review_decision": "approved_for_task12",
                "task09_eligibility": "approved_formal_node", "audit_status": "pass",
                "audit_reason": final_reason, "primary_pending_confirmation": "no",
            }
            approved_rows.append(mapping)
        elif event_id in PENDING_TAXONOMY_IDS:
            status = "pending_taxonomy_approval"
            application_verified = "yes"
            taxonomy_verified = "no"
            final_reason = item["task11_reason"] + " 任务十二未发现正式审批记录，且现有正式节点不能准确替代。"
        else:
            status = "pending_evidence"
            application_verified = "no"
            taxonomy_verified = "not_applicable"
            final_reason = (
                "任务十二已复核任务一至十一历史材料，并新增企业官网、产品、客户、政府、专利和高校方向检索；"
                "仍未取得可将具体材料产品直接连接到正式应用节点的充分A/B级或交叉验证证据。"
            )
        application_evidence.append({
            "stable_event_id": event_id, "company_id": item["company_id"], "company_name": item["company"],
            "application_product": APPROVALS.get(event_id, {}).get("application_product", item["core_product"]),
            "downstream_application": APPROVALS.get(event_id, {}).get("downstream_application", ""),
            "application_verified": application_verified, "taxonomy_verified": taxonomy_verified,
            "candidate_category_id": APPROVALS.get(event_id, {}).get("category_id", ""),
            "application_stage": APPROVALS.get(event_id, {}).get("application_stage", ""),
            "evidence_level": APPROVALS.get(event_id, {}).get("evidence_level", old["evidence_level"]),
            "evidence_url": old["evidence_url"], "evidence_title": old["source_name"],
            "evidence_date": old["publication_date"], "evidence_excerpt": excerpt,
            "review_status": status, "review_note": final_reason,
        })
        review = {
            "sequence": item["sequence"], "batch": item["batch"], "stable_event_id": event_id,
            "company_id": item["company_id"], "company_name": item["company"], "event_date": item["date"],
            "round": item["round"], "task11_reason_code": item["task11_reason_code"],
            "entity_verified": "yes", "material_product_verified": old["material_product_verified"],
            "application_verified": application_verified, "taxonomy_verified": taxonomy_verified,
            "final_status": status, "approved_category_ids": APPROVALS.get(event_id, {}).get("category_id", ""),
            "approved_mapping_count": "1" if event_id in APPROVALS else "0", "final_reason": final_reason,
            "evidence_url": old["evidence_url"], "completed_date": COMPLETED_DATE,
        }
        reviews.append(review)
        if event_id not in APPROVALS:
            pending_rows.append({**item, **review, "pending_reason": final_reason})

    assert len(reviews) == 104 and len(approved_rows) == 7 and len(pending_rows) == 97
    assert Counter(row["final_status"] for row in reviews) == Counter({
        "pending_evidence": 94, "mapped_parent_level": 7, "pending_taxonomy_approval": 3,
    })

    write_csv(OUT / "APPLICATION_TASK12_COMPANY_PRODUCT_EVIDENCE.csv", company_evidence, list(company_evidence[0]))
    write_csv(OUT / "APPLICATION_TASK12_APPLICATION_EVIDENCE.csv", application_evidence, list(application_evidence[0]))
    write_csv(OUT / "APPLICATION_TASK12_EVENT_REVIEW.csv", reviews, list(reviews[0]))
    write_csv(OUT / "APPLICATION_TASK12_APPROVED_MAPPINGS.csv", approved_rows, list(approved_rows[0]))
    write_csv(OUT / "APPLICATION_TASK12_PENDING_EVENTS.csv", pending_rows, list(pending_rows[0]))

    required_mapping_fields = list(approved_rows[0])
    final_mappings: list[dict[str, object]] = []
    for old in task11_mappings:
        event = event_by_id.get(old["stable_event_id"], {})
        augmented = dict(old)
        augmented.update({
            "company_name": old.get("company") or event.get("company", ""),
            "application_product": event.get("core_product", "") or event.get("main_material", ""),
            "downstream_application": old.get("category_path", ""),
            "evidence_date": "", "review_status": old.get("review_decision", "historical_approved"),
            "classification_reason": old.get("audit_reason", "历史已批准正式映射。"),
        })
        final_mappings.append(augmented)
    final_mappings.extend(approved_rows)
    final_fields = list(dict.fromkeys(list(task11_mappings[0]) + required_mapping_fields))
    write_csv(OUT / "APPLICATION_TASK12_FINAL_EVENT_MAPPINGS.csv", final_mappings, final_fields)

    remaining_other = [row for row in task11_other if row["stable_event_id"] not in APPROVALS]
    for row in remaining_other:
        review = next(item for item in reviews if item["stable_event_id"] == row["stable_event_id"])
        row["unclassified_reason_code"] = review["final_status"].upper()
        row["unclassified_reason"] = review["final_reason"]
    write_csv(OUT / "APPLICATION_TASK12_FINAL_OTHER_EVENTS.csv", remaining_other, list(remaining_other[0]))

    task11_proposals = read_csv(TASK11 / "APPLICATION_TASK11_TAXONOMY_PROPOSALS.csv")
    proposal_rows = []
    for row in task11_proposals:
        if row["proposal_id"] == "TASK11-PENDING-008":
            continue
        status = "taxonomy_pending"
        resolution = ""
        if row["proposal_id"] in {"TASK11-GAP-001", "TASK11-GAP-002", "TASK11-PENDING-004", "TASK11-PENDING-005", "TASK11-PENDING-006"}:
            status = "finer_node_pending_parent_mapped"
            resolution = "任务十二使用现有正式父级完成映射；细分节点未获批准，正式树不变。"
        elif row["proposal_id"] == "TASK11-PENDING-007":
            status = "pending_evidence_and_taxonomy"
            resolution = "直接风电叶片应用证据仍不足，未映射；节点建议继续待审。"
        else:
            resolution = "相关APP-14路径未获正式批准，现有节点不能准确替代。"
        proposal_rows.append({**row, "task12_status": status, "task12_resolution": resolution})
    write_csv(OUT / "APPLICATION_TASK12_TAXONOMY_PROPOSALS.csv", proposal_rows, list(proposal_rows[0]))

    active = [row for row in final_mappings if row.get("display_active") == "yes"]
    active_ids = {row["stable_event_id"] for row in active}
    mapping_counts = Counter(row["stable_event_id"] for row in active)
    reconciled = [
        {"metric": "effective_events", "before": 558, "after": 558, "delta": 0},
        {"metric": "classified_events", "before": 454, "after": 461, "delta": 7},
        {"metric": "other_events", "before": 104, "after": 97, "delta": -7},
        {"metric": "active_mappings", "before": 516, "after": 523, "delta": 7},
        {"metric": "multi_application_events", "before": 55, "after": sum(value > 1 for value in mapping_counts.values()),
         "delta": sum(value > 1 for value in mapping_counts.values()) - 55},
        {"metric": "taxonomy_nodes", "before": 310, "after": 310, "delta": 0},
        {"metric": "task12_reviewed_events", "before": 0, "after": 104, "delta": 104},
        {"metric": "pending_evidence", "before": 94, "after": 94, "delta": 0},
        {"metric": "pending_taxonomy_approval", "before": 8, "after": 3, "delta": -5},
        {"metric": "resolved_parent_mapping", "before": 0, "after": 7, "delta": 7},
    ]
    assert len(active_ids) == 461 and len(remaining_other) == 97 and len(active) == 523
    write_csv(OUT / "APPLICATION_TASK12_FINAL_RECONCILIATION.csv", reconciled, list(reconciled[0]))

    CANONICAL.mkdir(parents=True, exist_ok=True)
    write_csv(CANONICAL / "APPLICATION_TAXONOMY_V2.csv", taxonomy, list(taxonomy[0]))
    write_csv(CANONICAL / "APPLICATION_EVENT_MAPPINGS_V4.csv", final_mappings, final_fields)
    write_csv(CANONICAL / "APPLICATION_OTHER_EVENTS_V4.csv", remaining_other, list(remaining_other[0]))
    version = {
        "version": "task12-v4", "published_date": COMPLETED_DATE,
        "effective_events": 558, "classified_events": 461, "other_events": 97,
        "active_mappings": 523, "taxonomy_nodes": 310,
        "source_task": "work/materials/application_classification/task_12",
        "taxonomy_policy": "No pending node was approved; seven events use existing approved parent nodes.",
    }
    (CANONICAL / "APPLICATION_DATA_VERSION.json").write_text(
        json.dumps(version, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (CANONICAL / "README.md").write_text(
        "# Canonical application classification data\n\n"
        "These versioned files are the production data source for the materials application view. "
        "Task 12 adds seven evidence-reviewed parent-level mappings while retaining 97 unresolved events. "
        "The approved 310-node taxonomy is unchanged.\n",
        encoding="utf-8",
    )
    print({
        "reviewed": len(reviews), "approved_events": len(APPROVALS), "new_mappings": len(approved_rows),
        "classified": len(active_ids), "other": len(remaining_other), "active_mappings": len(active),
        "multi_application_events": sum(value > 1 for value in mapping_counts.values()),
    })


if __name__ == "__main__":
    main()
