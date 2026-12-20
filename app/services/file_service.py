import asyncio
import hashlib
import uuid
from pathlib import Path

from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from google.oauth2.credentials import Credentials

from app.core.config import settings
from app.core.exceptions import DriveAPIError, ProcessingError
from app.core.utils import detect_file_type, sanitize_filename


class FileService:
    """Service for managing file downloads from Google Drive."""
    
    def __init__(self, credentials: Credentials):
        """
        Initialize service with Google credentials.
        
        Args:
            credentials: Valid Google Credentials object
        """
        self.drive_service = build('drive', 'v3', credentials=credentials)
        self.storage_dir = Path(settings.UPLOAD_DIR)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
    
    async def download_file(
        self, 
        file_id: str, 
        file_name: str,
        user_id: str
    ) -> tuple[str, int, str]:
        """
        Download a file from Google Drive.
        
        Args:
            file_id: Google Drive file ID
            file_name: Original file name
            user_id: User ID (for organizing storage)
        
        Returns:
            (local_path, file_size_bytes, file_hash_sha256)
        """
        try:
            # All Google Drive API calls are synchronous — run in a thread
            # to avoid blocking the asyncio event loop during downloads.
            return await asyncio.to_thread(
                self._download_file_sync, file_id, file_name, user_id
            )
        except DriveAPIError:
            raise
        except Exception as e:
            raise DriveAPIError(f"Failed to download file {file_id}: {str(e)}")

    def _download_file_sync(
        self, file_id: str, file_name: str, user_id: str
    ) -> tuple:
        """Synchronous download — called via asyncio.to_thread()."""
        user_dir = self.storage_dir / user_id
        user_dir.mkdir(parents=True, exist_ok=True)

        safe_name = sanitize_filename(file_name, default="download")
        unique_filename = f"{uuid.uuid4()}_{safe_name}"
        local_path = user_dir / unique_filename

        # Download file content directly — skip metadata pre-check
        # (metadata is already known from Classroom API, and the
        #  files().get() call fails for teacher-owned announcement files)
        request = self.drive_service.files().get_media(
            fileId=file_id, supportsAllDrives=True
        )

        try:
            # Stream straight to disk instead of buffering large files in RAM.
            with open(local_path, "wb") as f:
                downloader = MediaIoBaseDownload(f, request)
                done = False
                while not done:
                    _, done = downloader.next_chunk()
        except Exception:
            local_path.unlink(missing_ok=True)
            raise

        file_hash = self._calculate_hash(local_path)
        file_size = local_path.stat().st_size

        return str(local_path), file_size, file_hash
    
    async def get_file_metadata(self, file_id: str) -> dict:
        """
        Get file metadata from Google Drive.
        
        Returns:
            {
                "id": ...,
                "name": ...,
                "mimeType": ...,
                "size": ...,
                "webViewLink": ...
            }
        """
        try:
            return await asyncio.to_thread(
                lambda: self.drive_service.files().get(
                    fileId=file_id,
                    fields="id,name,mimeType,size,webViewLink,createdTime,modifiedTime",
                ).execute()
            )
        except Exception as e:
            raise DriveAPIError(f"Failed to get metadata for {file_id}: {str(e)}")
    
    def _calculate_hash(self, file_path: Path) -> str:
        """Calculate SHA-256 hash of a file."""
        with open(file_path, "rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest()
    
    @staticmethod
    def detect_file_type(mime_type: str, file_name: str) -> str:
        """Detect normalized file type. Delegates to shared utility."""
        return detect_file_type(mime_type, file_name)
    
    def delete_file(self, local_path: str) -> bool:
        """
        Delete a file from local storage.
        
        Returns:
            True if deleted, False if file didn't exist
        """
        try:
            path = Path(local_path)
            if path.exists():
                path.unlink()
                return True
            return False
        except Exception as e:
            raise ProcessingError(f"Failed to delete file {local_path}: {str(e)}")