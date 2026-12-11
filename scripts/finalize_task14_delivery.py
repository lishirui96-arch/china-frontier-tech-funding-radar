from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "classification_basis" / "application"
TASK = ROOT / "work" / "materials" / "application_classification" / "task_14"
DATE = "2026-12-11"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict[str, str]], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or list(rows[0])
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


DECISIONS = {
    "15c7e5aa-4ef0-5001-b235-472ea0f7615b": {
        "category_id": "APP-03", "confidence": "A", "basis": "direct_application",
        "verification": "confirmed_classification", "stage": "R&D",
        "evidence_url": "https://patents.google.com/patent/CN112054166B/zh",
        "evidence_title": "核壳结构电化学活性材料、制备方法和电池",
        "evidence_excerpt": "专利权人为苏州第一元素纳米技术有限公司；摘要明确该电化学活性材料及其制备方法用于电池。",
        "product": "碳纳米管及电化学活性材料", "application": "新能源电池材料研发",
        "reason": "企业专利将其电化学活性材料直接连接到电池用途；尚不能可靠细分正极或负极，归入APP-03一级。",
        "role": "material_manufacturer",
    },
    "65cc5c45-3b4c-5c7b-8532-4d81dfcf9fda": {
        "category_id": "APP-11-03", "confidence": "A", "basis": "direct_application",
        "verification": "confirmed_classification", "stage": "R&D",
        "evidence_url": "https://patents.google.com/patent/CN119346620A/zh",
        "evidence_title": "镍钢复合板高温塑性流动调控方法及加工设备",
        "evidence_excerpt": "专利权人为安徽中钢联新材料有限公司；专利明确研发加工镍钢复合板，并有钛钢复合板等企业专利形成产品交叉验证。",
        "product": "镍钢、钛钢等金属复合板", "application": "高性能工业金属复合材料",
        "reason": "企业专利直接证明金属复合板产品研发和加工用途，现有APP-11-03可准确承接。",
        "role": "material_manufacturer",
    },
    "7b9e9165-4565-5c59-92cb-c90091f3c04a": {
        "category_id": "APP-11-04-04", "confidence": "A", "basis": "direct_application",
        "verification": "confirmed_classification", "stage": "R&D",
        "evidence_url": "https://patents.google.com/patent/CN121319778A/zh",
        "evidence_title": "改性耐高温隔热防腐涂料及其制备方法",
        "evidence_excerpt": "申请人为陕西秦港智材科技有限公司；专利明确产品为耐高温、隔热、防腐涂料，并另有重防腐自修复涂料专利。",
        "product": "耐高温隔热防腐涂料", "application": "工业防腐表面工程",
        "reason": "企业专利直接证明防腐涂层的设计用途，与APP-11-04-04完全对应。",
        "role": "material_manufacturer",
    },
    "caf1998b-61c2-5254-b9cc-98a776e0c931": {
        "category_id": "APP-08-04", "confidence": "C", "basis": "reasonable_application_inference",
        "verification": "provisional_classification", "stage": "product_design",
        "evidence_url": "https://m.pedaily.cn/vc/company/11124.html",
        "evidence_title": "多肯新_橡胶混炼胶预混胶制造商｜投资界",
        "evidence_excerpt": "企业资料列明FKM、HNBR、NBR、EPDM等定制混炼胶和预混胶，并称终端客户涵盖国内主流车厂及新能源汽车头部企业。",
        "product": "特种橡胶混炼胶与预混胶", "application": "汽车及新能源汽车弹性体材料",
        "reason": "产品体系和客户行业一致指向汽车弹性体，但缺少具体客户项目原始文件，按C级暂定归入APP-08-04。",
        "role": "material_manufacturer",
    },
}


TAXONOMY_PENDING = {
    "c53af44c-d99c-5c71-8336-2fc272f31cf8": ("APP-15-01（建议）", "原子级制造与通用新材料研发平台未限定单一下游行业。"),
    "d71b071d-8be4-52d8-954d-6efb96132549": ("APP-15-01（建议）", "同一企业另一轮融资；原子级制造与通用新材料研发平台未限定单一下游行业。"),
    "f1f759e0-b202-5de6-bef4-7f19d46203cf": ("APP-15-01（建议）", "纳米科技成果转化平台缺少特定下游行业。"),
    "31acd606-3103-5be4-9a7e-9e060fc9b1fc": ("APP-15-02（建议）", "先进微球材料平台提供概念验证、中试熟化、性能测评和成果转化服务，横跨多种微球应用。"),
    "de12cf6c-9259-5457-871f-214a4965a5bb": ("APP-15-03（建议）", "材料加工、检测和多场耦合处理设备服务跨行业材料研发。"),
    "0a85aae3-b0c5-53b3-b525-983375f1ab19": ("APP-15-04（建议）", "新材料技术研发与推广服务未限定具体下游行业。"),
    "389194c8-fde3-51c4-9d2c-888d347b804f": ("APP-15-01（建议）", "纳米微球材料研发尚未披露特定终端应用。"),
}


