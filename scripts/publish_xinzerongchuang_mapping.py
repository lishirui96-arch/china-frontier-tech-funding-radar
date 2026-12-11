from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "classification_basis" / "application"
EVENT_ID = "29578589-bba2-5595-b81e-bf2123f5a9ea"


def read_csv(name: str) -> tuple[list[str], list[dict[str, str]]]:
    with (APP / name).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def write_csv(name: str, fields: list[str], rows: list[dict[str, str]]) -> None:
    with (APP / name).open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


taxonomy_fields, taxonomy = read_csv("APPLICATION_TAXONOMY_V5.csv")
assert not any(row["category_id"] == "APP-16-09" for row in taxonomy)
taxonomy.append({
    "taxonomy_dimension": "application",
    "category_id": "APP-16-09",
    "parent_id": "APP-16",
    "category_level": "2",
    "category_name": "通用金属及电子功能件研发与制造技术",
    "category_path": "跨行业材料产品功能与制造技术 > 通用金属及电子功能件研发与制造技术",
    "display_order": "9",
    "source_version": "task16_v6",
    "website_status": "formal",
    "approval_status": "approved",
})
write_csv("APPLICATION_TAXONOMY_V6.csv", taxonomy_fields, taxonomy)

approval_fields, approvals = read_csv("APPLICATION_TAXONOMY_APPROVAL_RECORD_V5.csv")
approvals.append({
    "category_id": "APP-16-09",
    "category_name": "通用金属及电子功能件研发与制造技术",
    "parent_id": "APP-16",
    "category_level": "2",
    "business_definition": "面向跨行业通讯、电子及工业装备场景，开展通用金属功能件、电子功能件及其制造技术研发。",
    "inclusion_and_exclusion_boundary": "纳入企业资料明确指向金属制品、通讯或电子功能件及相关机械制造技术的业务；排除只有宽泛新材料或一般机械经营范围、且没有一致业务线索的企业。不得据此声称具体终端客户或商业化订单。",
    "duplicate_review": "passed_with_product_function_scope",
    "approval_status": "approved",
    "approval_basis": "user_directed_taxonomy_expansion_2026-12-11",
    "approved_date": "2026-12-11",
    "other_historical_nodes_changed": "no",
})
write_csv("APPLICATION_TAXONOMY_APPROVAL_RECORD_V6.csv", approval_fields, approvals)

mapping_fields, mappings = read_csv("APPLICATION_EVENT_MAPPINGS_V8.csv")
assert not any(row["stable_event_id"] == EVENT_ID for row in mappings)
mappings.append({
    "stable_event_id": EVENT_ID,
    "company_id": "736f6e8b-c75a-5e9a-9618-426c939078d6",
    "company": "新泽熔创",
    "event_date": "2026-11-18",
    "round": "天使轮",
    "category_id": "APP-16-09",
    "category_name": "通用金属及电子功能件研发与制造技术",
    "category_path": "跨行业材料产品功能与制造技术 > 通用金属及电子功能件研发与制造技术",
    "category_level": "2",
    "mapping_type": "primary",
    "primary_or_secondary": "primary",
    "mapping_status": "provisional_classified",
    "display_active": "yes",
    "candidate_scope": "user_directed_task16_followup",
    "source_task": "task_16_followup",
    "application_stage": "R&D",
    "evidence_url": "https://vc.pedaily.cn/invest/461467.html",
    "evidence_title": "新泽熔创融资事件及业务方向",
    "evidence_excerpt": "融资披露指向新材料技术研发并巩固通讯设备领域布局；历史审核同时记录金属制品和机械研发经营方向。尚未核实具体产品、客户或商业化订单。",
    "evidence_level": "C",
    "review_decision": "provisional_classification",
    "task09_eligibility": "approved_for_user_directed_followup",
    "audit_status": "provisional_pass",
    "audit_reason": "根据用户指定分类方向，将一致的通讯设备、金属制品与机械研发线索归入通用金属及电子功能件研发与制造技术；不声称已核实具体终端应用。",
    "primary_pending_confirmation": "no",
    "company_name": "新泽熔创",
    "application_product": "通用金属及电子功能件研发与制造技术",
    "downstream_application": "跨行业产品功能，具体终端行业未确认",
    "evidence_date": "2026-12-11",
    "review_status": "provisional_classification",
    "classification_reason": "现有线索一致支持金属、通讯及机械制造技术方向，但缺少具体产品与客户证据，因此按C级产品功能分类暂定接入。",
    "classification_confidence": "C",
    "classification_basis_type": "product_function_classification",
    "verification_status": "provisional_classification",
    "provisional_classification": "yes",
    "inference_reason": "融资披露与历史经营线索共同指向通讯设备、金属制品和机械研发制造方向；终端行业及商业化状态未核实。",
    "business_role": "material_equipment",
    "mapping_scope": "cross_industry_product_function",
    "product_function": "通用金属及电子功能件研发与制造技术",
    "terminal_application_status": "not_asserted",
})
write_csv("APPLICATION_EVENT_MAPPINGS_V9.csv", mapping_fields, mappings)

