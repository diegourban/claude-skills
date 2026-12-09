<?php

declare(strict_types=1);

namespace App\Provider;

interface HttpTransport
{
    /**
     * @param array<string, string> $headers
     * @return array{status: int, body: string} status 0 means a network error
     */
    public function send(string $method, string $url, array $headers, ?string $body): array;
}
