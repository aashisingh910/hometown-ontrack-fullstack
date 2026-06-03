from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

# FastAPI exception handlers bypass CORSMiddleware — the middleware only wraps
# successful responses. Any JSONResponse returned here never passes through
# CORSMiddleware, so the browser sees no Access-Control-Allow-Origin header
# and reports a CORS error even though the real problem is a 4xx/5xx.
# Fix: inject CORS headers manually into every exception response.
def _cors_headers(request: Request) -> dict[str, str]:
    origin = request.headers.get("origin", "*")
    return {
        "Access-Control-Allow-Origin": origin,
        "Access-Control-Allow-Credentials": "true",
        "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS",
        "Access-Control-Allow-Headers": "Authorization, Content-Type, Accept",
        "Vary": "Origin",
    }


class AppException(HTTPException):
    def __init__(self, status_code: int, message: str, errors: list | None = None):
        super().__init__(status_code=status_code, detail=message)
        self.message = message
        self.errors = errors or []


class NotFoundException(AppException):
    def __init__(self, resource: str = "Resource"):
        super().__init__(404, f"{resource} not found")


class UnauthorizedException(AppException):
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(401, message)


class ForbiddenException(AppException):
    def __init__(self, message: str = "Forbidden"):
        super().__init__(403, message)


class BadRequestException(AppException):
    def __init__(self, message: str, errors: list | None = None):
        super().__init__(400, message, errors)


class ConflictException(AppException):
    def __init__(self, message: str):
        super().__init__(409, message)


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        headers=_cors_headers(request),
        content={
            "success": False,
            "message": exc.message,
            "data": None,
            "errors": exc.errors,
        },
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    import traceback, os
    tb = traceback.format_exc()
    # In development expose the real error; in production hide it.
    dev = os.getenv("ENVIRONMENT", "development").lower() in ("development", "dev", "local")
    message = f"{type(exc).__name__}: {exc}" if dev else "Internal server error"
    if dev:
        print(f"[500] {request.method} {request.url}\n{tb}")
    return JSONResponse(
        status_code=500,
        headers=_cors_headers(request),
        content={
            "success": False,
            "message": message,
            "data": None,
            "errors": [tb] if dev else [],
        },
    )
