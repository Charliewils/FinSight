"""前端调用后端 REST API 的轻量封装。"""
import os

import requests

API_BASE = os.environ.get("API_BASE", "http://127.0.0.1:8000")


class ApiError(Exception):
    pass


def _handle(resp: requests.Response):
    if resp.status_code >= 400:
        try:
            detail = resp.json().get("detail", resp.text)
        except Exception:
            detail = resp.text
        raise ApiError(f"后端错误 {resp.status_code}: {detail}")
    return resp.json()


def get(path: str, **kwargs):
    return _handle(requests.get(f"{API_BASE}{path}", timeout=120, **kwargs))


def post(path: str, json=None):
    return _handle(requests.post(f"{API_BASE}{path}", json=json or {}, timeout=300))


def put(path: str, json=None):
    return _handle(requests.put(f"{API_BASE}{path}", json=json or {}, timeout=120))
