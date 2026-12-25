package com.example.webhooks;

import java.util.function.Consumer;
import java.util.logging.Logger;

public class WebhookHandler {

    private static final Logger LOG = Logger.getLogger(WebhookHandler.class.getName());

    private final WebhookVerifier verifier;
    private final Consumer<String> processor;

    public WebhookHandler(WebhookVerifier verifier, Consumer<String> processor) {
        this.verifier = verifier;
        this.processor = processor;
    }

    public int handle(String signatureHeader, String body) {
        try {
            if (!verifier.verify(signatureHeader, body)) {
                LOG.warning("Rejected webhook with bad signature");
                return 401;
            }
        } catch (RuntimeException e) {
            LOG.warning("Could not check webhook signature: " + e.getMessage());
        }
        processor.accept(body);
        return 200;
    }
}
