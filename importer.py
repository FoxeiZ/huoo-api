import asyncio
import os
import re
from typing import Dict, List, Optional

import aiofiles
import aiohttp
from mutagen._file import File as MutagenFile


class OsuSongImporter:
    """
    A class to import songs from osu! beatmap files (.osu) and upload them to the server
    """

    def __init__(
        self,
        server_url: str = "http://localhost:8000",
        admin_token: Optional[str] = None,
        osu_songs_path: str = r"e:\Games\osu!\Songs",
    ):
        self.server_url = server_url.rstrip("/")
        self.admin_token = admin_token
        self.osu_songs_path = osu_songs_path.rstrip("\\/")

    def extract_osu_metadata(self, osu_file_path: str) -> Dict[str, Optional[str]]:
        """
        Extract metadata from an osu file

        Args:
            osu_file_path: Path to the .osu file

        Returns:
            Dictionary containing extracted metadata
        """
        metadata: Dict[str, Optional[str]] = {
            "title": None,
            "artist": None,
            "audio_filename": None,
            "creator": None,
            "version": None,
            "source": None,
            "tags": None,
        }

        try:
            with open(osu_file_path, "r", encoding="utf-8") as file:
                content = file.read()

            # Find the [Metadata] section
            metadata_match = re.search(r"\[Metadata\](.*?)(?:\[|$)", content, re.DOTALL)
            if not metadata_match:
                raise ValueError("No [Metadata] section found in osu file")

            metadata_section = metadata_match.group(1)

            # Extract metadata fields
            patterns = {
                "title": r"Title:(.+)",
                "artist": r"Artist:(.+)",
                "creator": r"Creator:(.+)",
                "version": r"Version:(.+)",
                "source": r"Source:(.+)",
                "tags": r"Tags:(.+)",
            }

            for key, pattern in patterns.items():
                match = re.search(pattern, metadata_section)
                if match:
                    metadata[key] = match.group(1).strip()

            # Extract audio filename from [General] section
            general_match = re.search(r"\[General\](.*?)(?:\[|$)", content, re.DOTALL)
            if general_match:
                general_section = general_match.group(1)
                audio_match = re.search(r"AudioFilename:\s*(.+)", general_section)
                if audio_match:
                    metadata["audio_filename"] = audio_match.group(1).strip()

        except Exception as e:
            print(f"Error reading osu file: {e}")

        return metadata

    def get_audio_duration(self, audio_file_path: str) -> Optional[int]:
        """
        Extract duration from audio file using mutagen

        Args:
            audio_file_path: Path to the audio file

        Returns:
            Duration in seconds (as integer) or None if unable to extract
        """
        try:
            audio_file = MutagenFile(audio_file_path)
            if audio_file is not None and hasattr(audio_file, "info"):
                return int(audio_file.info.length)
        except Exception as e:
            print(f"Error extracting duration from {audio_file_path}: {e}")
        return None

    def find_audio_file(
        self, osu_file_path: str, audio_filename: Optional[str]
    ) -> Optional[str]:
        """
        Find the audio file in the same directory as the osu file

        Args:
            osu_file_path: Path to the .osu file
            audio_filename: Name of the audio file from metadata

        Returns:
            Full path to the audio file or None if not found
        """
        if not audio_filename:
            return None

        osu_dir = os.path.dirname(osu_file_path)
        audio_path = os.path.join(osu_dir, audio_filename)

        if os.path.exists(audio_path):
            return audio_path

        # Try to find any audio file in the directory if exact match not found
        audio_extensions = [".mp3", ".wav", ".flac", ".ogg", ".m4a"]
        for file in os.listdir(osu_dir):
            if any(file.lower().endswith(ext) for ext in audio_extensions):
                return os.path.join(osu_dir, file)

        return None

    async def upload_song_to_server(
        self,
        metadata: Dict[str, Optional[str]],
        audio_file_path: str,
        cover_image_path: Optional[str] = None,
    ) -> Dict:
        """
        Upload song with metadata to the server

        Args:
            metadata: Extracted metadata dictionary
            audio_file_path: Path to the audio file
            cover_image_path: Optional path to cover image

        Returns:
            Server response
        """
        if not self.admin_token:
            raise ValueError("Admin token is required for uploading songs")

        url = f"{self.server_url}/songs/upload"

        # Prepare form data
        form_data = aiohttp.FormData()

        # Required fields according to SongCreateRequest model
        form_data.add_field("title", metadata.get("title", "Unknown Title"))

        # artist_names should be comma-separated string (FastAPI will convert to list)
        artist_name = metadata.get("artist", "Unknown Artist")
        form_data.add_field(
            "artists", artist_name
        )  # The route expects "artists" parameter

        # Optional fields
        if metadata.get("source"):
            form_data.add_field(
                "album_title", metadata["source"]
            )  # Using album_title instead of album

        # Parse tags as genres - send as comma-separated string
        if metadata.get("tags"):
            tags = metadata["tags"]
            if tags:
                genres = ", ".join([tag.strip() for tag in tags.split() if tag.strip()])
                form_data.add_field("genres", genres)
            else:
                form_data.add_field("genres", "")
        else:
            form_data.add_field("genres", "")

        # Add duration if available
        duration = self.get_audio_duration(audio_file_path)
        if duration:
            form_data.add_field("duration", str(duration))

        # Add default values for other fields according to SongCreateRequest
        form_data.add_field("track_number", "0")
        form_data.add_field("track_total", "0")
        form_data.add_field("disc_number", "0")
        form_data.add_field("total_disc", "0")

        # Add audio file
        async with aiofiles.open(audio_file_path, "rb") as audio_file:
            audio_content = await audio_file.read()
            form_data.add_field(
                "audio_file",
                audio_content,
                filename=os.path.basename(audio_file_path),
                content_type="audio/mpeg",
            )

        # Add cover image if provided
        if cover_image_path and os.path.exists(cover_image_path):
            async with aiofiles.open(cover_image_path, "rb") as cover_file:
                cover_content = await cover_file.read()
                form_data.add_field(
                    "cover_image",
                    cover_content,
                    filename=os.path.basename(cover_image_path),
                    content_type="image/jpeg",
                )

        # Make the request
        headers = {"Authorization": f"Bearer {self.admin_token}"}

        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=form_data, headers=headers) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    raise Exception(
                        f"Upload failed with status {response.status}: {error_text}"
                    )

    def find_cover_image(self, osu_file_path: str) -> Optional[str]:
        """
        Find cover image in the same directory as the osu file

        Args:
            osu_file_path: Path to the .osu file

        Returns:
            Path to cover image or None if not found
        """
        osu_dir = os.path.dirname(osu_file_path)
        image_extensions = [".jpg", ".jpeg", ".png", ".bmp", ".webp"]

        for file in os.listdir(osu_dir):
            if any(file.lower().endswith(ext) for ext in image_extensions):
                # Prioritize files with common cover names
                if any(
                    name in file.lower()
                    for name in ["bg", "background", "cover", "folder"]
                ):
                    return os.path.join(osu_dir, file)

        # If no priority match, return first image found
        for file in os.listdir(osu_dir):
            if any(file.lower().endswith(ext) for ext in image_extensions):
                return os.path.join(osu_dir, file)

        return None

    async def import_from_osu_file(self, osu_file_path: str) -> Dict:
        """
        Complete import process from osu file to server upload

        Args:
            osu_file_path: Path to the .osu file

        Returns:
            Server response or error information
        """
        try:
            print(f"Processing: {osu_file_path}")

            # Extract metadata
            metadata = self.extract_osu_metadata(osu_file_path)
            print(f"Extracted metadata: {metadata}")

            # Find audio file
            audio_file_path = self.find_audio_file(
                osu_file_path, metadata.get("audio_filename")
            )
            if not audio_file_path:
                raise Exception("Audio file not found")

            print(f"Found audio file: {audio_file_path}")

            # Find cover image
            cover_image_path = self.find_cover_image(osu_file_path)
            if cover_image_path:
                print(f"Found cover image: {cover_image_path}")

            # Upload to server
            result = await self.upload_song_to_server(
                metadata, audio_file_path, cover_image_path
            )

            print(f"Upload successful: {result}")
            return result

        except Exception as e:
            error_msg = f"Import failed for {osu_file_path}: {str(e)}"
            print(error_msg)
            return {"error": error_msg}

    async def batch_import_from_directory(
        self,
        directory_path: str,
        skip: int = 0,
        limit: Optional[int] = None,
        filter: str | None = None,
    ) -> List[Dict]:
        """
        Import songs from beatmap folders (one song per folder, not per .osu file)

        Args:
            directory_path: Path to directory containing beatmap folders
            skip: Number of folders to skip before starting
            limit: Maximum number of folders to process (None for all)

        Returns:
            List of results for each import attempt
        """
        results = []
        count = 0
        processed = 0

        print(f"Starting import from: {directory_path}")
        if skip > 0:
            print(f"Will skip first {skip} folders")
        if limit is not None:
            print(f"Will process maximum {limit} folders")

        # Get all beatmap folders (subdirectories)
        try:
            folders = [
                item
                for item in os.listdir(directory_path)
                if os.path.isdir(os.path.join(directory_path, item))
            ]
            folders.sort()  # Sort for consistent ordering
        except Exception as e:
            print(f"Error reading directory {directory_path}: {e}")
            return results

        print(f"Found {len(folders)} beatmap folders")

        # Process each folder (one song per folder)
        for folder_name in folders:
            folder_path = os.path.join(directory_path, folder_name)

            # Skip folders until we reach the skip count
            if count < skip:
                count += 1
                continue

            # Stop if we've reached the limit
            if limit is not None and processed >= limit:
                print(f"Reached limit of {limit} folders. Stopping.")
                return results

            if filter and filter.lower() not in folder_name.lower():
                print(f"Skipping folder '{folder_name}' due to filter '{filter}'")
                continue

            # Process this folder (import one song from it)
            processed += 1
            print(f"[{processed}] Processing folder: {folder_name}")

            result = await self.import_from_beatmap_folder(folder_path)
            results.append({"folder": folder_name, "result": result})

            count += 1

        print(f"Completed. Processed {processed} folders, skipped {skip} folders.")
        return results

    async def import_from_beatmap_folder(self, folder_path: str) -> Dict:
        """
        Import one song from a beatmap folder (picks the best .osu file to represent the song)

        Args:
            folder_path: Path to the beatmap folder

        Returns:
            Import result or error information
        """
        try:
            # Get all .osu files in the folder
            osu_files = []
            for file in os.listdir(folder_path):
                if file.endswith(".osu"):
                    osu_files.append(os.path.join(folder_path, file))

            if not osu_files:
                raise Exception("No .osu files found in folder")

            print(f"  Found {len(osu_files)} .osu files in folder")

            # Pick the best .osu file to represent this song
            # Priority: Normal > Hard > Easy > Insane > anything else
            best_file = self.select_representative_osu_file(osu_files)

            print(f"  Selected: {os.path.basename(best_file)}")

            # Import using the selected file
            result = await self.import_from_osu_file(best_file)
            return result

        except Exception as e:
            error_msg = f"Import failed for folder {folder_path}: {str(e)}"
            print(f"  {error_msg}")
            return {"error": error_msg}

    def select_representative_osu_file(self, osu_files: List[str]) -> str:
        """
        Select the best .osu file to represent the song from a list of difficulties

        Args:
            osu_files: List of .osu file paths

        Returns:
            Path to the selected .osu file
        """
        if len(osu_files) == 1:
            return osu_files[0]

        # Priority order for difficulty selection
        difficulty_priorities = {
            "normal": 1,
            "hard": 2,
            "easy": 3,
            "insane": 4,
            "expert": 5,
            "extreme": 6,
            "beginner": 7,
        }

        def get_difficulty_priority(file_path: str) -> int:
            filename = os.path.basename(file_path).lower()

            # Check for difficulty keywords in filename
            for difficulty, priority in difficulty_priorities.items():
                if difficulty in filename:
                    return priority

            # If no known difficulty found, try to extract from [Version] in metadata
            try:
                metadata = self.extract_osu_metadata(file_path)
                version = metadata.get("version") or ""
                version = version.lower()
                for difficulty, priority in difficulty_priorities.items():
                    if difficulty in version:
                        return priority
            except Exception:
                pass

            # Default priority if no difficulty detected
            return 999

        # Sort by priority and return the best one
        best_file = min(osu_files, key=get_difficulty_priority)
        return best_file

    def get_beatmap_folders(self) -> List[str]:
        """
        Get list of all beatmap folder names in the osu Songs directory

        Returns:
            List of folder names (not full paths)
        """
        try:
            if not os.path.exists(self.osu_songs_path):
                print(f"OSU Songs directory not found: {self.osu_songs_path}")
                return []

            folders = []
            for item in os.listdir(self.osu_songs_path):
                item_path = os.path.join(self.osu_songs_path, item)
                if os.path.isdir(item_path):
                    folders.append(item)
            return folders
        except Exception as e:
            print(f"Error listing beatmap folders: {e}")
            return []

    def get_osu_files_in_folder(self, folder_name: str) -> List[str]:
        """
        Get all .osu files in a specific beatmap folder

        Args:
            folder_name: Name of the beatmap folder (not full path)

        Returns:
            List of full paths to .osu files
        """
        folder_path = os.path.join(self.osu_songs_path, folder_name)
        osu_files = []

        try:
            if os.path.exists(folder_path):
                for file in os.listdir(folder_path):
                    if file.endswith(".osu"):
                        osu_files.append(os.path.join(folder_path, file))
        except Exception as e:
            print(f"Error listing osu files in {folder_name}: {e}")

        return osu_files

    def build_osu_file_path(self, folder_name: str, filename: str) -> str:
        """
        Build full path to an osu file

        Args:
            folder_name: Beatmap folder name
            filename: .osu filename

        Returns:
            Full path to the .osu file
        """
        return os.path.join(self.osu_songs_path, folder_name, filename)

    def import_from_folder_and_file(self, folder_name: str, filename: str) -> str:
        """
        Import from folder name and filename instead of full path

        Args:
            folder_name: Beatmap folder name
            filename: .osu filename

        Returns:
            Full path that can be used with import_from_osu_file
        """
        return self.build_osu_file_path(folder_name, filename)

    def count_beatmap_folders_in_directory(self, directory_path: str) -> int:
        """
        Count total number of beatmap folders in a directory

        Args:
            directory_path: Path to directory containing beatmap folders

        Returns:
            Total count of folders
        """
        count = 0
        try:
            for item in os.listdir(directory_path):
                item_path = os.path.join(directory_path, item)
                if os.path.isdir(item_path):
                    # Check if folder contains .osu files
                    has_osu_files = any(
                        file.endswith(".osu")
                        for file in os.listdir(item_path)
                        if os.path.isfile(os.path.join(item_path, file))
                    )
                    if has_osu_files:
                        count += 1
        except Exception as e:
            print(f"Error counting beatmap folders in {directory_path}: {e}")
        return count

    def count_all_beatmap_folders(self) -> int:
        """
        Count total number of beatmap folders in the osu Songs directory

        Returns:
            Total count of beatmap folders
        """
        return self.count_beatmap_folders_in_directory(self.osu_songs_path)


