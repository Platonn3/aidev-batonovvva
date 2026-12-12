"""Render validation errors even when an unknown input key is not UTF-8 text."""

import json

from fastapi.responses import JSONResponse


class ErrorJSONResponse(JSONResponse):
    def render(self, content) -> bytes:
        # JSON escapes preserve the reported field while keeping the wire valid UTF-8.
        return json.dumps(
            content, ensure_ascii=True, allow_nan=False, separators=(",", ":")
        ).encode("ascii")
