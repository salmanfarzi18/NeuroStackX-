import contextlib
from typing import Callable, Any

class TransactionManager:
    """Provides a safe transactional boundary for operations."""

    @contextlib.contextmanager
    def transaction_scope(self, execution_id: str):
        # Simulated transaction lifecycle
        try:
            yield
        except Exception as e:
            # Automatic rollback happens here in a real DB setting
            raise e

transaction_manager = TransactionManager()
