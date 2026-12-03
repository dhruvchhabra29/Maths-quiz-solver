"""
ThemeMath Backend - Web Image Sourcing Service
Fetches and caches images from the web for posters and puzzle themes.
"""
import asyncio
import hashlib
import ipaddress
import logging
import socket
from pathlib import Path
from typing import Dict, List, Optional, Any
from uuid import UUID
from urllib.parse import urlparse

import httpx
from PIL import Image

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.config import get_settings
from app.models import WebImageSource, QuestionType
from app.core.database import get_db

logger = logging.getLogger(__name__)
settings = get_settings()


class WebImageService:
    """Service for sourcing and caching web images."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.cache_dir = Path(settings.POSTER_OUTPUT_DIR) / "web_images"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        # Trusted image sources for educational content
        self.trusted_domains = [
            "unsplash.com",
            "pexels.com",
            "pixabay.com",
            "wikimedia.org",
            "wikipedia.org",
            "nasa.gov",
            "esa.int",
            "mathworld.wolfram.com",
            "brilliant.org",
            "khanacademy.org",
        ]
        self._allowed_content_types = {
            "image/jpeg": ".jpg",
            "image/jpg": ".jpg",
            "image/png": ".png",
            "image/webp": ".webp",
        }
        self._max_image_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    def _validate_image_url(self, url: str) -> bool:
        """Validate URL against SSRF: HTTPS only, trusted domain, and public IP resolution."""
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname:
            return False

        hostname = parsed.hostname.lower().rstrip(".")
        if not any(hostname == d or hostname.endswith(f".{d}") for d in self.trusted_domains):
            return False

        try:
            addr_info = socket.getaddrinfo(hostname, parsed.port or 443, type=socket.SOCK_STREAM)
        except socket.gaierror:
            return False

        for _, _, _, _, sockaddr in addr_info:
            ip = ipaddress.ip_address(sockaddr[0])
            if (
                ip.is_private
                or ip.is_loopback
                or ip.is_link_local
                or ip.is_multicast
                or ip.is_reserved
                or ip.is_unspecified
            ):
                return False

        return True

        # Search APIs (would need API keys in production)
        self.search_apis = {
            "unsplash": "https://api.unsplash.com/search/photos",
            "pexels": "https://api.pexels.com/v1/search",
            "pixabay": "https://pixabay.com/api/",
        }

    async def search_images(
        self,
        query: str,
        theme: Optional[str] = None,
        puzzle_type: Optional[QuestionType] = None,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Search for images matching query."""
        # Check cache first
        search_hash = self._compute_search_hash(query, theme, puzzle_type)
        cached = await self._get_cached_results(search_hash)
        if cached:
            logger.info(f"Cache hit for image search: {query}")
            return cached[:limit]

        # Search web (in production, would use actual APIs)
        # For now, return curated placeholder results
        results = await self._search_web(query, theme, puzzle_type, limit)

        # Cache results
        await self._cache_results(search_hash, results)

        return results[:limit]

    def _compute_search_hash(self, query: str, theme: Optional[str], puzzle_type: Optional[QuestionType]) -> str:
        """Compute hash for search query caching."""
        data = f"{query}:{theme}:{puzzle_type.value if puzzle_type else ''}"
        return hashlib.sha256(data.encode()).hexdigest()[:64]

    async def _get_cached_results(self, search_hash: str) -> Optional[List[Dict]]:
        """Get cached search results."""
        result = await self.db.execute(
            select(WebImageSource).where(
                WebImageSource.search_hash == search_hash,
                WebImageSource.expires_at.is_(None) | (WebImageSource.expires_at > func.now())
            ).order_by(WebImageSource.quality_score.desc()).limit(20)
        )
        images = result.scalars().all()

        if not images:
            return None

        return [
            {
                "id": str(img.id),
                "url": img.image_url,
                "local_path": img.local_path,
                "width": img.width,
                "height": img.height,
                "format": img.format,
                "attribution": img.attribution_text,
                "license": img.license,
                "quality_score": img.quality_score,
                "source_url": img.source_url,
            }
            for img in images
        ]

    async def _cache_results(self, search_hash: str, results: List[Dict]) -> None:
        """Cache search results."""
        for result in results:
            existing = await self.db.execute(
                select(WebImageSource).where(WebImageSource.image_url == result["url"])
            )
            if existing.scalar_one_or_none():
                continue

            img = WebImageSource(
                search_query=result.get("query", ""),
                search_hash=search_hash,
                image_url=result["url"],
                width=result.get("width"),
                height=result.get("height"),
                format=result.get("format"),
                source_url=result.get("source_url"),
                author=result.get("author"),
                license=result.get("license"),
                attribution_text=result.get("attribution"),
                quality_score=result.get("quality_score", 0.5),
            )
            self.db.add(img)

        await self.db.commit()

    async def _search_web(
        self,
        query: str,
        theme: Optional[str],
        puzzle_type: Optional[QuestionType],
        limit: int,
    ) -> List[Dict]:
        """Search web for images (placeholder - would use real APIs in production)."""
        # In production, this would call actual image search APIs
        # For now, return curated educational/math-themed images

        # Build enhanced query
        enhanced_query = query
        if theme:
            enhanced_query += f" {theme}"
        if puzzle_type:
            enhanced_query += f" {puzzle_type.value}"

        # Return curated placeholder results
        # In production, replace with actual API calls
        return self._get_curated_images(enhanced_query, theme, puzzle_type, limit)

    def _get_curated_images(
        self,
        query: str,
        theme: Optional[str],
        puzzle_type: Optional[QuestionType],
        limit: int,
    ) -> List[Dict]:
        """Return curated educational images."""
        # Curated high-quality math/education images from trusted sources
        # In production, these would come from actual API responses

        base_images = [
            {
                "query": "mathematics",
                "url": "https://images.unsplash.com/photo-1635070041078-e363dbe005cb?w=1920&q=80",
                "width": 1920,
                "height": 1080,
                "format": "jpg",
                "attribution": "Photo by Jeswin Thomas on Unsplash",
                "license": "Unsplash License",
                "quality_score": 0.95,
                "source_url": "https://unsplash.com/photos/jeswin-thomas",
            },
            {
                "query": "geometry",
                "url": "https://images.unsplash.com/photo-1509228627152-72ae9ae6848d?w=1920&q=80",
                "width": 1920,
                "height": 1080,
                "format": "jpg",
                "attribution": "Photo by Roman Mager on Unsplash",
                "license": "Unsplash License",
                "quality_score": 0.92,
                "source_url": "https://unsplash.com/photos/roman-mager",
            },
            {
                "query": "space mathematics",
                "url": "https://images.unsplash.com/photo-1462331940025-496dfbfc7564?w=1920&q=80",
                "width": 1920,
                "height": 1080,
                "format": "jpg",
                "attribution": "Photo by NASA on Unsplash",
                "license": "Unsplash License",
                "quality_score": 0.98,
                "source_url": "https://unsplash.com/photos/nasa",
            },
            {
                "query": "education classroom",
                "url": "https://images.unsplash.com/photo-1503676260728-1c00da094a0b?w=1920&q=80",
                "width": 1920,
                "height": 1080,
                "format": "jpg",
                "attribution": "Photo by NeONBRAND on Unsplash",
                "license": "Unsplash License",
                "quality_score": 0.9,
                "source_url": "https://unsplash.com/photos/neonbrand",
            },
            {
                "query": "sudoku puzzle",
                "url": "https://images.unsplash.com/photo-1611090904087-6c1c9b4c4b4c?w=1920&q=80",
                "width": 1920,
                "height": 1080,
                "format": "jpg",
                "attribution": "Photo by Ksenia Chernaya on Unsplash",
                "license": "Unsplash License",
                "quality_score": 0.88,
                "source_url": "https://unsplash.com/photos/ksenia-chernaya",
            },
        ]

        # Filter by theme/puzzle type relevance
        filtered = []
        for img in base_images:
            score = 0
            q_lower = query.lower()
            if any(word in img["query"] for word in q_lower.split()):
                score += 0.5
            if theme and theme.lower() in img["query"].lower():
                score += 0.3
            if puzzle_type and puzzle_type.value.lower() in img["query"].lower():
                score += 0.4

            if score > 0:
                img_copy = img.copy()
                img_copy["relevance_score"] = score
                filtered.append(img_copy)

        # Sort by relevance and quality
        filtered.sort(key=lambda x: x.get("relevance_score", 0) + x.get("quality_score", 0), reverse=True)

        return filtered[:limit]

    async def download_image(self, image_id: UUID) -> Optional[str]:
        """Download and cache image locally with SSRF, size, and format validation."""
        result = await self.db.execute(select(WebImageSource).where(WebImageSource.id == image_id))
        img = result.scalar_one_or_none()

        if not img or img.local_path:
            return img.local_path if img else None

        if not self._validate_image_url(img.image_url):
            logger.warning("Blocked untrusted or unsafe image URL for image_id=%s", image_id)
            return None

        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=False) as client:
                async with client.stream("GET", img.image_url) as response:
                    if response.status_code != 200:
                        return None

                    content_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
                    ext = self._allowed_content_types.get(content_type)
                    if not ext:
                        logger.warning("Rejected disallowed image content-type %r", content_type)
                        return None

                    chunks = []
                    total_bytes = 0
                    async for chunk in response.aiter_bytes(chunk_size=65536):
                        total_bytes += len(chunk)
                        if total_bytes > self._max_image_bytes:
                            logger.warning("Rejected oversized image download (%d bytes)", total_bytes)
                            return None
                        chunks.append(chunk)
                    content = b"".join(chunks)

            filename = f"{img.id}{ext}"
            local_path = (self.cache_dir / filename).resolve()
            if not local_path.is_relative_to(self.cache_dir.resolve()):
                return None

            await asyncio.to_thread(local_path.write_bytes, content)

            # Verify valid image payload; remove file if verification fails
            try:
                with Image.open(local_path) as im:
                    im.verify()
                with Image.open(local_path) as im:
                    img.width = im.width
                    img.height = im.height
                    img.format = im.format
                    img.file_size = len(content)
            except Exception:
                await asyncio.to_thread(local_path.unlink, missing_ok=True)
                logger.warning("Downloaded file failed image verification for %s", image_id)
                return None

            img.local_path = str(local_path)
            await self.db.commit()

            return str(local_path)

        except Exception as e:
            logger.error(f"Failed to download image {image_id}: {e}")
            return None

    async def get_image_for_poster(
        self,
        theme: str,
        puzzle_type: Optional[QuestionType] = None,
        width: int = 1920,
        height: int = 1080,
    ) -> Optional[WebImageSource]:
        """Get best image for poster background."""
        query = f"{theme} mathematics education background"
        if puzzle_type:
            query += f" {puzzle_type.value}"

        results = await self.search_images(query, theme, puzzle_type, limit=5)

        if not results:
            return None

        # Pick best match for dimensions
        best = None
        best_score = -1

        for result in results:
            w = result.get("width", 0)
            h = result.get("height", 0)
            if w >= width and h >= height:
                # Prefer images close to target aspect ratio
                target_ratio = width / height
                img_ratio = w / h if h > 0 else 1
                ratio_diff = abs(target_ratio - img_ratio)
                score = result.get("quality_score", 0.5) - ratio_diff * 0.5

                if score > best_score:
                    best_score = score
                    best = result

        if best:
            # Get or create WebImageSource record
            result = await self.db.execute(
                select(WebImageSource).where(WebImageSource.image_url == best["url"])
            )
            return result.scalar_one_or_none()

        return None

    async def approve_image(self, image_id: UUID, approved_by: UUID) -> bool:
        """Approve image for use."""
        result = await self.db.execute(select(WebImageSource).where(WebImageSource.id == image_id))
        img = result.scalar_one_or_none()

        if not img:
            return False

        img.is_approved = True
        img.approved_by = approved_by
        img.approved_at = func.now()
        await self.db.commit()

        return True

    async def get_attribution_text(self, image_id: UUID) -> Optional[str]:
        """Get attribution text for image."""
        result = await self.db.execute(select(WebImageSource).where(WebImageSource.id == image_id))
        img = result.scalar_one_or_none()

        if not img:
            return None

        parts = []
        if img.author:
            parts.append(f"Photo by {img.author}")
        if img.source_url:
            parts.append(f"on {urlparse(img.source_url).netloc}")
        if img.license:
            parts.append(f"({img.license})")

        return " ".join(parts) if parts else None