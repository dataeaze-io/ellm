import functools
import logging
import time
from typing import Callable, Any
from src.backend.utils.timer import Timer
from rich.logging import RichHandler
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger as data_pipeline_logger


# logging.basicConfig(level=logging.INFO,                   
#                     format='%(asctime)s - %(name)s - %(levelname)s: %(message)s')

FORMAT = "%(message)s"
logging.basicConfig(
    level=logging.INFO,
    format=FORMAT,
    datefmt="[%X]",
    handlers=[RichHandler()]
)  
logger = logging.getLogger("rich")

def trace_datapipeline(phase: str = "data_scrapping") -> Callable:
    """
    Decorator factory to trace the execution time of a function using Timer class and catch exception.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            tmr = Timer(func.__name__, verbose=False)
            tmr.start()

            # Attempt to get class name from the first arg (typically 'self')
            class_name = args[0].__class__.__name__ if args and hasattr(args[0], '__class__') else "Global"

            data_pipeline_logger.bind(phase=phase).info(
                f"Starting execution of {class_name}.{func.__name__}"
            )
            try:
                return func(*args, **kwargs)
            except Exception as e:
                data_pipeline_logger.bind(phase=phase).error(
                    f"Error in {class_name}.{func.__name__}: {e}"
                )
                raise
            finally:
                elapsed_time = tmr.stop()
                data_pipeline_logger.bind(phase=phase).info(
                    f"Finished executing {class_name}.{func.__name__}"
                )
                data_pipeline_logger.bind(phase=phase).info(
                    f"Execution time: {elapsed_time:.4f} seconds for {class_name}.{func.__name__}"
                )

        return wrapper
    return decorator


def trace(func: Callable) -> Callable:
    """
    Decorator to trace the execution time of a function using Timer class and catch exception.

    Args:
        func (Callable): The function to be traced.

    Returns:
        Callable: The wrapped function with tracing functionality.
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        """
        Wrapper function to measure execution time and handle exceptions.

        Args:
            *args: Positional arguments for the wrapped function.
            **kwargs: Keyword arguments for the wrapped function.

        Returns:
            Any: The result of the wrapped function.
        """
  
        tmr = Timer(func.__name__, verbose=False)
        tmr.start()
        logging.info(f"Starting execution of {func.__name__}")
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logging.error(f"Error in {func.__name__}: {e}")
            raise
        finally:
            elapsed_time = tmr.stop()
            logging.info(f"Finished executing {func.__name__}")
            logging.info(f"Execution time: {elapsed_time:.4f} seconds")
        
    return wrapper

# Example usage
@trace
def example_function(x: int, y: int) -> int:
    """
    Example function to demonstrate the use of the trace decorator.

    Args:
        x (int): First integer.
        y (int): Second integer.

    Returns:
        int: The sum of x and y.
    """
    time.sleep(1)
    return x + y

@trace
def example_with_error(x: int, y: int) -> int:
    """
    Example function to demonstrate the use of the trace decorator with an error.

    Args:
        x (int): First integer.
        y (int): Second integer.

    Returns:
        int: The sum of x and y.
    """
    time.sleep(1)
    return x / 0
    # This will raise a ZeroDivisionError

if __name__ == "__main__":
    result = example_function(5, 10)
    print(f"Result: {result}")

    result_with_error = example_with_error(5, 0)
    print(f"Result with error: {result_with_error}")