CREATE TABLE payments (
    id              CHAR(32)     NOT NULL PRIMARY KEY,
    merchant_id     VARCHAR(64)  NOT NULL,
    idempotency_key VARCHAR(64)  NOT NULL,
    amount_minor    BIGINT       NOT NULL,
    currency        CHAR(3)      NOT NULL,
    reference       VARCHAR(140) NULL,
    status          VARCHAR(16)  NOT NULL,
    created_at      VARCHAR(20)  NOT NULL
);

CREATE INDEX idx_payments_idempotency_key ON payments (idempotency_key);
