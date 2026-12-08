from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parent
EVENTS_V4 = ROOT / "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V4.csv"
MAPPINGS_V4 = ROOT / "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V4.csv"
TAXONOMY = ROOT / "MATERIALS_TAXONOMY_1207_V2_FULL.csv"
REMAINING_V4 = ROOT / "MATERIALS_58_REMAINING_UNCLASSIFIED.csv"

EVENTS_V5 = ROOT / "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V5.csv"
MAPPINGS_V5 = ROOT / "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V5.csv"
REMAINING_V5 = ROOT / "MATERIALS_V5_REMAINING_UNCLASSIFIED.csv"
AUDIT_V5 = ROOT / "MATERIALS_V5_MULTILABEL_CLASSIFICATION_AUDIT.csv"
REPORT_V5 = ROOT / "MATERIALS_V5_MULTILABEL_CLASSIFICATION_REPORT.md"


CORRECTIONS = {
    "d58002ef-abc7-5d84-b69d-c90675576342": {
        "company": "封睿电子材料",
        "primary": "MAT-04",
        "secondary": ["MAT-02"],
        "main_material": "高性能纤维及复合材料、非金属矿物制品",
        "evidence": "经营范围明确包含高性能纤维及复合材料制造、非金属矿物制品制造，并列有金属基复合材料和陶瓷基复合材料销售。",
        "url": "https://www.zhaopin.com/companydetail/9133X3U10UDY0ZK6I3.htm",
        "provisional": "no",
    },
    "de12cf6c-9259-5457-871f-214a4965a5bb": {
        "company": "易飞得材料",
        "primary": "MAT-01",
        "secondary": ["MAT-02", "MAT-04"],
        "main_material": "金属材料、陶瓷材料、复合材料",
        "evidence": "经营范围明确包含金属材料、陶瓷材料和复合材料的研发、生产、检测及销售。",
        "url": "https://map.360.cn/?pid=shuidixy_b7cae89906b77021098563a1d2029501&src=sd-onebox",
        "provisional": "no",
    },
    "d5b15fff-53b7-5ee9-bb8a-0b0ae9fdf411": {
        "company": "深轨变幻",
        "primary": "MAT-04",
        "secondary": ["MAT-05"],
        "main_material": "高性能纤维及复合材料、石墨及碳素制品",
        "evidence": "经营范围明确包含高性能纤维及复合材料制造，以及石墨及碳素制品制造和销售。",
        "url": "https://shuidi.cn/company-56dbd822b57aef4ba03c1e0142594601.html",
        "provisional": "no",
    },
    "4ffa5ee6-e490-508e-b094-10df8524ba88": {
        "company": "创能惠通",
        "primary": "MAT-02-07",
        "secondary": [],
        "main_material": "富锂层状氧化物材料",
        "evidence": "公开企业资料明确标注富锂层状氧化物材料，属于电池无机化合物材料。",
        "url": "https://qiye.qizhidao.com/company/5771ba358f48b74af392e4385b54a22b.html",
        "provisional": "yes",
    },
    "c8deaea2-6798-5e71-b6a0-72d87908d222": {
        "company": "思科赛",
        "primary": "MAT-03",
        "secondary": [],
        "main_material": "合成材料",
        "evidence": "企业官网和公开经营资料明确包含合成材料制造；按本轮确认口径归入高分子材料一级，具体品种仍待细化。",
        "url": "http://www.xa-sks.com/",
        "provisional": "yes",
    },
    "d1669fb9-4307-5847-8a1d-951745fce519": {
        "company": "奇麟正维KylinWay",
        "primary": "MAT-01-08",
        "secondary": ["MAT-04-01"],
        "main_material": "高温超导线（带）材、金属复合功能材料",
        "evidence": "记录中的企业全称对应公开资料，明确研发生产高温超导线（带）材及高性能金属复合功能材料；品牌与主体关系仍保留人工核验标记。",
        "url": "https://map.360.cn/?pid=5e5750dc66855c17&src=sd-onebox",
        "provisional": "yes",
    },
}


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader.fieldnames or []), [dict(row) for row in reader]


def write_csv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def path_fields(category_id: str, nodes: dict[str, dict[str, str]]) -> dict[str, str]:
    chain: list[dict[str, str]] = []
    current = nodes[category_id]
    while current:
        chain.append(current)
        parent = current.get("parent_id", "")
        current = nodes.get(parent) if parent else None
    by_level = {int(node["category_level"]): node for node in chain}
    result: dict[str, str] = {}
    for level in (1, 2, 3):
        node = by_level.get(level)
        result[f"material_l{level}_id"] = node["category_id"] if node else ""
        result[f"material_l{level}_name"] = node["category_name"] if node else ""
    selected = nodes[category_id]
    result["material_category_path"] = selected["category_path"]
    result["material_matched_level"] = selected["category_level"]
    return result


