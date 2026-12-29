import logging
from typing import Protocol

import httpx

from intibak_api.config import Settings
from intibak_api.net.safe_url import assert_safe_outbound_url

logger = logging.getLogger(__name__)

VERIFY_URLS = {
    "turnstile": "https://challenges.cloudflare.com/turnstile/v0/siteverify",
    "hcaptcha": "https://api.hcaptcha.com/siteverify",
}


class CaptchaVerifier(Protocol):
    def verify(self, token: str | None, remote_ip: str | None) -> bool: ...


class NoCaptchaVerifier:
    def verify(self, token: str | None, remote_ip: str | None) -> bool:
        return True


class SiteverifyCaptchaVerifier:
    """Turnstile and hCaptcha share the same siteverify contract. Fails closed."""

    def __init__(self, url: str, secret: str, client: httpx.Client | None = None) -> None:
        self._url = assert_safe_outbound_url(
            url,
            allowed_hosts=frozenset(
                {"challenges.cloudflare.com", "api.hcaptcha.com"},
            ),
        )
        self._secret = secret
        self._client = client or httpx.Client(timeout=5.0, follow_redirects=False)

    def verify(self, token: str | None, remote_ip: str | None) -> bool:
        if not token:
            return False
        data = {"secret": self._secret, "response": token}
        if remote_ip:
            data["remoteip"] = remote_ip
        try:
            response = self._client.post(self._url, data=data)
            response.raise_for_status()
            return response.json().get("success") is True
        except (httpx.HTTPError, ValueError):
            logger.warning("Captcha verification request failed")
            return False


def create_captcha_verifier(settings: Settings) -> CaptchaVerifier:
    if settings.captcha_provider == "none":
        return NoCaptchaVerifier()
    if not settings.captcha_secret_key:
        raise ValueError("CAPTCHA_SECRET_KEY is required when CAPTCHA_PROVIDER is set")
    return SiteverifyCaptchaVerifier(
        VERIFY_URLS[settings.captcha_provider],
        settings.captcha_secret_key,
    )
