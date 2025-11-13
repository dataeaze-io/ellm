"""
Adaptive Garbage Collection Module for ELLM Data Pipeline

This module provides adaptive garbage collection capabilities that automatically
adjust Python's GC thresholds based on memory usage and GC overhead.

"""

import gc
import time
import threading
from collections import deque
import math
from typing import Tuple, Dict, Any, Optional
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

__version__ = "1.0.0"
__all__ = ['AdaptiveGC', 'get_rss_bytes', 'GCTimer', 'format_gc_stats']

logger =  logger.bind(phase="application")

# ============================================================================
# Memory Measurement
# ============================================================================

def get_rss_bytes() -> int:
    """
    Get current process Resident Set Size (RSS) in bytes.
    
    Tries psutil first, then falls back to resource module (Unix).
    Returns 0 if unable to determine memory usage.
    
    Returns:
        int: Current RSS in bytes, or 0 if unavailable
    """
    try:
        import psutil
        return psutil.Process().memory_info().rss
    except Exception:
        # Unix fallback via resource module
        try:
            import resource
            pages = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            # ru_maxrss unit differs by platform
            # On Linux it's KB, on macOS it's bytes
            if pages < 1 << 20:  # likely KB
                return int(pages * 1024)
            return int(pages)
        except Exception:
            return 0


# ============================================================================
# GC Time Tracking
# ============================================================================

class GCTimer:
    """
    Tracks time spent in garbage collection using gc.callbacks.
    
    Maintains a sliding window of GC events and calculates the fraction
    of wall-clock time spent in garbage collection.
    """
    
    def __init__(self, window_seconds: int = 60):
        """
        Initialize GC timer.
        
        Args:
            window_seconds: Size of sliding window for GC time calculation
        """
        self.window_seconds = window_seconds
        self._events = deque()  # (t_end, duration)
        self._t0_collect: Optional[float] = None
        self._lock = threading.Lock()

    def _cb(self, phase: str, info: Dict[str, Any]) -> None:
        """
        Callback function for gc.callbacks.
        
        Args:
            phase: GC phase ("start" or "stop")
            info: Additional GC information from CPython
        """
        if phase == "start":
            self._t0_collect = time.perf_counter()
        elif phase == "stop" and self._t0_collect is not None:
            dur = time.perf_counter() - self._t0_collect
            with self._lock:
                now = time.perf_counter()
                self._events.append((now, dur))
                self._trim(now)
            self._t0_collect = None

    def attach(self) -> None:
        """Attach timer to gc.callbacks to begin tracking."""
        gc.callbacks.append(self._cb)

    def detach(self) -> None:
        """Detach timer from gc.callbacks to stop tracking."""
        try:
            gc.callbacks.remove(self._cb)
        except ValueError:
            pass

    def _trim(self, now: float) -> None:
        """
        Remove events outside the sliding window.
        
        Args:
            now: Current time in seconds (perf_counter)
        """
        cutoff = now - self.window_seconds
        while self._events and self._events[0][0] < cutoff:
            self._events.popleft()

    def gc_time_ratio(self) -> float:
        """
        Calculate fraction of window time spent in GC.
        
        Returns:
            float: Ratio between 0.0 and 1.0 representing GC time percentage
        """
        with self._lock:
            now = time.perf_counter()
            self._trim(now)
            total_gc = sum(d for _, d in self._events)
        return min(1.0, total_gc / max(1e-6, self.window_seconds))
    
    def get_event_count(self) -> int:
        """
        Get number of GC events in current window.
        
        Returns:
            int: Number of GC collections in the window
        """
        with self._lock:
            now = time.perf_counter()
            self._trim(now)
            return len(self._events)


# ============================================================================
# Adaptive GC Controller
# ============================================================================

