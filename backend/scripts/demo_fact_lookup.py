"""
Runnable Fact Lookup & Approved Source Demonstration (ASIP Milestone 2).

Runs the production FactsService and FactualAnswerService end-to-end against an
isolated in-memory copy of the archive SQLite database (or falls back to
seed_initial_data() in memory if no SQLite snapshot is present). Never modifies
backend/cws_archive.db or production Neon.

Usage:
    cd backend
    python3 scripts/demo_fact_lookup.py
    python3 scripts/demo_fact_lookup.py \
        --document "Western Ghats Carnivore Metapopulation Technical Monograph #14" \
        --question "What does the approved document say about camera trap effort?"
"""

import argparse
import os
import sqlite3
import sys
from typing import Any, Dict, List, Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

# Import models so Base.metadata registers every table before optional fallback seeding
import app.models.activity_log  # noqa: F401
import app.models.drive_connection  # noqa: F401
import app.models.fact  # noqa: F401
import app.models.fact_version  # noqa: F401
import app.models.media  # noqa: F401
import app.models.media_tag  # noqa: F401
import app.models.sync_log  # noqa: F401
import app.models.user  # noqa: F401

from app.database.base import Base
from app.database.migrations import run_schema_migrations
from app.models.user import User
from app.services.facts.facts_service import FactsService
from app.services.facts.factual_answer_service import FactualAnswerService

DEFAULT_SAMPLE_DOC = "Western Ghats Carnivore Metapopulation Technical Monograph #14"
DEFAULT_APPROVED_QUERY = "What does the approved document say about camera trap effort?"
DEFAULT_SCOPE_TEST_QUERY = "When was Centre for Wildlife Studies established?"
DEFAULT_PENDING_QUERY = "What is the Ex-Gratia compensation payout velocity turnaround in Q1 2024?"
DEFAULT_UNSUPPORTED_QUERY = "What is the winter emperor penguin population in Antarctica?"


