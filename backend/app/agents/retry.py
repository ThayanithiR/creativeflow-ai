
import asyncio


async def execute_with_retry(
    tool,
    description: str,
    context: dict,
    max_attempts: int = 3,
    base_delay: float = 1,
    timeout: float = 10
):

    last_error = None

    for attempt in range(1, max_attempts + 1):

        try:

            # Run synchronous tools without blocking the event loop
            result = await asyncio.wait_for(
                asyncio.to_thread(
                    tool,
                    description,
                    context
                ),
                timeout=timeout
            )

            if result.get("status") != "completed":
                raise RuntimeError("Tool returned unsuccessful status")

            result["attempts"] = attempt

            return result

        except Exception as error:

            last_error = error

            if attempt == max_attempts:
                break

            delay = base_delay * (2 ** (attempt - 1))

            await asyncio.sleep(delay)

    raise RuntimeError(
        f"Tool failed after {max_attempts} attempts: {last_error}"
    )
