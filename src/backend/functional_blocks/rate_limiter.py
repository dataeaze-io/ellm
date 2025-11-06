import time
import threading
from collections import deque
import ray


class LocalRateLimiter:
    """
    Memory-optimized local rate limiter that doesn't require Ray actors.
    Uses token bucket algorithm with efficient state management.
    """
    def __init__(self, rpm: int):
        """
        Initialize rate limiter with requests per minute.

        Args:
            rpm: Requests per minute limit
        """
        self.rpm = rpm
        self.tokens = rpm
        self.last_refill = time.time()
        self.lock = threading.Lock()
        # Track request timestamps for more accurate rate limiting
        self.request_times = deque(maxlen=rpm)

    def acquire(self, blocking: bool = True, timeout: float = None) -> bool:
        """
        Acquire a token to make a request.

        Args:
            blocking: If True, wait for token availability
            timeout: Maximum time to wait in seconds (only used if blocking=True)

        Returns:
            True if token acquired, False otherwise
        """
        start_time = time.time()

        while True:
            with self.lock:
                now = time.time()

                # Refill tokens based on elapsed time
                elapsed = now - self.last_refill
                if elapsed >= 60:
                    self.tokens = self.rpm
                    self.last_refill = now
                    self.request_times.clear()

                # Check if we have tokens available
                if self.tokens > 0:
                    self.tokens -= 1
                    self.request_times.append(now)
                    return True

                # If non-blocking, return immediately
                if not blocking:
                    return False

                # Check timeout
                if timeout is not None and (time.time() - start_time) >= timeout:
                    return False

            # Sleep briefly before retrying (more efficient than busy-wait)
            time.sleep(0.01)  # 10ms sleep instead of 100ms

    def get_status(self) -> dict:
        """Get current rate limiter status."""
        with self.lock:
            now = time.time()
            elapsed = now - self.last_refill

            return {
                "rpm_limit": self.rpm,
                "tokens_remaining": self.tokens,
                "seconds_since_last_refill": round(elapsed, 2),
                "will_refill_in": max(0, round(60 - elapsed, 2)),
                "requests_in_last_minute": len(self.request_times)
            }

    def reset(self):
        """Reset the rate limiter to initial state."""
        with self.lock:
            self.tokens = self.rpm
            self.last_refill = time.time()
            self.request_times.clear()


@ray.remote
class RateLimiter:
    """
    Optimized Ray actor for rate limiting when distributed rate limiting is needed.
    Uses more efficient algorithms than the original implementation.
    """
    def __init__(self, rpm: int):
        self.rpm = rpm
        self.tokens = rpm
        self.last_refill = time.time()
        # Use sliding window for better accuracy
        self.request_times = deque(maxlen=rpm)

    def acquire(self) -> dict:
        """
        Non-blocking acquire that returns status immediately.
        Let the caller handle retries to avoid blocking the actor.

        Returns:
            dict with 'granted' (bool) and 'wait_time' (float in seconds)
        """
        now = time.time()

        # Refill tokens if a minute has passed
        elapsed = now - self.last_refill
        if elapsed >= 60:
            self.tokens = self.rpm
            self.last_refill = now
            self.request_times.clear()

        if self.tokens > 0:
            self.tokens -= 1
            self.request_times.append(now)
            return {"granted": True, "wait_time": 0}
        else:
            # Calculate how long until next token is available
            wait_time = max(0, 60 - elapsed)
            return {"granted": False, "wait_time": wait_time}

    def get_status(self) -> dict:
        now = time.time()
        elapsed = now - self.last_refill

        return {
            "rpm_limit": self.rpm,
            "tokens_remaining": self.tokens,
            "seconds_since_last_refill": round(elapsed, 2),
            "will_refill_in": max(0, round(60 - elapsed, 2)),
            "requests_in_last_minute": len(self.request_times)
        }


class RayRateLimiterWrapper:
    """
    Wrapper for Ray-based rate limiter with client-side retry logic.
    This reduces the load on the Ray actor and makes it more memory efficient.
    """
    def __init__(self, ray_actor):
        self.ray_actor = ray_actor

    def acquire(self, max_retries: int = 60, retry_delay: float = 1.0) -> bool:
        """
        Acquire with client-side retry logic.

        Args:
            max_retries: Maximum number of retry attempts
            retry_delay: Base delay between retries in seconds

        Returns:
            True if acquired, False if max retries exceeded
        """
        for attempt in range(max_retries):
            result = ray.get(self.ray_actor.acquire.remote())

            if result["granted"]:
                return True

            # Use adaptive sleep based on wait_time from actor
            sleep_time = min(result["wait_time"], retry_delay)
            if sleep_time > 0:
                time.sleep(sleep_time)
            else:
                time.sleep(0.1)  # Small delay if wait_time is 0

        return False

    def get_status(self) -> dict:
        return ray.get(self.ray_actor.get_status.remote())


class RateLimiterFactory:
    """
    Factory to create the appropriate rate limiter based on configuration.
    Use LocalRateLimiter for single-process applications to save memory.
    """
    @staticmethod
    def create_rate_limiter(rpm: int, use_ray: bool = False):
        """
        Create a rate limiter instance.

        Args:
            rpm: Requests per minute limit
            use_ray: If True, use Ray-based distributed rate limiter
                    If False, use local thread-safe rate limiter (more memory efficient)

        Returns:
            Rate limiter instance with acquire() and get_status() methods
        """
        if use_ray:
            actor = RateLimiter.remote(rpm)
            return RayRateLimiterWrapper(actor)
        else:
            return LocalRateLimiter(rpm)


