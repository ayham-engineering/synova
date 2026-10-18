"""The retired Engine 1 mounted the way the shell used to mount it.

The shell no longer serves the retired engine, so its tests need a stand-in:
a bare application that mounts it at /engine1 and serves the shared static
files at /static, which is all the shell did for it. The retired pages then
render exactly as they did inside the shell (same mount path, same
navigation), so the reference images taken inside the real shell remain a
valid check that nothing about the retired page changed when it moved.

This is test scaffolding only. Nothing in the product imports it.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from legacy.engine1.app import app as legacy_engine1_app

REPO_ROOT = Path(__file__).resolve().parents[2]


def legacy_engine1_mounted_like_the_shell() -> FastAPI:
    wrapper = FastAPI()
    wrapper.mount("/static", StaticFiles(directory=str(REPO_ROOT / "shell" / "static")), name="static")
    wrapper.mount("/engine1", legacy_engine1_app)
    return wrapper
