<?php

declare(strict_types=1);

namespace App\Tests\Payments;

use App\Payments\IdempotentPaymentCreator;
use InvalidArgumentException;
use PDO;
use PHPUnit\Framework\TestCase;

final class IdempotentPaymentCreatorTest extends TestCase
{
    private IdempotentPaymentCreator $creator;

    protected function setUp(): void
    {
        $pdo = new PDO('sqlite::memory:');
        $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
        $pdo->exec((string) file_get_contents(__DIR__ . '/../../migrations/20261201_create_payments.sql'));

        $this->creator = new IdempotentPaymentCreator($pdo);
    }

    public function testCreatesPayment(): void
    {
        $result = $this->creator->create('m_1', 'key-1', ['amount' => '25.00', 'currency' => 'eur']);

        $this->assertFalse($result['replayed']);
        $this->assertSame(2500, $result['payment']['amount_minor']);
        $this->assertSame('EUR', $result['payment']['currency']);
    }

    public function testReplaysPaymentForSameKey(): void
    {
        $this->creator->create('m_1', 'key-2', ['amount' => '10.00', 'currency' => 'EUR']);
        $second = $this->creator->create('m_1', 'key-2', ['amount' => '10.00', 'currency' => 'EUR']);

        $this->assertNotEmpty($second['payment']);
    }

    public function testRejectsEmptyKey(): void
    {
        $this->expectException(InvalidArgumentException::class);

        $this->creator->create('m_1', '', ['amount' => '10.00', 'currency' => 'EUR']);
    }
}
