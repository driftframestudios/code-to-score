"""Keep loop ownership at the boundary between scripts and async callers."""

import asyncio
from collections.abc import Callable, Coroutine
from typing import Any


def run_sync[T, **P](
    operation: Callable[P, Coroutine[Any, Any, T]], *args: P.args, **kwargs: P.kwargs
) -> T:
    """Check for an active loop before creating a coroutine that needs an owner."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        pass
    else:
        raise RuntimeError(f"An event loop is active. Use await {operation.__name__}(...).")
    return asyncio.run(operation(*args, **kwargs))