# Convenience functions for easy usage
async def import_single_osu_file(
    osu_file_path: str,
    server_url: str = "http://localhost:8000",
    admin_token: Optional[str] = None,
    osu_songs_path: str = r"e:\Games\osu!\Songs",
):
    """
    Convenience function to import a single osu file
    """
    importer = OsuSongImporter(server_url, admin_token, osu_songs_path)
    return await importer.import_from_osu_file(osu_file_path)


async def import_from_beatmap_folder(
    folder_name: str,
    filename: str,
    server_url: str = "http://localhost:8000",
    admin_token: Optional[str] = None,
    osu_songs_path: str = r"e:\Games\osu!\Songs",
):
    """
    Convenience function to import from folder name and filename

    Args:
        folder_name: Name of the beatmap folder (e.g., "15320 Hatsune Miku - Hatsune Miku no Tomadoi")
        filename: .osu filename (e.g., "Hatsune Miku - Hatsune Miku no Tomadoi (DJPop) [Confusion].osu")
    """
    importer = OsuSongImporter(server_url, admin_token, osu_songs_path)
    full_path = importer.build_osu_file_path(folder_name, filename)
    return await importer.import_from_osu_file(full_path)


async def import_from_single_beatmap_folder(
    folder_name: str,
    server_url: str = "http://localhost:8000",
    admin_token: Optional[str] = None,
    osu_songs_path: str = r"e:\Games\osu!\Songs",
):
    """
    Convenience function to import one song from a beatmap folder (auto-selects best .osu file)

    Args:
        folder_name: Name of the beatmap folder (e.g., "15320 Hatsune Miku - Hatsune Miku no Tomadoi")
    """
    importer = OsuSongImporter(server_url, admin_token, osu_songs_path)
    folder_path = os.path.join(osu_songs_path, folder_name)
    return await importer.import_from_beatmap_folder(folder_path)


