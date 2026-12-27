#!/usr/bin/env python3
"""Refresh the checked-in GitHub star snapshot used by the static site."""

from datetime import datetime, timezone
import json
import os
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from update import CONTENT, read, repository, update

SNAPSHOT = CONTENT / "stars.json"


def repository_names():
    urls = (url for paper in read("publications") for url in paper["links"].values())
    return sorted({repository(url) for url in urls} - {None}, key=str.casefold)


def fetch_star_count(repo, token):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "KDharmarajanDev.github.io-star-refresh",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(f"https://api.github.com/repos/{repo}", headers=headers)
    for attempt in range(3):
        try:
            with urlopen(request, timeout=20) as response:
                value = json.load(response).get("stargazers_count")
                if not isinstance(value, int):
                    raise ValueError("response has no integer stargazers_count")
                return value
        except HTTPError as error:
            if error.code not in {403, 429, 500, 502, 503, 504} or attempt == 2:
                raise
        except (URLError, TimeoutError, ValueError):
            if attempt == 2:
                raise
        time.sleep(2**attempt)


def write_snapshot(counts):
    updated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    data = {"updatedAt": updated_at, "repos": counts}
    temporary = SNAPSHOT.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    temporary.replace(SNAPSHOT)
    update()


def main():
    repos = repository_names()
    counts = {}
    failures = []
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

    for repo in repos:
        try:
            counts[repo] = fetch_star_count(repo, token)
            print(f"{repo}: {counts[repo]}")
        except (HTTPError, URLError, TimeoutError, ValueError) as error:
            failures.append(f"{repo}: {error}")

    if failures:
        suffix = "\nThe previous snapshot was left unchanged."
        raise SystemExit("Could not create a complete snapshot:\n- " + "\n- ".join(failures) + suffix)

    write_snapshot(counts)
    print(f"Updated {SNAPSHOT.name} with {len(counts)} repositories.")


if __name__ == "__main__":
    main()
