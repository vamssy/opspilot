"""PII masking for logs (PRD §6.3)."""

from sme_api.util import mask_pii


def test_masks_phone_keeping_last_4():
    out = mask_pii("Customer phone is +971501234567 please call")
    assert "+971501234567" not in out
    assert "4567" in out


def test_masks_email_keeping_domain():
    out = mask_pii("reach me at fatima@example.ae")
    assert "fatima@example.ae" not in out
    assert "@example.ae" in out
    assert out.startswith("reach me at f")


def test_leaves_plain_text_untouched():
    assert mask_pii("2BR in Marina under 150k") == "2BR in Marina under 150k"
