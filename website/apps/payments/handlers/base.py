import logging
from typing import Protocol, runtime_checkable

logger = logging.getLogger(__name__)


@runtime_checkable
class EventHandler(Protocol):
    """
    Protocol for event handlers.

    Using Protocol instead of ABC provides structural subtyping -
    any class with a matching `handle` method satisfies this interface
    without explicit inheritance.
    """

    def handle(self) -> bool:
        """
        Process the event.

        Returns:
            True if handled successfully, False otherwise.
        """
        ...
