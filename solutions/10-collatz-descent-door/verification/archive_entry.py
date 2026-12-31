"""Archive-entry witness, version 10.

Sample odd starts above the verified archive B = 2e12 and count raw
steps until the orbit enters the archive (x <= B), where the verdict
is already known. Seed fixed; reruns reproduce the table.
"""
import random
import statistics

B = 2_000_000_000_000


def main():
    random.seed(20261231)
    for lo, hi, label in [(B, 3_000_000_000_000, "2-3T"),
                          (B, 10_000_000_000_000, "2-10T"),
                          (10_000_000_000_000, 100_000_000_000_000, "10-100T")]:
        steps = []
        for _ in range(200_000):
            n = random.randrange(lo // 2, hi // 2) * 2 + 1
            x, s = n, 0
            while x > B:
                x = x // 2 if x % 2 == 0 else 3 * x + 1
                s += 1
            steps.append(s)
        steps.sort()
        print(label, "mean", round(statistics.mean(steps), 2),
              "p99", steps[int(0.99 * len(steps))], "max", steps[-1])


if __name__ == "__main__":
    main()
