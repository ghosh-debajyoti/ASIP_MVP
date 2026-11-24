#!/usr/bin/env python3
import os
import sys
import uuid
from datetime import datetime, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database.session import SessionLocal, engine
from app.database.migrations import run_schema_migrations
from app.models.user import User
from app.models.activity_log import ActivityLog
from app.core.security import hash_password, generate_secure_token


def create_or_update_admin(
    full_name: str = "Debajyoti Ghosh",
    email: str = "debajyoti0607@gmail.com",
    role: str = "admin",
    organisation: str = "Centre for Wildlife Studies (CWS)",
    title: str = "Administrator & Systems Lead",
    password: str = None,
):
    print("=" * 60)
    print("CWS SMART ARCHIVE — Administrator Account Provisioning")
    print("=" * 60)

    # 1. Ensure migrations are applied
    run_schema_migrations(engine)

    db = SessionLocal()
    try:
        email_clean = email.strip().lower()
        user = db.query(User).filter(User.email == email_clean).first()

        if user:
            print(f"Existing account found for {email_clean} (ID: {user.id}).")
            print(f"Previous Role: {user.role} | Active: {user.is_active}")

            # Verify and update
            old_role = user.role
            user.role = role
            user.full_name = full_name
            user.organisation = organisation
            user.title = title
            user.is_active = True
            user.is_activated = True

            if password:
                user.hashed_password = hash_password(password)

            log = ActivityLog(
                id=str(uuid.uuid4()),
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="role_assigned",
                action_label="Updated administrator role",
                entity_type="user",
                entity_id=user.id,
                entity_title=user.full_name,
                details=f"Admin account {user.email} updated to {role} in {organisation}.",
                created_at=datetime.now(timezone.utc),
            )
            db.add(log)
            db.commit()
            db.refresh(user)

            print(f"Account updated successfully to Admin.")
        else:
            print(f"Creating new Admin account for {email_clean}...")
            user_id = "usr-debajyoti"
            activation_token = None
            hashed_pw = None
            is_activated = True

            if password:
                hashed_pw = hash_password(password)
                is_activated = True
            else:
                activation_token = generate_secure_token()
                is_activated = True  # Active by default for administrator provisioning

            user = User(
                id=user_id,
                email=email_clean,
                full_name=full_name,
                role=role,
                organisation=organisation,
                title=title,
                hashed_password=hashed_pw,
                activation_token=activation_token,
                is_active=True,
                is_activated=is_activated,
            )
            db.add(user)

            log = ActivityLog(
                id=str(uuid.uuid4()),
                user_id=user.id,
                user_name=user.full_name,
                user_role=user.role.capitalize(),
                action="user_created",
                action_label="Provisioned Administrator Account",
                entity_type="user",
                entity_id=user.id,
                entity_title=user.full_name,
                details=f"Provisioned administrator account for {user.email} with role {user.role} in {user.organisation}.",
                created_at=datetime.now(timezone.utc),
            )
            db.add(log)
            db.commit()
            db.refresh(user)

            print(f"Account created successfully!")

        print("\nProvisioned Administrator Record:")
        print(f"  • User ID:       {user.id}")
        print(f"  • Full Name:     {user.full_name}")
        print(f"  • Email:         {user.email}")
        print(f"  • Role:          {user.role} (Administrator)")
        print(f"  • Organisation:  {user.organisation}")
        print(f"  • Title:         {user.title}")
        print(f"  • Access Status: {'Active' if user.is_active else 'Inactive'}")
        print(f"  • Activation:    {'Activated' if user.is_activated else 'Pending'}")
        if user.activation_token:
            print(f"  • Setup Link:    /activate?token={user.activation_token}")
        print("=" * 60)

        return user

    finally:
        db.close()


if __name__ == "__main__":
    create_or_update_admin()
