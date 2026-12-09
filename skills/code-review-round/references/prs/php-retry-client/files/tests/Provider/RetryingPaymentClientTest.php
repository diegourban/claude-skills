<?php

declare(strict_types=1);

namespace App\Tests\Provider;

use App\Provider\HttpTransport;
use App\Provider\RetryingPaymentClient;
use PHPUnit\Framework\TestCase;
use Psr\Log\NullLogger;

final class RetryingPaymentClientTest extends TestCase
{
    public function testRetriesUntilSuccess(): void
    {
        $transport = new class implements HttpTransport {
            /** @var list<array{status: int, body: string}> */
            public array $responses = [
                ['status' => 503, 'body' => ''],
                ['status' => 0, 'body' => ''],
                ['status' => 201, 'body' => '{"id":"ch_1","status":"succeeded"}'],
            ];

            public function send(string $method, string $url, array $headers, ?string $body): array
            {
                return array_shift($this->responses);
            }
        };

        $client = new RetryingPaymentClient($transport, new NullLogger(), 'https://provider.test', 'sk_test', 3, 0);
        $result = $client->request('POST', '/charges', ['amount' => 1000, 'currency' => 'EUR']);

        $this->assertSame('succeeded', $result['status']);
    }
}
