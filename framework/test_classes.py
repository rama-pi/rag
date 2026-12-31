from abc import ABC, abstractmethod
from typing import ClassVar

class Test(ABC):
    registry: ClassVar[dict[str | None, type["Test"]]]  = {}

    @abstractmethod
    def test(self):
        pass
    def __init_subclass__(cls, test_name=None, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.test_name = test_name
        Test.registry[test_name]=cls



