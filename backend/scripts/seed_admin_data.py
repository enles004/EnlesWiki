#!/usr/bin/env python3
"""
Seed admin dashboard and management pages with realistic sample data.

Populates PostgreSQL (users, repos, ingestion jobs, LLM usage, system events,
audit logs, settings, notifications) and MongoDB (chat sessions, messages,
feedback, wiki docs).

Usage:
    python scripts/seed_admin_data.py              # dry run
    python scripts/seed_admin_data.py --apply      # write data
    python scripts/seed_admin_data.py --force      # skip existing-data check
"""

import argparse
import asyncio
import os
import random
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy import select, func, text as sa_text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from config import get_config_main
from libs.common import generate_uuid
from src.domain.sql_models import (
    User,
    UserGithub,
    Repo,
    GithubRepo,
    IngestionJob,
    LLMUsageLog,
    SystemEvent,
)
from src.domain.audit_log import AuditLog
from src.domain.admin_setting import AdminSetting
from src.domain.notification import Notification
from src.adapters.storage.mongo import get_mongo_client

# ── Sample data ──────────────────────────────────────────────────────────

ADMIN_USER = {"username": "Faris - Admin", "email": "admin@enleswiki.com", "password": "Fuoc123!", "role": "admin"}
USERS = [
    {"username": "Nguyen Van A", "email": "nguyenvana@example.com", "password": "User123!", "role": "user"},
    {"username": "Tran Thi B", "email": "tranthib@example.com", "password": "User123!", "role": "user"},
    {"username": "Le Van C", "email": "levanc@example.com", "password": "User123!", "role": "user"},
    {"username": "Pham Thi D", "email": "phamthid@example.com", "password": "User123!", "role": "user"},
    {"username": "Hoang Van E", "email": "hoangvane@example.com", "password": "User123!", "role": "user"},
    {"username": "Do Thi F", "email": "dothif@example.com", "password": "User123!", "role": "user"},
]

GITHUB_USERS = [
    {"github_username": "farisadmin", "github_email": "faris@github.com"},
    {"github_username": "nguyena-dev", "github_email": "nguyena@gmail.com"},
    {"github_username": "tranthib-dev", "github_email": "tranthib@gmail.com"},
    {"github_username": "levanc-dev", "github_email": "levanc@gmail.com"},
    {"github_username": "phamthid-dev", "github_email": "phamthid@gmail.com"},
]

REPOS = [
    {"name": "enles-core", "description": "Core engine for code intelligence platform", "language": "Python", "stars": 128, "private": False, "status": "indexed"},
    {"name": "enles-frontend", "description": "Next.js frontend for EnlesWiki platform", "language": "TypeScript", "stars": 89, "private": False, "status": "indexed"},
    {"name": "data-pipeline", "description": "ETL and data processing pipeline", "language": "Python", "stars": 45, "private": True, "status": "indexed"},
    {"name": "ml-service", "description": "Machine learning inference service", "language": "Python", "stars": 67, "private": False, "status": "indexed"},
    {"name": "api-gateway", "description": "API gateway and rate limiting service", "language": "Go", "stars": 34, "private": True, "status": "indexed"},
    {"name": "auth-service", "description": "Authentication and authorization microservice", "language": "Rust", "stars": 23, "private": False, "status": "indexed"},
    {"name": "notification-service", "description": "Push notification and email delivery service", "language": "TypeScript", "stars": 12, "private": True, "status": "indexing"},
    {"name": "search-engine", "description": "Full-text search and indexing engine", "language": "Rust", "stars": 56, "private": False, "status": "failed"},
    {"name": "legacy-monolith", "description": "Legacy monolith application (deprecated)", "language": "Java", "stars": 8, "private": True, "status": "not_indexed"},
    {"name": "docs-generator", "description": "Automated documentation generator", "language": "Python", "stars": 31, "private": False, "status": "pending"},
]

