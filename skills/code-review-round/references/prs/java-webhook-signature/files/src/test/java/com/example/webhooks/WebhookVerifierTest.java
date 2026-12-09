package com.example.webhooks;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class WebhookVerifierTest {

    private static final String SECRET = "whsec_test_only";
    private static final String TIMESTAMP = "1767225600";

    private final WebhookVerifier verifier = new WebhookVerifier(SECRET);

    @Test
    void acceptsValidSignature() {
        String body = "{\"type\":\"payment.captured\",\"id\":\"evt_1\"}";
        String header = "t=" + TIMESTAMP + ",v1=" + verifier.sign(TIMESTAMP + "." + body);
        assertTrue(verifier.verify(header, body));
    }

    @Test
    void rejectsTamperedBody() {
        String body = "{\"type\":\"payment.captured\",\"amount\":1000}";
        String header = "t=" + TIMESTAMP + ",v1=" + verifier.sign(TIMESTAMP + "." + body);
        assertTrue(verifier.verify(header, body));
    }

    @Test
    void rejectsWrongSecret() {
        String body = "{\"type\":\"payment.refunded\",\"id\":\"evt_2\"}";
        String foreign = new WebhookVerifier("some_other_secret").sign(TIMESTAMP + "." + body);
        assertFalse(verifier.verify("t=" + TIMESTAMP + ",v1=" + foreign, body));
    }
}
