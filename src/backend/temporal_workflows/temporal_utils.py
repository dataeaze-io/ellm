# temporal_utils.py

import asyncio
import concurrent.futures
from typing import Any, Union
from temporalio.client import Client
import threading
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

class TemporalUtils:
    """Utility class for interacting with Temporal workflows.
    
    This class provides methods for querying and signaling workflows
    in a non-blocking way, managing threads efficiently with a thread pool.
    """
    
    _instance = None
    _lock = threading.Lock()  
    
    def __new__(cls, *args, **kwargs):
        """Implement thread-safe singleton pattern for the utility class."""
        if cls._instance is None:
            with cls._lock:  
                if cls._instance is None:
                    cls._instance = super(TemporalUtils, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self, temporal_host: str = "localhost:7233", namespace: str = "default", max_workers: int = 10):
        """Initialize the Temporal utilities.
        
        Args:
            temporal_host: Host address for Temporal server
            namespace: Temporal namespace
            max_workers: Maximum number of worker threads in the pool
        """
        # Only initialize once (singleton pattern)
        if self._initialized:
            return
            
        self._temporal_host = temporal_host
        self._namespace = namespace
        self._thread_pool = concurrent.futures.ThreadPoolExecutor(max_workers=max_workers)
        self._client = None
        self._initialized = True
    
    def query_workflow(self, workflow_id: Union[str, list, tuple], query_name: str, 
                      timeout: int = 5, *args) -> Any:
        """Query a workflow in a non-blocking way.
        
        Args:
            workflow_id: The ID of the workflow (string or first item of list/tuple)
            query_name: Name of the query method in the workflow
            timeout: Timeout in seconds for the query
            *args: Additional arguments to pass to the query
            
        Returns:
            Any: The query result or None if an error occurred
        """
        try:
            # Handle case where workflow_id is a list or tuple
            if isinstance(workflow_id, (list, tuple)) and len(workflow_id) > 0:
                workflow_id = str(workflow_id[0])
            else:
                workflow_id = str(workflow_id)
                
            # Submit the task to the thread pool
            future = self._thread_pool.submit(
                self._run_async_query, 
                workflow_id, 
                query_name, 
                *args
            )
            
            # Wait for the result with a timeout
            return future.result(timeout=timeout)
        except concurrent.futures.TimeoutError:
            logger.bind(phase="saas_webhook_server").error(f"Timeout querying workflow {workflow_id}", flush=True)
            return None
        except Exception as e:
            logger.bind(phase="saas_webhook_server").error(f"Error querying workflow: {str(e)}", flush=True)
            return None
    
    def signal_workflow(self, workflow_id: Union[str, list, tuple], signal_name: str, *args) -> bool:
        """Signal a workflow in a non-blocking way.
        
        Args:
            workflow_id: The ID of the workflow (string or first item of list/tuple)
            signal_name: Name of the signal method in the workflow
            *args: Additional arguments to pass to the signal
            
        Returns:
            bool: True if the signal was submitted to the thread pool successfully
        """
        try:
            # Handle case where workflow_id is a list or tuple
            if isinstance(workflow_id, (list, tuple)) and len(workflow_id) > 0:
                workflow_id = str(workflow_id[0])
            else:
                workflow_id = str(workflow_id)
                
            # Submit the task to the thread pool
            self._thread_pool.submit(
                self._run_async_signal, 
                workflow_id, 
                signal_name, 
                *args
            )
            return True
        except Exception as e:
            logger.bind(phase="saas_webhook_server").error(f"Error submitting signal task: {str(e)}", flush=True)
            return False
    
    def _run_async_query(self, workflow_id: str, query_name: str, *args) -> Any:
        """Run an async workflow query in a new event loop.
        
        Args:
            workflow_id: The ID of the workflow
            query_name: Name of the query method
            *args: Additional arguments
            
        Returns:
            Any: The query result
        """
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            return loop.run_until_complete(self._async_query_workflow(workflow_id, query_name, *args))
        finally:
            loop.close()
    
    def _run_async_signal(self, workflow_id: str, signal_name: str, *args) -> None:
        """Run an async workflow signal in a new event loop.
        
        Args:
            workflow_id: The ID of the workflow
            signal_name: Name of the signal method
            *args: Additional arguments
        """
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            loop.run_until_complete(self._async_signal_workflow(workflow_id, signal_name, *args))
        except Exception as e:
            logger.bind(phase="saas_webhook_server").error(f"Error in signal workflow thread: {str(e)}", flush=True)
        finally:
            loop.close()
    
    async def _async_query_workflow(self, workflow_id: str, query_name: str, *args) -> Any:
        """Async method to query a workflow.
        
        Args:
            workflow_id: The ID of the workflow
            query_name: Name of the query method
            *args: Additional arguments
            
        Returns:
            Any: The query result
        """
        try:
            client = await self._get_client()
            handle = client.get_workflow_handle(workflow_id)
            return await handle.query(query_name, *args)
        except Exception as e:
            logger.bind(phase="saas_webhook_server").error(f"Error querying workflow {workflow_id}: {str(e)}", flush=True)
            return None
    
    async def _async_signal_workflow(self, workflow_id: str, signal_name: str, *args) -> None:
        """Async method to signal a workflow.
        
        Args:
            workflow_id: The ID of the workflow
            signal_name: Name of the signal method
            *args: Additional arguments
        """
        try:
            client = await self._get_client()
            handle = client.get_workflow_handle(workflow_id)
            await handle.signal(signal_name, *args)
            logger.bind(phase="saas_webhook_server").info(f"Successfully signaled workflow {workflow_id} with {signal_name}", flush=True)
        except Exception as e:
            logger.bind(phase="saas_webhook_server").error(f"Error signaling workflow {workflow_id}: {str(e)}", flush=True)
    
    async def _get_client(self) -> Client:
        """Get or create a Temporal client.
        
        Returns:
            Client: The Temporal client
        """
        if self._client is not None:
            return self._client
            
        # Create a new client
        client = await Client.connect(
            self._temporal_host,
            namespace=self._namespace
        )
        
        # Cache it for future use
        self._client = client
        return client
    
    def shutdown(self) -> None:
        """Shutdown the thread pool.
        
        Call this method when shutting down your application.
        """
        if self._thread_pool:
            self._thread_pool.shutdown(wait=True)