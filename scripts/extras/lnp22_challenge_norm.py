"""Estimate the challenge constant eta of LNP22 by sampling. Not used for the paper.

LNP22 needs a heuristic bound eta on ||sigma_{-1}(c^k) c^k||_1^(1/(2k)) for k = 32,
where the challenge c has coefficients in [-kappa, kappa]. The challenges here
are sampled with sigma_{-1}(c) = c, i.e. c = a_0 + sum_i a_i (X^i - X^(d-i)) for
0 < i < d/2, so the quantity is ||c^(2k)||_1^(1/(2k)). The estimate of eta is the
given quantile of the samples. Example:

    sage -python extras/lnp22_challenge_norm.py -d 64 --kappa 8 --seed 1 --output-dir out
"""

import argparse
import csv
import random
from pathlib import Path

from sage.all import ZZ, Integer, PolynomialRing, log, round


def random_challenge(ring, d, kappa):
    """c = a_0 + sum_{0 < i < d/2} a_i (X^i - X^(d-i)) with a_i uniform in [-kappa, kappa]."""
    x = ring.gen()
    a = [random.randint(-kappa, kappa) for _ in range(d // 2)]
    c = ring(a[0])
    for i in range(1, d // 2):
        c += a[i] * x**i - a[i] * x**(d - i)
    return c


def challenge_norm(c, k):
    """||c^(2k)||_1^(1/(2k)), which equals ||sigma_{-1}(c^k) c^k||_1^(1/(2k)) for these challenges."""
    coefficients = ((c**k) ** 2).lift().coefficients(sparse=False)
    return sum(abs(a) for a in coefficients) ** (Integer(1) / (2 * k))


def write_outputs(directory, samples, eta):
    """CSV of all samples sorted by norm, a scatter plot and a histogram of the norms."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    directory.mkdir(parents=True, exist_ok=True)
    with open(directory / "challenge_bound_eta.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["L1_norm", "challenge"])
        for norm, c in samples:
            writer.writerow([norm, str(c)])
        writer.writerow(["eta", round(eta, 3)])

    norms = [norm for norm, _ in samples]
    plt.figure(figsize=(10, 6))
    plt.scatter(norms, range(len(norms)), color="blue", marker=".")
    plt.xlabel("L1 norm")
    plt.ylabel("sample, sorted by norm")
    plt.grid(True)
    plt.savefig(directory / "challenge_L1_norms.png")
    plt.close()

    plt.figure(figsize=(10, 6))
    plt.hist(norms, bins=160, density=True, alpha=0.6, color="g")
    plt.xlabel("L1 norm")
    plt.ylabel("probability density")
    plt.grid(True)
    plt.savefig(directory / "challenge_density_L1_norms.png")
    plt.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-d", "--ring-degree", type=int, default=64)
    parser.add_argument("--kappa", type=int, default=8, help="challenge coefficients are in [-kappa, kappa]")
    parser.add_argument("-k", type=int, default=32)
    parser.add_argument("--samples", type=int, default=1000)
    parser.add_argument("--quantile", type=float, default=0.99)
    parser.add_argument("--seed", type=int, help="seed for Python's random module")
    parser.add_argument("--output-dir", type=Path, help="write a CSV of the samples and two plots here")
    args = parser.parse_args(argv)

    if args.seed is not None:
        random.seed(args.seed)
    d = args.ring_degree
    R = PolynomialRing(ZZ, "X")
    ring = R.quotient(R.gen() ** d + 1, "Xbar")

    samples = []
    for _ in range(args.samples):
        c = random_challenge(ring, d, args.kappa)
        samples.append((round(challenge_norm(c, args.k), 3), c))
    samples.sort(key=lambda sample: sample[0])
    eta = samples[int(args.quantile * args.samples)][0]

    print("log2 of the challenge space:", round(log((2 * args.kappa + 1) ** (Integer(d) / 2), 2), 3))
    print("samples:", args.samples, " quantile:", args.quantile)
    print("eta:", round(eta, 3))
    if args.output_dir:
        write_outputs(args.output_dir, samples, eta)
        print("wrote the samples and two plots to", args.output_dir)


if __name__ == "__main__":
    main()
