from __future__ import annotations


def success_response(data, message: str = "success", code: int = 200) -> dict:
    return {"code": code, "message": message, "data": data}
