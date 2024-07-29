from abc import ABC, abstractmethod


class DzWorkflow:
    @abstractmethod
    def __init__(self, *args, **kwargs):
        pass

    @abstractmethod
    def execute(
        self, 
        user_query:str, 
        **kwargs
        ):
        raise NotImplementedError
