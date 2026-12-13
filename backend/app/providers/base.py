
from abc import ABC, abstractmethod


class AIProvider(ABC):

    @abstractmethod
    def generate_image(self, description: str, context: dict) -> dict:
        pass

    @abstractmethod
    def generate_video(self, description: str, context: dict) -> dict:
        pass
