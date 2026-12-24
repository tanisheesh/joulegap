"""Count primes with one or more processes. Used by the quick example in docs/USAGE.md."""

import argparse
from multiprocessing import Pool


def is_prime(number: int) -> bool:
    if number < 2:
        return False
    divisor = 2
    while divisor * divisor <= number:
        if number % divisor == 0:
            return False
        divisor += 1
    return True


def count_primes(bounds: tuple[int, int]) -> int:
    return sum(is_prime(number) for number in range(*bounds))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--limit", type=int, default=300_000)
    options = parser.parse_args()
    step = max(options.limit // 48, 1)
    chunks = [(low, min(low + step, options.limit)) for low in range(0, options.limit, step)]
    if options.workers == 1:
        total = sum(count_primes(chunk) for chunk in chunks)
    else:
        with Pool(options.workers) as pool:
            total = sum(pool.imap_unordered(count_primes, chunks))
    print(f"{total} primes below {options.limit}")


if __name__ == "__main__":
    main()
