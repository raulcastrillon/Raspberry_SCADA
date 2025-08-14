import time
from typing import Any, Dict, Optional
from core.libs.persistent_data import PersistentData


class TimeDriver:
    """
    A driver wrapper that tracks cumulative elapsed time since a threshold has been exceeded.

    Uses PersistentData to store timing information across power cycles.
    Uses time.ticks_ms() for MicroPython compatibility, handling tick restart after reboot.
    Prevents loss of active session time during reboots.
    """

    # Class-level constants for persistent data keys
    KEY_CUMULATIVE_ELAPSED_TIME_MS = "cumulative_elapsed_time_ms"
    KEY_THRESHOLD_EXCEEDED = "threshold_exceeded"
    KEY_LAST_VALUE = "last_value"
    KEY_ACTIVE_SESSION_TIME_MS = "active_session_time_ms"

    def __init__(
        self,
        wrapped_driver: Any,
        threshold_value: float,
        storage_path: str = "time_driver_data",
        max_files: int = 3,
        save_interval_ms: int = 5000,  # Save every 5 seconds during active sessions
    ):
        """
        Initialize the TimeDriver wrapper.

        Args:
            wrapped_driver: The driver instance to wrap
            threshold_value: The threshold value to monitor
            storage_path: Path for persistent data storage
            max_files: Maximum number of persistent files to keep
            save_interval_ms: How often to save during active sessions (milliseconds)
        """
        self.wrapped_driver = wrapped_driver
        self.threshold_value = threshold_value
        self.save_interval_ms = save_interval_ms

        # Initialize persistent storage
        self.storage = PersistentData(
            base_path=storage_path, max_files=max_files, file_prefix="timing"
        )

        # Load previous state or initialize
        self._load_state()

    def _get_ticks_ms(self) -> int:
        """Get current ticks in milliseconds."""
        return time.ticks_ms()

    def _ticks_diff_ms(self, start_ticks: int, end_ticks: int) -> int:
        """Calculate difference between ticks handling rollover."""
        return time.ticks_diff(end_ticks, start_ticks)

    def _load_state(self):
        """Load previous timing state from persistent storage."""
        saved_data = self.storage.get_latest()

        if saved_data and isinstance(saved_data, dict):
            # Load cumulative time (this persists across reboots)
            self.cumulative_elapsed_time_ms = saved_data.get(
                TimeDriver.KEY_CUMULATIVE_ELAPSED_TIME_MS, 0
            )
            self.threshold_exceeded = saved_data.get(TimeDriver.KEY_THRESHOLD_EXCEEDED, False)
            self.last_value = saved_data.get(TimeDriver.KEY_LAST_VALUE, None)

            # Handle recovery from active session
            saved_session_time_ms = saved_data.get(TimeDriver.KEY_ACTIVE_SESSION_TIME_MS, 0)
            if self.threshold_exceeded and saved_session_time_ms > 0:
                # We were in an active session when rebooted, recover the session time
                self.cumulative_elapsed_time_ms += saved_session_time_ms
                # Start fresh session after recovery
                self.current_session_start_ticks = self._get_ticks_ms()
                self.last_save_ticks = self.current_session_start_ticks
            else:
                self.current_session_start_ticks = None
                self.last_save_ticks = None
        else:
            self.cumulative_elapsed_time_ms = 0
            self.threshold_exceeded = False
            self.current_session_start_ticks = None
            self.last_save_ticks = None
            self.last_value = None

    def _save_state(self, force_save: bool = False):
        """Save current timing state to persistent storage."""
        current_ticks = self._get_ticks_ms()
        active_session_time_ms = 0

        # Calculate current session time if active
        if self.threshold_exceeded and self.current_session_start_ticks is not None:
            active_session_time_ms = self._ticks_diff_ms(
                self.current_session_start_ticks, current_ticks
            )

        # Check if we should save (either forced or interval reached)
        should_save = force_save
        if (
            not should_save
            and self.threshold_exceeded
            and self.last_save_ticks is not None
        ):
            time_since_last_save = self._ticks_diff_ms(
                self.last_save_ticks, current_ticks
            )
            should_save = time_since_last_save >= self.save_interval_ms

        if should_save:
            # Only save essential fields needed for recovery
            state_data = {
                TimeDriver.KEY_CUMULATIVE_ELAPSED_TIME_MS: self.cumulative_elapsed_time_ms,
                TimeDriver.KEY_THRESHOLD_EXCEEDED: self.threshold_exceeded,
                TimeDriver.KEY_LAST_VALUE: self.last_value,
                TimeDriver.KEY_ACTIVE_SESSION_TIME_MS: active_session_time_ms,  # Current session progress
            }
            self.storage.store(state_data)
            self.last_save_ticks = current_ticks

    def _check_threshold(self, current_value: float):
        """Check if threshold has been exceeded and update timing state."""
        if current_value >= self.threshold_value:
            if not self.threshold_exceeded:
                # Threshold just exceeded, start new session
                self.threshold_exceeded = True
                current_ticks = self._get_ticks_ms()
                self.current_session_start_ticks = current_ticks
                self.last_save_ticks = current_ticks
                # Save state when threshold is exceeded
                self._save_state(force_save=True)
            else:
                # Still exceeded, check if we should save progress
                self._save_state()
        else:
            if self.threshold_exceeded:
                # Value dropped below threshold, finalize session
                if self.current_session_start_ticks is not None:
                    current_ticks = self._get_ticks_ms()
                    session_elapsed_ms = self._ticks_diff_ms(
                        self.current_session_start_ticks, current_ticks
                    )
                    self.cumulative_elapsed_time_ms += session_elapsed_ms

                self.threshold_exceeded = False
                self.current_session_start_ticks = None
                self.last_save_ticks = None

                # Save final state when session ends
                self._save_state(force_save=True)

        self.last_value = current_value

    def read(self) -> Any:
        """Read from wrapped driver and update timing state."""
        value = self.wrapped_driver.read()

        # If the value is numeric, check threshold
        if isinstance(value, (int, float)):
            self._check_threshold(value)

        return value

    def write(self, value: Any):
        """Write to wrapped driver."""
        if hasattr(self.wrapped_driver, "write"):
            return self.wrapped_driver.write(value)
        else:
            raise AttributeError(
                f"Wrapped driver {type(self.wrapped_driver)} does not support write operation"
            )

    def get_elapsed_time(self) -> float:
        """
        Get total cumulative elapsed time since threshold exceedances.

        Returns:
            Total cumulative elapsed time in seconds
        """
        total_time_ms = self.cumulative_elapsed_time_ms

        # Add current session time if threshold is currently exceeded
        if self.threshold_exceeded and self.current_session_start_ticks is not None:
            current_ticks = self._get_ticks_ms()
            current_session_time_ms = self._ticks_diff_ms(
                self.current_session_start_ticks, current_ticks
            )
            total_time_ms += current_session_time_ms

        return total_time_ms / 1000.0  # Convert to seconds

    def get_elapsed_time_ms(self) -> int:
        """
        Get total cumulative elapsed time since threshold exceedances in milliseconds.

        Returns:
            Total cumulative elapsed time in milliseconds
        """
        total_time_ms = self.cumulative_elapsed_time_ms

        # Add current session time if threshold is currently exceeded
        if self.threshold_exceeded and self.current_session_start_ticks is not None:
            current_ticks = self._get_ticks_ms()
            current_session_time_ms = self._ticks_diff_ms(
                self.current_session_start_ticks, current_ticks
            )
            total_time_ms += current_session_time_ms

        return total_time_ms

    def is_threshold_exceeded(self) -> bool:
        """Check if threshold is currently exceeded."""
        return self.threshold_exceeded

    def get_last_value(self) -> Any:
        """Get the last read value."""
        return self.last_value

    def reset_timing(self):
        """Reset all timing state and clear persistent data."""
        # If currently in exceeded state, don't accumulate current session
        self.cumulative_elapsed_time_ms = 0
        self.threshold_exceeded = False
        self.current_session_start_ticks = None
        self.last_value = None
        self.storage.clear()

    def set_threshold(self, new_threshold: float):
        """Update the threshold value."""
        self.threshold_value = new_threshold
        # Re-check current value against new threshold if available
        if self.last_value is not None:
            self._check_threshold(self.last_value)

    def get_current_session_time(self) -> Optional[float]:
        """
        Get elapsed time for the current threshold exceedance session.

        Returns:
            Current session elapsed time in seconds if threshold is exceeded, None otherwise
        """
        if self.threshold_exceeded and self.current_session_start_ticks is not None:
            current_ticks = self._get_ticks_ms()
            session_time_ms = self._ticks_diff_ms(
                self.current_session_start_ticks, current_ticks
            )
            return session_time_ms / 1000.0  # Convert to seconds
        return None

    def get_current_session_time_ms(self) -> Optional[int]:
        """
        Get elapsed time for the current threshold exceedance session in milliseconds.

        Returns:
            Current session elapsed time in milliseconds if threshold is exceeded, None otherwise
        """
        if self.threshold_exceeded and self.current_session_start_ticks is not None:
            current_ticks = self._get_ticks_ms()
            return self._ticks_diff_ms(self.current_session_start_ticks, current_ticks)
        return None

    def force_save(self):
        """Force save current state to persistent storage."""
        self._save_state(force_save=True)

    def set_save_interval(self, interval_ms: int):
        """Set the save interval for active sessions."""
        self.save_interval_ms = max(1000, interval_ms)  # Minimum 1 second

    def get_timing_stats(self) -> Dict[str, Any]:
        """
        Get comprehensive timing statistics.

        Returns:
            Dictionary with timing information and storage stats
        """
        current_session_time_s = self.get_current_session_time()
        current_session_time_ms = self.get_current_session_time_ms()
        total_elapsed_time_s = self.get_elapsed_time()
        total_elapsed_time_ms = self.get_elapsed_time_ms()
        storage_stats = self.storage.get_stats()

        return {
            "threshold_value": self.threshold_value,
            "threshold_exceeded": self.threshold_exceeded,
            "total_elapsed_time_seconds": total_elapsed_time_s,
            "total_elapsed_time_ms": total_elapsed_time_ms,
            "cumulative_elapsed_time_ms": self.cumulative_elapsed_time_ms,
            "current_session_time_seconds": current_session_time_s,
            "current_session_time_ms": current_session_time_ms,
            "last_value": self.last_value,
            "current_session_start_ticks": self.current_session_start_ticks,
            "save_interval_ms": self.save_interval_ms,
            "storage_stats": storage_stats,
        }

    def __getattr__(self, name: str):
        """Delegate unknown attributes to the wrapped driver."""
        return getattr(self.wrapped_driver, name)
