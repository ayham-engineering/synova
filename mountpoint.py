"""Where an app is mounted, known per request.

Each app (Engine 1, Engine 2, Strain comparison) can run on its own or be
mounted by the shell at a path such as /engine2. Its pages need to know
which: links into the app must carry the mount path, and the navigation to
the other apps exists only when the shell is in front. The mount path comes
from the ASGI scope's `root_path`, which Starlette sets for a mounted app
and leaves empty for a standalone one, so no state is shared between the two
ways of running (a test can run both in one process).

This module imports nothing from any app or from the shell, so ADR-0005 holds.
"""

from __future__ import annotations

from contextvars import ContextVar
from typing import Any

from starlette.types import ASGIApp, Receive, Scope, Send

_mount: ContextVar[str] = ContextVar("mount", default="")


class MountMiddleware:
    """Records the request's mount path for the templates rendered under it."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket"):
            _mount.set(scope.get("root_path", "").rstrip("/"))
        await self.app(scope, receive, send)


def mount() -> str:
    """The path this app is mounted at, "" when it runs on its own."""
    return _mount.get()


def in_shell() -> bool:
    return bool(_mount.get())


def install(app: Any, templates: Any) -> None:
    """Make `mount()` and `in_shell()` available to an app's templates."""
    app.add_middleware(MountMiddleware)
    templates.env.globals.update(mount=mount, in_shell=in_shell)
