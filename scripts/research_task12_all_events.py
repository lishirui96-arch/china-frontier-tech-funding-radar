from __future__ import annotations

import csv
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from urllib.parse import quote

from research_task11_all_batches import blocked, bing_rss, fetch, historical_urls, read_csv, write_csv


ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "work" / "materials" / "application_classification"
TASK11 = TASKS / "task_11"
OUT = TASKS / "task_12"
ACCESS_DATE = date(2026, 12, 11).isoformat()


def build_queue() -> list[dict[str, str]]:
    other = read_csv(TASK11 / "APPLICATION_TASK11_REMAINING_OTHER.csv")
    final = read_csv(TASK11 / "APPLICATION_TASK11_ALL_EVENTS_FINAL.csv")
    final_by_id = {row["stable_event_id"]: row for row in final}
    assert len(other) == 104 and len({row["stable_event_id"] for row in other}) == 104
    assert set(row["stable_event_id"] for row in other) <= set(final_by_id)
    priority = {"TAXONOMY_GAP": 0, "TAXONOMY_PENDING": 1, "APPLICATION_INSUFFICIENT": 2}
    ordered = sorted(
        other,
        key=lambda row: (
            priority.get(final_by_id[row["stable_event_id"]]["final_reason_code"], 9),
            row["company"], row["date"], row["stable_event_id"],
        ),
    )
    queue: list[dict[str, str]] = []
    for index, event in enumerate(ordered, 1):
        prior = final_by_id[event["stable_event_id"]]
        batch_number = min(4, (index - 1) // 26 + 1)
        queue.append({
            "sequence": str(index), "batch": f"batch_{batch_number:02d}",
            "batch_sequence": str((index - 1) % 26 + 1), **event,
            "task11_reason_code": prior["final_reason_code"],
            "task11_reason": prior["final_reason"],
            "task11_evidence_url": prior["evidence_url"],
            "task11_evidence_source": prior["evidence_source"],
            "research_status": "queued", "checkpoint_date": ACCESS_DATE,
        })
    assert [sum(row["batch"] == f"batch_{i:02d}" for row in queue) for i in range(1, 5)] == [26] * 4
    write_csv(OUT / "APPLICATION_TASK12_104_EVENT_MASTER_QUEUE.csv", queue, list(queue[0]))
    return queue


def prior_attempts() -> dict[str, set[str]]:
    attempted: dict[str, set[str]] = defaultdict(set)
    for task in ("task_08a", "task_08b", "task_10", "task_11"):
        folder = TASKS / task
        if not folder.exists():
            continue
        for path in folder.glob("*SEARCH_LOG*.csv"):
            for row in read_csv(path):
                event_id = row.get("stable_event_id", "")
                for key in ("requested_url", "actual_url"):
                    if row.get(key):
                        attempted[event_id].add(row[key])
    return attempted


def query_specs(event: dict[str, str]) -> list[str]:
    company = event["company"]
    full = event["company_full"]
    product = event["core_product"] or event["main_material"]
    material = event["main_material"]
    return list(dict.fromkeys([
        f'"{full}" 产品 应用于',
        f'"{company}" "{product}" 应用 客户',
        f'"{company}" "{material}" 量产 供货',
        f'"{company}" 官网 产品中心',
        f'"{company}" 专利 用于',
        f'site:gov.cn "{company}" 材料 项目',
        f'site:edu.cn "{company}" 材料 应用',
        f'"{company}" 技术 产品 下游',
    ]))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    queue = build_queue()
    event_ids = {row["stable_event_id"] for row in queue}
    attempted = prior_attempts()
    history = historical_urls(event_ids)
    logs: list[dict[str, object]] = []
    discovered: dict[str, list[tuple[str, str]]] = defaultdict(list)

    query_jobs = [(event, query) for event in queue for query in query_specs(event)]
    with ThreadPoolExecutor(max_workers=20) as executor:
        futures = {executor.submit(bing_rss, query): (event, query) for event, query in query_jobs}
        for future in as_completed(futures):
            event, query = futures[future]
            event_id = event["stable_event_id"]
            links = future.result()
            logs.append({
                "stable_event_id": event_id, "company_id": event["company_id"], "company": event["company"],
                "batch": event["batch"], "record_kind": "search", "search_query": query,
                "requested_url": "https://www.bing.com/search?format=rss&q=" + quote(query),
                "actual_url": "", "http_status": "200" if links else "",
                "access_status": "success" if links else "failed_or_empty", "source_name": "Bing RSS search",
                "publication_date": "", "access_date": ACCESS_DATE, "source_type": "search_result_page",
                "entity_match": "not_applicable", "product_match": "not_applicable", "product_hits": "",
                "application_term_hits": "", "evidence_usable": "no", "evidence_excerpt": "",
                "access_error": "" if links else "No new direct result links returned.", "elapsed_ms": "",
            })
            for link in links:
                if link in attempted[event_id] or blocked(link):
                    continue
                if link not in [item[0] for item in discovered[event_id]]:
                    discovered[event_id].append((link, query))

    jobs: list[tuple[dict[str, str], str, str]] = []
    for event in queue:
        event_id = event["stable_event_id"]
        candidates: list[tuple[str, str]] = []
        # Historical URLs never fetched in prior search logs remain useful direct seeds.
        for url in sorted(history[event_id]):
            if url not in attempted[event_id] and not blocked(url):
                candidates.append((url, "unvisited_historical_source"))
        for url, query in discovered[event_id]:
            if url not in [item[0] for item in candidates]:
                candidates.append((url, query))
        for url, origin in candidates[:24]:
            jobs.append((event, url, origin))

    with ThreadPoolExecutor(max_workers=20) as executor:
        futures = {executor.submit(fetch, url, event): (event, url, origin) for event, url, origin in jobs}
        for future in as_completed(futures):
            event, requested_url, origin = futures[future]
            result = future.result()
            logs.append({
                "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
                "company": event["company"], "batch": event["batch"], "record_kind": "direct_access",
                "search_query": origin, "requested_url": requested_url, "actual_url": result["actual_url"],
                "http_status": result["http_status"], "access_status": result["access_status"],
                "source_name": result["source_name"], "publication_date": result["publication_date"],
                "access_date": ACCESS_DATE, "source_type": result["source_type"],
                "entity_match": result["entity_match"], "product_match": result["product_match"],
                "product_hits": result["product_hits"], "application_term_hits": result["application_term_hits"],
                "evidence_usable": result["evidence_usable"], "evidence_excerpt": result["evidence_excerpt"],
                "access_error": result["access_error"], "elapsed_ms": result["elapsed_ms"],
            })

    logs.sort(key=lambda row: (
        next(int(event["sequence"]) for event in queue if event["stable_event_id"] == row["stable_event_id"]),
        0 if row["record_kind"] == "search" else 1, row["requested_url"],
    ))
    fields = [
        "stable_event_id", "company_id", "company", "batch", "record_kind", "search_query",
        "requested_url", "actual_url", "http_status", "access_status", "source_name", "publication_date",
        "access_date", "source_type", "entity_match", "product_match", "product_hits",
        "application_term_hits", "evidence_usable", "evidence_excerpt", "access_error", "elapsed_ms",
    ]
    write_csv(OUT / "APPLICATION_TASK12_SEARCH_LOG.csv", logs, fields)
    completed = []
    for event in queue:
        event_logs = [row for row in logs if row["stable_event_id"] == event["stable_event_id"]]
        completed.append({
            **event, "research_status": "completed",
            "new_search_queries": str(sum(row["record_kind"] == "search" for row in event_logs)),
            "new_direct_accesses": str(sum(row["record_kind"] == "direct_access" for row in event_logs)),
            "new_successful_pages": str(sum(row["record_kind"] == "direct_access" and row["access_status"] == "success" for row in event_logs)),
            "new_usable_pages": str(sum(row["record_kind"] == "direct_access" and row["evidence_usable"] == "yes" for row in event_logs)),
        })
    write_csv(OUT / "APPLICATION_TASK12_104_EVENT_MASTER_QUEUE.csv", completed, list(completed[0]))
    print({
        "events": len(queue), "queries": sum(row["record_kind"] == "search" for row in logs),
        "direct_accesses": sum(row["record_kind"] == "direct_access" for row in logs),
        "successful_pages": sum(row["record_kind"] == "direct_access" and row["access_status"] == "success" for row in logs),
        "usable_pages": sum(row["record_kind"] == "direct_access" and row["evidence_usable"] == "yes" for row in logs),
    })


if __name__ == "__main__":
    main()
