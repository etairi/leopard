"""Gaussian widths for the MLWE-PRF-RU assumption (Section 3).

Tabulates the widths of Theorem 2 for several choices of
its free parameters delta, eta and eps_p, with N, d and h fixed. Run it with
Sage's Python, for example

    sage -python mlwe_prf_ru_widths.py
    sage -python mlwe_prf_ru_widths.py --kappa 32 --delta 1 --eta 1/2 1/4

Numbers of at least 10000 are printed as powers of two. The last column says
which condition determines s: the ratio to s0 (Equation (3)) or the lower
bound in terms of eps_p (Equation (5)).
"""

import argparse
import itertools

from sage.all import QQ, Integer, log, round, table
from sage.rings.integer import Integer as SageInteger
from sage.rings.rational import Rational
from sage.rings.real_mpfr import RealNumber

from leopard.widths import gaussian_widths, max_queries_per_input

COLUMNS = ["N", "Qx", "eta", "delta", "eps_p", "s0", "s", "s1bar", "s1B", "s1", "s from"]


def compact(x):
    """Numbers >= 10000 as 2^{log2 x}, other non-integers rounded to two decimals."""
    if isinstance(x, (SageInteger, Rational, RealNumber)) and x >= 10000:
        return f"2^{{{round(log(x, 2), 2)}}}"
    if isinstance(x, (Rational, RealNumber)) and x > 1:
        return round(x, 2)
    return x


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--kappa", type=Integer, nargs="+", default=[0, 16, 32, 64],
                        help="Q_max = 2^kappa in the OPRF mode")
    parser.add_argument("--mode", choices=["POPRF", "OPRF"], default="OPRF")
    parser.add_argument("--delta", type=QQ, nargs="+", default=["1", "1/2", "1/4", "1/8"])
    parser.add_argument("--eta", type=QQ, nargs="+", default=["1", "1/2", "1/4", "1/8"])
    parser.add_argument("--eps-p", type=QQ, nargs="+", default=["1/100"])
    parser.add_argument("-N", type=Integer, default=50, help="rows of the MLWE matrix, m + ell")
    parser.add_argument("-d", "--ring-degree", type=Integer, default=64)
    parser.add_argument("--h", type=Integer, default=1, help="rows of the client's matrix R")
    args = parser.parse_args(argv)
    # argparse does not apply ``type`` to defaults that are not strings.
    for name in ("kappa", "delta", "eta", "eps_p"):
        setattr(args, name, [QQ(x) if name != "kappa" else Integer(x) for x in getattr(args, name)])
    return args


def main(argv=None):
    args = parse_args(argv)
    N, d, h = Integer(args.N), Integer(args.ring_degree), Integer(args.h)
    rows = [COLUMNS]
    for kappa, delta, eta, eps_p in itertools.product(args.kappa, args.delta, args.eta, args.eps_p):
        q_max = max_queries_per_input(args.mode, kappa)
        w = gaussian_widths(q_max, d, N, h, delta=delta, eta=eta, eps_p=eps_p)
        rows.append([N, q_max, round(eta, 2), round(delta, 2), round(eps_p, 2),
                     w.s0, w.s, w.s1_bar, w.s1_B, w.s1,
                     "eps_p bound" if w.s_from_eps_p_bound else "s0 ratio"])
    print(table([[compact(x) for x in row] for row in rows]))


if __name__ == "__main__":
    main()