# Random fingerprint patterns for repos
FINGERPRINTS = [
    {"languages": ["python"], "frameworks": ["fastapi", "sqlalchemy"], "has_tests": True, "has_docker": True, "has_ci": True},
    {"languages": ["python", "typescript"], "frameworks": ["react", "nextjs"], "has_tests": True, "has_docker": False, "has_ci": True},
    {"languages": ["python"], "frameworks": ["pandas", "airflow"], "has_tests": False, "has_docker": True, "has_ci": False},
    {"languages": ["python"], "frameworks": ["pytorch", "transformers"], "has_tests": True, "has_docker": True, "has_ci": True},
    {"languages": ["go"], "frameworks": ["gin"], "has_tests": True, "has_docker": True, "has_ci": True},
    {"languages": ["rust"], "frameworks": ["axum"], "has_tests": True, "has_docker": False, "has_ci": True},
    {"languages": ["typescript"], "frameworks": ["nestjs"], "has_tests": True, "has_docker": True, "has_ci": True},
    {"languages": ["rust"], "frameworks": ["tantivy"], "has_tests": True, "has_docker": True, "has_ci": False},
    {"languages": ["java"], "frameworks": ["spring"], "has_tests": False, "has_docker": False, "has_ci": False},
    {"languages": ["python"], "frameworks": ["sphinx", "mkdocs"], "has_tests": False, "has_docker": False, "has_ci": True},
]

PURPOSES = [
    "answer", "answer", "answer", "chat", "chat", "chat",
    "embedding", "embedding", "embedding", "embedding",
    "wiki", "wiki", "metadata", "metadata",
    "verification", "classify", "overview",
]

MODELS = [
    "deepseek-v4-flash",
    "deepseek-v4-pro",
    "text-embedding-3-small",
]

EVENT_TYPES = [
    ("ingestion_failure", "danger", "Failed to clone repository enles-core: connection timeout after 30s"),
    ("llm_error", "danger", "OpenAI API rate limit exceeded for user nguyena-dev"),
    ("ingestion_failure", "warning", "Repository data-pipeline has 3 files exceeding 10MB limit"),
    ("queue_backlog", "warning", "Ingestion queue backlog: 12 pending jobs waiting more than 5 minutes"),
    ("indexing_failure", "danger", "Indexing failed for search-engine: parser error in src/main.rs:142"),
    ("rate_limit", "warning", "GitHub API rate limit at 85% capacity for token ****f3a2"),
    ("ingestion_failure", "warning", "Repository legacy-monolith uses unsupported language (Kotlin)"),
    ("llm_error", "danger", "DeepSeek API returned 503 Service Unavailable for wiki generation"),
    ("queue_backlog", "warning", "Wiki generation queue backlog: 5 pending tasks"),
    ("ingestion_failure", "danger", "Repository ml-service: disk space insufficient (only 2GB remaining)"),
    ("indexing_failure", "warning", "Incremental indexing mismatch for api-gateway: 15 files changed unexpectedly"),
    ("llm_error", "warning", "Token limit exceeded for chat session session-42: 32000 tokens requested"),
]

AUDIT_ACTIONS = [
    ("user.create", "user", "Created user account for Nguyen Van A"),
    ("user.create", "user", "Created user account for Tran Thi B"),
    ("user.create", "user", "Created user account for Le Van C"),
    ("user.block", "user", "Blocked user account for Do Thi F — TOS violation"),
    ("user.create", "user", "Created user account for Hoang Van E"),
    ("user.create", "user", "Created user account for Pham Thi D"),
    ("repo.create", "repo", "Added repository enles-core for indexing"),
    ("repo.create", "repo", "Added repository enles-frontend for indexing"),
    ("system_event.resolve", "system_event", "Resolved 'Failed to clone repository' event"),
    ("setting.update", "setting", "Updated site_name to 'EnlesWiki Production'"),
    ("setting.update", "setting", "Updated max_repos_per_user to 15"),
    ("user.delete", "user", "Deleted user account for spammer_account_42"),
    ("repo.reindex", "repo", "Triggered re-index for repository data-pipeline"),
]

SETTINGS = [
    ("site_name", "EnlesWiki"),
    ("max_repos_per_user", "15"),
    ("maintenance_mode", "false"),
    ("default_llm_model", "deepseek-v4-flash"),
    ("max_concurrent_jobs", "8"),
    ("sso_enabled", "true"),
    ("audit_log_retention_days", "90"),
    ("max_file_size_mb", "10"),
]

NOTIFICATIONS = [
    ("System maintenance scheduled", "The system will be down for maintenance on Saturday 02:00-04:00 UTC", "system", None),
    ("New LLM model available", "DeepSeek v4 Pro is now available for wiki generation tasks", "system", None),
    ("Welcome to EnlesWiki", "Thank you for joining! Start by connecting your GitHub repositories.", "admin", None),
    ("Indexing complete", "Your repository enles-core has been fully indexed.", "indexing", None),
    ("Indexing failed", "Repository search-engine failed during indexing. Check error log.", "error", None),
    ("Usage limit warning", "Your team has used 75% of the monthly LLM token quota.", "system", None),
    ("New feature: Code Graph", "Explore code relationships with the new interactive 3D graph view.", "system", None),
]

