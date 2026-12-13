"""Tests for EmailService."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch, mock_open
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.services.email_service import EmailService, EMAIL_TEMPLATES


@pytest.fixture
def email_service():
    """Create EmailService with mocked settings."""
    with patch('app.services.email_service.get_settings') as mock_settings:
        mock_settings.return_value.SMTP_HOST = "smtp.example.com"
        mock_settings.return_value.SMTP_PORT = 587
        mock_settings.return_value.SMTP_USERNAME = "test@example.com"
        mock_settings.return_value.SMTP_PASSWORD = "password123"
        mock_settings.return_value.SMTP_USE_TLS = True
        mock_settings.return_value.SMTP_USE_SSL = False
        mock_settings.return_value.EMAIL_FROM = "noreply@thememath.example.com"
        mock_settings.return_value.EMAIL_FROM_NAME = "ThemeMath"
        mock_settings.return_value.INSTITUTION_NAME = "Test University"
        mock_settings.return_value.INSTITUTION_CONTACT_EMAIL = "support@thememath.example.com"
        
        service = EmailService()
        return service


class TestEmailService:
    """Test EmailService functionality."""

    def test_templates_exist(self):
        """Test that all required templates exist."""
        assert "otp" in EMAIL_TEMPLATES
        assert "submission_confirmation" in EMAIL_TEMPLATES
        assert "results_notification" in EMAIL_TEMPLATES

    def test_otp_template_contains_placeholders(self):
        """Test OTP template has required placeholders."""
        template = EMAIL_TEMPLATES["otp"]
        assert "{{ otp }}" in template
        assert "{{ expiry_minutes }}" in template
        assert "{{ institution_name }}" in template
        assert "{{ contact_email }}" in template

    def test_submission_template_contains_placeholders(self):
        """Test submission confirmation template."""
        template = EMAIL_TEMPLATES["submission_confirmation"]
        assert "{{ student_name }}" in template
        assert "{{ campaign_title }}" in template
        assert "{{ submission_time }}" in template
        assert "{{ institution_name }}" in template
        assert "{{ contact_email }}" in template

    def test_results_template_contains_placeholders(self):
        """Test results notification template."""
        template = EMAIL_TEMPLATES["results_notification"]
        assert "{{ student_name }}" in template
        assert "{{ campaign_title }}" in template
        assert "{{ score }}" in template
        assert "{{ max_score }}" in template
        assert "{{ percentage }}" in template
        assert "{{ institution_name }}" in template
        assert "{{ contact_email }}" in template

    @pytest.mark.asyncio
    async def test_send_email_no_smtp_config(self, email_service):
        """Test send_email returns False when SMTP not configured."""
        email_service.smtp_host = None
        
        result = await email_service.send_email(
            to_email="test@example.com",
            subject="Test",
            template_name="otp",
            template_data={"otp": "123456", "expiry_minutes": 10}
        )
        
        assert result is False

    @pytest.mark.asyncio
    async def test_send_otp_email(self, email_service):
        """Test sending OTP email."""
        with patch.object(email_service, 'send_email', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = True
            
            result = await email_service.send_otp_email("student@university.edu", "123456", 10)
            
            assert result is True
            mock_send.assert_called_once()
            call_args = mock_send.call_args
            assert call_args.kwargs["to_email"] == "student@university.edu"
            assert "123456" in call_args.kwargs["subject"]
            assert call_args.kwargs["template_name"] == "otp"
            assert call_args.kwargs["template_data"]["otp"] == "123456"
            assert call_args.kwargs["template_data"]["expiry_minutes"] == 10

    @pytest.mark.asyncio
    async def test_send_submission_confirmation(self, email_service):
        """Test sending submission confirmation."""
        with patch.object(email_service, 'send_email', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = True
            
            result = await email_service.send_submission_confirmation(
                to_email="student@university.edu",
                student_name="Alice",
                campaign_title="Space Math Challenge",
                submission_time="2024-01-15 14:30:00"
            )
            
            assert result is True
            mock_send.assert_called_once()
            call_args = mock_send.call_args
            assert call_args.kwargs["template_name"] == "submission_confirmation"
            assert call_args.kwargs["template_data"]["student_name"] == "Alice"
            assert call_args.kwargs["template_data"]["campaign_title"] == "Space Math Challenge"

    @pytest.mark.asyncio
    async def test_send_results_notification(self, email_service):
        """Test sending results notification."""
        with patch.object(email_service, 'send_email', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = True
            
            result = await email_service.send_results_notification(
                to_email="student@university.edu",
                student_name="Alice",
                campaign_title="Space Math Challenge",
                score=85,
                max_score=100,
                percentage=85.0
            )
            
            assert result is True
            mock_send.assert_called_once()
            call_args = mock_send.call_args
            assert call_args.kwargs["template_name"] == "results_notification"
            assert call_args.kwargs["template_data"]["score"] == 85
            assert call_args.kwargs["template_data"]["max_score"] == 100
            assert call_args.kwargs["template_data"]["percentage"] == 85.0

    @pytest.mark.asyncio
    async def test_test_connection_success(self, email_service):
        """Test SMTP connection test success."""
        with patch('aiosmtplib.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.return_value = MagicMock()
            
            result = await email_service.test_connection()
            
            assert result is True
            mock_connect.assert_called_once()

    @pytest.mark.asyncio
    async def test_test_connection_failure(self, email_service):
        """Test SMTP connection test failure."""
        with patch('aiosmtplib.connect', new_callable=AsyncMock) as mock_connect:
            mock_connect.side_effect = Exception("Connection refused")
            
            result = await email_service.test_connection()
            
            assert result is False

    @pytest.mark.asyncio
    async def test_test_connection_no_smtp(self, email_service):
        """Test connection test without SMTP config."""
        email_service.smtp_host = None
        
        result = await email_service.test_connection()
        
        assert result is False

    @pytest.mark.asyncio
    async def test_send_email_ssl(self, email_service):
        """Test sending email with SSL."""
        email_service.smtp_use_ssl = True
        email_service.smtp_use_tls = False
        
        with patch('aiosmtplib.send', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = None
            
            result = await email_service.send_email(
                to_email="test@example.com",
                subject="Test",
                template_name="otp",
                template_data={"otp": "123456", "expiry_minutes": 10}
            )
            
            assert result is True
            mock_send.assert_called_once()
            # Check use_tls=True was passed for SSL
            call_kwargs = mock_send.call_args.kwargs
            assert call_kwargs["use_tls"] is True

    @pytest.mark.asyncio
    async def test_send_email_tls(self, email_service):
        """Test sending email with STARTTLS."""
        email_service.smtp_use_ssl = False
        email_service.smtp_use_tls = True
        
        with patch('aiosmtplib.send', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = None
            
            result = await email_service.send_email(
                to_email="test@example.com",
                subject="Test",
                template_name="otp",
                template_data={"otp": "123456", "expiry_minutes": 10}
            )
            
            assert result is True
            call_kwargs = mock_send.call_args.kwargs
            assert call_kwargs["start_tls"] is True

    @pytest.mark.asyncio
    async def test_send_email_plain(self, email_service):
        """Test sending email without TLS/SSL."""
        email_service.smtp_use_ssl = False
        email_service.smtp_use_tls = False
        
        with patch('aiosmtplib.send', new_callable=AsyncMock) as mock_send:
            mock_send.return_value = None
            
            result = await email_service.send_email(
                to_email="test@example.com",
                subject="Test",
                template_name="otp",
                template_data={"otp": "123456", "expiry_minutes": 10}
            )
            
            assert result is True
            call_kwargs = mock_send.call_args.kwargs
            assert "use_tls" not in call_kwargs or call_kwargs.get("use_tls") is not True
            assert "start_tls" not in call_kwargs or call_kwargs.get("start_tls") is not True


class TestEmailServiceEdgeCases:
    """Test edge cases for EmailService."""

    @pytest.mark.asyncio
    async def test_send_email_render_error(self, email_service):
        """Test handling of template render errors."""
        with patch.object(email_service.template_env, 'get_template') as mock_get:
            mock_get.side_effect = Exception("Template not found")
            
            result = await email_service.send_email(
                to_email="test@example.com",
                subject="Test",
                template_name="nonexistent",
                template_data={}
            )
            
            assert result is False

    @pytest.mark.asyncio
    async def test_send_email_smtp_error(self, email_service):
        """Test handling of SMTP send errors."""
        with patch('aiosmtplib.send', new_callable=AsyncMock) as mock_send:
            mock_send.side_effect = Exception("SMTP error")
            
            result = await email_service.send_email(
                to_email="test@example.com",
                subject="Test",
                template_name="otp",
                template_data={"otp": "123456", "expiry_minutes": 10}
            )
            
            assert result is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
