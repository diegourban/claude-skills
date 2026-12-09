<?php

declare(strict_types=1);

namespace App\Provider;

use Psr\Log\LoggerInterface;
use RuntimeException;

final class RetryingPaymentClient
{
    public function __construct(
        private HttpTransport $transport,
        private LoggerInterface $logger,
        private string $baseUrl,
        private string $apiKey,
        private int $maxAttempts = 3,
        private int $baseDelayMs = 200,
    ) {
    }

    /**
     * @param array<string, mixed>|null $payload
     * @return array<string, mixed>
     */
    public function request(string $method, string $path, ?array $payload = null): array
    {
        $headers = [
            'Authorization' => 'Bearer ' . $this->apiKey,
            'Content-Type' => 'application/json',
            'Accept' => 'application/json',
        ];
        $body = $payload === null ? null : json_encode($payload, JSON_THROW_ON_ERROR);
        $delay = $this->baseDelayMs;
        $attempt = 0;

        while (true) {
            $attempt++;
            $response = $this->transport->send($method, $this->baseUrl . $path, $headers, $body);

            if ($response['status'] >= 200 && $response['status'] < 300) {
                return json_decode($response['body'], true, 512, JSON_THROW_ON_ERROR);
            }

            $this->logger->warning('Payment provider call failed', [
                'method' => $method,
                'path' => $path,
                'status' => $response['status'],
                'attempt' => $attempt,
                'headers' => $headers,
            ]);

            if ($attempt >= $this->maxAttempts || !$this->isRetryable($response['status'])) {
                throw new RuntimeException(sprintf(
                    'Payment provider returned %d after %d attempt(s)',
                    $response['status'],
                    $attempt
                ));
            }

            sleep($delay);
            $delay = min($delay * 2, 5000);
        }
    }

    private function isRetryable(int $status): bool
    {
        return $status === 0 || $status >= 400;
    }
}
