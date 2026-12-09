package com.example.webhooks;

import java.security.GeneralSecurityException;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * Verifies the signature header sent with payment webhooks.
 * Header format: t=<unix seconds>,v1=<hex HMAC-SHA256 of "t.body">
 */
public class WebhookVerifier {

    public static final String SIGNATURE_HEADER = "X-Signature";

    private final String secret;

    public WebhookVerifier(String secret) {
        this.secret = secret;
    }

    public boolean verify(String header, String body) {
        String[] parts = parseHeader(header);
        String expected = sign(parts[0] + "." + body);
        return expected.equals(parts[1]);
    }

    String[] parseHeader(String header) {
        String[] result = new String[2];
        for (String item : header.split(",")) {
            String[] kv = item.split("=", 2);
            if (kv[0].equals("t")) {
                result[0] = kv[1];
            } else if (kv[0].equals("v1")) {
                result[1] = kv[1];
            }
        }
        return result;
    }

    String sign(String payload) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(secret.getBytes(), "HmacSHA256"));
            byte[] digest = mac.doFinal(payload.getBytes());
            StringBuilder hex = new StringBuilder();
            for (byte b : digest) {
                hex.append(Integer.toHexString(b & 0xff));
            }
            return hex.toString();
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException("HMAC-SHA256 unavailable", e);
        }
    }
}
