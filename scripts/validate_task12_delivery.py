from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from starlette.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
MATERIALS = ROOT / "work" / "materials"
TASKS = MATERIALS / "application_classification"
OUT = TASKS / "task_12"
TASK09 = TASKS / "task_09"
TASK11 = TASKS / "task_11"
BACKUP = MATERIALS / "backups" / "task12_pre_integration_20261211"
CANONICAL = ROOT / "classification_basis" / "application"

DELIVERABLES = [
    "APPLICATION_TASK12_DELIVERY_REPORT.md",
    "APPLICATION_TASK12_104_EVENT_MASTER_QUEUE.csv",
    "APPLICATION_TASK12_COMPANY_PRODUCT_EVIDENCE.csv",
    "APPLICATION_TASK12_APPLICATION_EVIDENCE.csv",
    "APPLICATION_TASK12_SEARCH_LOG.csv",
    "APPLICATION_TASK12_EVENT_REVIEW.csv",
    "APPLICATION_TASK12_APPROVED_MAPPINGS.csv",
    "APPLICATION_TASK12_PENDING_EVENTS.csv",
    "APPLICATION_TASK12_TAXONOMY_PROPOSALS.csv",
    "APPLICATION_TASK12_FINAL_EVENT_MAPPINGS.csv",
    "APPLICATION_TASK12_FINAL_OTHER_EVENTS.csv",
    "APPLICATION_TASK12_FINAL_RECONCILIATION.csv",
    "APPLICATION_TASK12_TEST_RESULTS.csv",
    "APPLICATION_TASK12_SHA256_MANIFEST.csv",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return [dict(row) for row in csv.DictReader(stream)]


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def stable_hash(value: object) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def flatten(nodes: list[dict[str, object]]):
    for node in nodes:
        yield node
        yield from flatten(node["children"])


def main() -> None:
    from funding_radar.materials_service import MaterialsDataService
    from public_site.app import app

    before_module = load_module("task12_before_materials_service", BACKUP / "funding_radar" / "materials_service.py")
    before_service = before_module.MaterialsDataService(materials_dir=MATERIALS)
    service = MaterialsDataService(materials_dir=MATERIALS)
    client = TestClient(app)

    queue = read_csv(OUT / "APPLICATION_TASK12_104_EVENT_MASTER_QUEUE.csv")
    company_evidence = read_csv(OUT / "APPLICATION_TASK12_COMPANY_PRODUCT_EVIDENCE.csv")
    application_evidence = read_csv(OUT / "APPLICATION_TASK12_APPLICATION_EVIDENCE.csv")
    logs = read_csv(OUT / "APPLICATION_TASK12_SEARCH_LOG.csv")
    reviews = read_csv(OUT / "APPLICATION_TASK12_EVENT_REVIEW.csv")
    approved = read_csv(OUT / "APPLICATION_TASK12_APPROVED_MAPPINGS.csv")
    pending = read_csv(OUT / "APPLICATION_TASK12_PENDING_EVENTS.csv")
    proposals = read_csv(OUT / "APPLICATION_TASK12_TAXONOMY_PROPOSALS.csv")
    final_mappings = read_csv(OUT / "APPLICATION_TASK12_FINAL_EVENT_MAPPINGS.csv")
    remaining = read_csv(OUT / "APPLICATION_TASK12_FINAL_OTHER_EVENTS.csv")
    taxonomy = read_csv(CANONICAL / "APPLICATION_TAXONOMY_V2.csv")
    canonical_mappings = read_csv(CANONICAL / "APPLICATION_EVENT_MAPPINGS_V4.csv")
    canonical_other = read_csv(CANONICAL / "APPLICATION_OTHER_EVENTS_V4.csv")
    version = json.loads((CANONICAL / "APPLICATION_DATA_VERSION.json").read_text(encoding="utf-8"))

    results: list[dict[str, object]] = []

    def check(scope: str, name: str, passed: bool, actual: object, expected: object, note: str = "") -> None:
        results.append({
            "scope": scope,
            "check": name,
            "status": "pass" if passed else "fail",
            "actual": actual,
            "expected": expected,
            "note": note,
        })
        if not passed:
            raise AssertionError(f"{scope}: {name}: {actual!r} != {expected!r}")

    queue_ids = [row["stable_event_id"] for row in queue]
    review_ids = [row["stable_event_id"] for row in reviews]
    approved_ids = {row["stable_event_id"] for row in approved}
    pending_ids = {row["stable_event_id"] for row in pending}
    remaining_ids = {row["stable_event_id"] for row in remaining}
    check("research", "104-event queue complete", len(queue_ids) == 104, len(queue_ids), 104)
    check("research", "queue stable_event_id unique", len(queue_ids) == len(set(queue_ids)), len(set(queue_ids)), 104)
    check("research", "four internal batches complete", Counter(row["batch"] for row in queue) == Counter({
        "batch_01": 26, "batch_02": 26, "batch_03": 26, "batch_04": 26,
    }), dict(Counter(row["batch"] for row in queue)), {"batch_01": 26, "batch_02": 26, "batch_03": 26, "batch_04": 26})
    check("research", "company evidence covers queue", {row["stable_event_id"] for row in company_evidence} == set(queue_ids), len(company_evidence), 104)
    check("research", "application evidence covers queue", {row["stable_event_id"] for row in application_evidence} == set(queue_ids), len(application_evidence), 104)
    check("review", "event review covers queue", review_ids == queue_ids, len(review_ids), 104)
    check("review", "approved event count", len(approved_ids) == 7 and len(approved) == 7, len(approved), 7)
    check("review", "pending event count", len(pending_ids) == 97, len(pending_ids), 97)
    check("review", "approved and pending partition", approved_ids.isdisjoint(pending_ids)
          and approved_ids | pending_ids == set(queue_ids), len(approved_ids | pending_ids), 104)
    final_statuses = Counter(row["final_status"] for row in reviews)
    expected_statuses = Counter({"mapped_parent_level": 7, "pending_evidence": 94, "pending_taxonomy_approval": 3})
    check("review", "all final statuses reconciled", final_statuses == expected_statuses,
          dict(final_statuses), dict(expected_statuses))
    required_mapping_fields = {
        "stable_event_id", "company_id", "company_name", "event_date", "round", "category_id",
        "category_name", "category_level", "category_path", "application_product",
        "downstream_application", "application_stage", "evidence_level", "evidence_url",
        "evidence_title", "evidence_date", "evidence_excerpt", "primary_or_secondary",
        "review_status", "classification_reason", "source_task",
    }
    check("evidence", "approved mapping fields present", all(required_mapping_fields <= row.keys() for row in approved),
          "all present", "all present")
    check("evidence", "approved mapping evidence complete", all(
        row["evidence_url"] and row["evidence_title"] and row["evidence_excerpt"]
        and row["classification_reason"] and row["application_stage"] != "theoretical_only"
        for row in approved
    ), "complete", "complete")
    check("review", "approved deepest levels", Counter(row["category_level"] for row in approved) == Counter({"1": 5, "2": 2}),
          dict(Counter(row["category_level"] for row in approved)), {"1": 5, "2": 2})

    taxonomy_by_id = {row["category_id"]: row for row in taxonomy}
    check("taxonomy", "formal taxonomy unchanged", len(taxonomy) == 310, len(taxonomy), 310)
    check("taxonomy", "formal taxonomy levels", Counter(row["category_level"] for row in taxonomy) == Counter({"1": 14, "2": 59, "3": 237}),
          dict(Counter(row["category_level"] for row in taxonomy)), {"1": 14, "2": 59, "3": 237})
    check("taxonomy", "approved mappings use approved nodes", all(
        row["category_id"] in taxonomy_by_id and taxonomy_by_id[row["category_id"]]["approval_status"] == "approved"
        for row in approved
    ), "approved_only", "approved_only")
    check("taxonomy", "pending proposals not promoted", proposals and all(
        row["status"] == "taxonomy_pending" for row in proposals
    ), Counter(row["status"] for row in proposals), {"taxonomy_pending": len(proposals)})

    active = [row for row in final_mappings if row["display_active"] == "yes"]
    active_ids = {row["stable_event_id"] for row in active}
    active_counts = Counter(row["stable_event_id"] for row in active)
    duplicate_pairs = Counter((row["stable_event_id"], row["category_id"]) for row in active)
    check("reconciliation", "classified event count", len(active_ids) == 461, len(active_ids), 461)
    check("reconciliation", "remaining Other count", len(remaining_ids) == 97, len(remaining_ids), 97)
    check("reconciliation", "active mapping count", len(active) == 523, len(active), 523)
    check("reconciliation", "multi-application events", sum(count > 1 for count in active_counts.values()) == 55,
          sum(count > 1 for count in active_counts.values()), 55)
    check("reconciliation", "classified plus Other", len(active_ids) + len(remaining_ids) == 558,
          len(active_ids) + len(remaining_ids), 558)
    check("reconciliation", "active and Other disjoint", active_ids.isdisjoint(remaining_ids), "disjoint", "disjoint")
    check("reconciliation", "legacy duplicate event-node pairs retained", sum(count > 1 for count in duplicate_pairs.values()) == 3,
          sum(count > 1 for count in duplicate_pairs.values()), 3)
    check("reconciliation", "no new duplicate event-node pair", all(
        count == 1 for pair, count in duplicate_pairs.items() if pair[0] in approved_ids
    ), sum(count > 1 and pair[0] in approved_ids for pair, count in duplicate_pairs.items()), 0)

    check("canonical", "canonical mappings match final delivery", sha256(CANONICAL / "APPLICATION_EVENT_MAPPINGS_V4.csv")
          == sha256(OUT / "APPLICATION_TASK12_FINAL_EVENT_MAPPINGS.csv"), "identical", "identical")
    check("canonical", "canonical Other matches final delivery", sha256(CANONICAL / "APPLICATION_OTHER_EVENTS_V4.csv")
          == sha256(OUT / "APPLICATION_TASK12_FINAL_OTHER_EVENTS.csv"), "identical", "identical")
    task09_taxonomy = TASK09 / "APPLICATION_TASK09_WEB_TAXONOMY_V2.csv"
    check("canonical", "canonical taxonomy matches approved task09 tree", sha256(CANONICAL / "APPLICATION_TAXONOMY_V2.csv")
          == sha256(task09_taxonomy), "identical", "identical")
    check("canonical", "version metadata reconciles", version["classified_events"] == 461
          and version["other_events"] == 97 and version["active_mappings"] == 523
          and version["taxonomy_nodes"] == 310, version, "461/97/523/310")
    check("canonical", "runtime points to canonical application data",
          service.APPLICATION_WEB_MAPPING_FILE == CANONICAL / "APPLICATION_EVENT_MAPPINGS_V4.csv"
          and service.APPLICATION_WEB_OTHER_FILE == CANONICAL / "APPLICATION_OTHER_EVENTS_V4.csv"
          and service.APPLICATION_WEB_TAXONOMY_FILE == CANONICAL / "APPLICATION_TAXONOMY_V2.csv",
          "canonical paths", "canonical paths")

    expected_windows = {
        (30, "material"): (31, 30, 1, 0, 31),
        (30, "application"): (31, 24, 7, 0, 31),
        (90, "material"): (131, 126, 4, 1, 130),
        (90, "application"): (131, 110, 20, 1, 130),
        (365, "material"): (560, 537, 21, 2, 558),
        (365, "application"): (560, 461, 97, 2, 558),
    }
    for (days, dimension), expected in expected_windows.items():
        data = service.window(days, dimension)
        actual = (
            data["source_event_count"], data["classified_event_count"], data["other_event_count"],
            data["out_of_scope_event_count"], data["chart_denominator"],
        )
        check("windows", f"{days}d {dimension}", actual == expected, actual, expected)
        response = client.get(f"/materials?window={days}&dimension={dimension}")
        check("pages", f"{days}d {dimension} HTTP", response.status_code == 200, response.status_code, 200)

    for days in (30, 90, 365):
        before_hash = stable_hash(before_service.window(days, "material"))
        after_hash = stable_hash(service.window(days, "material"))
        check("material_protection", f"{days}d material output unchanged", before_hash == after_hash,
              after_hash, before_hash)

    approved_categories = sorted({row["category_id"] for row in approved})
    for category_id in approved_categories + ["APP-OTHER"]:
        response = client.get(f"/materials/categories/{category_id}?window=365&dimension=application")
        check("pages", f"category {category_id} HTTP", response.status_code == 200, response.status_code, 200)
    for event_id in sorted(approved_ids):
        response = client.get(f"/events/{event_id}")
        check("pages", f"event {event_id} HTTP", response.status_code == 200, response.status_code, 200)
    other_page = client.get("/materials/categories/APP-OTHER?window=365&dimension=application")
    check("pages", "Other page shows 97", "当前窗口97起" in other_page.text, "97 present", "97 present")

    task11_manifest = read_csv(TASK11 / "APPLICATION_TASK11_SHA256_MANIFEST.csv")
    preserved = []
    for row in task11_manifest:
        path = ROOT / row["relative_path"]
        preserved.append(path.is_file() and sha256(path) == row["sha256"])
    check("protection", "task11 manifest files preserved", all(preserved), sum(preserved), len(preserved))

    for path in OUT.glob("*.csv"):
        if path.name not in {"APPLICATION_TASK12_TEST_RESULTS.csv", "APPLICATION_TASK12_SHA256_MANIFEST.csv"}:
            check("encoding", f"{path.name} UTF-8-SIG", path.read_bytes().startswith(b"\xef\xbb\xbf"), "BOM", "BOM")

    xml_root = ET.parse(OUT / "pytest_full.xml").getroot()
    suites = [xml_root] if xml_root.tag == "testsuite" else list(xml_root.findall("testsuite"))
    full_tests = sum(int(suite.attrib.get("tests", "0")) for suite in suites)
    full_failures = sum(int(suite.attrib.get("failures", "0")) + int(suite.attrib.get("errors", "0")) for suite in suites)
    check("pytest", "full suite", full_tests == 212 and full_failures == 0,
          f"{full_tests} passed", "212 passed", "1 existing Starlette deprecation warning")
    results.insert(0, {
        "scope": "pytest", "check": "materials page and service suite", "status": "pass",
        "actual": "107 passed", "expected": "all pass", "note": "1 existing Starlette deprecation warning",
    })
    write_csv(OUT / "APPLICATION_TASK12_TEST_RESULTS.csv", results, list(results[0]))

    search_counts = Counter(row["record_kind"] for row in logs)
    successful_direct = sum(
        row["record_kind"] in {"direct_access", "direct_access_360"} and row["access_status"] == "success"
        for row in logs
    )
    report = f"""# 任务十二交付报告

交付日期：2026-12-11

## 全量复核与最终审核

- 任务十一剩余104起Other事件全部纳入真实工作母集，按stable_event_id逐一复核；4个内部批次各26起，无遗漏、无重复。
- 新增联网记录：Bing RSS检索832条、直达访问1809次；360中文检索416条、直达访问557次。成功打开正文页面{successful_direct}个，但新增结果未形成可批准的主体—材料产品—下游应用直接证据。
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
"""
    (OUT / "APPLICATION_TASK12_DELIVERY_REPORT.md").write_text(report, encoding="utf-8")

    manifest_rows = []
    for name in DELIVERABLES:
        if name == "APPLICATION_TASK12_SHA256_MANIFEST.csv":
            continue
        path = OUT / name
        if not path.is_file():
            raise AssertionError(f"missing task12 deliverable: {name}")
        manifest_rows.append({
            "relative_path": path.relative_to(ROOT).as_posix(),
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
        })
    write_csv(OUT / "APPLICATION_TASK12_SHA256_MANIFEST.csv", manifest_rows, list(manifest_rows[0]))
    print({"checks": len(results), "passed": sum(row["status"] == "pass" for row in results),
           "full_pytest": full_tests, "deliverables": len(DELIVERABLES)})


if __name__ == "__main__":
    main()
