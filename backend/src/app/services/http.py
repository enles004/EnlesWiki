from abc import ABC, abstractmethod


class HTTP(ABC):
    @abstractmethod
    async def __aenter__(self):
        pass

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass
