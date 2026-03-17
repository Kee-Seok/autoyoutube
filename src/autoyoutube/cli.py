from __future__ import annotations

import argparse

from autoyoutube.config import configure_logging, load_settings
from autoyoutube.pipeline import AutoYouTubePipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Daily economy Shorts generator and YouTube uploader.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Generate one Shorts video.")
    run_parser.add_argument("--upload", action="store_true", help="Upload the generated video to YouTube.")

    subparsers.add_parser("auth-youtube", help="Run YouTube OAuth flow and save token.")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    settings = load_settings()
    configure_logging(settings.log_level)
    pipeline = AutoYouTubePipeline(settings)

    if args.command == "auth-youtube":
        pipeline.auth_youtube()
        return

    artifacts = pipeline.run(upload=args.upload)
    print(f"Video created: {artifacts.video_path}")
    if artifacts.upload_url:
        print(f"Uploaded: {artifacts.upload_url}")
