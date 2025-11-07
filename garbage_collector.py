import gc
import threading
from collections import deque
import math
import time
import logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

def _rss_bytes():
    """Get current process RSS in bytes."""
    try:
        import psutil
        return psutil.Process().memory_info().rss
    except Exception:
        try:
            import resource, os
            pages = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            if pages < 1 << 20:  # likely KB
                return int(pages * 1024)
            return int(pages)
        except Exception:
            return 0

class GCTimer:
    """Tracks time spent in GC using gc.callbacks."""
    def __init__(self, window_seconds=60):
        self.window_seconds = window_seconds
        self._events = deque()  # (t_end, duration)
        self._t0_collect = None
        self._lock = threading.Lock()

    def _cb(self, phase, info):
        if phase == "start":
            self._t0_collect = time.perf_counter()
        elif phase == "stop" and self._t0_collect is not None:
            dur = time.perf_counter() - self._t0_collect
            with self._lock:
                now = time.perf_counter()
                self._events.append((now, dur))
                self._trim(now)
            self._t0_collect = None

    def attach(self):
        gc.callbacks.append(self._cb)

    def detach(self):
        try:
            gc.callbacks.remove(self._cb)
        except ValueError:
            pass

    def _trim(self, now):
        cutoff = now - self.window_seconds
        while self._events and self._events[0][0] < cutoff:
            self._events.popleft()

    def gc_time_ratio(self):
        """Return fraction of window time spent in GC (0..1)."""
        with self._lock:
            now = time.perf_counter()
            self._trim(now)
            total_gc = sum(d for _, d in self._events)
        return min(1.0, total_gc / max(1e-6, self.window_seconds))

class AdaptiveGC:
    """Adaptive GC controller for data pipeline workloads."""
    def __init__(
        self,
        target_rss_mb: int,
        time_budget_pct: float,
        check_interval_s: float = 2.0,
        window_seconds: int = 60,
        min_threshold=(100, 10, 10),
        max_threshold=(200000, 1000, 1000),
        change_cap_pct=20.0,
        k_mem=0.8,
        k_time=0.8,
        smoothing=0.5,
    ):
        self.target_rss = target_rss_mb * (1 << 20)
        self.time_budget = time_budget_pct / 100.0
        self.check_interval_s = check_interval_s
        self.min_threshold = min_threshold
        self.max_threshold = max_threshold
        self.k_mem = k_mem
        self.k_time = k_time
        self.smoothing = smoothing
        self.change_cap_pct = change_cap_pct
        self._stop = threading.Event()
        self._thread = None
        self._timer = GCTimer(window_seconds=window_seconds)
        self._ema_scale = 1.0
        self._base = gc.get_threshold()

    def start(self, daemon=True):
        log.info(
            "Starting AdaptiveGC: target_rss=%d MB, time_budget=%.2f%%, base=%s",
            self.target_rss >> 20, self.time_budget * 100, self._base
        )
        self._timer.attach()
        self._thread = threading.Thread(target=self._run, daemon=daemon)
        self._thread.start()

    def stop(self):
        log.info("Stopping AdaptiveGC controller...")
        self._stop.set()
        self._timer.detach()
        if self._thread:
            self._thread.join(timeout=2)
        log.info("AdaptiveGC stopped.")

    def _run(self):
        while not self._stop.is_set():
            time.sleep(self.check_interval_s)
            self._adjust_once()

    def _adjust_once(self):
        rss = _rss_bytes()
        if rss <= 0:
            return

        mem_over = max(0.0, (rss / max(1.0, self.target_rss)) - 1.0)
        time_ratio = self._timer.gc_time_ratio()
        time_over = max(0.0, (time_ratio / max(1e-6, self.time_budget)) - 1.0)

        up = 1.0 + self.k_time * time_over
        down = 1.0 + self.k_mem * mem_over
        raw_scale = up / down

        self._ema_scale = self.smoothing * raw_scale + (1 - self.smoothing) * self._ema_scale

        cap = 1.0 + (self.change_cap_pct / 100.0)
        step_scale = max(1.0 / cap, min(cap, self._ema_scale))

        current = gc.get_threshold()
        proposed = tuple(
            int(max(self.min_threshold[i],
                    min(self.max_threshold[i], max(1, math.floor(current[i] * step_scale)))))
            for i in range(3)
        )

        if proposed != current:
            gc.set_threshold(*proposed)
            log.info(
                "AdaptiveGC: rss=%0.1f MB (target=%d MB), GC%%=%0.2f%% (budget=%0.2f%%) "
                "scale=%.3f thresholds %s → %s",
                rss / (1 << 20), self.target_rss >> 20, time_ratio * 100, self.time_budget * 100,
                step_scale, current, proposed
            )

        counts = gc.get_count()
        th = gc.get_threshold()
        if any(counts[i] >= th[i] for i in (0, 1, 2)):
            t0 = time.perf_counter()
            n = gc.collect()
            dt = time.perf_counter() - t0
            log.debug("AdaptiveGC: forced gc.collect(); collected=%d in %.3fs", n, dt)

    def get_stats(self):
        """Return current GC statistics for monitoring."""
        rss = _rss_bytes()
        time_ratio = self._timer.gc_time_ratio()
        return {
            "rss_mb": rss / (1 << 20),
            "target_rss_mb": self.target_rss >> 20,
            "gc_time_pct": time_ratio * 100,
            "time_budget_pct": self.time_budget * 100,
            "current_thresholds": gc.get_threshold(),
            "current_counts": gc.get_count(),
        }