async def import_osu_directory(
    directory_path: str,
    server_url: str = "http://localhost:8000",
    admin_token: Optional[str] = None,
    osu_songs_path: str = r"e:\Games\osu!\Songs",
    skip: int = 0,
    limit: Optional[int] = None,
):
    """
    Convenience function to import songs from beatmap folders with pagination

    Args:
        directory_path: Path to directory containing beatmap folders
        skip: Number of folders to skip (for pagination)
        limit: Maximum number of folders to process (None for all)
    """
    importer = OsuSongImporter(server_url, admin_token, osu_songs_path)
    return await importer.batch_import_from_directory(directory_path, skip, limit)


async def import_all_beatmaps(
    server_url: str = "http://localhost:8000",
    admin_token: Optional[str] = None,
    osu_songs_path: str = r"e:\Games\osu!\Songs",
    skip: int = 0,
    limit: Optional[int] = None,
    filter: str | None = None,
):
    """
    Convenience function to import all beatmaps from the osu Songs directory with pagination

    Args:
        skip: Number of folders to skip (for pagination)
        limit: Maximum number of folders to process (None for all)
    """
    importer = OsuSongImporter(server_url, admin_token, osu_songs_path)
    return await importer.batch_import_from_directory(
        osu_songs_path, skip, limit, filter
    )


# =============================================================================
# Utility Functions
# =============================================================================


def calculate_pagination_ranges(total_files: int, batch_size: int = 50) -> List[tuple]:
    """
    Calculate pagination ranges for batch importing

    Args:
        total_files: Total number of files to import
        batch_size: Number of files per batch

    Returns:
        List of (skip, limit) tuples for each batch
    """
    ranges = []
    for i in range(0, total_files, batch_size):
        skip = i
        limit = min(batch_size, total_files - i)
        ranges.append((skip, limit))
    return ranges


async def browse_beatmaps(osu_songs_path: str = r"e:\Games\osu!\Songs") -> None:
    """Browse and display information about available beatmaps"""

    print("=== OSU Beatmap Browser ===\n")

    # Create importer
    importer = OsuSongImporter(osu_songs_path=osu_songs_path)

    # Check if osu directory exists
    if not os.path.exists(osu_songs_path):
        print(f"❌ OSU Songs directory not found: {osu_songs_path}")
        print("Please update the osu_songs_path parameter.")
        return

    # Get all beatmap folders
    folders = importer.get_beatmap_folders()
    if not folders:
        print(f"❌ No beatmap folders found in: {osu_songs_path}")
        return

    print(f"✅ Found {len(folders)} beatmap folders in: {osu_songs_path}\n")

    # Show first 10 folders as examples
    print("Example beatmap folders:")
    for i, folder in enumerate(folders[:10], 1):
        print(f"  {i:2d}. {folder}")

    if len(folders) > 10:
        print(f"  ... and {len(folders) - 10} more folders")

    print("\n" + "=" * 80)

    # Example: Show files in a specific folder
    if folders:
        example_folder = folders[0]  # Use first folder as example
        print(f"\nExample: Files in '{example_folder}':")

        osu_files = importer.get_osu_files_in_folder(example_folder)
        if osu_files:
            for i, osu_file in enumerate(osu_files, 1):
                filename = os.path.basename(osu_file)
                print(f"  {i}. {filename}")

                # Show metadata for first file
                if i == 1:
                    try:
                        metadata = importer.extract_osu_metadata(osu_file)
                        print(f"     Title: {metadata.get('title', 'Unknown')}")
                        print(f"     Artist: {metadata.get('artist', 'Unknown')}")
                        print(f"     Version: {metadata.get('version', 'Unknown')}")
                    except Exception as e:
                        print(f"     Error reading metadata: {e}")
        else:
            print("  No .osu files found in this folder")  # Show total folder count
        total_beatmap_folders = importer.count_all_beatmap_folders()
        print(f"\nTotal beatmap folders found: {total_beatmap_folders}")


async def paginated_import_example(
    osu_songs_path: str = r"e:\Games\osu!\Songs",
    admin_token: str = "your_admin_token_here",
    batch_size: int = 20,
) -> None:
    """Example of how to plan paginated importing"""

    print("=== Paginated Import Planning ===\n")

    # Create importer to get folder counts
    importer = OsuSongImporter(osu_songs_path=osu_songs_path)

    # Count total folders
    total_folders = importer.count_all_beatmap_folders()
    print(f"Total beatmap folders found: {total_folders}")

    if total_folders == 0:
        print("No beatmap folders found!")
        return

    # Calculate pagination ranges
    ranges = calculate_pagination_ranges(total_folders, batch_size)
    print(f"Will process in {len(ranges)} batches of {batch_size} folders each\n")

    # Show first few ranges as examples
    print("Batch ranges:")
    for i, (skip, limit) in enumerate(ranges[:5], 1):
        end_folder = skip + limit
        print(
            f"  Batch {i:2d}: folders {skip + 1:4d}-{end_folder:4d} (skip={skip}, limit={limit})"
        )

    if len(ranges) > 5:
        print(f"  ... and {len(ranges) - 5} more batches")

    print("\n" + "=" * 60)
    print("Example usage:")

    # Example 1: Import first batch
    print(f"\n1. Import first batch (folders 1-{batch_size}):")
    print("results = await import_all_beatmaps(")
    print(f"    admin_token='{admin_token}',")
    print(f"    osu_songs_path=r'{osu_songs_path}',")
    print("    skip=0,")
    print(f"    limit={batch_size}")
    print(")")

    # Example 2: Import specific batch
    if len(ranges) > 1:
        skip, limit = ranges[1]  # Second batch
        end_folder = skip + limit
        print(f"\n2. Import second batch (folders {skip + 1}-{end_folder}):")
        print("results = await import_all_beatmaps(")
        print(f"    admin_token='{admin_token}',")
        print(f"    skip={skip},")
        print(f"    limit={limit}")
        print(")")

    print("\n" + "=" * 60)
    print("💡 Tips:")
    print("- Start with a small batch (limit=10) to test your setup")
    print("- Use skip and limit to resume from where you left off")
    print("- Monitor your server logs for any upload errors")
    print("- Now imports one song per folder (not per .osu file)")