other_fields, other = read_csv("APPLICATION_OTHER_EVENTS_V8.csv")
assert sum(row["stable_event_id"] == EVENT_ID for row in other) == 1
write_csv("APPLICATION_OTHER_EVENTS_V9.csv", other_fields, [row for row in other if row["stable_event_id"] != EVENT_ID])

confidence_fields, confidence = read_csv("APPLICATION_CONFIDENCE_REVIEW_V8.csv")
target = next(row for row in confidence if row["stable_event_id"] == EVENT_ID)
target.update({
    "verification_status": "provisional_classification",
    "classification_confidence": "C",
    "category_ids": "APP-16-09",
    "mapping_count": "1",
    "classification_basis_types": "product_function_classification",
    "business_role": "material_equipment",
    "review_source": "user_directed_task16_followup",
    "mapping_scope": "cross_industry_product_function",
    "product_function": "通用金属及电子功能件研发与制造技术",
    "final_application_state": "provisional_classification",
    "state_reason": "现有通讯设备、金属制品和机械研发线索支持C级产品功能分类；具体产品、客户和终端行业仍待核实。",
})
write_csv("APPLICATION_CONFIDENCE_REVIEW_V9.csv", confidence_fields, confidence)

potential_fields, potential = read_csv("APPLICATION_POTENTIAL_MAPPINGS_V8.csv")
write_csv("APPLICATION_POTENTIAL_MAPPINGS_V9.csv", potential_fields, potential)

boundary_source = "APPLICATION_FINAL_BOUNDARY_REVIEW_V1.csv" if (APP / "APPLICATION_FINAL_BOUNDARY_REVIEW_V1.csv").is_file() else "APPLICATION_FINAL_BOUNDARY_REVIEW.csv"
boundary_fields, boundary = read_csv(boundary_source)
if not (APP / "APPLICATION_FINAL_BOUNDARY_REVIEW_V1.csv").is_file():
    write_csv("APPLICATION_FINAL_BOUNDARY_REVIEW_V1.csv", boundary_fields, boundary)
boundary_target = next(row for row in boundary if row["stable_event_id"] == EVENT_ID)
boundary_target.update({
    "boundary_review_status": "resolved_for_application_mapping",
    "boundary_decision": "included_as_provisional_product_function",
    "evidence_excerpt": "用户指定将一致的通讯设备、金属制品和机械研发方向归入APP-16-09；具体产品、客户和终端行业仍待核实。",
    "exclusion_recommended": "no",
    "exclusion_reason": "已建立C级暂定产品功能映射，不提出排除。",
    "application_mapping_eligible": "yes",
})
write_csv("APPLICATION_FINAL_BOUNDARY_REVIEW_V2.csv", boundary_fields, boundary)
write_csv("APPLICATION_FINAL_BOUNDARY_REVIEW.csv", boundary_fields, boundary)

version = {
    "version": "task16-followup-v9",
    "published_date": "2026-12-11",
    "effective_events": 558,
    "confirmed_classified_events": 520,
    "provisional_classified_events": 30,
    "product_function_classified_events": 15,
    "other_events": 8,
    "confirmed_material_application_unknown_events": 3,
    "pending_material_boundary_events": 5,
    "active_mappings": 616,
    "product_function_mappings": 15,
    "potential_mappings": 0,
    "multi_application_events": 58,
    "taxonomy_nodes": 326,
    "approved_taxonomy_nodes": 314,
    "taxonomy_levels": {"level_1": 16, "level_2": 73, "level_3": 237},
    "source_task": "task_16_followup",
    "classification_policy": "Newzerongchuang is a C-confidence provisional product-function mapping. The mapping does not assert a verified product, customer, order or terminal industry.",
    "reconciliation": "520 confirmed + 30 provisional + 8 Other = 558.",
}
for name in ("APPLICATION_DATA_VERSION.json", "APPLICATION_DATA_VERSION_V9.json"):
    (APP / name).write_text(json.dumps(version, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

(APP / "APPLICATION_VERSION_NOTES_V9.md").write_text(
    "# Application data V9\n\n"
    "- 新增 `APP-16-09 通用金属及电子功能件研发与制造技术`。\n"
    "- 新泽熔创按用户指定方向建立C级暂定产品功能映射。\n"
    "- 该映射不声称已核实具体产品、客户、订单或终端行业。\n"
    "- 正式520起、暂定30起、Other 8起，合计558起；有效映射616条；分类树326节点。\n",
    encoding="utf-8",
)

print(version)