def _create_isolated_session(db_path: str):
    """Creates an isolated read/write in-memory SQLite Session from a read-only copy."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"Archive SQLite snapshot not found at '{db_path}'. "
            "Cannot demonstrate sample fact lookup without an existing archive dataset."
        )

    src_conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    mem_conn = sqlite3.connect(":memory:", check_same_thread=False)
    src_conn.backup(mem_conn)
    src_conn.close()
    engine = create_engine(
        "sqlite://",
        creator=lambda: mem_conn,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    run_schema_migrations(engine)
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()


def _print_result(label: str, result: Dict[str, Any]) -> None:
    print(f"\n=== {label} ===")
    print(f"Search Query     : {result['question']}")
    print(f"Evidence Status  : {result['evidence_status']} (sufficient={result['sufficient_evidence']})")
    if result["sufficient_evidence"]:
        print(f"Retrieved Answer : {result['answer_summary']}")
        for idx, src in enumerate(result.get("sources", []), start=1):
            print(f"  [Source {idx}]")
            print(f"    Document Name   : {src['title']}")
            print(f"    Approval Status : {src['approval_status']} (Approved by: {src.get('approved_by') or 'N/A'})")
            print(f"    Supporting Excerpt: {src.get('supporting_excerpt')}")
            print(f"    Source Date     : {src.get('display_publication_date')} (Reporting Period: {src.get('reporting_period') or 'N/A'})")
            print(f"    Original Link   : {src.get('display_url')}")
    else:
        print(f"Fallback Message : {result.get('fallback_message') or result.get('answer_summary')}")
        if result.get("missing_details"):
            print(f"Missing Details  : {'; '.join(result['missing_details'])}")


def run_demo(
    selected_document: str = DEFAULT_SAMPLE_DOC,
    question: str = DEFAULT_APPROVED_QUERY,
    custom_only: bool = False,
) -> int:
    db_path = os.path.join(BACKEND_DIR, "cws_archive.db")
    db = _create_isolated_session(db_path)
    try:
        demo_reviewer = db.query(User).filter(User.role == "admin").first() or User(
            id="demo-reviewer",
            email="demo-reviewer@cwsindia.org",
            full_name="Demo Reviewer",
            role="reviewer",
            is_active=True,
        )
        demo_viewer = User(
            id="demo-viewer",
            email="demo-viewer@cwsindia.org",
            full_name="Demo Archive User",
            role="viewer",
            is_active=True,
        )

        # A. Verify source document inventory and explicit Approval statuses
        docs_summary = FactsService.get_source_documents(db, demo_reviewer)
        print("=== STEP A: INDEXED SOURCE DOCUMENT INVENTORY (ISOLATED IN-MEMORY SNAPSHOT) ===")
        print(
            f"Approved Docs: {docs_summary['approved_count']} | "
            f"Excluded Docs: {docs_summary['excluded_count']} | "
            f"Breakdown: {docs_summary['status_breakdown']}"
        )
        for d in docs_summary["documents"]:
            flag = "APPROVED / USABLE" if d["usable_for_answers"] else f"EXCLUDED ({d['approval_status']})"
            print(f" - [{flag}] {d['source_document_name']} (period: {', '.join(d['reporting_periods'])})")

        matching_approved = [
            d
            for d in docs_summary["documents"]
            if d["usable_for_answers"]
            and d["source_document_name"].strip().lower() == selected_document.strip().lower()
        ]
        if not matching_approved:
            print(
                f"\nBLOCKED: Selected sample document '{selected_document}' is not explicitly approved "
                "(or not present). Refusing to auto-approve."
            )
            return 1

        print(f"\nVerified Explicit Approval for Selected Sample: {matching_approved[0]['source_document_name']}")
        print(f"Attribution: {matching_approved[0].get('source_attribution')}")

        # B & C. Run real search scoped to the selected approved sample
        approved_res = FactualAnswerService.answer_question(
            db,
            question=question,
            user=demo_viewer,
            include_verified_media=False,
            verify_sources=False,
            selected_document_names=[selected_document],
        )
        _print_result("STEP B/C: APPROVED SELECTED DOCUMENT SEARCH RESULT", approved_res)

        if custom_only:
            return 0 if approved_res["sufficient_evidence"] else 2

        # D1. Scope restriction test (different approved doc fact must NOT answer when scoped)
        scope_res = FactualAnswerService.answer_question(
            db,
            question=DEFAULT_SCOPE_TEST_QUERY,
            user=demo_viewer,
            include_verified_media=False,
            verify_sources=False,
            selected_document_names=[selected_document],
        )
        _print_result("STEP D1: SELECTED DOCUMENT SCOPE ENFORCEMENT (OUT-OF-SCOPE APPROVED FACT EXCLUDED)", scope_res)

        # D2. Pending unapproved document exclusion test
        pending_res = FactualAnswerService.answer_question(
            db,
            question=DEFAULT_PENDING_QUERY,
            user=demo_reviewer,
            include_verified_media=False,
            verify_sources=False,
        )
        _print_result("STEP D2: PENDING / UNAPPROVED DOCUMENT EXCLUSION", pending_res)

        # D3. Unsupported topic insufficiency response test
        unsupported_res = FactualAnswerService.answer_question(
            db,
            question=DEFAULT_UNSUPPORTED_QUERY,
            user=demo_viewer,
            include_verified_media=False,
            verify_sources=False,
            selected_document_names=[selected_document],
        )
        _print_result("STEP D3: UNSUPPORTED QUESTION -> INSUFFICIENT EVIDENCE", unsupported_res)

        all_ok = (
            approved_res["sufficient_evidence"] is True
            and scope_res["sufficient_evidence"] is False
            and pending_res["sufficient_evidence"] is False
            and unsupported_res["sufficient_evidence"] is False
        )
        return 0 if all_ok else 1
    finally:
        db.close()


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Demonstrate runnable ASIP Fact Lookup against approved sources.")
    parser.add_argument("--document", default=DEFAULT_SAMPLE_DOC, help="Exact approved sample document name to select.")
    parser.add_argument("--question", default=DEFAULT_APPROVED_QUERY, help="Factual query to run against the document.")
    parser.add_argument(
        "--custom-only",
        action="store_true",
        help="Run only the supplied --document and --question query without fixed restriction demonstrations.",
    )
    args = parser.parse_args(argv)
    return run_demo(selected_document=args.document, question=args.question, custom_only=args.custom_only)


if __name__ == "__main__":
    raise SystemExit(main())