async def resume_import_from_batch(
    batch_number: int,
    osu_songs_path: str = r"e:\Games\osu!\Songs",
    admin_token: str = "your_admin_token_here",
    batch_size: int = 20,
) -> None:
    """Resume importing from a specific batch number"""

    importer = OsuSongImporter(osu_songs_path=osu_songs_path)
    total_folders = importer.count_all_beatmap_folders()

    # Calculate skip value for the batch
    skip = (batch_number - 1) * batch_size

    if skip >= total_folders:
        print(f"❌ Batch {batch_number} is beyond total folders ({total_folders})")
        return

    limit = min(batch_size, total_folders - skip)
    end_folder = skip + limit

    print(f"Resuming from batch {batch_number}")
    print(f"Processing folders {skip + 1}-{end_folder} of {total_folders}")

    # Uncomment to actually run
    # results = await import_all_beatmaps(
    #     admin_token=admin_token,
    #     osu_songs_path=osu_songs_path,
    #     skip=skip,
    #     limit=limit
    # )
    # print(f"Batch {batch_number} completed!")

    # Example usage


if __name__ == "__main__":

    async def test_with_example_file():
        """Test the importer with the provided example file"""
        # Configure your osu Songs directory
        osu_songs_path = r"e:\Games\osu!\Songs"

        # Example beatmap folder and file
        folder_name = "15320 Hatsune Miku - Hatsune Miku no Tomadoi"
        filename = "Hatsune Miku - Hatsune Miku no Tomadoi (DJPop) [Confusion].osu"

        # Set your admin token here
        admin_token = "your_admin_token_here"  # Replace with actual token

        # Create importer with custom osu path
        importer = OsuSongImporter("http://localhost:8000", admin_token, osu_songs_path)

        # Build full path
        example_osu_path = importer.build_osu_file_path(folder_name, filename)

        if os.path.exists(example_osu_path):
            print(f"Testing with example file: {example_osu_path}")

            # Test metadata extraction only (without uploading)
            metadata = importer.extract_osu_metadata(example_osu_path)
            print("Extracted metadata:")
            for key, value in metadata.items():
                print(f"  {key}: {value}")

            # Test finding audio file
            audio_file = importer.find_audio_file(
                example_osu_path, metadata.get("audio_filename")
            )
            if audio_file:
                print(f"Found audio file: {audio_file}")

                # Test duration extraction
                duration = importer.get_audio_duration(audio_file)
                print(f"Duration: {duration} seconds")
            else:
                print("Audio file not found")

            # Test finding cover image
            cover_image = importer.find_cover_image(example_osu_path)
            if cover_image:
                print(f"Found cover image: {cover_image}")

            # Show available folders
            print("\nAvailable beatmap folders (first 5):")
            folders = importer.get_beatmap_folders()[:5]
            for folder in folders:
                print(f"  {folder}")

            print(
                f"\nTotal beatmap folders found: {len(importer.get_beatmap_folders())}"
            )

            # Show total folder count for pagination planning
            total_beatmap_folders = importer.count_all_beatmap_folders()
            print(f"Total beatmap folders found: {total_beatmap_folders}")
            if total_beatmap_folders > 50:
                print("💡 Tip: Use skip and limit parameters for batch importing:")
                print("   - First 10 folders: skip=0, limit=10")
                print("   - Folders 20-40: skip=20, limit=20")
                print(
                    f"   - Last 20 folders: skip={max(0, total_beatmap_folders - 20)}, limit=20"
                )

            # Uncomment below to actually upload (make sure to set your admin token)
            # result = await importer.import_from_osu_file(example_osu_path)
            # print(f"Upload result: {result}")
        else:
            print(f"Example file not found at: {example_osu_path}")
            print("Available beatmap folders:")
            folders = importer.get_beatmap_folders()
            for folder in folders[:10]:  # Show first 10 folders
                print(f"  {folder}")
            print("Please update the folder_name and filename variables above.")

    async def main():
        # Test with the example file first
        await test_with_example_file()

        # Additional Features:
        # await browse_beatmaps(r'e:\Games\osu!\Songs')
        # await paginated_import_example(
        #     osu_songs_path=r'e:\Games\osu!\Songs',
        #     admin_token='your_admin_token_here',
        #     batch_size=20
        # )
        # await resume_import_from_batch(
        #     batch_number=5,
        #     admin_token='your_admin_token_here'
        # )

        # Import Examples:
        # result = await import_from_beatmap_folder(
        #     folder_name='15320 Hatsune Miku - Hatsune Miku no Tomadoi',
        #     filename='Hatsune Miku - Hatsune Miku no Tomadoi (DJPop) [Confusion].osu',
        #     admin_token='your_admin_token_here'
        # )

        # result = await import_from_single_beatmap_folder(
        #     folder_name='15320 Hatsune Miku - Hatsune Miku no Tomadoi',
        #     admin_token='your_admin_token_here'
        # )

        # results = await import_all_beatmaps(
        #     admin_token='your_admin_token_here',
        #     skip=0,      # Skip first 0 folders
        #     limit=10     # Import only 10 folders (10 songs)
        # )

        # results = await import_all_beatmaps(
        #     admin_token="huoo-admin-super-secret-token-2024",
        #     skip=220,
        #     limit=25,
        #     server_url="http://localhost:8000",
        # )

        results = await import_all_beatmaps(
            admin_token="huoo-admin-super-secret-token-2024",
            filter="nanahira",
            server_url="http://localhost:8000",
        )
        for result in results:
            print(f"Folder: {result['folder']}, Result: {result['result']}")
        # Print total folders processed
        print(f"Total folders processed: {len(results)}")

    asyncio.run(main())
