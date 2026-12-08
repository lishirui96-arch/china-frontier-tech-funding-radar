from __future__ import annotations

import csv
from collections import Counter, defaultdict
from datetime import date, timedelta
import json
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MATERIALS_DIR = PROJECT_ROOT / "work" / "materials"


class MaterialsDataError(RuntimeError):
    """Raised when the materials classification dataset is incomplete."""


class MaterialsDataService:
    WINDOWS = {30, 90, 365}
    DIMENSIONS = {"material", "application"}
    EVENTS_FILE = "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V5.csv"
    MAPPING_FILE = "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V5.csv"
    TAXONOMY_FILE = "MATERIALS_TAXONOMY_1207_V2_FULL.csv"
    MATERIAL_TREE_FILE = "MATERIALS_TAXONOMY_1207_V2_MATERIAL.json"
    VALID_CLASSIFIED_STATUSES = {
        "classified_l1", "classified_l2", "classified_l3",
        "classified_direct", "classified_related", "classified_inferred",
    }
    BUSINESS_ROLE_LABELS = {
        "material_manufacturer": "材料生产制造",
        "material_research": "材料研发",
        "material_processing": "材料加工与改性",
        "material_equipment": "材料设备",
        "material_testing": "材料检测",
        "material_service": "材料技术服务",
        "material_software": "材料软件及研发平台",
        "downstream_component": "下游器件及制造",
        "material_recycling": "材料回收与再生",
        "diversified": "多元业务",
        "unknown": "暂未明确",
    }
    CLASSIFICATION_BASIS_LABELS = {
        "direct_material": "实际主营材料",
        "served_material": "主要服务材料领域",
        "industry_chain": "明确材料产业链关联",
        "reasonable_inference": "现有证据合理推断",
        "direct": "外部资料直接证明",
        "related": "材料产业链及服务关联",
        "inferred": "公开资料合理推断",
        "pending": "证据不足，待分类",
    }

    def __init__(self, materials_dir: Path | None = None, public_service: object | None = None) -> None:
        self.materials_dir = (materials_dir or DEFAULT_MATERIALS_DIR).resolve()
        self.public_service = public_service

    def _read_csv(self, name: str, required: set[str]) -> list[dict[str, str]]:
        path = self.materials_dir / name
        if not path.is_file():
            raise MaterialsDataError(f"missing materials dataset: {name}")
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            fields = set(reader.fieldnames or [])
            missing = required - fields
            if missing:
                raise MaterialsDataError(f"{name} missing fields: {', '.join(sorted(missing))}")
            return [dict(row) for row in reader]

    def _read_taxonomy(self) -> list[dict[str, str]]:
        required = {
            "taxonomy_dimension", "category_id", "parent_id", "category_level", "category_name",
            "category_path", "display_order",
        }
        full = self._read_csv(self.TAXONOMY_FILE, required)
        path = self.materials_dir / self.MATERIAL_TREE_FILE
        if not path.is_file():
            raise MaterialsDataError(f"missing materials dataset: {self.MATERIAL_TREE_FILE}")
        payload = json.loads(path.read_text(encoding="utf-8"))

        def flatten(nodes: list[dict[str, Any]]) -> list[dict[str, str]]:
            rows: list[dict[str, str]] = []
            for node in nodes:
                rows.append({
                    "taxonomy_dimension": "material",
                    "category_id": str(node["category_id"]),
                    "parent_id": str(node.get("parent_id") or ""),
                    "category_level": str(node["category_level"]),
                    "category_name": str(node["category_name"]),
                    "category_path": str(node["category_path"]),
                    "display_order": str(node["display_order"]),
                })
                rows.extend(flatten(node.get("children", [])))
            return rows

        material = flatten(payload.get("categories", []))
        material_csv = [row for row in full if row["taxonomy_dimension"] == "material"]
        if {row["category_id"] for row in material} != {row["category_id"] for row in material_csv}:
            raise MaterialsDataError("material taxonomy JSON and full CSV node sets differ")
        return material + [row for row in full if row["taxonomy_dimension"] == "application"]

    @staticmethod
    def _unique(rows: list[dict[str, str]], key: str, label: str) -> dict[str, dict[str, str]]:
        result: dict[str, dict[str, str]] = {}
        for row in rows:
            value = (row.get(key) or "").strip()
            if not value or value in result:
                raise MaterialsDataError(f"{label} has empty or duplicate {key}: {value}")
            result[value] = row
        return result

    @staticmethod
    def _source_url(row: dict[str, str]) -> str:
        return row.get("detail_url", "") or row.get("source_url", "") or row.get("company_url", "")

    @staticmethod
    def _reliable(row: dict[str, str], dimension: str) -> bool:
        return (
            row.get("material_boundary_status") == "included_material"
            and row.get(f"{dimension}_classification_status", "") in MaterialsDataService.VALID_CLASSIFIED_STATUSES
            and bool(row.get(f"{dimension}_l1_id", "").strip())
        )

    @staticmethod
    def _event_view(row: dict[str, str], dimension: str, group: str = "") -> dict[str, Any]:
        l1 = row.get(f"{dimension}_l1_name", "")
        l2 = row.get(f"{dimension}_l2_name", "")
        l3 = row.get(f"{dimension}_l3_name", "")
        source_url = MaterialsDataService._source_url(row)
        evidence_url = row.get("external_evidence_source_url", "")
        business_role = row.get("business_role", "")
        basis_type = row.get("classification_basis_type", "")
        return {
            "stable_event_id": row["stable_event_id"],
            "company_id": row["company_id"],
            "company": row.get("company", ""),
            "company_name": row.get("company", ""),
            "date": row.get("date", ""),
            "announcement_date": row.get("date", ""),
            "round": row.get("round", ""),
            "financing_round": row.get("round", ""),
            "investors": row.get("investors", ""),
            "intro": row.get("intro", ""),
            "summary": row.get("summary", ""),
            "core_product": row.get("core_product", "") or row.get("intro", ""),
            "main_material": row.get("main_material", ""),
            "source_url": source_url,
            "display_source_url": source_url,
            "source_links": [{"name": "原始来源", "url": source_url}] if source_url else [],
            "classification_evidence_url": evidence_url,
            "detail_url": source_url or "#",
            "detail_external": True,
            "category_id": row.get(f"{dimension}_l3_id") or row.get(f"{dimension}_l2_id") or row.get(f"{dimension}_l1_id"),
            "category_path": row.get(f"{dimension}_category_path", ""),
            "l1_id": row.get(f"{dimension}_l1_id", ""),
            "l2_id": row.get(f"{dimension}_l2_id", ""),
            "l3_id": row.get(f"{dimension}_l3_id", ""),
            "primary_material_category": l1 or "其他",
            "secondary_material_category": l2 or group or "细分分类待核验",
            "topics": [l3] if l3 else [],
            "other_group": group,
            "material_boundary_status": row.get("material_boundary_status", ""),
            "review_reason": row.get("material_boundary_reason", "") or row.get(f"{dimension}_evidence", ""),
            "audit_label": group or "已分类",
            "needs_review": bool(group and group != "不纳入材料统计"),
            "review_warnings": [row.get("material_boundary_reason", "") or row.get(f"{dimension}_evidence", "")] if group else [],
            "business_role": business_role,
            "business_role_label": MaterialsDataService.BUSINESS_ROLE_LABELS.get(business_role, ""),
            "classification_basis_type": basis_type,
            "classification_basis_label": MaterialsDataService.CLASSIFICATION_BASIS_LABELS.get(basis_type, ""),
            "material_provisional": row.get("material_provisional", "no"),
        }

    def _taxonomy_tree(
        self,
        taxonomy: list[dict[str, str]],
        rows: list[dict[str, str]],
        dimension: str,
        category_event_ids: dict[str, set[str]] | None = None,
    ) -> list[dict[str, Any]]:
        nodes = [row for row in taxonomy if row["taxonomy_dimension"] == dimension]
        by_parent: dict[str, list[dict[str, str]]] = defaultdict(list)
        for node in nodes:
            by_parent[node.get("parent_id", "")].append(node)
        for children in by_parent.values():
            children.sort(key=lambda x: (int(x.get("display_order") or 0), x["category_id"]))

        def build(node: dict[str, str]) -> dict[str, Any]:
            category_id = node["category_id"]
            level = int(node["category_level"])
            if category_event_ids is None:
                event_rows = [
                    row for row in rows
                    if self._reliable(row, dimension)
                    and category_id in {
                        row.get(f"{dimension}_l1_id", ""),
                        row.get(f"{dimension}_l2_id", ""),
                        row.get(f"{dimension}_l3_id", ""),
                    }
                ]
            else:
                selected_ids = category_event_ids.get(category_id, set())
                event_rows = [row for row in rows if row["stable_event_id"] in selected_ids]
            return {
                "category_id": category_id,
                "parent_id": node.get("parent_id", ""),
                "category_level": level,
                "category_name": node["category_name"],
                "category_path": node["category_path"],
                "display_order": int(node.get("display_order") or 0),
                "event_count": len(event_rows),
                "company_count": len({row["company_id"] for row in event_rows}),
                "event_ids": sorted(row["stable_event_id"] for row in event_rows),
                "detail_status": "细分分类待核验" if level < 3 and any(
                    not row.get(f"{dimension}_l{level + 1}_id", "") for row in event_rows
                ) else "",
                "children": [build(child) for child in by_parent.get(category_id, [])],
            }

        return [build(node) for node in by_parent.get("", [])]

    def window(self, days: int = 30, dimension: str = "material") -> dict[str, Any]:
        if days not in self.WINDOWS:
            raise ValueError("materials window must be 30, 90 or 365")
        if dimension not in self.DIMENSIONS:
            raise ValueError("materials dimension must be material or application")

        rows = self._read_csv(self.EVENTS_FILE, {
            "stable_event_id", "company_id", "date", "company", "round", "investors", "intro", "summary",
            "main_material", "core_product", "detail_url", "source_url", "material_boundary_status",
            "external_evidence_source_url",
            f"{dimension}_l1_id", f"{dimension}_l1_name", f"{dimension}_l2_id", f"{dimension}_l2_name",
            f"{dimension}_l3_id", f"{dimension}_l3_name", f"{dimension}_category_path",
            f"{dimension}_confidence", f"{dimension}_evidence", f"{dimension}_classification_status",
            "business_role", "classification_basis_type", "material_provisional",
        })
        event_by_id = self._unique(rows, "stable_event_id", "V5 classified events")
        try:
            data_as_of = max(date.fromisoformat(row["date"]) for row in event_by_id.values())
        except (KeyError, ValueError) as exc:
            raise MaterialsDataError(f"invalid event date: {exc}") from exc
        start = data_as_of - timedelta(days=days - 1)
        visible = [row for row in event_by_id.values() if start <= date.fromisoformat(row["date"]) <= data_as_of]
        visible.sort(key=lambda row: (row["date"], row.get("company", ""), row["stable_event_id"]), reverse=True)

        included = [row for row in visible if row["material_boundary_status"] == "included_material"]
        boundary = [row for row in visible if row["material_boundary_status"] == "pending_boundary_review"]
        excluded = [row for row in visible if row["material_boundary_status"] == "out_of_scope"]
        classified = [row for row in included if self._reliable(row, dimension)]
        pending = [row for row in included if not self._reliable(row, dimension)]
        denominator = len(classified) + len(pending) + len(boundary)

        taxonomy = self._read_taxonomy()
        node_by_id = {
            node["category_id"]: node for node in taxonomy if node["taxonomy_dimension"] == dimension
        }
        l1_nodes = sorted(
            (node for node in taxonomy if node["taxonomy_dimension"] == dimension and node["category_level"] == "1"),
            key=lambda node: int(node["display_order"]),
        )
        reliable_ids = {row["stable_event_id"] for row in classified}
        category_event_ids: dict[str, set[str]] = defaultdict(set)
        for row in classified:
            event_id = row["stable_event_id"]
            for level in (1, 2, 3):
                category_id = row.get(f"{dimension}_l{level}_id", "")
                if category_id:
                    category_event_ids[category_id].add(event_id)

        if dimension == "material":
            mapping_rows = self._read_csv(self.MAPPING_FILE, {
                "stable_event_id", "taxonomy_dimension", "category_id", "mapping_type", "mapping_status",
            })
            for mapping in mapping_rows:
                if (
                    mapping["taxonomy_dimension"] != dimension
                    or mapping["mapping_type"] != "secondary"
                    or mapping["mapping_status"] not in self.VALID_CLASSIFIED_STATUSES
                    or mapping["stable_event_id"] not in reliable_ids
                    or mapping["category_id"] not in node_by_id
                ):
                    continue
                event_id = mapping["stable_event_id"]
                current = node_by_id[mapping["category_id"]]
                while current:
                    category_event_ids[current["category_id"]].add(event_id)
                    parent_id = current.get("parent_id", "")
                    current = node_by_id.get(parent_id) if parent_id else None

        stats: list[dict[str, Any]] = []
        for node in l1_nodes:
            grouped_ids = category_event_ids.get(node["category_id"], set())
            grouped = [event_by_id[event_id] for event_id in grouped_ids]
            stats.append({
                "category_id": node["category_id"],
                "display_order": int(node["display_order"]),
                "category_name": node["category_name"],
                "event_count": len(grouped),
                "company_count": len({row["company_id"] for row in grouped}),
                "share": len(grouped) / denominator if denominator else 0.0,
                "event_ids": sorted(row["stable_event_id"] for row in grouped),
            })
        other_rows = pending + boundary
        other_id = "MAT-OTHER" if dimension == "material" else "APP-OTHER"
        stats.append({
            "category_id": other_id,
            "display_order": len(l1_nodes) + 1,
            "category_name": "其他",
            "event_count": len(other_rows),
            "company_count": len({row["company_id"] for row in other_rows}),
            "share": len(other_rows) / denominator if denominator else 0.0,
            "event_ids": sorted(row["stable_event_id"] for row in other_rows),
        })

        groups = {
            "待分类": [self._event_view(row, dimension, "待分类") for row in pending],
            "材料边界待核验": [self._event_view(row, dimension, "材料边界待核验") for row in boundary],
            "不纳入材料统计": [self._event_view(row, dimension, "不纳入材料统计") for row in excluded],
        }
        financing_events = []
        for row in visible:
            group = ""
            if row["material_boundary_status"] == "out_of_scope":
                group = "不纳入材料统计"
            elif row["material_boundary_status"] == "pending_boundary_review":
                group = "材料边界待核验"
            elif not self._reliable(row, dimension):
                group = "待分类"
            financing_events.append(self._event_view(row, dimension, group))

        distribution = []
        for item in stats:
            if not item["event_ids"]:
                continue
            item_rows = [event_by_id[event_id] for event_id in item["event_ids"]]
            distribution.append({
                "category_id": item["category_id"],
                "primary_category": item["category_name"], "name": item["category_name"],
                "event_count": item["event_count"], "company_count": item["company_count"],
                "share": item["share"], "event_ids": item["event_ids"],
                "companies": sorted({row["company"] for row in item_rows}),
                "latest_date": max(row["date"] for row in item_rows),
            })
        rounds_by_l1: dict[str, Counter[str]] = defaultdict(Counter)
        for node in l1_nodes:
            for event_id in category_event_ids.get(node["category_id"], set()):
                row = event_by_id[event_id]
                rounds_by_l1[node["category_id"]][row.get("round", "待披露")] += 1
        hot_tracks = [{
            **item,
            "representative_companies": "",
            "round_distribution": "、".join(f"{name} {count}起" for name, count in sorted(rounds_by_l1[item["category_id"]].items())),
        } for item in distribution]

        result = {
            "status": "ready",
            "window": days,
            "dimension": dimension,
            "coverage_start": start.isoformat(),
            "coverage_end": data_as_of.isoformat(),
            "data_as_of": data_as_of.isoformat(),
            "source_event_count": len(visible),
            "included_material_event_count": len(included),
            "pending_boundary_event_count": len(boundary),
            "out_of_scope_event_count": len(excluded),
            "classified_event_count": len(classified),
            "other_event_count": len(other_rows),
            "chart_denominator": denominator,
            "unique_company_count": len({row["company_id"] for row in classified + pending + boundary}),
            "source_unique_company_count": len({row["company_id"] for row in visible}),
            "primary_category_statistics": stats,
            "taxonomy_tree": self._taxonomy_tree(taxonomy, visible, dimension, category_event_ids),
            "other_groups": groups,
            "financing_events": financing_events,
            # Compatibility fields for the current page; Task 5 can consume the new fields directly.
            "days": days,
            "cutoff_date": data_as_of.isoformat(),
            "start_date": start.isoformat(),
            "end_date": data_as_of.isoformat(),
            "coverage_status": f"数据截至{data_as_of.isoformat()}；窗口按自然日首尾均包含。",
            "metrics": {
                "candidate_event_count": denominator,
                "company_count": len({row["company_id"] for row in classified + pending + boundary}),
                "classified_event_count": len(classified),
                "pending_review_count": len(other_rows),
                "covered_topic_count": sum(item["event_count"] > 0 for item in stats[:-1]),
                "taxonomy_topic_count": len(taxonomy),
            },
            "distribution": distribution,
            "hot_tracks": hot_tracks,
            "latest_events": financing_events,
            "review_queue_count": len(other_rows),
            "methodology": "事件总数按stable_event_id去重；材料类别采用多标签统计，同一事件有多个明确材料类别时在各类别分别计1次，因此类别计数之和可大于事件总数。明确排除事件仅作观察，不进入图表分母；其他由待分类与材料边界待核验两个互斥集合组成。统计范围包含材料研发、生产、加工及相关设备、检测、技术服务和具有明确材料产业链关联的企业。",
        }
        return result

    def category_detail(self, days: int, dimension: str, category_id: str) -> dict[str, Any]:
        """Return one formal taxonomy node and its primary/secondary event drill-down."""
        data = self.window(days, dimension)
        taxonomy = self._read_taxonomy()
        node_by_id = {
            row["category_id"]: row for row in taxonomy if row["taxonomy_dimension"] == dimension
        }
        if category_id not in node_by_id:
            raise MaterialsDataError(f"unknown {dimension} category: {category_id}")

        def flatten(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
            result: list[dict[str, Any]] = []
            for node in nodes:
                result.append(node)
                result.extend(flatten(node["children"]))
            return result

        flat_tree = flatten(data["taxonomy_tree"])
        tree_by_id = {node["category_id"]: node for node in flat_tree}
        selected = tree_by_id[category_id]
        descendant_ids = {node["category_id"] for node in flatten([selected])}
        event_by_id = {row["stable_event_id"]: row for row in data["financing_events"]}
        primary_ids = set(selected["event_ids"])
        primary_events = [event_by_id[event_id] for event_id in primary_ids]
        primary_events.sort(key=lambda row: (row["date"], row["company"]), reverse=True)

        level = int(selected["category_level"])
        refinement_pending = [
            row for row in primary_events
            if level < 3 and not row.get(f"l{level + 1}_id", "")
        ]
        mapping = self._read_csv(self.MAPPING_FILE, {
            "stable_event_id", "taxonomy_dimension", "category_id", "mapping_type", "mapping_status",
        })
        secondary_ids = {
            row["stable_event_id"] for row in mapping
            if row["taxonomy_dimension"] == dimension
            and row["mapping_type"] == "secondary"
            and row["category_id"] in descendant_ids
            and row["stable_event_id"] in event_by_id
            and row["stable_event_id"] not in primary_ids
        }
        secondary_events = [event_by_id[event_id] for event_id in secondary_ids]
        secondary_events.sort(key=lambda row: (row["date"], row["company"]), reverse=True)

        ancestors = []
        current = node_by_id[category_id]
        while current.get("parent_id"):
            current = node_by_id[current["parent_id"]]
            ancestors.append({
                "category_id": current["category_id"],
                "category_name": current["category_name"],
                "category_level": int(current["category_level"]),
            })
        ancestors.reverse()
        return {
            "window": days,
            "dimension": dimension,
            "data_as_of": data["data_as_of"],
            "node": selected,
            "ancestors": ancestors,
            "primary_events": primary_events,
            "secondary_events": secondary_events,
            "refinement_pending_events": refinement_pending,
            "chart_denominator": data["chart_denominator"],
        }
