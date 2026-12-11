from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup

from research_task11_all_batches import HEADERS, fetch, read_csv, write_csv


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work" / "materials" / "application_classification" / "task_12"
ACCESS_DATE = date(2026, 12, 11).isoformat()


def queries(event: dict[str, str]) -> list[str]:
    company = event["company"]
    full = event["company_full"]
    product = event["core_product"] or event["main_material"]
    material = event["main_material"]
    return list(dict.fromkeys([
        f"{full} 产品 应用",
        f"{company} {product} 下游",
        f"{company} {material} 客户 应用",
        f"{company} 官网 产品",
    ]))


def search_360(query: str) -> tuple[str, list[tuple[str, str]], str]:
    url = "https://www.so.com/s?q=" + quote(query)
    started = time.monotonic()
    try:
        response = requests.get(url, headers=HEADERS, timeout=25)
        response.encoding = response.apparent_encoding or "utf-8"
        soup = BeautifulSoup(response.text, "html.parser")
        results: list[tuple[str, str]] = []
        for anchor in soup.select("h3 a[href]"):
            link = str(anchor.get("href") or "")
            title = " ".join(anchor.get_text(" ", strip=True).split())
            if not link.startswith("http") or not title:
                continue
            if link not in [item[0] for item in results]:
                results.append((link, title))
            if len(results) >= 8:
                break
        return url, results, str(round((time.monotonic() - started) * 1000))
    except requests.RequestException as exc:
        return url, [], f"{type(exc).__name__}: {exc}"


def main() -> None:
    queue = read_csv(OUT / "APPLICATION_TASK12_104_EVENT_MASTER_QUEUE.csv")
    log_path = OUT / "APPLICATION_TASK12_SEARCH_LOG.csv"
    logs = read_csv(log_path)
    attempted: dict[str, set[str]] = {row["stable_event_id"]: set() for row in queue}
    for row in logs:
        for key in ("requested_url", "actual_url"):
            if row.get(key):
                attempted.setdefault(row["stable_event_id"], set()).add(row[key])

    found: dict[str, list[tuple[str, str]]] = {row["stable_event_id"]: [] for row in queue}
    jobs = [(event, query) for event in queue for query in queries(event)]
    with ThreadPoolExecutor(max_workers=16) as executor:
        futures = {executor.submit(search_360, query): (event, query) for event, query in jobs}
        for future in as_completed(futures):
            event, query = futures[future]
            search_url, results, elapsed = future.result()
            logs.append({
                "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
                "company": event["company"], "batch": event["batch"], "record_kind": "search_360",
                "search_query": query, "requested_url": search_url, "actual_url": "",
                "http_status": "200" if results else "", "access_status": "success" if results else "failed_or_empty",
                "source_name": "360搜索结果页", "publication_date": "", "access_date": ACCESS_DATE,
                "source_type": "search_result_page", "entity_match": "not_applicable",
                "product_match": "not_applicable", "product_hits": "", "application_term_hits": "",
                "evidence_usable": "no", "evidence_excerpt": "",
                "access_error": "" if results else "No result links returned.", "elapsed_ms": elapsed,
            })
            for link, title in results:
                if link in attempted[event["stable_event_id"]]:
                    continue
                if link not in [item[0] for item in found[event["stable_event_id"]]]:
                    found[event["stable_event_id"]].append((link, title))

    direct_jobs = []
    for event in queue:
        for link, title in found[event["stable_event_id"]][:16]:
            direct_jobs.append((event, link, title))
    with ThreadPoolExecutor(max_workers=16) as executor:
        futures = {executor.submit(fetch, link, event): (event, link, title) for event, link, title in direct_jobs}
        for future in as_completed(futures):
            event, link, result_title = futures[future]
            result = future.result()
            logs.append({
                "stable_event_id": event["stable_event_id"], "company_id": event["company_id"],
                "company": event["company"], "batch": event["batch"], "record_kind": "direct_access_360",
                "search_query": result_title, "requested_url": link, "actual_url": result["actual_url"],
                "http_status": result["http_status"], "access_status": result["access_status"],
                "source_name": result["source_name"], "publication_date": result["publication_date"],
                "access_date": ACCESS_DATE, "source_type": result["source_type"],
                "entity_match": result["entity_match"], "product_match": result["product_match"],
                "product_hits": result["product_hits"], "application_term_hits": result["application_term_hits"],
                "evidence_usable": result["evidence_usable"], "evidence_excerpt": result["evidence_excerpt"],
                "access_error": result["access_error"], "elapsed_ms": result["elapsed_ms"],
            })

    sequence = {row["stable_event_id"]: int(row["sequence"]) for row in queue}
    rank = {"search": 0, "direct_access": 1, "search_360": 2, "direct_access_360": 3}
    logs.sort(key=lambda row: (sequence[row["stable_event_id"]], rank.get(row["record_kind"], 9), row["requested_url"]))
    fields = list(logs[0])
    write_csv(log_path, logs, fields)
    new_direct = [row for row in logs if row["record_kind"] == "direct_access_360"]
    print({
        "searches_360": sum(row["record_kind"] == "search_360" for row in logs),
        "direct_accesses_360": len(new_direct),
        "successful_pages_360": sum(row["access_status"] == "success" for row in new_direct),
        "entity_matches_360": sum(row["entity_match"] == "yes" for row in new_direct),
        "usable_pages_360": sum(row["evidence_usable"] == "yes" for row in new_direct),
    })


if __name__ == "__main__":
    main()
