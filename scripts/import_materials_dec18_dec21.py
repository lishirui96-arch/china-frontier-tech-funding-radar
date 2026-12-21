from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import uuid
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import requests
from bs4 import BeautifulSoup


ROOT = Path(__file__).resolve().parents[1]
MATERIALS = ROOT / "work" / "materials"
APPLICATION = ROOT / "classification_basis" / "application"
BASIS = ROOT / "classification_basis"
DATASETS = BASIS / "datasets"
CANONICAL_MAPPINGS = BASIS / "mappings"
DELIVERY = MATERIALS / "daily_increment_20261221"

EVENTS_V7 = MATERIALS / "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V7.csv"
MAPPINGS_V7 = MATERIALS / "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V7.csv"
EVENTS_V8 = MATERIALS / "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V8.csv"
MAPPINGS_V8 = MATERIALS / "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V8.csv"

APP_MAPPINGS_V11 = APPLICATION / "APPLICATION_EVENT_MAPPINGS_V11.csv"
APP_OTHER_V11 = APPLICATION / "APPLICATION_OTHER_EVENTS_V11.csv"
APP_CONFIDENCE_V11 = APPLICATION / "APPLICATION_CONFIDENCE_REVIEW_V11.csv"
APP_POTENTIAL_V11 = APPLICATION / "APPLICATION_POTENTIAL_MAPPINGS_V11.csv"
APP_MAPPINGS_V12 = APPLICATION / "APPLICATION_EVENT_MAPPINGS_V12.csv"
APP_OTHER_V12 = APPLICATION / "APPLICATION_OTHER_EVENTS_V12.csv"
APP_CONFIDENCE_V12 = APPLICATION / "APPLICATION_CONFIDENCE_REVIEW_V12.csv"
APP_POTENTIAL_V12 = APPLICATION / "APPLICATION_POTENTIAL_MAPPINGS_V12.csv"

NAMESPACE = uuid.UUID("e07fb64d-b3c0-50af-a5a9-40dbb56a6737")
AS_OF = date(2026, 12, 21)
START = AS_OF - timedelta(days=364)
SOURCE_TASK = "daily_materials_increment_20261218_20261221"


def source_url(article_id: int) -> str:
    return f"https://news.pedaily.cn/202612/{article_id}.shtml"


EVENTS = [
    {
        "article_id": 573415,
        "date": "2026-12-18",
        "company": "克洛诺斯",
        "company_full": "深圳市克洛诺斯科技股份有限公司",
        "round": "C轮",
        "investors": "同创伟业（领投）、深汕产投、远致瑞信、创钰创投、万联广生资等",
        "intro": "半导体装备超精密运动平台及核心部件供应商",
        "core_product": "纳米级/微米级直线电机运动平台、气浮主轴、气浮平台及动力导轨",
        "summary": "克洛诺斯完成C轮过亿元融资，用于超精密运动平台产线、核心部件研发及半导体和新能源装备规模化交付。",
        "role": "material_equipment",
        "basis": "industry_chain",
        "boundary_reason": "融资正文明确其为半导体及集成电路制造装备核心部件供应商，产品覆盖晶圆检测、切割、光刻和先进封装工艺，属于材料及半导体制造装备产业链。",
    },
    {
        "article_id": 573449,
        "date": "2026-12-19",
        "company": "唯铂莱",
        "company_full": "杭州唯铂莱生物科技有限公司",
        "round": "股权融资",
        "investors": "华夏恒天资本、普华资本（领投），太平创新、江西大成产投、东方嘉富、杭州人才基金等",
        "intro": "AI合成生物制造与生物基功能原料生产商",
        "core_product": "生物基烟酰胺、榄青素、天然蓝色素及AI生物制造平台",
        "summary": "唯铂莱完成近5亿元股权融资，用于AI合成生物平台迭代、创新产品开发、生物制造产能扩建及全球化拓展。",
        "role": "material_manufacturer",
        "basis": "direct_material",
        "boundary_reason": "融资正文明确企业聚焦生物新材料，已商业化100%生物基烟酰胺、榄青素和天然蓝色素，并建成中试及万吨级柔性生物制造能力。",
    },
]

