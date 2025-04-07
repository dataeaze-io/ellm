import time

class LocalTimer:
    def __init__(self):
        self.start_time = None
        self.elapsed_time = 0

    def __enter__(self):
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, type, value, traceback):
        if traceback is None:
            end_time = time.perf_counter()
            self.elapsed_time = end_time - self.start_time
        self.reset()

    def avg_elapsed_ms(self):
        return self.elapsed_time

    def reset(self):
        self.start_time = None