"""In-memory upload-id store bridging the two-step upload flow.

No disk persistence: Engine 2's input stage is a single-user local tool
(docs/specs/spec-input-stage.md).
"""

from typing import Any
from uuid import uuid4


class UploadStore:
    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    def put(self, payload: Any) -> str:
        # Deliberately untyped: this ticket proves the store bridges a
        # two-step flow. What a real upload leaves pending (a sample list,
        # a contrast list) is defined by the parsing tickets that follow.
        upload_id = uuid4().hex
        self._data[upload_id] = payload
        return upload_id

    def get(self, upload_id: str) -> Any | None:
        return self._data.get(upload_id)
