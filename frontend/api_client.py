"""前端调用后端 REST API 的轻量封装。"""
import os

import requests

API_BASE = os.environ.get("API_BASE", "http://127.0.0.1:8000")
DETECTIVE_VERSION = os.environ.get("DETECTIVE_VERSION", "motion6")
DETECTIVE_URL = os.environ.get(
    "DETECTIVE_URL",
    f"{API_BASE.rstrip('/')}/static/market_detective/?v={DETECTIVE_VERSION}",
)


class ApiError(Exception):
    pass


def _handle(resp: requests.Response):
    if resp.status_code >= 400:
        try:
            detail = resp.json().get("detail", resp.text)
        except Exception:
            detail = resp.text
        raise ApiError(f"API error {resp.status_code}: {detail}")
    return resp.json()


def get(path: str, **kwargs):
    timeout = kwargs.pop("timeout", 120)
    return _handle(requests.get(f"{API_BASE}{path}", timeout=timeout, **kwargs))


def post(path: str, json=None):
    return _handle(requests.post(f"{API_BASE}{path}", json=json or {}, timeout=300))


def put(path: str, json=None):
    return _handle(requests.put(f"{API_BASE}{path}", json=json or {}, timeout=120))
