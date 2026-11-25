#!/usr/bin/env python3
"""Safely link an existing workspace user record to a server-verified Firebase UID."""
import argparse
import os
import sys
from typing import Callable, List

from sqlalchemy import func
from sqlalchemy.orm import Session

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.exceptions import CWSException
from app.database.session import SessionLocal
from app.models.user import User
from app.services.auth.auth_service import AuthService


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Link a pre-existing workspace user to a server-verified Firebase identity."
    )
    parser.add_argument("email", help="Target workspace user email address.")
    parser.add_argument(
        "--admin-email",
        required=True,
        help="Authorizing active Administrator email recorded in the audit log.",
    )
    parser.add_argument(
        "--firebase-uid",
        default=None,
        help="Optional expected Firebase UID (independently verified against Firebase Admin Auth).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Inspect and verify all preconditions without modifying database records.",
    )
    return parser.parse_args(argv)


def run_cli(argv: List[str], db_factory: Callable[[], Session] = SessionLocal) -> int:
    args = parse_args(argv)
    target_email = args.email.strip().lower()
    admin_email = args.admin_email.strip().lower()
    db = db_factory()
    try:
        admin_matches = db.query(User).filter(func.lower(User.email) == admin_email).all()
        if len(admin_matches) != 1:
            print(f"Error: Authorizing admin '{admin_email}' did not resolve to a unique user.")
            return 1
        admin = admin_matches[0]
        if admin.role != "admin" or not admin.is_active:
            print(f"Error: '{admin_email}' is not an active administrator.")
            return 1

        if args.dry_run:
            target, verified = AuthService.validate_firebase_link(
                db=db,
                admin=admin,
                email=target_email,
                firebase_uid=args.firebase_uid,
            )
            print(
                f"[DRY-RUN] Verified link candidate: user_id={target.id}, email={target.email}, "
                f"role={target.role}, current_uid={target.firebase_uid}, verified_uid={verified['uid']}"
            )
            return 0

        linked = AuthService.link_firebase_account(
            db=db,
            email=target_email,
            firebase_uid=args.firebase_uid,
            admin=admin,
        )
        print(
            f"Linked user_id={linked.id} ({linked.email}, role={linked.role}) "
            f"to verified Firebase UID {linked.firebase_uid}."
        )
        return 0
    except CWSException as exc:
        print(f"Error ({exc.error_code}): {exc.message}")
        return 1
    finally:
        db.close()


def main() -> int:
    return run_cli(sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())