class AdaptiveGC:
    """
    Adaptive garbage collection controller for data pipeline workloads.
    
    Dynamically adjusts Python's GC thresholds based on:
      - Memory pressure: When RSS exceeds target, lowers thresholds (more frequent GC)
      - Time pressure: When GC% exceeds budget, raises thresholds (less frequent GC)
    
    The controller runs in a background thread and periodically adjusts thresholds
    to balance memory usage and GC overhead.
    
    Example:
        >>> controller = AdaptiveGC(target_rss_mb=2048, time_budget_pct=4.0)
        >>> controller.start()
        >>> # ... run workload ...
        >>> stats = controller.get_stats()
        >>> controller.stop()
    """
    
    def __init__(
        self,
        target_rss_mb: int,
        time_budget_pct: float,
        check_interval_s: float = 5.0,
        window_seconds: int = 120,
        min_threshold: Tuple[int, int, int] = (200, 10, 10),
        max_threshold: Tuple[int, int, int] = (100_000, 1_000, 1_000),
        change_cap_pct: float = 25.0,
        k_mem: float = 1.0,
        k_time: float = 0.8,
        smoothing: float = 0.5,
    ):
        """
        Initialize adaptive GC controller.
        
        Args:
            target_rss_mb: Target RSS memory in megabytes
            time_budget_pct: Target GC time as percentage of wall-clock time
            check_interval_s: How often to check and adjust thresholds (seconds)
            window_seconds: Sliding window size for GC time calculations
            min_threshold: Minimum GC thresholds (gen0, gen1, gen2)
            max_threshold: Maximum GC thresholds (gen0, gen1, gen2)
            change_cap_pct: Maximum percentage change per adjustment step
            k_mem: Memory pressure coefficient
            k_time: Time pressure coefficient
            smoothing: EMA smoothing factor (0-1)
        """
        self.target_rss = target_rss_mb * (1 << 20)
        self.time_budget = time_budget_pct / 100.0
        self.check_interval_s = check_interval_s
        self.window_seconds = window_seconds
        self.min_threshold = min_threshold
        self.max_threshold = max_threshold
        self.k_mem = k_mem
        self.k_time = k_time
        self.smoothing = smoothing
        self.change_cap_pct = change_cap_pct
        
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._timer = GCTimer(window_seconds=window_seconds)
        self._ema_scale = 1.0
        self._base = gc.get_threshold()
        self._adjustment_count = 0

    def start(self, daemon: bool = True) -> None:
        """
        Start the adaptive GC controller in a background thread.
        
        Args:
            daemon: Whether the controller thread should be a daemon thread
        """
        logger.info(
            "Starting AdaptiveGC: target_rss=%d MB, time_budget=%.2f%%, "
            "check_interval=%.1fs, base_thresholds=%s",
            self.target_rss >> 20, 
            self.time_budget * 100,
            self.check_interval_s,
            self._base
        )
        self._timer.attach()
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, 
            daemon=daemon, 
            name="AdaptiveGC-ELLM"
        )
        self._thread.start()

    def stop(self, timeout: float = 2.0) -> None:
        """
        Stop the adaptive GC controller.
        
        Args:
            timeout: Maximum time to wait for thread to stop (seconds)
        """
        logger.info("Stopping AdaptiveGC controller...")
        self._stop.set()
        self._timer.detach()
        if self._thread:
            self._thread.join(timeout=timeout)
            if self._thread.is_alive():
                logger.warning("AdaptiveGC thread did not stop within timeout")
        logger.info("AdaptiveGC stopped. Total adjustments: %d", self._adjustment_count)

    def _run(self) -> None:
        """Main loop for the controller thread."""
        while not self._stop.is_set():
            # time.sleep(self.check_interval_s)
            time.sleep(self.check_interval_s)
            
            if not self._stop.is_set():
                self._adjust_once()

    def _adjust_once(self) -> None:
        """
        Perform one adjustment cycle.
        
        Measures current memory and GC time, calculates pressure factors,
        and adjusts GC thresholds accordingly.
        """
        rss = get_rss_bytes()
        if rss <= 0:
            return  # memory unknown; skip this cycle

        # Calculate memory pressure (>0 means over budget)
        mem_over = max(0.0, (rss / max(1.0, self.target_rss)) - 1.0)
        
        # Calculate time pressure (>0 means over budget)
        time_ratio = self._timer.gc_time_ratio()
        time_over = max(0.0, (time_ratio / max(1e-6, self.time_budget)) - 1.0)

        # Translate pressures into opposing scale factors
        up = 1.0 + self.k_time * time_over
        down = 1.0 + self.k_mem * mem_over
        raw_scale = up / down

        # Smooth to avoid jitter
        self._ema_scale = (self.smoothing * raw_scale + 
                          (1 - self.smoothing) * self._ema_scale)

        # Cap the change per step to avoid oscillation
        cap = 1.0 + (self.change_cap_pct / 100.0)
        step_scale = max(1.0 / cap, min(cap, self._ema_scale))

        # Calculate new thresholds
        current = gc.get_threshold()
        proposed = tuple(
            int(max(self.min_threshold[i],
                    min(self.max_threshold[i], 
                        max(1, math.floor(current[i] * step_scale)))))
            for i in range(3)
        )

        # Only apply when it actually changes something
        if proposed != current:
            gc.set_threshold(*proposed)
            self._adjustment_count += 1
            
            logger.info(
                "AdaptiveGC adjustment #%d: rss=%0.1f MB (target=%d MB), "
                "GC%%=%0.2f (budget=%0.2f%%) scale=%.3f thresholds %s → %s",
                self._adjustment_count,
                rss / (1 << 20), 
                self.target_rss >> 20,
                time_ratio * 100,
                self.time_budget * 100,
                step_scale,
                current,
                proposed
            )

        # Force collection if gen0 counter exceeded threshold
        counts = gc.get_count()
        th = gc.get_threshold()
        logger.info("GC counts:",counts," thresholds:",th)
        # if any(counts[i] >= th[i] for i in range(len(counts))):
        t0 = time.perf_counter()
        n = gc.collect()
        dt = time.perf_counter() - t0
        logger.info("GC collect result: n=%d  dt=%.6f", n, dt)

        logger.error(
            "AdaptiveGC: forced gc.collect(); collected=%d objects in %.3fs",
            n, dt
        )

    def get_stats(self) -> Dict[str, Any]:
        """
        Get current GC statistics and controller state.
        
        Returns:
            dict: Statistics including RSS, GC time, thresholds, etc.
        """
        rss = get_rss_bytes()
        time_ratio = self._timer.gc_time_ratio()
        
        return {
            "rss_mb": rss / (1 << 20),
            "target_rss_mb": self.target_rss >> 20,
            "gc_time_pct": time_ratio * 100,
            "time_budget_pct": self.time_budget * 100,
            "current_thresholds": gc.get_threshold(),
            "current_counts": gc.get_count(),
            "adjustment_count": self._adjustment_count,
            "gc_event_count": self._timer.get_event_count(),
            "is_running": self._thread.is_alive() if self._thread else False,
        }
    
    def reset_stats(self) -> None:
        """Reset adjustment counter."""
        self._adjustment_count = 0
        logger.info("AdaptiveGC statistics reset")

    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()
        return False


# ============================================================================
# Utility Functions
# ============================================================================

def format_gc_stats(stats: Dict[str, Any]) -> str:
    """
    Format GC statistics for human-readable display.
    
    Args:
        stats: Statistics dictionary from AdaptiveGC.get_stats()
    
    Returns:
        str: Formatted statistics string
    """
    return (
        f"RSS: {stats['rss_mb']:.1f}/{stats['target_rss_mb']} MB | "
        f"GC: {stats['gc_time_pct']:.2f}/{stats['time_budget_pct']:.2f}% | "
        f"Thresholds: {stats['current_thresholds']} | "
        f"Adjustments: {stats['adjustment_count']}"
    )


def get_gc_info() -> Dict[str, Any]:
    """
    Get current garbage collection information.
    
    Returns:
        dict: Current GC state including thresholds, counts, and stats
    """
    return {
        "thresholds": gc.get_threshold(),
        "counts": gc.get_count(),
        "stats": gc.get_stats(),
        "is_enabled": gc.isenabled(),
        "callbacks": len(gc.callbacks),
    }