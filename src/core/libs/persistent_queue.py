import json
import time
import os
from typing import Any, Dict, List, Optional


class PersistentQueue:
    """
    A nonvolatile data queue that stores data in rotating files to reduce memory wear.

    Features:
    - Automatic file rotation based on number of entries
    - Persistent storage with JSON format
    - Memory-efficient by keeping only active file in memory
    - Configurable rotation parameters
    """

    def __init__(
        self,
        base_path: str = "queue_data",
        max_entries_per_file: int = 20,
        max_files: int = 10,
        file_prefix: str = "queue",
    ):
        """
        Initialize the persistent queue.

        Args:
            base_path: Directory to store queue files
            max_entries_per_file: Maximum entries per file
            max_files: Maximum number of files to keep (oldest are deleted)
            file_prefix: Prefix for queue files
        """
        self.base_path = base_path
        self.max_entries_per_file = max_entries_per_file
        self.max_files = max_files
        self.file_prefix = file_prefix

        # Current file info
        self._current_file_index = 0
        self._current_entries_count = 0

        # In-memory buffer for current file (reduces I/O)
        self._current_buffer: List[Dict[str, Any]] = []
        self._buffer_size_limit = min(
            self.max_entries_per_file // 4, 10
        )  # Flush buffer after this many entries

        # Initialize directory
        self._mkdir_p(self.base_path)

        # Load existing state
        self._load_existing_state()

    def _mkdir_p(self, path: str):
        """Create directory if it doesn't exist."""
        try:
            os.stat(path)
        except OSError:
            try:
                os.mkdir(path)
            except OSError:
                pass

    def _load_existing_state(self):
        """Load existing queue files and determine current state."""
        existing_files = self._get_queue_files()

        if existing_files:
            # Sort files by index
            existing_files.sort(key=lambda x: self._extract_file_index(x))
            latest_file = existing_files[-1]

            # Set current index to latest + 1
            self._current_file_index = self._extract_file_index(latest_file) + 1

            # Load the latest file to check its size
            try:
                with open(self._join_path(self.base_path, latest_file), "r") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        self._current_entries_count = len(data)
                        if self._current_entries_count < self.max_entries_per_file:
                            # Continue with the existing file
                            self._current_file_index -= 1
                            self._current_buffer = data.copy()
                            # Keep _current_entries_count as is since buffer now matches file content
            except (ValueError, OSError):  # ValueError is MicroPython's JSON error
                pass

    def _get_queue_files(self) -> List[str]:
        """Get list of queue files in the directory."""
        try:
            files = os.listdir(self.base_path)
            return [
                f
                for f in files
                if f.startswith(self.file_prefix + "_") and f.endswith(".json")
            ]
        except OSError:
            return []

    def _join_path(self, *parts) -> str:
        """Join path components."""
        return "/".join(parts)

    def _extract_file_index(self, filename: str) -> int:
        """Extract index from filename."""
        try:
            return int(filename.split("_")[1].split(".")[0])
        except (IndexError, ValueError):
            return 0

    def _get_current_file_path(self) -> str:
        """Get the path for the current active file."""
        filename = f"{self.file_prefix}_{self._current_file_index:06d}.json"
        return self._join_path(self.base_path, filename)

    def _should_rotate(self) -> bool:
        """Check if file rotation is needed."""
        # Check entry count only
        if self._current_entries_count >= self.max_entries_per_file:
            return True

        return False

    def _rotate_file(self):
        """Rotate to a new file and clean up old files if necessary."""
        # Flush current buffer to file
        self._flush_buffer()

        # Move to next file
        self._current_file_index += 1
        self._current_entries_count = 0
        self._current_buffer = []

        # Clean up old files if we exceed max_files
        self._cleanup_old_files()

    def _flush_buffer(self):
        """Flush the in-memory buffer to the current file."""
        if not self._current_buffer:
            return

        current_file = self._get_current_file_path()

        try:
            # If file exists, load and append
            existing_data = []
            try:
                os.stat(current_file)
                with open(current_file, "r") as f:
                    try:
                        existing_data = json.load(f)
                        if not isinstance(existing_data, list):
                            existing_data = []
                    except ValueError:  # MicroPython JSON error
                        existing_data = []
            except OSError:
                # File doesn't exist
                pass

            # Combine existing data with buffer
            combined_data = existing_data + self._current_buffer

            # Write back to file
            with open(current_file, "w") as f:
                json.dump(combined_data, f)

            # Clear buffer and update count to match file content
            self._current_buffer = []
            self._current_entries_count = len(combined_data)

        except OSError as e:
            print(f"Error flushing buffer: {e}")

    def _cleanup_old_files(self):
        """Remove old files if we exceed the maximum number of files."""
        existing_files = self._get_queue_files()

        if len(existing_files) > self.max_files:
            # Sort by index and remove oldest
            existing_files.sort(key=lambda x: self._extract_file_index(x))
            files_to_remove = existing_files[: -self.max_files]

            for filename in files_to_remove:
                file_path = self._join_path(self.base_path, filename)
                try:
                    os.remove(file_path)
                    print(f"Removed old queue file: {filename}")
                except OSError as e:
                    print(f"Error removing file {filename}: {e}")

    def enqueue(self, item: Dict[str, Any]):
        """
        Add an item to the queue.

        Args:
            item: Dictionary to add to the queue
        """
        # Add timestamp if not present
        if "TIME" not in item:
            item["QUEUE_TIMESTAMP"] = (
                "{:04d}-{:02d}-{:02d}T{:02d}:{:02d}:{:02d}Z".format(*time.gmtime()[:6])
            )

        # Add to buffer
        self._current_buffer.append(item.copy())
        self._current_entries_count += 1

        # Check if we need to flush buffer
        if len(self._current_buffer) >= self._buffer_size_limit:
            self._flush_buffer()

        # Check if we need to rotate
        if self._should_rotate():
            self._rotate_file()

    def dequeue(self) -> Optional[Dict[str, Any]]:
        """
        Remove and return the oldest item from the queue.

        Returns:
            The oldest item or None if queue is empty
        """
        # Get all queue files
        queue_files = self._get_queue_files()

        # If no files exist and we have buffer data, return directly from buffer
        if not queue_files and self._current_buffer:
            item = self._current_buffer.pop(0)
            self._current_entries_count -= 1
            return item

        # If no files and no buffer data, queue is empty
        if not queue_files:
            return None

        # If files exist, flush buffer first to maintain FIFO order
        self._flush_buffer()

        # Sort files by index (oldest first)
        queue_files.sort(key=lambda x: self._extract_file_index(x))

        for filename in queue_files:
            file_path = self._join_path(self.base_path, filename)
            try:
                with open(file_path, "r") as f:
                    data = json.load(f)
                    if isinstance(data, list) and data:
                        # Remove first item
                        item = data.pop(0)

                        # Write back the modified data
                        if data:
                            with open(file_path, "w") as f_write:
                                json.dump(data, f_write)
                        else:
                            # File is empty, remove it
                            os.remove(file_path)

                        return item

            except (ValueError, OSError) as e:  # ValueError for JSON errors
                print(f"Error reading queue file {filename}: {e}")
                continue

        return None

    def peek(self) -> Optional[Dict[str, Any]]:
        """
        Return the oldest item without removing it.

        Returns:
            The oldest item or None if queue is empty
        """
        # Get all queue files
        queue_files = self._get_queue_files()

        # If no files exist and we have buffer data, return first item from buffer
        if not queue_files and self._current_buffer:
            return self._current_buffer[0].copy()

        # If no files and no buffer data, queue is empty
        if not queue_files:
            return None

        # Sort files by index (oldest first)
        queue_files.sort(key=lambda x: self._extract_file_index(x))

        for filename in queue_files:
            file_path = self._join_path(self.base_path, filename)
            try:
                with open(file_path, "r") as f:
                    data = json.load(f)
                    if isinstance(data, list) and data:
                        return data[0].copy()

            except (ValueError, OSError) as e:
                print(f"Error reading queue file {filename}: {e}")
                continue

        return None

    def size(self) -> int:
        """
        Get the total number of items in the queue.

        Returns:
            Total number of items
        """
        total = 0

        # Count items in buffer
        total += len(self._current_buffer)

        # Count items in files
        queue_files = self._get_queue_files()

        for filename in queue_files:
            file_path = self._join_path(self.base_path, filename)
            try:
                with open(file_path, "r") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        total += len(data)

            except (ValueError, OSError):
                continue

        return total

    def is_empty(self) -> bool:
        """
        Check if the queue is empty.

        Returns:
            True if queue is empty, False otherwise
        """
        return self.size() == 0

    def flush(self):
        """Flush any buffered data to disk."""
        self._flush_buffer()

    def drop(self):
        """ "Drop the first item in the queue without returning it."""
        self.dequeue()

    def clear(self):
        """Clear all items from the queue and remove all files."""
        # Clear buffer and reset count
        self._current_buffer = []
        self._current_entries_count = 0

        # Remove all queue files
        queue_files = self._get_queue_files()
        for filename in queue_files:
            file_path = self._join_path(self.base_path, filename)
            try:
                os.remove(file_path)
            except OSError:
                pass

        # Reset state
        self._current_file_index = 0

    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the queue.

        Returns:
            Dictionary with queue statistics
        """
        queue_files = self._get_queue_files()
        total_size = 0

        # Calculate file sizes
        for filename in queue_files:
            file_path = self._join_path(self.base_path, filename)
            try:
                stat_info = os.stat(file_path)
                total_size += stat_info[6]  # Size is at index 6 in MicroPython
            except OSError:
                pass

        # Calculate total items
        total_items = len(self._current_buffer)  # Items in buffer

        # Count items in files
        for filename in queue_files:
            file_path = self._join_path(self.base_path, filename)
            try:
                with open(file_path, "r") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        total_items += len(data)

            except (ValueError, OSError):
                continue

        return {
            "total_items": total_items,
            "num_files": len(queue_files),
            "total_disk_size": total_size,
            "buffer_size": len(self._current_buffer),
            "current_file_index": self._current_file_index,
            "max_files": self.max_files,
            "max_entries_per_file": self.max_entries_per_file,
        }

    def __del__(self):
        """Ensure buffer is flushed when object is destroyed."""
        try:
            self.flush()
        except Exception:
            pass
