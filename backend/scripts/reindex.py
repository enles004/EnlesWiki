#!/usr/bin/env python3
"""
CLI script to manually trigger re-indexing of a repository.

Usage:
    python scripts/reindex.py --repo-id <uuid>
    python scripts/reindex.py --repo-id <uuid> --api-url http://localhost:8000

Environment variables:
    ENLES_API_KEY  -- API key for authentication (required if auth enabled)
"""

import argparse
import os
import sys
from pathlib import Path

import httpx
import yaml


def load_api_url() -> str:
    config_path = Path(__file__).resolve().parent.parent / "env.yaml"
    if config_path.exists():
        with open(config_path) as f:
            data = yaml.safe_load(f) or {}
        api_section = data.get("api", {})
        port = api_section.get("port", 8000)
        return f"http://localhost:{port}"
    return "http://localhost:8000"


def main():
    parser = argparse.ArgumentParser(description="Trigger repository re-indexing")
    parser.add_argument("--repo-id", required=True, help="Repository UUID to re-index")
    parser.add_argument("--api-url", default=None, help="Backend API base URL")
    args = parser.parse_args()

    api_url = args.api_url or load_api_url()
    api_key = os.environ.get("ENLES_API_KEY", "")

    headers = {"Content-Type": "application/json"}
    if api_key:
        # Backend reads JWT from cookie (request.cookies.get("token"))
        headers["Cookie"] = f"token={api_key}"

    url = f"{api_url}/api/repos/{args.repo_id}/index"
    payload = {"repo_id": args.repo_id, "force": True}

    print(f"Triggering re-index for repo {args.repo_id}...")
    print(f"POST {url}")

    try:
        response = httpx.post(url, json=payload, headers=headers, timeout=30)
    except httpx.ConnectError:
        print(f"Error: Could not connect to {api_url}. Is the backend running?")
        sys.exit(1)

    if response.status_code == 202:
        data = response.json()
        print(f"Re-index triggered successfully!")
        print(f"Correlation ID: {data.get('data', {}).get('correlation_id', 'N/A')}")
        sys.exit(0)
    elif response.status_code == 409:
        detail = response.json().get("detail", "")
        print(f"Conflict: {detail}")
        sys.exit(1)
    else:
        print(f"Error {response.status_code}: {response.text}")
        sys.exit(1)


if __name__ == "__main__":
    main()