BOUNDARY_REASONS = {
    "29578589-bba2-5595-b81e-bf2123f5a9ea": "通讯设备、金属制品和机械研发经营范围并存，但未找到实际材料产品、牌号、项目或客户，证据仍不足。",
    "79c3ad43-5531-59bc-b2be-0fdd0f18ef5c": "公开资料以软件、智能硬件、可穿戴设备及电子专用材料研发经营范围为主，未证明实际材料业务，证据仍不足。",
    "beb4f915-e84b-56fe-9f28-0587ee41f934": "经营范围覆盖大量材料类别但没有具体产品、产线、专利或客户项目，无法排除宽泛登记信息，证据仍不足。",
    "d0a510b6-346d-5a43-914f-cd2573d15c9d": "已确认专业技术服务及催化材料销售经营范围，但未找到实际材料服务项目或产品交付，证据仍不足。",
    "81f82d2c-8488-5789-834d-3bde5f7330fd": "企业名称指向医药，但公开材料仅有新材料研发等宽泛经营范围，未找到医药或材料产品，证据仍不足。",
    "00b7b422-c740-53ab-9174-087bca518b73": "仅取得出资设立和新材料行业记录，未找到实际产品、技术路线或客户，证据仍不足。",
}


SPECIFIC_REASONS = {
    "dd57e1d6-009c-5eb8-834b-e89842756acb": "已核实石墨及碳素制品与碳纳米管提纯专利，但未披露产品面向电池、热管理、工业或其他具体应用。",
    "9a0e713a-fad6-5314-9617-b941c55cfa2c": "现有外部链接实际指向其他企业的碳纳米管报道；未取得电创新材料自身产品或客户资料。",
    "b1d72fdb-d999-5a39-800f-35e1d802b361": "已核实芳纶浆粕及预分散专利，但专利资料未明确其摩擦、密封、防护或其他终端应用，不能按材料通用途径推断。",
    "d82c1182-0ba9-5a12-965b-89f048b36800": "仅确认高性能新材料研发定位，未取得具体材料产品、规格、专利用途或客户行业。",
    "ca0c6453-48ef-571d-af33-b9dc6895e015": "已核实PEEK产品，但PEEK同时覆盖汽车、医疗、增材制造和工业装备；缺少企业目标市场证据，不能选择节点。",
    "8cffc667-200d-5311-9f5a-92d96642095f": "仅确认复合材料研发生产，未取得树脂体系、增强体、牌号或航空汽车等下游证据。",
    "61430e23-4170-5d22-aa5a-fd6230a5248a": "已确认洁净煤转化和新型碳材料研发，但未证明产品是能源转换催化材料、储能材料或工业碳材料。",
    "f0168bbf-b689-528f-be13-064fab0e8d37": "已确认高熔体强度聚烯烃改性材料专利，但未披露汽车、包装、发泡或其他目标市场。",
    "c48804c9-62f8-51f7-a6b3-29ddd46b60bd": "已确认氯化法钛白粉产线，但现有分类树缺少可准确承接涂料、塑料、油墨和颜料应用的节点，且未披露企业主要下游。",
    "d3dda5f2-3869-5f66-a4c1-e2878ff952e3": "已确认石墨烯材料销售，但未取得导热、导电、储能、涂层或复合增强等企业实际用途。",
    "2f2a80e0-e884-54bc-884b-4b684a4cfede": "已确认铂金催化剂研发制造，但铂金催化剂可服务多类化学反应；未取得企业具体目标工艺或客户行业。",
    "783d47b9-2652-52be-8b2b-b97432614fee": "已确认碳纤维复合材料制品，但未取得航空、汽车、风电、增材制造或工业装备等具体终端证据。",
}


