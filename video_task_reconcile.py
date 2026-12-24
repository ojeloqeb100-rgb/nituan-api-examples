#!/usr/bin/env python3
"""Submit one video task, poll its terminal state, and avoid duplicate writes.

The default command uses FakeTransport and never contacts a provider.
Pass --live only when you intend to create a billable video task.
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable, Protocol

BASE_URL = "https://api.nituan.cc"
VIDEO_PATH = "/v1/videos"
TERMINAL_STATES = {"completed", "failed", "cancelled", "rejected"}


class Transport(Protocol):
    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, Any]]:
        ...


@dataclass(frozen=True)
class Task:
    task_id: str
    status: str


def _task_from_response(status_code: int, body: dict[str, Any]) -> Task:
    if status_code not in {200, 201, 202}:
        raise RuntimeError(f"video submission failed with HTTP {status_code}")
    task_id = body.get("id") or body.get("task_id")
    if not isinstance(task_id, str) or not task_id.strip():
        raise RuntimeError("video submission returned no task ID")
    status = body.get("status", "queued")
    if not isinstance(status, str):
        raise RuntimeError("video submission returned an invalid status")
    return Task(task_id, status)


def submit_video(
    prompt: str,
    model: str,
    transport: Transport,
    idempotency_key: str,
) -> Task:
    if not prompt.strip():
        raise ValueError("prompt must not be empty")
    if not model.strip():
        raise ValueError("model must not be empty")
    if not idempotency_key.strip():
        raise ValueError("idempotency_key must not be empty")
    code, body = transport.request(
        "POST",
        VIDEO_PATH,
        {"model": model, "prompt": prompt},
        {"Idempotency-Key": idempotency_key},
    )
    return _task_from_response(code, body)


def poll_video(
    task_id: str,
    transport: Transport,
    sleep: Callable[[float], None] = time.sleep,
    max_attempts: int = 8,
) -> Task:
    if not task_id.strip():
        raise ValueError("task_id must not be empty")
    if max_attempts < 1:
        raise ValueError("max_attempts must be positive")

    delay = 1.0
    for attempt in range(max_attempts):
        code, body = transport.request("GET", f"{VIDEO_PATH}/{task_id}")
        if code != 200:
            raise RuntimeError(f"video status failed with HTTP {code}")
        status = body.get("status")
        if not isinstance(status, str):
            raise RuntimeError("video status returned no status")
        if status in TERMINAL_STATES:
            return Task(task_id, status)
        if status not in {"queued", "in_progress", "processing"}:
            raise RuntimeError(f"unknown video status: {status}")
        if attempt + 1 < max_attempts:
            sleep(delay)
            delay = min(delay * 2, 8.0)
    raise TimeoutError(f"video task {task_id} did not reach a terminal state")


class HttpTransport:
    def __init__(self, api_key: str, base_url: str = BASE_URL) -> None:
        if not api_key.strip():
            raise ValueError("Set NITUAN_API_KEY for --live")
        self.base_url = base_url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, Any]]:
        merged = {**self.headers, **(headers or {})}
        data = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(
            self.base_url + path, data=data, headers=merged, method=method
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"video API returned HTTP {error.code}") from error
        except (urllib.error.URLError, TimeoutError) as error:
            raise RuntimeError("video API request failed; retry after checking connectivity") from error


class FakeTransport:
    """A deterministic fixture with one queued state and one completed state."""

    def __init__(self, states: list[str] | None = None) -> None:
        self.states = states or ["queued", "in_progress", "completed"]
        self.calls: list[tuple[str, str]] = []
        self.submissions: dict[str, Task] = {}

    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, Any]]:
        self.calls.append((method, path))
        if method == "POST":
            key = (headers or {}).get("Idempotency-Key", "")
            task = self.submissions.setdefault(key, Task("video-fixture-1", "queued"))
            return 202, {"id": task.task_id, "status": task.status}
        if method == "GET" and path == f"{VIDEO_PATH}/video-fixture-1":
            index = min(sum(1 for method, _ in self.calls if method == "GET") - 1, len(self.states) - 1)
            return 200, {"id": "video-fixture-1", "status": self.states[index]}
        return 404, {}


def run_offline() -> None:
    transport = FakeTransport()
    key = "demo-video-20261224"
    first = submit_video("A red bicycle follows a riverside path.", "MiniMax-H3", transport, key)
    second = submit_video("A red bicycle follows a riverside path.", "MiniMax-H3", transport, key)
    final = poll_video(first.task_id, transport, sleep=lambda _: None)
    print(f"first submit | {first.task_id} | {first.status}")
    print(f"same key   | {second.task_id} | duplicate write avoided by fixture")
    print(f"terminal   | {final.task_id} | {final.status}")
    print(f"requests   | {transport.calls}")


def run_live(model: str, prompt: str) -> None:
    transport = HttpTransport(os.environ.get("NITUAN_API_KEY", ""))
    key = f"video-example-{int(time.time())}"
    task = submit_video(prompt, model, transport, key)
    final = poll_video(task.task_id, transport)
    print(f"terminal | {final.task_id} | {final.status}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="create a real, potentially billable video task")
    parser.add_argument("--model", default="MiniMax-H3")
    parser.add_argument("--prompt", default="A red bicycle follows a riverside path from left to right.")
    args = parser.parse_args()
    if args.live:
        run_live(args.model, args.prompt)
    else:
        run_offline()


if __name__ == "__main__":
    main()
