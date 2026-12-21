from __future__ import annotations

import csv
from collections import Counter, defaultdict
from datetime import date, timedelta
import json
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MATERIALS_DIR = PROJECT_ROOT / "work" / "materials"
APPLICATION_DATA_DIR = PROJECT_ROOT / "classification_basis" / "application"


class MaterialsDataError(RuntimeError):
    """Raised when the materials classification dataset is incomplete."""


class MaterialsDataService:
    WINDOWS = {30, 90, 365}
    DIMENSIONS = {"material", "application"}
    EVENTS_FILE = "MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V8.csv"
    MAPPING_FILE = "MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V8.csv"
    TAXONOMY_FILE = "MATERIALS_TAXONOMY_1207_V2_FULL.csv"
    MATERIAL_TREE_FILE = "MATERIALS_TAXONOMY_1207_V2_MATERIAL.json"
    APPLICATION_WEB_TAXONOMY_FILE = APPLICATION_DATA_DIR / "APPLICATION_TAXONOMY_V6.csv"
    APPLICATION_WEB_MAPPING_FILE = APPLICATION_DATA_DIR / "APPLICATION_EVENT_MAPPINGS_V12.csv"
    APPLICATION_WEB_POTENTIAL_FILE = APPLICATION_DATA_DIR / "APPLICATION_POTENTIAL_MAPPINGS_V12.csv"
    APPLICATION_WEB_OTHER_FILE = APPLICATION_DATA_DIR / "APPLICATION_OTHER_EVENTS_V12.csv"
    APPLICATION_DATA_VERSION_FILE = APPLICATION_DATA_DIR / "APPLICATION_DATA_VERSION.json"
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
        return self._read_csv_path(path, required, name)

    @staticmethod
    def _read_csv_path(path: Path, required: set[str], label: str | Path) -> list[dict[str, str]]:
        if not path.is_file():
            raise MaterialsDataError(f"missing materials dataset: {label}")
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            fields = set(reader.fieldnames or [])
            missing = required - fields
            if missing:
                raise MaterialsDataError(f"{label} missing fields: {', '.join(sorted(missing))}")
            return [dict(row) for row in reader]

    def _read_application_csv(self, path: Path, required: set[str]) -> list[dict[str, str]]:
        return self._read_csv_path(path, required, path.relative_to(PROJECT_ROOT))

    def _data_as_of(self, rows: list[dict[str, str]]) -> date:
        """Use the audited search cutoff, even when no event was accepted that day."""
        latest_event = max(date.fromisoformat(row["date"]) for row in rows)
        if not self.APPLICATION_DATA_VERSION_FILE.is_file():
            return latest_event
        try:
            payload = json.loads(self.APPLICATION_DATA_VERSION_FILE.read_text(encoding="utf-8"))
            audited_cutoff = date.fromisoformat(str(payload["coverage_end"]))
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise MaterialsDataError(f"invalid application data version coverage_end: {exc}") from exc
        if audited_cutoff < latest_event:
            raise MaterialsDataError("application data version coverage_end predates the latest event")
        return audited_cutoff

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
        application = self._read_application_csv(self.APPLICATION_WEB_TAXONOMY_FILE, required)
        if len(application) != 326:
            raise MaterialsDataError("website application taxonomy must contain 326 nodes")
        return material + application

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
    def _event_view(
        row: dict[str, str], dimension: str, group: str = "",
        classification: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        classification = classification or {}
        l1 = row.get(f"{dimension}_l1_name", "")
        l2 = row.get(f"{dimension}_l2_name", "")
        l3 = row.get(f"{dimension}_l3_name", "")
        source_url = MaterialsDataService._source_url(row)
        evidence_url = row.get("external_evidence_source_url", "")
        business_role = row.get("business_role", "")
        basis_type = classification.get("classification_basis_type") or row.get("classification_basis_type", "")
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
            "material_category_path": row.get("material_category_path", ""),
            "source_url": source_url,
            "display_source_url": source_url,
            "source_links": [{"name": "原始来源", "url": source_url}] if source_url else [],
            "classification_evidence_url": evidence_url,
            "detail_url": source_url or "#",
            "detail_external": True,
            "category_id": classification.get("category_id") or row.get(f"{dimension}_l3_id") or row.get(f"{dimension}_l2_id") or row.get(f"{dimension}_l1_id"),
            "category_path": classification.get("category_path") or row.get(f"{dimension}_category_path", ""),
            "l1_id": classification.get("l1_id") or row.get(f"{dimension}_l1_id", ""),
            "l2_id": classification.get("l2_id") or row.get(f"{dimension}_l2_id", ""),
            "l3_id": classification.get("l3_id") or row.get(f"{dimension}_l3_id", ""),
            "primary_material_category": classification.get("l1_name") or l1 or "其他",
            "secondary_material_category": classification.get("l2_name") or l2 or group or "细分分类待核验",
            "topics": [classification.get("l3_name") or l3] if (classification.get("l3_name") or l3) else [],
            "other_group": group,
            "material_boundary_status": row.get("material_boundary_status", ""),
            "review_reason": classification.get("review_reason") or row.get("material_boundary_reason", "") or row.get(f"{dimension}_evidence", ""),
            "audit_label": group or "已分类",
            "needs_review": bool(group and group != "不纳入材料统计"),
            "review_warnings": [row.get("material_boundary_reason", "") or row.get(f"{dimension}_evidence", "")] if group else [],
            "business_role": classification.get("business_role") or business_role,
            "business_role_label": MaterialsDataService.BUSINESS_ROLE_LABELS.get(
                classification.get("business_role") or business_role, ""
            ),
            "classification_basis_type": basis_type,
            "classification_basis_label": {
                "direct_application": "直接应用分类",
                "industry_chain_application": "产业链相关应用分类",
                "reasonable_application_inference": "合理推断分类",
                "product_function_classification": "产品功能分类",
            }.get(basis_type, MaterialsDataService.CLASSIFICATION_BASIS_LABELS.get(basis_type, "")),
            "classification_confidence": classification.get("classification_confidence", ""),
            "verification_status": classification.get("verification_status", ""),
            "application_stage": classification.get("application_stage", ""),
            "inference_reason": classification.get("inference_reason", ""),
            "provisional_classification": classification.get("provisional_classification", "no"),
            "classification_evidence_url": classification.get("evidence_url") or evidence_url,
            "classification_evidence_excerpt": classification.get("evidence_excerpt", ""),
            "material_provisional": row.get("material_provisional", "no"),
            "application_mapping_type": classification.get("mapping_type", ""),
            "primary_pending_confirmation": classification.get("primary_pending_confirmation", "no"),
            "application_mapping_count": int(classification.get("mapping_count") or 0),
            "unclassified_reason_code": classification.get("unclassified_reason_code", ""),
            "final_application_state": classification.get("final_application_state", ""),
            "application_state_reason": classification.get("application_state_reason", ""),
            "potential_mapping_count": int(classification.get("potential_mapping_count") or 0),
        }

    @staticmethod
    def _classification_from_mapping(
        mapping: dict[str, str], node_by_id: dict[str, dict[str, str]], mapping_count: int,
    ) -> dict[str, str]:
        chain: dict[int, dict[str, str]] = {}
        current = node_by_id[mapping["category_id"]]
        while current:
            chain[int(current["category_level"])] = current
            parent_id = current.get("parent_id", "")
            current = node_by_id.get(parent_id) if parent_id else None
        return {
            "category_id": mapping["category_id"],
            "category_path": mapping["category_path"],
            "l1_id": chain.get(1, {}).get("category_id", ""),
            "l1_name": chain.get(1, {}).get("category_name", ""),
            "l2_id": chain.get(2, {}).get("category_id", ""),
            "l2_name": chain.get(2, {}).get("category_name", ""),
            "l3_id": chain.get(3, {}).get("category_id", ""),
            "l3_name": chain.get(3, {}).get("category_name", ""),
            "mapping_type": mapping["mapping_type"],
            "primary_pending_confirmation": mapping.get("primary_pending_confirmation", "no"),
            "mapping_count": str(mapping_count),
            "classification_confidence": mapping.get("classification_confidence", ""),
            "classification_basis_type": mapping.get("classification_basis_type", ""),
            "verification_status": mapping.get("verification_status", ""),
            "application_stage": mapping.get("application_stage", ""),
            "inference_reason": mapping.get("inference_reason", ""),
            "provisional_classification": mapping.get("provisional_classification", "no"),
            "evidence_url": mapping.get("evidence_url", ""),
            "evidence_excerpt": mapping.get("evidence_excerpt", ""),
            "business_role": mapping.get("business_role", ""),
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

    def _application_window(self, days: int) -> dict[str, Any]:
        rows = self._read_csv(self.EVENTS_FILE, {
            "stable_event_id", "company_id", "date", "company", "round", "investors", "intro", "summary",
            "main_material", "core_product", "detail_url", "source_url", "material_boundary_status",
            "external_evidence_source_url", "application_l1_id", "application_l1_name",
            "application_l2_id", "application_l2_name", "application_l3_id", "application_l3_name",
            "application_category_path", "application_confidence", "application_evidence",
            "application_classification_status", "business_role", "classification_basis_type", "material_provisional",
        })
        event_by_id = self._unique(rows, "stable_event_id", "classified events")
        data_as_of = self._data_as_of(rows)
        start = data_as_of - timedelta(days=days - 1)
        visible = [row for row in rows if start <= date.fromisoformat(row["date"]) <= data_as_of]
        visible.sort(key=lambda row: (row["date"], row.get("company", ""), row["stable_event_id"]), reverse=True)
        visible_ids = {row["stable_event_id"] for row in visible}

        taxonomy = self._read_taxonomy()
        application_nodes = [row for row in taxonomy if row["taxonomy_dimension"] == "application"]
        node_by_id = {row["category_id"]: row for row in application_nodes}
        l1_nodes = sorted(
            (node for node in application_nodes if node["category_level"] == "1"),
            key=lambda node: int(node["display_order"]),
        )
        mappings = self._read_application_csv(self.APPLICATION_WEB_MAPPING_FILE, {
            "stable_event_id", "category_id", "category_path", "mapping_type", "mapping_status",
            "display_active", "candidate_scope", "primary_pending_confirmation",
            "classification_confidence", "classification_basis_type", "verification_status",
            "application_stage", "inference_reason", "provisional_classification",
            "evidence_url", "evidence_excerpt", "business_role",
        })
        active_mappings = [
            row for row in mappings
            if row["display_active"] == "yes" and row["stable_event_id"] in visible_ids
            and row["category_id"] in node_by_id
        ]
        mappings_by_event: dict[str, list[dict[str, str]]] = defaultdict(list)
        category_event_ids: dict[str, set[str]] = defaultdict(set)
        for mapping in active_mappings:
            event_id = mapping["stable_event_id"]
            mappings_by_event[event_id].append(mapping)
            current = node_by_id[mapping["category_id"]]
            while current:
                category_event_ids[current["category_id"]].add(event_id)
                parent_id = current.get("parent_id", "")
                current = node_by_id.get(parent_id) if parent_id else None

        excluded = [row for row in visible if row["material_boundary_status"] == "out_of_scope"]
        effective = [row for row in visible if row["material_boundary_status"] != "out_of_scope"]
        classified = [row for row in effective if row["stable_event_id"] in mappings_by_event]
        provisional_ids = {
            event_id for event_id, items in mappings_by_event.items()
            if any(item.get("verification_status") == "provisional_classification" for item in items)
        }
        confirmed_ids = set(mappings_by_event) - provisional_ids
        product_function_ids = {
            event_id for event_id, items in mappings_by_event.items()
            if any(item.get("classification_basis_type") == "product_function_classification" for item in items)
        }
        other_source = self._read_application_csv(self.APPLICATION_WEB_OTHER_FILE, {
            "stable_event_id", "unclassified_reason_code", "unclassified_reason", "display_group",
            "final_application_state", "application_state_reason", "potential_mapping_count",
        })
        other_by_id = {row["stable_event_id"]: row for row in other_source}
        pending = [row for row in effective if row["stable_event_id"] in other_by_id]
        potential_mappings = self._read_application_csv(self.APPLICATION_WEB_POTENTIAL_FILE, {
            "stable_event_id", "company_id", "category_id", "category_name", "category_path",
            "category_level", "mapping_nature", "mapping_scope", "potential_application",
            "product_or_service", "product_evidence_url", "product_evidence_excerpt",
            "technical_application_evidence_url", "technical_application_evidence_title",
            "technical_application_evidence_excerpt", "inference_reason", "verification_status",
            "mapping_status", "display_active", "business_role",
        })
        active_potential = [
            row for row in potential_mappings
            if row["display_active"] == "yes" and row["stable_event_id"] in visible_ids
            and row["category_id"] in node_by_id
        ]
        potential_by_event: dict[str, list[dict[str, str]]] = defaultdict(list)
        for mapping in active_potential:
            potential_by_event[mapping["stable_event_id"]].append(mapping)
        potential_ids = set(potential_by_event)
        if potential_ids - set(other_by_id):
            raise MaterialsDataError("potential application mappings must remain in the Other event set")
        if potential_ids & set(mappings_by_event):
            raise MaterialsDataError("potential application events cannot also be confirmed or provisional")
        unassigned = {
            row["stable_event_id"] for row in effective
            if row["stable_event_id"] not in mappings_by_event and row["stable_event_id"] not in other_by_id
        }
        if unassigned:
            raise MaterialsDataError(f"application web data leaves events unassigned: {sorted(unassigned)[:3]}")
        denominator = len(effective)

        def preferred_mapping(event_id: str) -> dict[str, str]:
            priority = {"primary": 0, "primary_pending_confirmation": 1, "secondary": 2}
            return sorted(
                mappings_by_event[event_id],
                key=lambda row: (priority.get(row["mapping_type"], 3), -int(node_by_id[row["category_id"]]["category_level"]), row["category_id"]),
            )[0]

        event_views: dict[str, dict[str, Any]] = {}
        for row in visible:
            event_id = row["stable_event_id"]
            group = ""
            classification: dict[str, str] = {}
            if row["material_boundary_status"] == "out_of_scope":
                group = "不纳入材料统计"
            elif event_id in mappings_by_event:
                selected = preferred_mapping(event_id)
                classification = self._classification_from_mapping(selected, node_by_id, len(mappings_by_event[event_id]))
            else:
                reason = other_by_id[event_id]
                group = reason["display_group"] or "其他（待进一步分类）"
                classification = {
                    "review_reason": reason["unclassified_reason"],
                    "unclassified_reason_code": reason["unclassified_reason_code"],
                    "final_application_state": reason["final_application_state"],
                    "application_state_reason": reason["application_state_reason"],
                    "potential_mapping_count": reason["potential_mapping_count"],
                }
            event_views[event_id] = self._event_view(row, "application", group, classification)

        stats: list[dict[str, Any]] = []
        for node in l1_nodes:
            grouped_ids = category_event_ids.get(node["category_id"], set())
            grouped = [event_by_id[event_id] for event_id in grouped_ids]
            stats.append({
                "category_id": node["category_id"],
                "display_order": int(node["display_order"]),
                "category_name": node["category_name"],
                "event_count": len(grouped_ids),
                "company_count": len({row["company_id"] for row in grouped}),
                "share": len(grouped_ids) / denominator if denominator else 0.0,
                "event_ids": sorted(grouped_ids),
            })
        other_ids = {row["stable_event_id"] for row in pending}
        stats.append({
            "category_id": "APP-OTHER", "display_order": len(l1_nodes) + 1,
            "category_name": "其他（待进一步分类）", "event_count": len(other_ids),
            "company_count": len({row["company_id"] for row in pending}),
            "share": len(other_ids) / denominator if denominator else 0.0,
            "event_ids": sorted(other_ids),
        })
        groups = {
            "潜在应用": [
                event_views[row["stable_event_id"]] for row in pending
                if other_by_id[row["stable_event_id"]]["final_application_state"] == "potential_application_unverified"
            ],
            "已确认材料业务但用途未确定": [
                event_views[row["stable_event_id"]] for row in pending
                if other_by_id[row["stable_event_id"]]["final_application_state"] == "confirmed_material_application_unknown"
            ],
            "材料边界待核验": [
                event_views[row["stable_event_id"]] for row in pending
                if other_by_id[row["stable_event_id"]]["final_application_state"] == "pending_material_boundary"
            ],
            "不纳入材料统计": [event_views[row["stable_event_id"]] for row in excluded],
        }
        financing_events = [event_views[row["stable_event_id"]] for row in visible]
        distribution = []
        for item in stats:
            if not item["event_ids"]:
                continue
            item_rows = [event_by_id[event_id] for event_id in item["event_ids"]]
            distribution.append({
                "category_id": item["category_id"], "primary_category": item["category_name"],
                "name": item["category_name"], "event_count": item["event_count"],
                "company_count": item["company_count"], "share": item["share"],
                "event_ids": item["event_ids"], "companies": sorted({row["company"] for row in item_rows}),
                "latest_date": max(row["date"] for row in item_rows),
            })
        rounds_by_l1: dict[str, Counter[str]] = defaultdict(Counter)
        for node in l1_nodes:
            for event_id in category_event_ids.get(node["category_id"], set()):
                rounds_by_l1[node["category_id"]][event_by_id[event_id].get("round", "待披露")] += 1
        hot_tracks = [{
            **item, "representative_companies": "",
            "round_distribution": "、".join(f"{name} {count}起" for name, count in sorted(rounds_by_l1[item["category_id"]].items())),
        } for item in distribution]

        multi_ids = {event_id for event_id, items in mappings_by_event.items() if len(items) > 1}
        candidate_ids = provisional_ids
        return {
            "status": "ready", "window": days, "dimension": "application",
            "coverage_start": start.isoformat(), "coverage_end": data_as_of.isoformat(),
            "data_as_of": data_as_of.isoformat(), "source_event_count": len(visible),
            "included_material_event_count": sum(row["material_boundary_status"] == "included_material" for row in visible),
            "pending_boundary_event_count": sum(row["material_boundary_status"] == "pending_boundary_review" for row in visible),
            "out_of_scope_event_count": len(excluded), "classified_event_count": len(classified),
            "confirmed_classified_event_count": len(confirmed_ids & visible_ids),
            "provisional_classified_event_count": len(provisional_ids & visible_ids),
            "product_function_classified_event_count": len(product_function_ids & visible_ids),
            "candidate_classified_event_count": len(candidate_ids), "other_event_count": len(pending),
            "chart_denominator": denominator, "application_mapping_count": len(active_mappings),
            "potential_application_event_count": len(potential_ids),
            "potential_application_mapping_count": len(active_potential),
            "confirmed_material_application_unknown_count": len(groups["已确认材料业务但用途未确定"]),
            "application_pending_boundary_count": len(groups["材料边界待核验"]),
            "multi_application_event_count": len(multi_ids),
            "unique_company_count": len({row["company_id"] for row in effective}),
            "source_unique_company_count": len({row["company_id"] for row in visible}),
            "primary_category_statistics": stats,
            "taxonomy_tree": self._taxonomy_tree(taxonomy, visible, "application", category_event_ids),
            "other_groups": groups, "financing_events": financing_events,
            "days": days, "cutoff_date": data_as_of.isoformat(), "start_date": start.isoformat(),
            "end_date": data_as_of.isoformat(),
            "coverage_status": f"数据截至{data_as_of.isoformat()}；窗口按自然日首尾均包含。",
            "metrics": {
                "candidate_event_count": denominator, "company_count": len({row["company_id"] for row in effective}),
                "classified_event_count": len(classified),
                "confirmed_classified_event_count": len(confirmed_ids & visible_ids),
                "provisional_classified_event_count": len(provisional_ids & visible_ids),
                "product_function_classified_event_count": len(product_function_ids & visible_ids),
                "pending_review_count": len(pending),
                "potential_application_event_count": len(potential_ids),
                "confirmed_material_application_unknown_count": len(groups["已确认材料业务但用途未确定"]),
                "application_pending_boundary_count": len(groups["材料边界待核验"]),
                "covered_topic_count": sum(item["event_count"] > 0 for item in stats[:-1]),
                "taxonomy_topic_count": len(application_nodes),
            },
            "distribution": distribution, "hot_tracks": hot_tracks, "latest_events": financing_events,
            "review_queue_count": len(pending),
            "methodology": "应用分类事件按stable_event_id去重。S/A/B级进入正式分类，C级合理推断进入暂定分类；潜在应用只说明已核实产品与技术用途有关联，不计入正式、暂定或节点统计。正式、暂定、潜在、用途未定和边界待核验五个事件状态互斥。",
        }

    def window(self, days: int = 30, dimension: str = "material") -> dict[str, Any]:
        if days not in self.WINDOWS:
            raise ValueError("materials window must be 30, 90 or 365")
        if dimension not in self.DIMENSIONS:
            raise ValueError("materials dimension must be material or application")
        if dimension == "application":
            return self._application_window(days)

        rows = self._read_csv(self.EVENTS_FILE, {
            "stable_event_id", "company_id", "date", "company", "round", "investors", "intro", "summary",
            "main_material", "core_product", "detail_url", "source_url", "material_boundary_status",
            "external_evidence_source_url",
            f"{dimension}_l1_id", f"{dimension}_l1_name", f"{dimension}_l2_id", f"{dimension}_l2_name",
            f"{dimension}_l3_id", f"{dimension}_l3_name", f"{dimension}_category_path",
            f"{dimension}_confidence", f"{dimension}_evidence", f"{dimension}_classification_status",
            "business_role", "classification_basis_type", "material_provisional",
        })
        event_by_id = self._unique(rows, "stable_event_id", "classified events")
        try:
            data_as_of = self._data_as_of(list(event_by_id.values()))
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
        if dimension == "application":
            return self._application_category_detail(days, category_id)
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

    def application_event_detail(self, event_id: str) -> dict[str, Any] | None:
        """Return one V5 event with every active website application mapping."""
        rows = self._read_csv(self.EVENTS_FILE, {
            "stable_event_id", "company_id", "date", "company", "round", "investors", "intro", "summary",
            "main_material", "core_product", "detail_url", "source_url", "material_boundary_status",
            "external_evidence_source_url", "application_l1_id", "application_l1_name",
            "application_l2_id", "application_l2_name", "application_l3_id", "application_l3_name",
            "application_category_path", "application_confidence", "application_evidence",
            "application_classification_status", "business_role", "classification_basis_type", "material_provisional",
        })
        event = next((row for row in rows if row["stable_event_id"] == event_id), None)
        if event is None:
            return None
        taxonomy = {
            row["category_id"]: row
            for row in self._read_taxonomy()
            if row["taxonomy_dimension"] == "application"
        }
        mappings = [
            row for row in self._read_application_csv(self.APPLICATION_WEB_MAPPING_FILE, {
                "stable_event_id", "category_id", "category_name", "category_path", "category_level",
                "mapping_type", "display_active", "evidence_url", "evidence_excerpt", "evidence_level",
                "primary_pending_confirmation", "classification_confidence", "classification_basis_type",
                "verification_status", "application_stage", "inference_reason", "provisional_classification",
                "business_role",
            })
            if row["stable_event_id"] == event_id
            and row["display_active"] == "yes"
            and row["category_id"] in taxonomy
        ]
        for mapping in mappings:
            hierarchy = self._classification_from_mapping(mapping, taxonomy, len(mappings))
            mapping.update({
                "l1_id": hierarchy["l1_id"], "l1_name": hierarchy["l1_name"],
                "l2_id": hierarchy["l2_id"], "l2_name": hierarchy["l2_name"],
                "l3_id": hierarchy["l3_id"], "l3_name": hierarchy["l3_name"],
            })
        mappings.sort(key=lambda row: (-int(row["category_level"]), row["category_id"]))
        potential_mappings = [
            row for row in self._read_application_csv(self.APPLICATION_WEB_POTENTIAL_FILE, {
                "stable_event_id", "category_id", "category_name", "category_path", "category_level",
                "mapping_nature", "mapping_scope", "potential_application", "product_or_service",
                "product_evidence_url", "product_evidence_excerpt", "technical_application_evidence_url",
                "technical_application_evidence_title", "technical_application_evidence_excerpt",
                "inference_reason", "verification_status", "display_active", "business_role",
            })
            if row["stable_event_id"] == event_id
            and row["display_active"] == "yes"
            and row["category_id"] in taxonomy
        ]
        for mapping in potential_mappings:
            hierarchy = self._classification_from_mapping({
                **mapping,
                "mapping_type": "potential_application_mapping",
                "primary_pending_confirmation": "no",
                "classification_confidence": "",
                "classification_basis_type": "potential_application_mapping",
                "application_stage": "theoretical_only",
                "provisional_classification": "no",
                "evidence_url": mapping["product_evidence_url"],
                "evidence_excerpt": mapping["product_evidence_excerpt"],
            }, taxonomy, len(potential_mappings))
            mapping.update({
                "l1_id": hierarchy["l1_id"], "l1_name": hierarchy["l1_name"],
                "l2_id": hierarchy["l2_id"], "l2_name": hierarchy["l2_name"],
                "l3_id": hierarchy["l3_id"], "l3_name": hierarchy["l3_name"],
            })
        potential_mappings.sort(key=lambda row: (-int(row["category_level"]), row["category_id"]))

        preferred = mappings[0] if mappings else {}
        group = ""
        classification = preferred
        if not mappings:
            other = next((row for row in self._read_application_csv(self.APPLICATION_WEB_OTHER_FILE, {
                "stable_event_id", "display_group", "unclassified_reason", "unclassified_reason_code",
                "final_application_state", "application_state_reason", "potential_mapping_count",
            }) if row["stable_event_id"] == event_id), None)
            if other:
                group = other["display_group"]
                classification = {
                    "review_reason": other["unclassified_reason"],
                    "unclassified_reason_code": other["unclassified_reason_code"],
                    "final_application_state": other["final_application_state"],
                    "application_state_reason": other["application_state_reason"],
                    "potential_mapping_count": other["potential_mapping_count"],
                }
        return {
            "event": self._event_view(event, "application", group=group, classification=classification),
            "mappings": mappings,
            "potential_mappings": potential_mappings,
        }

    def _application_category_detail(self, days: int, category_id: str) -> dict[str, Any]:
        data = self._application_window(days)
        taxonomy = [row for row in self._read_taxonomy() if row["taxonomy_dimension"] == "application"]
        node_by_id = {row["category_id"]: row for row in taxonomy}
        if category_id not in node_by_id:
            raise MaterialsDataError(f"unknown application category: {category_id}")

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
        active = [
            row for row in self._read_application_csv(self.APPLICATION_WEB_MAPPING_FILE, {
                "stable_event_id", "category_id", "mapping_type", "display_active",
            })
            if row["display_active"] == "yes" and row["stable_event_id"] in event_by_id
            and row["category_id"] in descendant_ids
        ]
        primary_ids = {
            row["stable_event_id"] for row in active if row["mapping_type"] == "primary"
        }
        pending_primary_ids = {
            row["stable_event_id"] for row in active if row["mapping_type"] == "primary_pending_confirmation"
        }
        secondary_ids = {
            row["stable_event_id"] for row in active if row["mapping_type"] == "secondary"
        } - primary_ids - pending_primary_ids
        primary_events = sorted(
            (event_by_id[event_id] for event_id in primary_ids),
            key=lambda row: (row["date"], row["company"]), reverse=True,
        )
        pending_primary_events = sorted(
            (event_by_id[event_id] for event_id in pending_primary_ids),
            key=lambda row: (row["date"], row["company"]), reverse=True,
        )
        secondary_events = sorted(
            (event_by_id[event_id] for event_id in secondary_ids),
            key=lambda row: (row["date"], row["company"]), reverse=True,
        )
        potential = [
            row for row in self._read_application_csv(self.APPLICATION_WEB_POTENTIAL_FILE, {
                "stable_event_id", "category_id", "display_active", "potential_application",
                "product_evidence_url", "technical_application_evidence_url", "inference_reason",
                "verification_status",
            })
            if row["display_active"] == "yes" and row["stable_event_id"] in event_by_id
            and row["category_id"] in descendant_ids
        ]
        potential_by_event = {row["stable_event_id"]: row for row in potential}
        potential_events = []
        for event_id in sorted(
            potential_by_event,
            key=lambda value: (event_by_id[value]["date"], event_by_id[value]["company"]),
            reverse=True,
        ):
            potential_event = dict(event_by_id[event_id])
            potential_event.update({
                "potential_application": potential_by_event[event_id]["potential_application"],
                "product_evidence_url": potential_by_event[event_id]["product_evidence_url"],
                "technical_application_evidence_url": potential_by_event[event_id]["technical_application_evidence_url"],
                "potential_inference_reason": potential_by_event[event_id]["inference_reason"],
            })
            potential_events.append(potential_event)
        level = int(selected["category_level"])
        refinement_pending = [
            row for row in primary_events
            if level < 3 and not row.get(f"l{level + 1}_id", "")
        ]
        ancestors = []
        current = node_by_id[category_id]
        while current.get("parent_id"):
            current = node_by_id[current["parent_id"]]
            ancestors.append({
                "category_id": current["category_id"], "category_name": current["category_name"],
                "category_level": int(current["category_level"]),
            })
        ancestors.reverse()
        return {
            "window": days, "dimension": "application", "data_as_of": data["data_as_of"],
            "node": selected, "ancestors": ancestors, "primary_events": primary_events,
            "primary_pending_events": pending_primary_events, "secondary_events": secondary_events,
            "potential_events": potential_events,
            "refinement_pending_events": refinement_pending, "chart_denominator": data["chart_denominator"],
        }