# ── Helpers ──────────────────────────────────────────────────────────────

def random_date(days_ago: int) -> datetime:
    """Return a random datetime within the past `days_ago` days."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    delta = timedelta(
        days=random.randint(0, days_ago),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )
    return now - delta


def random_tokens() -> tuple[int, int, int]:
    prompt = random.randint(50, 4000)
    completion = random.randint(10, 2000)
    return prompt, completion, prompt + completion


# ── Main ─────────────────────────────────────────────────────────────────

async def main(apply: bool, force: bool) -> None:
    config = get_config_main()
    engine = create_async_engine(config.database.db_uri)

    # Check if already seeded
    async with AsyncSession(engine) as session:
        result = await session.execute(select(func.count(User.id)))
        existing_users = result.scalar() or 0

    if existing_users > 1 and not force and not apply:
        print(f"Database already has {existing_users} users. Use --force to re-seed or --apply to continue.")
        await engine.dispose()
        return

    if apply:
        print("Writing seed data ...")

    if force and apply:
        async with AsyncSession(engine) as session:
            for table in [Notification, AuditLog, AdminSetting, SystemEvent, LLMUsageLog,
                          IngestionJob, GithubRepo, Repo, UserGithub, User]:
                await session.execute(sa_text(f"DELETE FROM {table.__tablename__}"))
            await session.commit()
        print("  ✓ Cleared existing data")

    # ── 1. Users ──────────────────────────────────────────────────────
    import bcrypt

    all_users: list[User] = []
    all_user_ids: list[str] = []

    def make_user(u: dict, days_offset: int) -> User:
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(u["password"].encode("utf-8"), salt).decode("utf-8")
        created = random_date(days_offset)
        return User(
            id=generate_uuid(),
            username=u["username"],
            email=u["email"],
            hashed_password=hashed,
            role=u["role"],
            active=True,
            avatar_url=None,
            created_at=created,
            updated_at=created,
        )

    admin_user = make_user(ADMIN_USER, 90)
    admin_user_id = admin_user.id
    all_users.append(admin_user)
    all_user_ids.append(admin_user_id)

    for idx, u in enumerate(USERS):
        user = make_user(u, 90)
        if idx >= 5:
            user.active = False
        all_users.append(user)
        all_user_ids.append(user.id)

    if apply:
        async with AsyncSession(engine) as session:
            session.add_all(all_users)
            await session.commit()
        print(f"  ✓ Created {len(all_users)} users")
    else:
        print(f"  · Would create {len(all_users)} users")

    # ── 2. GitHub connections ─────────────────────────────────────────
    gh_connections: list[UserGithub] = []
    gh_connection_ids: list[str] = []
    gh_usernames: list[str] = [gh["github_username"] for gh in GITHUB_USERS]

    for idx, gh in enumerate(GITHUB_USERS):
        g_id = generate_uuid()
        gh_connection_ids.append(g_id)
        g = UserGithub(
            id=g_id,
            user_id=all_user_ids[idx],
            github_username=gh["github_username"],
            github_email=gh["github_email"],
            github_token=f"github_token_dummy_{idx}",
            repos_synced_at=random_date(7),
            created_at=random_date(60),
            updated_at=random_date(7),
        )
        gh_connections.append(g)

    if apply:
        async with AsyncSession(engine) as session:
            session.add_all(gh_connections)
            await session.commit()
        print(f"  ✓ Created {len(gh_connections)} GitHub connections")
    else:
        print(f"  · Would create {len(gh_connections)} GitHub connections")

    # ── 3. Repos ──────────────────────────────────────────────────────
    repos: list[Repo] = []
    github_repos: list[GithubRepo] = []
    repo_ids: list[str] = []
    repo_statuses: list[str] = []

    for idx, r in enumerate(REPOS):
        owner_idx = idx % len(gh_connections)
        r_id = generate_uuid()
        repo_ids.append(r_id)
        repo_statuses.append(r["status"])
        created = random_date(60)
        total = random.randint(50, 500)
        processed = total if r["status"] == "indexed" else random.randint(0, total)
        progress = 100.0 if r["status"] in ("indexed", "completed") else round(processed / total * 100, 1)

        repo = Repo(
            id=r_id,
            user_id=gh_connection_ids[owner_idx],
            name=r["name"],
            git_url=f"https://github.com/{gh_usernames[owner_idx]}/{r['name']}.git",
            default_branch="main",
            status=r["status"],
            local_path=f"/data/repos/{r['name']}" if r["status"] in ("indexed", "completed") else None,
            fingerprint=FINGERPRINTS[idx % len(FINGERPRINTS)],
            total_files=total,
            processed_files=processed,
            progress=progress,
            error_log="OOM during tree-sitter parsing" if r["status"] == "failed" else None,
            last_commit_hash=generate_uuid()[:12] if r["status"] in ("indexed", "completed") else None,
            created_at=created,
            updated_at=random_date(7),
        )
        repos.append(repo)

        # Matching GithubRepo
        gr = GithubRepo(
            id=generate_uuid(),
            user_github_id=gh_connection_ids[owner_idx],
            github_repo_id=10000 + idx,
            name=r["name"],
            full_name=f"{gh_usernames[owner_idx]}/{r['name']}",
            description=r["description"],
            html_url=f"https://github.com/{gh_usernames[owner_idx]}/{r['name']}",
            clone_url=f"https://github.com/{gh_usernames[owner_idx]}/{r['name']}.git",
            default_branch="main",
            private=r["private"],
            language=r["language"],
            stargazers_count=r["stars"],
            created_at=created,
            updated_at=created,
        )
        github_repos.append(gr)

    if apply:
        async with AsyncSession(engine) as session:
            session.add_all(repos)
            session.add_all(github_repos)
            await session.commit()
        print(f"  ✓ Created {len(repos)} repos + {len(github_repos)} GitHub repos")
    else:
        print(f"  · Would create {len(repos)} repos + {len(github_repos)} GitHub repos")

    # ── 4. Ingestion jobs ─────────────────────────────────────────────
    jobs: list[IngestionJob] = []

    for ridx, r_id in enumerate(repo_ids):
        n_jobs = random.randint(1, 5)
        is_indexed = repo_statuses[ridx] in ("indexed", "completed")
        for _ in range(n_jobs):
            job_status = "completed" if is_indexed else random.choice(["completed", "completed", "failed"])
            started = random_date(30)
            completed = started + timedelta(minutes=random.randint(1, 30)) if job_status == "completed" else None
            job = IngestionJob(
                id=generate_uuid(),
                repo_id=r_id,
                job_type=random.choice(["clone", "update", "reindex"]),
                status=job_status,
                started_at=started,
                completed_at=completed,
                error_log=None if job_status == "completed" else "Connection timeout after 30s",
                created_at=started,
                updated_at=completed or started,
            )
            jobs.append(job)

    if apply:
        async with AsyncSession(engine) as session:
            session.add_all(jobs)
            await session.commit()
        print(f"  ✓ Created {len(jobs)} ingestion jobs")
    else:
        print(f"  · Would create {len(jobs)} ingestion jobs")

    # ── 5. LLM usage logs ─────────────────────────────────────────────
    llm_logs: list[LLMUsageLog] = []

    for day_offset in range(30):
        n_records = random.randint(3, 12)
        for _ in range(n_records):
            purpose = random.choice(PURPOSES)
            model = random.choice(MODELS)
            prompt, completion, total_tok = random_tokens()
            cost = config.llm.estimate_cost(model, prompt, completion)
            r_id = random.choice(repo_ids)
            user = random.choice(gh_connection_ids[:3]) if random.random() < 0.6 else None

            llm_logs.append(LLMUsageLog(
                id=generate_uuid(),
                purpose=purpose,
                model=model,
                provider="openai" if "openai" in model.lower() or "embedding" in model else "deepseek",
                prompt_tokens=prompt,
                completion_tokens=completion,
                total_tokens=total_tok,
                estimated_cost=cost,
                user_id=user,
                repo_id=r_id if random.random() < 0.5 else None,
                created_at=random_date(day_offset),
            ))

    if apply:
        async with AsyncSession(engine) as session:
            session.add_all(llm_logs)
            await session.commit()
        print(f"  ✓ Created {len(llm_logs)} LLM usage logs")
    else:
        print(f"  · Would create {len(llm_logs)} LLM usage logs")

    # ── 6. System events ──────────────────────────────────────────────
    events: list[SystemEvent] = []
    event_ids: list[str] = []

    for event_type, severity, message in EVENT_TYPES:
        event = SystemEvent(
            id=generate_uuid(),
            event_type=event_type,
            severity=severity,
            message=message,
            details={"source": "auto-detected", "retry_count": random.randint(0, 3)},
            created_at=random_date(14),
            resolved_at=random_date(7) if random.random() < 0.4 else None,
            resolved_by=admin_user_id if random.random() < 0.3 else None,
        )
        events.append(event)
        event_ids.append(event.id)

    if apply:
        async with AsyncSession(engine) as session:
            session.add_all(events)
            await session.commit()
        print(f"  ✓ Created {len(events)} system events")
    else:
        print(f"  · Would create {len(events)} system events")

    # ── 7. Audit logs ─────────────────────────────────────────────────
    audit_logs: list[AuditLog] = []

    for action, target_type, message in AUDIT_ACTIONS:
        audit_logs.append(AuditLog(
            id=generate_uuid(),
            admin_id=admin_user_id,
            action=action,
            target_type=target_type,
            target_id=generate_uuid()[:12],
            details={"message": message, "ip_address": f"192.168.1.{random.randint(1, 255)}"},
            created_at=random_date(30),
        ))

    if apply:
        async with AsyncSession(engine) as session:
            session.add_all(audit_logs)
            await session.commit()
        print(f"  ✓ Created {len(audit_logs)} audit log entries")
    else:
        print(f"  · Would create {len(audit_logs)} audit log entries")

    # ── 8. Admin settings ─────────────────────────────────────────────
    settings: list[AdminSetting] = []

    for key, value in SETTINGS:
        settings.append(AdminSetting(
            key=key,
            value=value,
            updated_at=random_date(30),
            updated_by=admin_user_id,
        ))

    if apply:
        async with AsyncSession(engine) as session:
            session.add_all(settings)
            await session.commit()
        print(f"  ✓ Created {len(settings)} admin settings")
    else:
        print(f"  · Would create {len(settings)} admin settings")

    # ── 9. Notifications ──────────────────────────────────────────────
    notifications: list[Notification] = []

    for title, body, ntype, user_id in NOTIFICATIONS:
        is_read = random.random() < 0.5
        notifications.append(Notification(
            id=generate_uuid(),
            user_id=user_id,
            title=title,
            body=body,
            type=ntype,
            is_read=is_read,
            created_at=random_date(14),
        ))

    if apply:
        async with AsyncSession(engine) as session:
            session.add_all(notifications)
            await session.commit()
        print(f"  ✓ Created {len(notifications)} notifications")
    else:
        print(f"  · Would create {len(notifications)} notifications")

    # ── 10. MongoDB: Chat sessions + messages ─────────────────────────
    mongo_client = get_mongo_client()
    mongo_db = mongo_client[config.mongo.database]

    existing_sessions = await mongo_db.chat_sessions.count_documents({})
    if existing_sessions > 0 and not force:
        print(f"  · MongoDB already has {existing_sessions} chat sessions, skipping")
    else:
        if existing_sessions > 0:
            await mongo_db.chat_sessions.delete_many({})
            await mongo_db.chat_messages.delete_many({})
            await mongo_db.feedback_records.delete_many({})
            await mongo_db.wiki_docs.delete_many({})

        sessions_to_insert = []
        messages_to_insert = []
        feedback_to_insert = []

        for session_idx in range(15):
            r_id = random.choice(repo_ids)
            repo_name = REPOS[repo_ids.index(r_id)]["name"]
            user = random.choice(all_user_ids)
            session_id = generate_uuid()
            created = random_date(14)

            sessions_to_insert.append({
                "_id": session_id,
                "id": session_id,
                "user_id": user,
                "repo_id": r_id,
                "title": f"Session {session_idx + 1} — {repo_name}",
                "created_at": created,
                "updated_at": created + timedelta(hours=random.randint(0, 2)),
            })

            # Messages
            n_msg = random.randint(2, 8)
            for msg_idx in range(n_msg):
                msg_id = generate_uuid()
                role = "user" if msg_idx % 2 == 0 else "assistant"
                content = (
                    f"How does the {repo_name} authentication flow work?"
                    if role == "user"
                    else f"The {repo_name} service uses {random.choice(['JWT-based', 'OAuth2', 'API key'])} authentication. "
                         f"It validates tokens through a middleware pipeline and supports {random.choice(['RBAC', 'ABAC', 'role-based'])} authorization."
                )
                messages_to_insert.append({
                    "_id": msg_id,
                    "id": msg_id,
                    "session_id": session_id,
                    "role": role,
                    "content": content,
                    "created_at": created + timedelta(minutes=msg_idx * random.randint(1, 5)),
                })

            # Feedback for some sessions
            if random.random() < 0.5:
                feedback_id = generate_uuid()
                vote = "upvote" if random.random() < 0.7 else "downvote"
                feedback_to_insert.append({
                    "_id": feedback_id,
                    "id": feedback_id,
                    "message_id": messages_to_insert[-1]["id"] if messages_to_insert else msg_id,
                    "session_id": session_id,
                    "repo_id": r_id,
                    "user_id": user,
                    "query": "How does authentication work?",
                    "answer": "The service uses JWT-based authentication...",
                    "user_feedback": {
                        "vote": vote,
                        "text": "Great explanation!" if vote == "upvote" else "Not detailed enough"
                    } if random.random() < 0.8 else None,
                    "llm_eval": {
                        "faithfulness": round(random.uniform(0.7, 1.0), 2),
                        "relevance": round(random.uniform(0.6, 1.0), 2),
                        "completeness": round(random.uniform(0.5, 1.0), 2),
                        "composite_score": round(random.uniform(0.6, 1.0), 2),
                        "issues": [] if random.random() < 0.6 else ["Lacks code examples"]
                    } if random.random() < 0.6 else None,
                    "needs_correction": False,
                    "correction_status": "none",
                    "created_at": created,
                    "updated_at": created,
                })

        if apply:
            if sessions_to_insert:
                await mongo_db.chat_sessions.insert_many(sessions_to_insert)
            if messages_to_insert:
                await mongo_db.chat_messages.insert_many(messages_to_insert)
            if feedback_to_insert:
                await mongo_db.feedback_records.insert_many(feedback_to_insert)
            print(f"  ✓ Created {len(sessions_to_insert)} chat sessions, {len(messages_to_insert)} messages, {len(feedback_to_insert)} feedback records")
        else:
            print(f"  · Would create {len(sessions_to_insert)} chat sessions, {len(messages_to_insert)} messages, {len(feedback_to_insert)} feedback records")

    # ── 11. MongoDB: Wiki docs ────────────────────────────────────────
    existing_wiki = await mongo_db.wiki_docs.count_documents({})
    if existing_wiki > 0 and not force:
        print(f"  · MongoDB already has {existing_wiki} wiki docs, skipping")
    else:
        wiki_docs = []
        for ridx, r_id in enumerate(repo_ids[:5]):
            if repo_statuses[ridx] not in ("indexed", "completed"):
                continue
            repo_name = REPOS[ridx]["name"]
            sections = {}
            for slug, title in [("overview", "Overview"), ("getting-started", "Getting Started"),
                                 ("system-architecture", "System Architecture"), ("build-deployment", "Build & Deployment")]:
                verified = random.random() < 0.8
                sections[slug] = {
                    "content_markdown": f"# {title}\n\nThis section covers the {title.lower()} for {repo_name}.",
                    "last_updated": random_date(14),
                    "verified": verified,
                    "faithfulness_score": round(random.uniform(0.7, 1.0), 2),
                    "external_sources": [],
                }

            wiki_docs.append({
                "repo_id": r_id,
                "generated_at": random_date(14),
                "commit_sha": generate_uuid()[:12],
                "toc": [
                    {"id": "overview", "title": "Overview", "slug": "overview", "order": 0, "icon": "book-open"},
                    {"id": "getting-started", "title": "Getting Started", "slug": "getting-started", "order": 1, "icon": "rocket"},
                    {"id": "system-architecture", "title": "System Architecture", "slug": "system-architecture", "order": 2, "icon": "layout-dashboard"},
                    {"id": "build-deployment", "title": "Build & Deployment", "slug": "build-deployment", "order": 3, "icon": "container"},
                ],
                "sections": sections,
            })

        if apply:
            if wiki_docs:
                await mongo_db.wiki_docs.insert_many(wiki_docs)
            print(f"  ✓ Created {len(wiki_docs)} wiki docs")
        else:
            print(f"  · Would create {len(wiki_docs)} wiki docs")

    mongo_client.close()
    await engine.dispose()

    if not apply:
        print(f"\nThis was a dry run. Use --apply to write the data.")
    else:
        print(f"\n✓ Seed complete!")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write data to database")
    parser.add_argument("--force", action="store_true", help="skip existing-data check")
    args = parser.parse_args()
    asyncio.run(main(args.apply, args.force))
