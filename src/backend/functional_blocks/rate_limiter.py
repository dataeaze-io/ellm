import time
import ray


@ray.remote
class RateLimiter:
    def __init__(self, rpm):
        self.rpm = rpm
        self.tokens = rpm
        self.last_refill = time.time()

    def acquire(self):
        now = time.time()
        elapsed = now - self.last_refill
        # Refill tokens every minute
        if elapsed >= 60:
            self.tokens = self.rpm
            self.last_refill = now
        while self.tokens <= 0:
            time.sleep(0.1)
            now = time.time()
            elapsed = now - self.last_refill
            if elapsed >= 60:
                self.tokens = self.rpm
                self.last_refill = now
        self.tokens -= 1
        return True
    
    def get_status(self):
        now = time.time()
        elapsed = now - self.last_refill
        return {
            "rpm_limit": self.rpm,
            "tokens_remaining": self.tokens,
            "seconds_since_last_refill": round(elapsed, 2),
            "will_refill_in": max(0, round(60 - elapsed, 2)),
        }

class RayRateLimiterWrapper:
    def __init__(self, ray_actor):
        self.ray_actor = ray_actor

    def acquire(self):
        # Always blocking in this context
        return ray.get(self.ray_actor.acquire.remote())

    def get_status(self):
        return ray.get(self.ray_actor.get_status.remote())