def main() -> None:
    event_fields, events = read_csv(EVENTS_V4)
    mapping_fields, mappings = read_csv(MAPPINGS_V4)
    _, taxonomy = read_csv(TAXONOMY)
    remaining_fields, remaining = read_csv(REMAINING_V4)
    material_nodes = {
        row["category_id"]: row for row in taxonomy if row["taxonomy_dimension"] == "material"
    }

    event_by_id = {row["stable_event_id"]: row for row in events}
    if len(event_by_id) != len(events):
        raise RuntimeError("V4 events contain duplicate stable_event_id")
    if set(CORRECTIONS) - set(event_by_id):
        raise RuntimeError("correction event is missing from V4")

    audit_rows: list[dict[str, str]] = []
    for event_id, correction in CORRECTIONS.items():
        row = event_by_id[event_id]
        if row["company"] != correction["company"]:
            raise RuntimeError(f"company mismatch for {event_id}")
        row.update(path_fields(correction["primary"], material_nodes))
        row.update({
            "taxonomy_version": "1207-V2-multilabel",
            "main_material": correction["main_material"],
            "material_confidence": "中",
            "material_evidence": correction["evidence"],
            "material_classification_status": "classified_inferred",
            "classification_processing_status": "classified_material",
            "material_boundary_status": "included_material",
            "material_boundary_reason": correction["evidence"],
            "classification_basis_type": "inferred",
            "material_provisional": correction["provisional"],
            "external_evidence_source_url": correction["url"],
        })

        for mapping_type, category_ids in (
            ("primary", [correction["primary"]]),
            ("secondary", correction["secondary"]),
        ):
            for category_id in category_ids:
                node = material_nodes[category_id]
                audit_rows.append({
                    "stable_event_id": event_id,
                    "company_id": row["company_id"],
                    "company": row["company"],
                    "category_id": category_id,
                    "category_path": node["category_path"],
                    "mapping_type": mapping_type,
                    "count_in_category_statistics": "yes",
                    "classification_basis_type": "inferred",
                    "provisional": correction["provisional"],
                    "evidence_url": correction["url"],
                    "classification_reason": correction["evidence"],
                })

    corrected_ids = set(CORRECTIONS)
    mappings = [
        row for row in mappings
        if not (row["stable_event_id"] in corrected_ids and row["taxonomy_dimension"] == "material")
    ]
    for audit in audit_rows:
        event = event_by_id[audit["stable_event_id"]]
        node = material_nodes[audit["category_id"]]
        mappings.append({
            "stable_event_id": audit["stable_event_id"],
            "company_id": event["company_id"],
            "taxonomy_version": "1207-V2-multilabel",
            "taxonomy_dimension": "material",
            "category_id": audit["category_id"],
            "category_path": audit["category_path"],
            "matched_level": node["category_level"],
            "mapping_type": audit["mapping_type"],
            "confidence": "中",
            "evidence_reference": f"{audit['classification_reason']} 来源：{audit['evidence_url']}",
            "mapping_status": "classified_inferred",
        })

    mapping_keys = [
        (row["stable_event_id"], row["taxonomy_dimension"], row["category_id"], row["mapping_type"])
        for row in mappings
    ]
    if len(mapping_keys) != len(set(mapping_keys)):
        raise RuntimeError("V5 mappings contain duplicate event/category/type keys")

    remaining = [row for row in remaining if row["stable_event_id"] not in corrected_ids]
    write_csv(EVENTS_V5, event_fields, events)
    write_csv(MAPPINGS_V5, mapping_fields, sorted(
        mappings,
        key=lambda row: (row["stable_event_id"], row["taxonomy_dimension"], row["mapping_type"], row["category_id"]),
    ))
    write_csv(REMAINING_V5, remaining_fields, remaining)
    audit_fields = [
        "stable_event_id", "company_id", "company", "category_id", "category_path", "mapping_type",
        "count_in_category_statistics", "classification_basis_type", "provisional", "evidence_url",
        "classification_reason",
    ]
    write_csv(AUDIT_V5, audit_fields, audit_rows)

    secondary_count = sum(row["mapping_type"] == "secondary" for row in audit_rows)
    REPORT_V5.write_text(
        "# V5多标签材料分类纠偏报告\n\n"
        "## 口径\n\n"
        "融资事件仍按stable_event_id去重；同一事件有两个或以上明确材料类别时，每个对应类别均计1次。"
        "因此六大类别计数之和允许大于独立分类事件数。\n\n"
        "## 本轮调整\n\n"
        f"- 从待分类转为已分类：{len(CORRECTIONS)}起事件、{len(CORRECTIONS)}家企业。\n"
        f"- 新增主分类映射：{len(CORRECTIONS)}条。\n"
        f"- 新增辅助分类映射：{secondary_count}条。\n"
        f"- 剩余未分类：{len(remaining)}起事件。\n\n"
        "调整企业：" + "、".join(item["company"] for item in CORRECTIONS.values()) + "。\n\n"
        "奇麟正维KylinWay的材料分类依据来自记录所列企业全称，品牌与主体对应关系仍保留provisional标记。\n",
        encoding="utf-8",
    )

    print(f"events={len(events)} mappings={len(mappings)} remaining={len(remaining)} audit={len(audit_rows)}")


if __name__ == "__main__":
    main()
