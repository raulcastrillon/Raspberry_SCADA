import json
import os
from typing import Any, Dict, List, Optional


class PersistentData:
    """
    A nonvolatile data storage that stores single data entries in rotating files.

    Features:
    - One data entry per file
    - Automatic file rotation for each new data entry
    - Returns latest data without deletion
    - Configurable rotation parameters
    """

    def __init__(
        self,
        base_path: str = "data_storage",
        max_files: int = 5,
        file_prefix: str = "data",
    ):
        """
        Initialize the persistent data storage.

        Args:
            base_path: Directory to store data files
            max_files: Maximum number of files to keep (oldest are deleted)
            file_prefix: Prefix for data files
        """
        self.base_path = base_path
        self.max_files = max_files
        self.file_prefix = file_prefix

        # Current file info
        self._current_file_index = 0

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
        """Load existing data files and determine current state."""
        existing_files = self._get_data_files()

        if existing_files:
            # Sort files by index
            existing_files.sort(key=lambda x: self._extract_file_index(x))
            latest_file = existing_files[-1]

            # Set current index to latest + 1 for next data entry
            self._current_file_index = self._extract_file_index(latest_file) + 1
        else:
            self._current_file_index = 0

    def _get_data_files(self) -> List[str]:
        """Get list of data files in the directory."""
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

    def _get_file_path(self, index: int) -> str:
        """Get the path for a file with given index."""
        filename = f"{self.file_prefix}_{index:06d}.json"
        return self._join_path(self.base_path, filename)

    def _get_latest_file_path(self) -> str:
        """Get the path for the latest data file."""
        existing_files = self._get_data_files()
        if not existing_files:
            return None

        existing_files.sort(key=lambda x: self._extract_file_index(x))
        latest_file = existing_files[-1]
        return self._join_path(self.base_path, latest_file)

    def _cleanup_old_files(self):
        """Remove old files if we exceed the maximum number of files."""
        existing_files = self._get_data_files()

        if len(existing_files) > self.max_files:
            # Sort by index and remove oldest
            existing_files.sort(key=lambda x: self._extract_file_index(x))
            files_to_remove = existing_files[: -self.max_files]

            for filename in files_to_remove:
                file_path = self._join_path(self.base_path, filename)
                try:
                    os.remove(file_path)
                    print(f"Removed old data file: {filename}")
                except OSError as e:
                    print(f"Error removing file {filename}: {e}")

    def store(self, data: Dict[str, Any]):
        """
        Store a new data entry in a new file.

        Args:
            data: Dictionary to store
        """

        # Create new file for this data entry
        current_file_index = self._current_file_index
        current_file = self._get_file_path(self._current_file_index)
        temp_file = current_file + ".tmp"

        try:
            # Write to temporary file first
            with open(temp_file, "w") as f:
                json.dump(data, f)

            os.rename(temp_file, current_file)

            self._current_file_index += 1

            self._cleanup_old_files()

        except OSError as e:
            # Clean up temporary file if it exists
            try:
                os.remove(temp_file)
            except OSError:
                pass

            self._current_file_index = current_file_index  # revert index on failure
            print(f"Error storing data: {e}")

    def get_latest(self) -> Optional[Dict[str, Any]]:
        """
        Get the latest data entry without removing it.

        Returns:
            The latest data entry or None if no data exists
        """
        latest_file_path = self._get_latest_file_path()

        if not latest_file_path:
            return None

        try:
            with open(latest_file_path, "r") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data.copy()
        except (ValueError, OSError) as e:
            print(f"Error reading latest data file: {e}")

        return None

    def count(self) -> int:
        """
        Get the total number of data entries.

        Returns:
            Total number of data entries
        """
        return len(self._get_data_files())

    def is_empty(self) -> bool:
        """
        Check if there are no data entries.

        Returns:
            True if no data exists, False otherwise
        """
        return self.count() == 0

    def clear(self):
        """Clear all data entries and remove all files."""
        # Remove all data files
        data_files = self._get_data_files()
        for filename in data_files:
            file_path = self._join_path(self.base_path, filename)
            try:
                os.remove(file_path)
            except OSError:
                pass

        # Reset state
        self._current_file_index = 0

    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the data storage.

        Returns:
            Dictionary with storage statistics
        """
        data_files = self._get_data_files()
        total_size = 0

        # Calculate file sizes
        for filename in data_files:
            file_path = self._join_path(self.base_path, filename)
            try:
                stat_info = os.stat(file_path)
                total_size += stat_info[6]  # Size is at index 6 in MicroPython
            except OSError:
                pass

        return {
            "total_entries": len(data_files),
            "num_files": len(data_files),
            "total_disk_size": total_size,
            "current_file_index": self._current_file_index,
            "max_files": self.max_files,
        }
