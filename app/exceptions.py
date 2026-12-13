from functools import wraps

from fastapi.responses import JSONResponse


def swallow(fn):
    @wraps(fn)
    def inner(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ValueError as error:
            return JSONResponse(status_code=400, content={"detail": f"invalid {error}"})
        except (KeyError, IndexError):
            # Subclasses of LookupError that mean a bug, not a missing group.
            raise
        except LookupError:
            return JSONResponse(status_code=404, content={"detail": "not found"})

    return inner
