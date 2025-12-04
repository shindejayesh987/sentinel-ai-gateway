from app.utils.logging import mask_pii

def test_mask_email():
    text = "Contact me at test@example.com please"
    masked = mask_pii(text)
    assert "test@example.com" not in masked
    assert "[REDACTED_EMAIL]" in masked

def test_mask_long_digits():
    # 16 digits
    text = "My card is 4111111111111111"
    masked = mask_pii(text)
    assert "4111111111111111" not in masked
    assert "[REDACTED_NUMBER]" in masked

def test_mask_no_pii():
    text = "Just a normal message"
    masked = mask_pii(text)
    assert masked == text
