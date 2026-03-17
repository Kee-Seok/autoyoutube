from __future__ import annotations

from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from autoyoutube.config import Settings
from autoyoutube.models import ScriptPackage


SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


class YouTubeUploader:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.credentials = None

    def ensure_authenticated(self) -> None:
        if not self.settings.youtube_client_secrets:
            raise ValueError("YOUTUBE_CLIENT_SECRETS is not configured.")
        if not self.settings.youtube_token_file:
            raise ValueError("YOUTUBE_TOKEN_FILE is not configured.")

        creds = None
        if self.settings.youtube_token_file.exists():
            creds = Credentials.from_authorized_user_file(str(self.settings.youtube_token_file), SCOPES)
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        if not creds or not creds.valid:
            flow = InstalledAppFlow.from_client_secrets_file(str(self.settings.youtube_client_secrets), SCOPES)
            creds = flow.run_local_server(port=0)
            self.settings.youtube_token_file.write_text(creds.to_json(), encoding="utf-8")
        self.credentials = creds

    def upload(self, video_path: Path, package: ScriptPackage) -> str:
        if not self.credentials:
            self.ensure_authenticated()
        youtube = build("youtube", "v3", credentials=self.credentials)
        description = self._build_description(package)
        request = youtube.videos().insert(
            part="snippet,status",
            body={
                "snippet": {
                    "title": package.title[:100],
                    "description": description[:5000],
                    "tags": [tag.lstrip("#") for tag in package.tags][:15],
                    "categoryId": self.settings.youtube_category_id,
                },
                "status": {
                    "privacyStatus": self.settings.youtube_privacy_status,
                    "selfDeclaredMadeForKids": False,
                },
            },
            media_body=MediaFileUpload(str(video_path), chunksize=-1, resumable=True),
        )
        response = None
        while response is None:
            _, response = request.next_chunk()
        video_id = response["id"]
        return f"https://www.youtube.com/watch?v={video_id}"

    def _build_description(self, package: ScriptPackage) -> str:
        source_lines = "\n".join(f"- {source}" for source in package.sources_to_credit)
        return (
            f"{package.description}\n\n"
            f"{package.disclaimer}\n\n"
            "Sources\n"
            f"{source_lines}\n\n"
            "This short was generated automatically from daily market data and trusted news feeds."
        )