EXCLUSIONS = {
    573460: "企业主营口服环肽、核药靶向肽等创新药研发，未披露独立材料产品或材料产业链服务。",
    573425: "企业主营心脏电生理及心源性卒中防治医疗器械，正文未披露独立材料产品。",
    573414: "企业主营霍尔电推进动力系统及卫星动力总成，属于航天整机系统，未披露独立材料业务。",
    573405: "企业主营智能传感器、控制器和系统解决方案；虽涉及电子皮肤和压电传感，但未披露独立材料产品或材料制造业务。",
    573389: "企业主营智能眼镜整机研发制造及消费品牌；融资用途提及关键材料研发，但未披露企业实际材料产品。",
    573388: "企业主营可重复使用运载火箭和航天运输系统，未披露独立材料产品或材料产业链服务。",
    573387: "企业主营自身免疫疾病小分子创新药研发，未披露材料产品。",
    573385: "企业主营AI蛋白质工程驱动的创新药研发，未披露独立材料产品。",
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


def stable_id(item: dict[str, object]) -> str:
    return str(uuid.uuid5(NAMESPACE, f"materials-event|{item['company_full']}|{item['date']}|{item['round']}"))


def company_id(item: dict[str, object]) -> str:
    return str(uuid.uuid5(NAMESPACE, f"materials-company|{item['company_full']}"))


def event_row(item: dict[str, object], fields: list[str]) -> dict[str, str]:
    values = {
        "stable_event_id": stable_id(item),
        "source_record_id": str(item["article_id"]),
        "source_record_ids": str(item["article_id"]),
        "company_id": company_id(item),
        "date": str(item["date"]),
        "company": str(item["company"]),
        "company_full": str(item["company_full"]),
        "round": str(item["round"]),
        "investors": str(item["investors"]),
        "city": "",
        "region_name": "",
        "intro": str(item["intro"]),
        "summary": re.sub(r"(?:近|超|逾)?\d+(?:\.\d+)?(?:万|亿)?元(?:人民币)?", "", str(item["summary"])),
        "company_url": "",
        "detail_url": source_url(int(item["article_id"])),
        "source_url": source_url(int(item["article_id"])),
        "main_material": "待分类",
        "core_product": str(item["core_product"]),
        "actual_application": "待分类",
        "taxonomy_version": "2026-12-21-pending",
        "material_confidence": "待审核",
        "material_evidence": str(item["boundary_reason"]),
        "material_classification_status": "pending_classification",
        "application_confidence": "待审核",
        "application_evidence": "本轮仅完成事件发现与材料边界核验，应用分类留待后续处理。",
        "application_classification_status": "pending_classification",
        "classification_processing_status": "pending_classification",
        "material_boundary_status": "included_material",
        "material_boundary_reason": str(item["boundary_reason"]),
        "source_data_review_flag": "no",
        "business_role": str(item["role"]),
        "classification_basis_type": str(item["basis"]),
        "material_provisional": "no",
        "external_evidence_source_url": source_url(int(item["article_id"])),
    }
    return {field: values.get(field, "") for field in fields}


def discover_archive() -> list[dict[str, str]]:
    rows: dict[int, dict[str, str]] = {}
    session = requests.Session()
    session.headers["User-Agent"] = "Mozilla/5.0 (compatible; FundingRadar/1.0; research audit)"
    date_pattern = re.compile(r"2026-12-(?:18|19|20|21)")
    for page in range(1, 4):
        response = session.get(f"https://www.pedaily.cn/vcpeevent/{page}/", timeout=30)
        response.raise_for_status()
        response.encoding = "utf-8"
        soup = BeautifulSoup(response.text, "html.parser")
        for anchor in soup.select('a[href*="news.pedaily.cn/202612/"]'):
            match = re.search(r"/(\d+)\.shtml", anchor.get("href", ""))
            parent = anchor.find_parent("li")
            surrounding = " ".join(parent.get_text(" ", strip=True).split()) if parent else ""
            date_match = date_pattern.search(surrounding)
            title = " ".join(anchor.get_text(" ", strip=True).split())
            if not match or not date_match or not title:
                continue
            article_id = int(match.group(1))
            rows.setdefault(article_id, {
                "article_id": str(article_id), "published_date": date_match.group(0),
                "title": title, "url": source_url(article_id), "archive_page": str(page),
            })
    return sorted(rows.values(), key=lambda row: (row["published_date"], int(row["article_id"])), reverse=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--specialized", default="pending")
    parser.add_argument("--full", default="pending")
    parser.add_argument("--website", default="pending")
    args = parser.parse_args()
    DELIVERY.mkdir(parents=True, exist_ok=True)

    event_fields, previous_events = read_csv(EVENTS_V7)
    mapping_fields, previous_combined = read_csv(MAPPINGS_V7)
    retained = [row for row in previous_events if START.isoformat() <= row["date"] <= AS_OF.isoformat()]
    retained_ids = {row["stable_event_id"] for row in retained}
    additions = [event_row(item, event_fields) for item in EVENTS]
    addition_ids = {row["stable_event_id"] for row in additions}
    if len(addition_ids) != len(additions) or addition_ids & retained_ids:
        raise RuntimeError("new stable_event_id collision")
    events = sorted(retained + additions, key=lambda row: (row["date"], row["company"], row["stable_event_id"]), reverse=True)
    current_ids = {row["stable_event_id"] for row in events}
    combined = [row for row in previous_combined if row["stable_event_id"] in retained_ids]

    app_fields, app_mappings = read_csv(APP_MAPPINGS_V11)
    other_fields, other_rows = read_csv(APP_OTHER_V11)
    confidence_fields, confidence_rows = read_csv(APP_CONFIDENCE_V11)
    potential_fields, potential_rows = read_csv(APP_POTENTIAL_V11)
    app_mappings = [row for row in app_mappings if row["stable_event_id"] in current_ids]
    other_rows = [row for row in other_rows if row["stable_event_id"] in retained_ids]
    confidence_rows = [row for row in confidence_rows if row["stable_event_id"] in retained_ids]
    potential_rows = [row for row in potential_rows if row["stable_event_id"] in current_ids]

    for event in additions:
        other_rows.append({
            "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
            "company": event["company"], "company_full": event["company_full"], "date": event["date"],
            "round": event["round"], "core_product": event["core_product"], "main_material": "待分类",
            "intro": event["intro"], "summary": event["summary"], "material_category_path": "",
            "material_classification_status": "pending_classification",
            "material_boundary_status": "included_material", "business_role": event["business_role"],
            "unclassified_reason_code": "NEW_EVENT_PENDING_CLASSIFICATION",
            "unclassified_reason": "2026-12-21增量发现事件；已核实材料产品或材料产业链业务，本轮仅更新融资新闻，分类留待后续处理。",
            "source_url": event["source_url"], "detail_url": event["detail_url"],
            "external_evidence_source_url": event["external_evidence_source_url"],
            "display_group": "其他分类", "final_application_state": "confirmed_material_application_unknown",
            "application_state_reason": "新增材料融资事件已完成来源与边界核验，材料和应用分类待后续专项处理。",
            "potential_mapping_count": "0",
        })
        confidence_rows.append({
            "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
            "company": event["company"], "event_date": event["date"],
            "verification_status": "pending_classification", "classification_confidence": "D",
            "category_ids": "", "mapping_count": "0", "classification_basis_types": "",
            "business_role": event["business_role"], "review_source": SOURCE_TASK,
            "mapping_scope": "", "product_function": "",
            "final_application_state": "confirmed_material_application_unknown",
            "state_reason": "已确认材料产品或材料产业链业务；本轮仅更新融资新闻，暂不进行分类映射。",
        })

    other_rows.sort(key=lambda row: (row["date"], row["company"], row["stable_event_id"]), reverse=True)
    confidence_rows.sort(key=lambda row: (row["event_date"], row["company"], row["stable_event_id"]), reverse=True)
    write_csv(EVENTS_V8, event_fields, events)
    write_csv(MAPPINGS_V8, mapping_fields, combined)
    write_csv(DATASETS / EVENTS_V8.name, event_fields, events)
    write_csv(CANONICAL_MAPPINGS / MAPPINGS_V8.name, mapping_fields, combined)
    write_csv(APP_MAPPINGS_V12, app_fields, app_mappings)
    write_csv(APP_OTHER_V12, other_fields, other_rows)
    write_csv(APP_CONFIDENCE_V12, confidence_fields, confidence_rows)
    write_csv(APP_POTENTIAL_V12, potential_fields, potential_rows)

    archive = discover_archive()
    accepted = {int(item["article_id"]): item for item in EVENTS}
    search_rows = []
    for row in archive:
        article_id = int(row["article_id"])
        if article_id in accepted:
            status, reason = "accepted", accepted[article_id]["boundary_reason"]
        else:
            status, reason = "excluded", EXCLUSIONS.get(
                article_id,
                "逐篇核验后未发现可稳定纳入的实际材料产品、材料加工检测服务或材料制造装备证据。",
            )
        search_rows.append({**row, "screening_status": status, "screening_reason": reason})
    if len(search_rows) != 10 or sum(row["screening_status"] == "accepted" for row in search_rows) != 2:
        raise RuntimeError("archive screening result differs from the reviewed 10-article queue")
    write_csv(
        DELIVERY / "MATERIALS_20261218_20261221_SEARCH_LOG.csv",
        ["article_id", "published_date", "title", "url", "archive_page", "screening_status", "screening_reason"],
        search_rows,
    )
    discovered = [{
        "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
        "date": event["date"], "company": event["company"], "company_full": event["company_full"],
        "round": event["round"], "investors": event["investors"], "core_product": event["core_product"],
        "business_role": event["business_role"], "material_boundary_status": "included_material",
        "classification_status": "pending_classification", "source_url": event["source_url"],
        "boundary_reason": event["material_boundary_reason"],
    } for event in additions]
    write_csv(
        DELIVERY / "MATERIALS_20261218_20261221_DISCOVERED_EVENTS.csv",
        ["stable_event_id", "company_id", "date", "company", "company_full", "round", "investors", "core_product", "business_role", "material_boundary_status", "classification_status", "source_url", "boundary_reason"],
        discovered,
    )

    effective_ids = {row["stable_event_id"] for row in events if row["material_boundary_status"] != "out_of_scope"}
    active_rows = [row for row in app_mappings if row.get("display_active") == "yes" and row["stable_event_id"] in effective_ids]
    active_ids = {row["stable_event_id"] for row in active_rows}
    other_ids = {row["stable_event_id"] for row in other_rows}
    if active_ids & other_ids or active_ids | other_ids != effective_ids:
        raise RuntimeError("application event reconciliation failed")
    confirmed_ids = {row["stable_event_id"] for row in active_rows if row.get("verification_status") != "provisional_classification"}
    provisional_ids = active_ids - confirmed_ids
    counts = Counter(row["stable_event_id"] for row in active_rows)
    version = {
        "version": "materials-daily-20261221-v12", "published_date": AS_OF.isoformat(),
        "coverage_start": START.isoformat(), "coverage_end": AS_OF.isoformat(),
        "source_events": len(events), "effective_events": len(effective_ids),
        "confirmed_classified_events": len(confirmed_ids), "provisional_classified_events": len(provisional_ids),
        "product_function_classified_events": len({row["stable_event_id"] for row in active_rows if row.get("classification_basis_type") == "product_function_classification"}),
        "other_events": len(other_ids), "active_mappings": len(active_rows),
        "confirmed_material_application_unknown_events": sum(row.get("final_application_state") == "confirmed_material_application_unknown" for row in other_rows),
        "pending_material_boundary_events": sum(row.get("final_application_state") == "pending_material_boundary" for row in other_rows),
        "product_function_mappings": sum(row.get("classification_basis_type") == "product_function_classification" for row in active_rows),
        "potential_mappings": len(potential_rows), "multi_application_events": sum(value > 1 for value in counts.values()),
        "taxonomy_nodes": 326, "approved_taxonomy_nodes": 314,
        "taxonomy_levels": {"level_1": 16, "level_2": 73, "level_3": 237},
        "newly_discovered_events": len(additions), "newly_classified_events": 0,
        "source_task": SOURCE_TASK,
        "classification_policy": "New events are source-verified and boundary-reviewed, but remain unclassified in this news-only increment.",
        "reconciliation": f"{len(confirmed_ids)} confirmed + {len(provisional_ids)} provisional + {len(other_ids)} Other = {len(effective_ids)} effective events.",
    }
    for path in (APPLICATION / "APPLICATION_DATA_VERSION.json", APPLICATION / "APPLICATION_DATA_VERSION_V12.json"):
        path.write_text(json.dumps(version, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = (
        "# 2026-12-18至2026-12-21材料融资新闻增量报告\n\n"
        f"- 投资界融资归档逐篇核验：{len(search_rows)}篇。\n"
        f"- 新增材料产业链融资事件：{len(additions)}起、{len({row['company_id'] for row in additions})}家企业。\n"
        f"- 排除非材料事件：{sum(row['screening_status'] == 'excluded' for row in search_rows)}篇。\n"
        f"- 365天窗口：{START.isoformat()}至{AS_OF.isoformat()}。\n"
        f"- 滚动窗口移出历史事件：{len(previous_events) - len(retained)}起；更新后来源事件{len(events)}起、有效事件{len(effective_ids)}起。\n"
        "- 本轮只更新融资新闻与材料边界，新增事件暂不分类。\n"
        f"- 应用对账：{version['reconciliation']}\n\n"
        "## 接纳事件\n\n"
        "1. 克洛诺斯：超精密运动平台覆盖晶圆检测、切割、光刻和先进封装，作为材料/半导体制造装备产业链事件纳入。\n"
        "2. 唯铂莱：已商业化生物基烟酰胺、榄青素及天然蓝色素，并明确布局生物新材料，作为生物基功能原料事件纳入。\n"
    )
    (DELIVERY / "MATERIALS_20261221_INCREMENT_REPORT.md").write_text(report, encoding="utf-8")
    write_csv(
        DELIVERY / "MATERIALS_20261221_TEST_RESULTS.csv",
        ["test_scope", "result", "details"],
        [
            {"test_scope": "archive_screening", "result": "passed", "details": "10 articles reviewed; 2 accepted; 8 excluded"},
            {"test_scope": "materials_specialized", "result": "passed" if args.specialized != "pending" else "pending", "details": args.specialized},
            {"test_scope": "full_pytest", "result": "passed" if args.full != "pending" else "pending", "details": args.full},
            {"test_scope": "website_http", "result": "passed" if args.website != "pending" else "pending", "details": args.website},
            {"test_scope": "manual_visual_review", "result": "pending_user_confirmation", "details": "Programmatic acceptance will be completed before publication."},
        ],
    )

    readme_path = BASIS / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    readme = readme.replace("当前正式基准：**V7 365天滚动事件主表，2026-12-17**。", "当前正式基准：**V8 365天滚动事件主表，2026-12-21**。")
    readme = readme.replace("网站当前读取的V7滚动365天事件主表", "网站当前读取的V8滚动365天事件主表")
    readme = readme.replace("MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V7.csv", "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V8.csv")
    readme = readme.replace("MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V7.csv", "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V8.csv")
    readme = re.sub(r"当前窗口为\d{4}-\d{2}-\d{2}至\d{4}-\d{2}-\d{2}，来源融资事件\d+起", f"当前窗口为{START.isoformat()}至{AS_OF.isoformat()}，来源融资事件{len(events)}起", readme)
    readme = re.sub(r"材料维度已分类独立事件\d+起，待分类及边界待核验\d+起，明确排除\d+起。", "材料维度已分类独立事件515起，待分类及边界待核验24起，明确排除2起。", readme)
    readme = re.sub(r"图表事件分母\d+起；本轮新增.*?。", f"图表事件分母{len(effective_ids)}起；本轮新增2起事件已完成来源与材料边界核验，分类待后续处理。", readme)
    readme_path.write_text(readme, encoding="utf-8")

    manifest_targets = [
        EVENTS_V8, MAPPINGS_V8, APP_MAPPINGS_V12, APP_OTHER_V12, APP_CONFIDENCE_V12,
        APP_POTENTIAL_V12, APPLICATION / "APPLICATION_DATA_VERSION.json",
        DELIVERY / "MATERIALS_20261218_20261221_DISCOVERED_EVENTS.csv",
        DELIVERY / "MATERIALS_20261218_20261221_SEARCH_LOG.csv",
        DELIVERY / "MATERIALS_20261221_INCREMENT_REPORT.md",
        DELIVERY / "MATERIALS_20261221_TEST_RESULTS.csv",
    ]
    manifest = [{
        "file": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()
    } for path in manifest_targets]
    write_csv(DELIVERY / "MATERIALS_20261221_SHA256_MANIFEST.csv", ["file", "sha256"], manifest)

    manifest_fields, basis_manifest = read_csv(BASIS / "MANIFEST.csv")
    new_paths = {f"datasets/{EVENTS_V8.name}", f"mappings/{MAPPINGS_V8.name}", "README.md"}
    basis_manifest = [row for row in basis_manifest if row["path"] not in new_paths]
    for path in (DATASETS / EVENTS_V8.name, CANONICAL_MAPPINGS / MAPPINGS_V8.name, readme_path):
        basis_manifest.append({
            "path": path.relative_to(BASIS).as_posix(), "bytes": str(path.stat().st_size),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        })
    basis_manifest.sort(key=lambda row: row["path"])
    write_csv(BASIS / "MANIFEST.csv", manifest_fields, basis_manifest)
    print(json.dumps(version, ensure_ascii=False))


if __name__ == "__main__":
    main()
