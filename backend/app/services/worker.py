"""
ThemeMath Background Worker
Handles background jobs: AI question generation, poster rendering, cleanup tasks.
"""
import asyncio
import logging
import signal
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from app.core.database import async_session_maker
from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Shutdown event
shutdown_event = asyncio.Event()


def handle_signal(signum, frame):
    """Handle shutdown signals gracefully."""
    logger.info(f"Received signal {signum}, shutting down worker...")
    shutdown_event.set()


class BackgroundWorker:
    """Background worker for processing async tasks."""

    def __init__(self):
        self.running = False
        self.heartbeat = datetime.now(timezone.utc)

    async def start(self):
        """Start the worker loop."""
        self.running = not shutdown_event.is_set()
        logger.info("Background worker started")

        while self.running and not shutdown_event.is_set():
            try:
                self.heartbeat = datetime.now(timezone.utc)
                await self.process_jobs()
                await asyncio.sleep(5)
            except Exception as e:
                logger.error(f"Worker error: {e}")
                await asyncio.sleep(10)

        self.running = False
        logger.info("Background worker stopped")

    async def process_jobs(self):
        """Process pending background jobs."""
        # In production, this would query a job queue
        # For now, perform maintenance tasks
        await self.cleanup_temp_files()

    async def cleanup_temp_files(self, temp_dir: Optional[Path] = None):
        """Clean up temporary files older than retention period."""
        import os

        if temp_dir is None:
            temp_dir = Path("/tmp/thememath")
        if not temp_dir.exists():
            return

        cutoff = datetime.now(timezone.utc).timestamp() - (settings.TEMP_FILE_RETENTION_HOURS * 3600 if hasattr(settings, 'TEMP_FILE_RETENTION_HOURS') else 86400)

        for f in temp_dir.iterdir():
            if f.is_file() and f.stat().st_mtime < cutoff:
                try:
                    f.unlink()
                    logger.debug(f"Cleaned up temp file: {f}")
                except Exception as e:
                    logger.warning(f"Failed to clean up {f}: {e}")


async def main():
    """Main entry point for the worker."""
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    worker = BackgroundWorker()
    await worker.start()


if __name__ == "__main__":
    asyncio.run(main())