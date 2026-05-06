from fastapi import Request, status
from fastapi.responses import JSONResponse

class NyaayaException(Exception):
    def __init__(self, message: str, code: str = "INTERNAL_ERROR", status_code: int = 500, detail: dict = None):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.detail = detail or {}

async def nyaaya_exception_handler(request: Request, exc: NyaayaException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": exc.code,
                "message": exc.message,
                "detail": exc.detail
            }
        }
    )
