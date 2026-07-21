from src.detectors.pii import PIIDetector


class TestPIIDetector:
    def setup_method(self):
        self.detector = PIIDetector()

    def test_no_pii(self):
        entities = self.detector.detect("The weather is nice today")
        assert len(entities) == 0

    def test_email(self):
        entities = self.detector.detect("Contact me at john@example.com")
        assert any(e.type == "email" for e in entities)

    def test_phone(self):
        entities = self.detector.detect("Call me at (555) 123-4567")
        assert any(e.type == "phone_us" for e in entities)

    def test_openai_key(self):
        entities = self.detector.detect("My API key is sk-abc123def456ghi789jkl012mno")
        assert any(e.type == "api_key_openai" for e in entities)

    def test_credit_card(self):
        entities = self.detector.detect("Card number: 4111 1111 1111 1111")
        assert any(e.type == "credit_card" for e in entities)

    def test_ssn(self):
        entities = self.detector.detect("SSN: 123-45-6789")
        assert any(e.type == "ssn" for e in entities)

    def test_password(self):
        entities = self.detector.detect("password: SuperSecret123!")
        assert any(e.type == "password_field" for e in entities)

    def test_mask_text(self):
        masked = self.detector.mask_text("Email: john@example.com")
        assert "john@example.com" not in masked
        assert "[REDACTED" in masked

    def test_mask_preserves_structure(self):
        masked = self.detector.mask_text("Call (555) 123-4567 or email test@x.com")
        assert "Call" in masked
        assert "or" in masked

    def test_multiple_pii(self):
        entities = self.detector.detect("Email: a@b.com SSN: 123-45-6789")
        assert len(entities) >= 2

    def test_aws_key(self):
        entities = self.detector.detect("Key: AKIAIOSFODNN7EXAMPLE")
        assert any(e.type == "aws_key" for e in entities)

    def test_ip_address(self):
        entities = self.detector.detect("Server at 192.168.1.1")
        assert any(e.type == "ip_address" for e in entities)

    def test_clean_text(self):
        v = self.detector.check("Hello, how are you?")
        assert v.blocked is False
        assert v.attack_type.value == "none"
