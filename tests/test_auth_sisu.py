"""Tests for auth/sisu.py (Device Token and SISU authorization)."""

import pytest
import respx

from mc_xbox_dl.auth.signer import generate_keypair
from mc_xbox_dl.auth.sisu import authenticate_device, authorize_sisu
from mc_xbox_dl.config import XBL_DEVICE_AUTH_URL, XBL_SISU_AUTH_URL
from mc_xbox_dl.errors import AccessDeniedError
from mc_xbox_dl.http import HttpClient
from mc_xbox_dl.i18n import t

MOCK_JWT = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozG4ZupWpmD"
MOCK_JWE = (
    "eyJlbmMiOiJBMjU2R0NNIiwiYWxnIjoiZGlyIn0..iv_segment_123.ciphertext_segment_456.tag_segment_789"
)


@respx.mock
def test_authorize_sisu_401_action_signup_raises_friendly_error() -> None:
    respx.post(XBL_SISU_AUTH_URL).respond(
        401,
        json={
            "TitleToken": {"Token": MOCK_JWT},
            "UserToken": {"Token": MOCK_JWE},
            "AuthorizationTokens": {
                "http://accounts.xboxlive.com": {"Token": MOCK_JWT},
            },
            "WebPage": (
                "https://sisu.xboxlive.com:443/client/v68/0000000048183522/"
                "view/index.html?action=signup"
            ),
        },
    )

    private_key = generate_keypair()
    with HttpClient() as client:
        with pytest.raises(AccessDeniedError) as exc_info:
            authorize_sisu(client, "mock_access_token", "mock_device_token", private_key)

    message = str(exc_info.value)
    assert message == t("xerr_2148916233")
    assert MOCK_JWT not in message
    assert MOCK_JWE not in message


@respx.mock
def test_authorize_sisu_401_other_action_redacts_tokens() -> None:
    respx.post(XBL_SISU_AUTH_URL).respond(
        401,
        json={
            "TitleToken": {"Token": MOCK_JWT},
            "UserToken": {"Token": MOCK_JWE},
            "WebPage": "https://sisu.xboxlive.com/view/index.html?action=verify",
        },
    )

    private_key = generate_keypair()
    with HttpClient() as client:
        with pytest.raises(AccessDeniedError) as exc_info:
            authorize_sisu(client, "mock_access_token", "mock_device_token", private_key)

    message = str(exc_info.value)
    assert "HTTP 401" in message
    assert MOCK_JWT not in message
    assert MOCK_JWE not in message
    assert "***JWT***" in message


@respx.mock
def test_authorize_sisu_401_non_json_redacts_tokens() -> None:
    respx.post(XBL_SISU_AUTH_URL).respond(
        401,
        text=f"Unauthorized token={MOCK_JWT}",
    )

    private_key = generate_keypair()
    with HttpClient() as client:
        with pytest.raises(AccessDeniedError) as exc_info:
            authorize_sisu(client, "mock_access_token", "mock_device_token", private_key)

    message = str(exc_info.value)
    assert "HTTP 401" in message
    assert MOCK_JWT not in message


@respx.mock
def test_authenticate_device_error_redacts_tokens() -> None:
    respx.post(XBL_DEVICE_AUTH_URL).respond(
        401,
        text=f'{{"Token": "{MOCK_JWT}"}}',
    )

    private_key = generate_keypair()
    with HttpClient() as client:
        with pytest.raises(AccessDeniedError) as exc_info:
            authenticate_device(client, private_key)

    message = str(exc_info.value)
    assert "HTTP 401" in message
    assert MOCK_JWT not in message
    assert "***JWT***" in message