ROLE_OVERRIDES = {
    "dd57e1d6-009c-5eb8-834b-e89842756acb": "material_manufacturer",
    "b1d72fdb-d999-5a39-800f-35e1d802b361": "material_manufacturer",
    "ca0c6453-48ef-571d-af33-b9dc6895e015": "material_manufacturer",
    "0a85aae3-b0c5-53b3-b525-983375f1ab19": "material_service",
    "61430e23-4170-5d22-aa5a-fd6230a5248a": "material_research",
    "f0168bbf-b689-528f-be13-064fab0e8d37": "material_manufacturer",
    "c48804c9-62f8-51f7-a6b3-29ddd46b60bd": "material_manufacturer",
    "d3dda5f2-3869-5f66-a4c1-e2878ff952e3": "material_research",
    "389194c8-fde3-51c4-9d2c-888d347b804f": "material_research",
    "783d47b9-2652-52be-8b2b-b97432614fee": "material_manufacturer",
}


def main() -> None:
    TASK.mkdir(parents=True, exist_ok=True)
    old_mappings = read_csv(APP / "APPLICATION_EVENT_MAPPINGS_V5.csv")
    old_other = read_csv(APP / "APPLICATION_OTHER_EVENTS_V5.csv")
    taxonomy = read_csv(APP / "APPLICATION_TAXONOMY_V3.csv")
    old_confidence = read_csv(APP / "APPLICATION_CONFIDENCE_REVIEW_V5.csv")
    taxonomy_by_id = {row["category_id"]: row for row in taxonomy}
    assert len(old_other) == 29 and len({row["company_id"] for row in old_other}) == 28
    assert set(DECISIONS).issubset({row["stable_event_id"] for row in old_other})

    fields = list(old_mappings[0])
    new_rows: list[dict[str, str]] = []
    review_rows: list[dict[str, str]] = []
    search_rows: list[dict[str, str]] = []
    remaining: list[dict[str, str]] = []
    boundary_rows: list[dict[str, str]] = []
    old_by_id = {row["stable_event_id"]: row for row in old_other}

    for sequence, event in enumerate(old_other, 1):
        event_id = event["stable_event_id"]
        decision = DECISIONS.get(event_id)
        if decision:
            node = taxonomy_by_id[decision["category_id"]]
            status = decision["verification"]
            row = {field: "" for field in fields}
            row.update({
                "stable_event_id": event_id, "company_id": event["company_id"], "company": event["company"],
                "event_date": event["date"], "round": event["round"], "category_id": node["category_id"],
                "category_name": node["category_name"], "category_path": node["category_path"],
                "category_level": node["category_level"], "mapping_type": "primary", "primary_or_secondary": "primary",
                "mapping_status": "formal_classified" if status == "confirmed_classification" else "provisional_classified",
                "display_active": "yes", "candidate_scope": "task14_final_29", "source_task": "task_14",
                "application_stage": decision["stage"], "evidence_url": decision["evidence_url"],
                "evidence_title": decision["evidence_title"], "evidence_excerpt": decision["evidence_excerpt"],
                "evidence_level": decision["confidence"], "review_decision": status,
                "task09_eligibility": "approved_for_task14", "audit_status": "pass" if status == "confirmed_classification" else "provisional_pass",
                "audit_reason": decision["reason"], "primary_pending_confirmation": "no",
                "company_name": event["company"], "application_product": decision["product"],
                "downstream_application": decision["application"], "evidence_date": DATE,
                "review_status": status, "classification_reason": decision["reason"],
                "classification_confidence": decision["confidence"], "classification_basis_type": decision["basis"],
                "verification_status": status, "provisional_classification": "yes" if status == "provisional_classification" else "no",
                "inference_reason": decision["reason"] if status == "provisional_classification" else "",
                "business_role": decision["role"],
            })
            new_rows.append(row)
            final_status = status
            category = node["category_path"]
            reason = decision["reason"]
            evidence_url = decision["evidence_url"]
            evidence_excerpt = decision["evidence_excerpt"]
            confidence = decision["confidence"]
            basis = decision["basis"]
        elif event_id in TAXONOMY_PENDING:
            suggested, reason = TAXONOMY_PENDING[event_id]
            final_status, category, confidence, basis = "pending_taxonomy", suggested, "D", "industry_chain_application"
            evidence_url = event.get("external_evidence_source_url") or event["source_url"]
            evidence_excerpt = reason
            remaining.append({**event, "unclassified_reason_code": "PENDING_TAXONOMY", "unclassified_reason": reason})
        else:
            reason = BOUNDARY_REASONS.get(event_id) or SPECIFIC_REASONS[event_id]
            final_status = "pending_boundary" if event_id in BOUNDARY_REASONS else "insufficient_evidence"
            category, confidence, basis = "无法可靠建议正式分类路径（保留Other）", "D", "insufficient"
            evidence_url = event.get("external_evidence_source_url") or event["source_url"]
            evidence_excerpt = reason
            remaining.append({
                **event,
                "unclassified_reason_code": "PENDING_BOUNDARY" if final_status == "pending_boundary" else "INSUFFICIENT_EVIDENCE",
                "unclassified_reason": reason,
            })

        review_rows.append({
            "sequence": str(sequence), "stable_event_id": event_id, "company_id": event["company_id"],
            "company": event["company"], "company_full": event["company_full"], "event_date": event["date"],
            "known_product_or_service": event["core_product"], "prior_status": event["unclassified_reason_code"],
            "targeted_resolution_method": "历史证据复用；企业专利权人检索；产品、客户行业、政府项目与企业资料定向核验。",
            "evidence_url": evidence_url, "evidence_excerpt": evidence_excerpt,
            "suggested_category_path": category, "classification_confidence": confidence,
            "classification_basis_type": basis, "verification_status": final_status,
            "business_role": (DECISIONS.get(event_id) or {}).get("role") or event.get("business_role") or ROLE_OVERRIDES[event_id],
            "final_reason": reason, "completed_date": DATE,
        })
        search_rows.append({
            "stable_event_id": event_id, "company": event["company"],
            "search_scope": "产品牌号/企业专利权人/设计用途/客户行业/政府项目/历史证据",
            "source_url": evidence_url, "source_type": "enterprise_patent" if "patents.google.com" in evidence_url else "historical_or_company_profile",
            "result": final_status, "usable_for_mapping": "yes" if decision else "no",
            "search_note": reason, "checked_date": DATE,
        })
        if event_id in BOUNDARY_REASONS:
            boundary_rows.append({
                "stable_event_id": event_id, "company_id": event["company_id"], "company": event["company"],
                "original_material_boundary_status": event["material_boundary_status"],
                "task14_boundary_decision": "evidence_still_insufficient", "evidence_url": evidence_url,
                "decision_reason": BOUNDARY_REASONS[event_id], "exclusion_recommendation": "no",
                "v5_material_data_changed": "no",
            })

    final_mappings = old_mappings + new_rows
    active = [row for row in final_mappings if row["display_active"] == "yes"]
    active_by_event = Counter(row["stable_event_id"] for row in active)
    confirmed_ids = {row["stable_event_id"] for row in active if row["verification_status"] == "confirmed_classification"}
    provisional_ids = {row["stable_event_id"] for row in active if row["verification_status"] == "provisional_classification"}
    other_ids = {row["stable_event_id"] for row in remaining}
    assert (len(confirmed_ids), len(provisional_ids), len(other_ids)) == (504, 29, 25)
    assert not (confirmed_ids & provisional_ids or confirmed_ids & other_ids or provisional_ids & other_ids)
    assert len(confirmed_ids | provisional_ids | other_ids) == 558
    assert len(active) == 599 and sum(count > 1 for count in active_by_event.values()) == 58

    confidence_by_id = {row["stable_event_id"]: dict(row) for row in old_confidence}
    for row in new_rows:
        confidence_by_id[row["stable_event_id"]].update({
            "verification_status": row["verification_status"],
            "classification_confidence": row["classification_confidence"],
            "category_ids": row["category_id"], "mapping_count": "1",
            "classification_basis_types": row["classification_basis_type"],
            "business_role": row["business_role"], "review_source": "task_14",
        })
    for event_id in other_ids:
        review = next(row for row in review_rows if row["stable_event_id"] == event_id)
        confidence_by_id[event_id].update({
            "verification_status": review["verification_status"], "classification_confidence": "D",
            "category_ids": "", "mapping_count": "0", "classification_basis_types": review["classification_basis_type"],
            "business_role": review["business_role"], "review_source": "task_14",
        })

    taxonomy_proposals = [
        {"proposal_id": "APP-15", "proposed_parent_id": "", "proposed_level": "1", "proposed_name": "跨领域材料研发与产业技术服务", "business_definition": "面向多个材料门类、且无法由单一终端应用节点承接的独立研发、中试、检测与技术解决方案业务。", "approval_status": "pending_human_approval", "affected_events": "7", "overlap_control": "仅适用于已核实真实平台或服务业务且无明确主导下游行业；有明确行业服务对象时仍归入现有应用节点。"},
        {"proposal_id": "APP-15-01", "proposed_parent_id": "APP-15", "proposed_level": "2", "proposed_name": "通用材料研发平台", "business_definition": "跨材料体系开展研发或成果转化、无单一主导终端行业的平台。", "approval_status": "pending_human_approval", "affected_events": "4", "overlap_control": "不得承接仅有宽泛工商经营范围的企业。"},
        {"proposal_id": "APP-15-02", "proposed_parent_id": "APP-15", "proposed_level": "2", "proposed_name": "材料中试与产业化服务", "business_definition": "提供概念验证、中试熟化、原型制造和成果产业化的材料服务平台。", "approval_status": "pending_human_approval", "affected_events": "1", "overlap_control": "需有中试设施或公开服务内容。"},
        {"proposal_id": "APP-15-03", "proposed_parent_id": "APP-15", "proposed_level": "2", "proposed_name": "材料检测与表征", "business_definition": "跨行业提供材料性能检测、表征和验证服务。", "approval_status": "pending_human_approval", "affected_events": "1", "overlap_control": "不包含只销售通用仪器而无材料检测服务的企业。"},
        {"proposal_id": "APP-15-04", "proposed_parent_id": "APP-15", "proposed_level": "2", "proposed_name": "材料技术开发与解决方案", "business_definition": "跨行业提供材料配方、工艺开发、技术推广与综合解决方案。", "approval_status": "pending_human_approval", "affected_events": "1", "overlap_control": "已有明确下游行业时应使用该行业现有节点。"},
        {"proposal_id": "APP-12-05", "proposed_parent_id": "APP-12", "proposed_level": "2", "proposed_name": "涂料、油墨与颜料应用材料", "business_definition": "服务涂料、油墨、塑料着色与颜料体系的功能粉体和配方材料。", "approval_status": "pending_human_approval", "affected_events": "1", "overlap_control": "与APP-12-04成品涂层/镀层区分；本节点承接颜填料及涂料配方材料。"},
    ]

    write_csv(APP / "APPLICATION_EVENT_MAPPINGS_V6.csv", final_mappings, fields)
    write_csv(APP / "APPLICATION_OTHER_EVENTS_V6.csv", remaining, list(old_other[0]))
    write_csv(APP / "APPLICATION_CONFIDENCE_REVIEW_V6.csv", list(confidence_by_id.values()), list(old_confidence[0]))
    write_csv(TASK / "APPLICATION_TASK14_29_EVENT_REVIEW.csv", review_rows)
    write_csv(TASK / "APPLICATION_TASK14_SEARCH_LOG.csv", search_rows)
    write_csv(TASK / "APPLICATION_TASK14_NEW_MAPPINGS.csv", new_rows, fields)
    write_csv(TASK / "APPLICATION_TASK14_REMAINING_OTHER.csv", remaining, list(old_other[0]))
    write_csv(TASK / "APPLICATION_TASK14_BOUNDARY_REVIEW.csv", boundary_rows)
    write_csv(TASK / "APPLICATION_TASK14_TAXONOMY_PROPOSALS.csv", taxonomy_proposals)
    write_csv(TASK / "APPLICATION_TASK14_RECONCILIATION.csv", [
        {"metric": "effective_events", "before": "558", "after": "558", "delta": "0"},
        {"metric": "confirmed_classified_events", "before": "501", "after": "504", "delta": "3"},
        {"metric": "provisional_classified_events", "before": "28", "after": "29", "delta": "1"},
        {"metric": "other_events", "before": "29", "after": "25", "delta": "-4"},
        {"metric": "active_mappings", "before": "595", "after": "599", "delta": "4"},
        {"metric": "multi_application_events", "before": "58", "after": "58", "delta": "0"},
        {"metric": "taxonomy_nodes", "before": "310", "after": "310", "delta": "0"},
    ])
    version = {
        "version": "task14-v6", "published_date": DATE, "effective_events": 558,
        "confirmed_classified_events": 504, "provisional_classified_events": 29,
        "other_events": 25, "active_mappings": 599, "multi_application_events": 58,
        "taxonomy_nodes": 310, "approved_taxonomy_nodes": 298,
        "source_task": "work/materials/application_classification/task_14",
        "confidence_policy": "S/A/B are confirmed; C is provisional; D remains Other.",
        "taxonomy_policy": "Formal V3 taxonomy unchanged; APP-15 family and APP-12-05 are proposals pending human approval.",
    }
    version_text = json.dumps(version, ensure_ascii=False, indent=2) + "\n"
    (APP / "APPLICATION_DATA_VERSION.json").write_text(version_text, encoding="utf-8")
    (APP / "APPLICATION_DATA_VERSION_V6.json").write_text(version_text, encoding="utf-8")
    print({"reviewed": len(review_rows), "new_confirmed": 3, "new_provisional": 1, "remaining_other": len(remaining), "active_mappings": len(active)})


if __name__ == "__main__":
    main()
