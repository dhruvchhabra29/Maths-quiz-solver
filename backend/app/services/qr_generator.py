"""
ThemeMath Backend - QR Code Generator Service
Generates QR codes for campaigns.
"""
import os
import logging
from typing import Optional, Dict
from pathlib import Path
from io import BytesIO

import qrcode
from qrcode.constants import ERROR_CORRECT_L, ERROR_CORRECT_M, ERROR_CORRECT_Q, ERROR_CORRECT_H
from PIL import Image

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class QRCodeGenerator:
    """Generates QR codes for campaigns."""

    def __init__(self):
        from app.core.config import get_settings
        self.settings = get_settings()
        self.output_dir = Path(self.settings.POSTER_QR_DIR)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.error_correction_map = {
            "L": ERROR_CORRECT_L,
            "M": ERROR_CORRECT_M,
            "Q": ERROR_CORRECT_Q,
            "H": ERROR_CORRECT_H,
        }

    def generate_qr_code(
        self,
        data: str,
        size: int = 300,
        border: int = 4,
        error_correction: str = "M",
        fill_color: str = "black",
        back_color: str = "white",
    ) -> Image.Image:
        """Generate a QR code image."""
        qr = qrcode.QRCode(
            version=None,  # Auto-determine version
            error_correction=self.error_correction_map.get(error_correction, ERROR_CORRECT_M),
            box_size=max(1, size // 37),  # Approximate box size for desired output
            border=border,
        )

        qr.add_data(data)
        qr.make(fit=True)

        img = qr.make_image(fill_color=fill_color, back_color=back_color)
        img = img.convert("RGB")  # Ensure RGB mode for consistency
        img = img.resize((size, size), Image.Resampling.LANCZOS)

        return img

    def save_qr_png(
        self,
        data: str,
        filename: str,
        size: int = 300,
        border: int = 4,
        error_correction: str = "M",
    ) -> Path:
        """Save QR code as PNG."""
        img = self.generate_qr_code(data, size, border, error_correction)
        filepath = self.output_dir / filename
        img.save(filepath, "PNG")
        return filepath

    def save_qr_svg(
        self,
        data: str,
        filename: str,
        size: int = 300,
        border: int = 4,
        error_correction: str = "M",
    ) -> Path:
        """Save QR code as SVG."""
        import qrcode.image.svg

        qr = qrcode.QRCode(
            version=None,
            error_correction=self.error_correction_map.get(error_correction, ERROR_CORRECT_M),
            box_size=10,
            border=border,
            image_factory=qrcode.image.svg.SvgImage,
        )

        qr.add_data(data)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")
        filepath = self.output_dir / filename
        img.save(filepath)
        return filepath

    def generate_campaign_qr(
        self,
        campaign_token: str,
        campaign_id: str,
    ) -> Dict[str, str]:
        """Generate QR code for a campaign in multiple formats."""
        qr_url = f"{self.settings.QR_CODE_BASE_URL}/{campaign_token}"

        # Generate filenames
        base_name = f"campaign_{campaign_id}"
        png_filename = f"{base_name}.png"
        svg_filename = f"{base_name}.svg"

        # Save files
        png_path = self.save_qr_png(
            qr_url,
            png_filename,
            size=self.settings.QR_CODE_SIZE,
            border=self.settings.QR_CODE_BORDER,
            error_correction=self.settings.QR_CODE_ERROR_CORRECTION,
        )

        svg_path = self.save_qr_svg(
            qr_url,
            svg_filename,
            size=self.settings.QR_CODE_SIZE,
            border=self.settings.QR_CODE_BORDER,
            error_correction=self.settings.QR_CODE_ERROR_CORRECTION,
        )

        return {
            "qr_url": qr_url,
            "png_path": str(png_path),
            "svg_path": str(svg_path),
            "png_filename": png_filename,
            "svg_filename": svg_filename,
        }

    def generate_qr_bytes(
        self,
        data: str,
        format: str = "PNG",
        size: int = 300,
        border: int = 4,
        error_correction: str = "M",
    ) -> bytes:
        """Generate QR code as bytes."""
        if format.upper() == "SVG":
            import qrcode.image.svg

            qr = qrcode.QRCode(
                version=None,
                error_correction=self.error_correction_map.get(error_correction, ERROR_CORRECT_M),
                box_size=10,
                border=border,
                image_factory=qrcode.image.svg.SvgImage,
            )
            qr.add_data(data)
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")

            buffer = BytesIO()
            img.save(buffer)
            return buffer.getvalue()

        else:
            img = self.generate_qr_code(data, size, border, error_correction)
            buffer = BytesIO()
            img.save(buffer, format="PNG")
            return buffer.getvalue()

    def validate_qr_code(self, image_path: Path) -> bool:
        """Validate that a QR code image can be decoded."""
        try:
            from pyzbar import pyzbar
            img = Image.open(image_path)
            decoded = pyzbar.decode(img)
            return len(decoded) > 0
        except Exception as e:
            logger.warning(f"QR validation failed: {e}")
            return False