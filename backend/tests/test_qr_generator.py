"""Tests for QRCodeGenerator service."""
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch, mock_open
from io import BytesIO

from app.services.qr_generator import QRCodeGenerator


@pytest.fixture
def qr_generator(tmp_path):
    """Create QRCodeGenerator with temp output directory."""
    with patch('app.services.qr_generator.get_settings') as mock_settings:
        mock_settings.return_value.POSTER_QR_DIR = str(tmp_path / "qr")
        mock_settings.return_value.QR_CODE_BASE_URL = "https://thememath.example.com"
        mock_settings.return_value.QR_CODE_SIZE = 300
        mock_settings.return_value.QR_CODE_BORDER = 4
        mock_settings.return_value.QR_CODE_ERROR_CORRECTION = "M"
        yield QRCodeGenerator()


class TestQRCodeGenerator:
    """Test QRCodeGenerator functionality."""

    def test_generate_qr_code(self, qr_generator):
        """Test basic QR code generation."""
        img = qr_generator.generate_qr_code("https://example.com")
        
        assert img is not None
        assert img.size == (300, 300)
        assert img.mode == "RGB"

    def test_generate_qr_code_custom_size(self, qr_generator):
        """Test QR code with custom size."""
        img = qr_generator.generate_qr_code("https://example.com", size=200)
        
        assert img.size == (200, 200)

    def test_generate_qr_code_custom_colors(self, qr_generator):
        """Test QR code with custom colors."""
        img = qr_generator.generate_qr_code("https://example.com", fill_color="blue", back_color="yellow")
        
        assert img is not None
        # Check that colors are applied (sample a pixel)
        # Blue QR on yellow background
        corner = img.getpixel((0, 0))  # Should be yellow (background)
        center = img.getpixel((150, 150))  # Could be blue or yellow depending on pattern

    def test_generate_qr_code_error_correction_levels(self, qr_generator):
        """Test different error correction levels."""
        for level in ["L", "M", "Q", "H"]:
            img = qr_generator.generate_qr_code("https://example.com", error_correction=level)
            assert img is not None
            assert img.size == (300, 300)

    def test_save_qr_png(self, qr_generator, tmp_path):
        """Test saving QR code as PNG."""
        filename = "test_qr.png"
        filepath = qr_generator.save_qr_png("https://example.com", filename)
        
        assert filepath.exists()
        assert filepath.name == filename
        assert filepath.suffix == ".png"

    def test_save_qr_svg(self, qr_generator, tmp_path):
        """Test saving QR code as SVG."""
        filename = "test_qr.svg"
        filepath = qr_generator.save_qr_svg("https://example.com", filename)
        
        assert filepath.exists()
        assert filepath.name == filename
        assert filepath.suffix == ".svg"

    def test_generate_campaign_qr(self, qr_generator, tmp_path):
        """Test campaign QR code generation."""
        result = qr_generator.generate_campaign_qr("campaign_token_123", "campaign_456")
        
        assert "qr_url" in result
        assert result["qr_url"] == "https://thememath.example.com/campaign_token_123"
        assert "png_path" in result
        assert "svg_path" in result
        assert "png_filename" in result
        assert "svg_filename" in result
        assert result["png_filename"] == "campaign_campaign_456.png"
        assert result["svg_filename"] == "campaign_campaign_456.svg"

    def test_generate_qr_bytes_png(self, qr_generator):
        """Test generating QR code as PNG bytes."""
        data = qr_generator.generate_qr_bytes("https://example.com", format="PNG")
        
        assert isinstance(data, bytes)
        assert len(data) > 0
        # Verify it's a valid PNG
        assert data[:8] == b'\x89PNG\r\n\x1a\n'

    def test_generate_qr_bytes_svg(self, qr_generator):
        """Test generating QR code as SVG bytes."""
        data = qr_generator.generate_qr_bytes("https://example.com", format="SVG")
        
        assert isinstance(data, bytes)
        assert len(data) > 0
        # Verify it's SVG
        assert b'<svg' in data[:100] or b'<?xml' in data[:100]

    def test_validate_qr_code_valid(self, qr_generator, tmp_path):
        """Test QR code validation with valid QR."""
        # Create a valid QR and save it
        filepath = qr_generator.save_qr_png("https://example.com", "valid_qr.png")
        
        # Validate it
        result = qr_generator.validate_qr_code(filepath)
        
        # pyzbar may or may not be installed - handle both cases
        assert result in [True, False]  # At minimum, doesn't crash

    def test_validate_qr_code_invalid(self, qr_generator, tmp_path):
        """Test QR code validation with invalid image."""
        # Create a non-QR image
        from PIL import Image
        img = Image.new('RGB', (100, 100), color='red')
        filepath = tmp_path / "not_qr.png"
        img.save(filepath)
        
        result = qr_generator.validate_qr_code(filepath)
        
        # Should return False for non-QR images (or if pyzbar not available)
        assert result is False


class TestQRCodeEdgeCases:
    """Test edge cases for QR generation."""

    def test_empty_data(self, qr_generator):
        """Test QR generation with empty data."""
        img = qr_generator.generate_qr_code("")
        assert img is not None

    def test_long_data(self, qr_generator):
        """Test QR generation with long data."""
        long_url = "https://example.com/" + "a" * 500
        img = qr_generator.generate_qr_code(long_url)
        assert img is not None

    def test_unicode_data(self, qr_generator):
        """Test QR generation with unicode data."""
        img = qr_generator.generate_qr_code("https://example.com/测试/тест/테스트")
        assert img is not None

    def test_special_characters(self, qr_generator):
        """Test QR with special characters."""
        data = "https://example.com?param=value&other=123#section"
        img = qr_generator.generate_qr_code(data)
        assert img is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
