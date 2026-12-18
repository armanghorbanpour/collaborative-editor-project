from abc import ABC, abstractmethod


class ExecutionProviderError(Exception):
    pass


class ExecutionProvider(ABC):
    @abstractmethod
    def execute(self, *, compiler, code, stdin=""):
        raise NotImplementedError
