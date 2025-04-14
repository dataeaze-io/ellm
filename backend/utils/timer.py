import time

class Timer:
    """
    A simple Timer class for measuring execution time.

    This class can be used as a context manager or by calling start() and stop() explicitly.
    
    Example usage as a context manager:
        from utils.timer import Timer
        
        with Timer("Task A"):
            # your code here
            perform_task_a()

    Example usage with explicit calls:
        from utils.timer import Timer
        
        t = Timer("Task B")
        t.start()
        perform_task_b()
        elapsed = t.stop()  # elapsed time in seconds
        print(f"Task B took {elapsed:.4f} seconds")
    """
    
    def __init__(self, name: str = None, verbose: bool = True):
        """
        Initialize the Timer.

        Args:
            name (str, optional): A name for the timer (useful in logs). Defaults to None.
            verbose (bool, optional): If True, prints the elapsed time when stopping the timer. Defaults to True.
        """
        self.name = name
        self.verbose = verbose
        self._start_time = None
        self._end_time = None
        self.elapsed_time = None

    def start(self):
        """Starts the timer."""
        self._start_time = time.perf_counter()
        return self

    def stop(self):
        """
        Stops the timer, calculates the elapsed time, and prints it if verbose is True.

        Returns:
            float: The elapsed time in seconds.
        """
        self._end_time = time.perf_counter()
        self.elapsed_time = self._end_time - self._start_time
        if self.verbose:
            if self.name:
                print(f"[{self.name}] Elapsed time: {self.elapsed_time:.4f} seconds")
            else:
                print(f"Elapsed time: {self.elapsed_time:.4f} seconds")
        return self.elapsed_time

    def reset(self):
        """Resets the timer's internal state."""
        self._start_time = None
        self._end_time = None
        self.elapsed_time = None

    def __enter__(self):
        """Enters the runtime context and starts the timer."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        """Exits the runtime context and stops the timer."""
        self.stop()
