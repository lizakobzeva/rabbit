from __future__ import annotations

from abc import ABC, abstractmethod
from typing import AsyncIterator


class BrokerClient(ABC):
    @abstractmethod
    async def setup(self) -> None:
        ...

    @abstractmethod
    async def reset(self) -> None:
        ...

    @abstractmethod
    async def publish(self, body: bytes) -> None:
        ...

    @abstractmethod
    async def consume(self) -> AsyncIterator[bytes]:
        ...

    @abstractmethod
    async def backlog(self) -> int:
        ...

    @abstractmethod
    async def close(self) -> None:
        ...
