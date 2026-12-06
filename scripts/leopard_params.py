"""Parameters and communication costs of LeOPaRd.

Without arguments this prints the 128-bit parameter table of the paper
(Table 4). Run it with Sage's Python, for example

    sage -python leopard_params.py                  # 128-bit table
    sage -python leopard_params.py --security 90    # 90-bit table (Table 5)
    sage -python leopard_params.py --batch 1 64     # with batches of 64 queries
    sage -python leopard_params.py -d 256           # ring degree 256

The columns are explained in README.md. All sizes are in KB.
"""

import argparse
import itertools
import logging
import sys

from sage.all import Integer, round, table

from leopard.hardness import TARGET_RHF, MLWEDimensions
from leopard.modulus import MODULUS_RULES
from leopard.parameters import check_parameters, find_parameters
from leopard.sizes import (DROPPED_BITS, LABRADOR_PROOF_KB, PROOF_SYSTEM, client_costs,
                           public_key_kb, server_costs)

LOG = logging.getLogger("leopard")

COLUMNS = [
    "mode", "Batch", "PRF", "kappa", "p", "d", "m", "ell", "h", "n_s", "n_c", "gamma",
    "s0", "s", "s1", "D", "logq", "PK",
    "S-offline/eval", "S-proof-type", "S-proof", "S-online (no pi)", "S-online (total)",
    "C-offline/eval", "C-proof-type", "C-proof", "C-online (no pi)", "C-online (total)",
]


def table_row(params, batch):
    """One row of the table. Online costs are per query, offline costs per evaluation."""
    pr = params
    server = server_costs(pr.log_q, pr.d, pr.m, pr.ell, pr.h, batch)
    client = client_costs(pr.log_q, pr.d, pr.m, pr.ell, pr.h, pr.n_c, batch)
    return [
        pr.mode, batch, pr.prf, pr.kappa, pr.p, pr.d, pr.m, pr.ell, pr.h, pr.n_s, pr.n_c,
        "N/A" if pr.gadget_base is None else pr.gadget_base,
        round(pr.s0, 2), round(pr.s, 1), round(pr.s1), DROPPED_BITS, pr.log_q,
        public_key_kb(pr.prf, pr.log_q, pr.d, pr.m, pr.n_s),
        server.offline_per_query, PROOF_SYSTEM, server.proof,
        round(server.online_without_proof / batch, 2), round(server.online_total / batch, 2),
        client.offline_per_query, PROOF_SYSTEM, client.proof,
        round(client.online_without_proof / batch, 2), round(client.online_total / batch, 2),
    ]


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--security", type=int, choices=sorted(TARGET_RHF), default=128,
                        help="target security level in bits (root Hermite factor 1.0045 or 1.0060)")
    parser.add_argument("--kappa", type=Integer, nargs="+", default=[16, 32, 64],
                        help="correctness parameter kappa, the error is 2^-kappa")
    parser.add_argument("--mode", nargs="+", choices=["POPRF", "OPRF"], default=["POPRF", "OPRF"],
                        help="partially oblivious (Q_max = 2^16) or fully oblivious (Q_max = 2^kappa)")
    parser.add_argument("--batch", type=Integer, nargs="+", default=[1],
                        help="number of queries per batch (LaBRADOR sizes are known for 1 and 64)")
    parser.add_argument("--prf", nargs="+", choices=["BP14", "BLMR13"], default=["BP14"],
                        help="PRF used for the message mapping H")
    parser.add_argument("-d", "--ring-degree", type=Integer, nargs="+", default=[64],
                        help="degree d of the ring Z[X]/(X^d + 1)")
    parser.add_argument("--modulus", choices=MODULUS_RULES, default="both",
                        help="both: q satisfies p_u <= 2^-kappa and the correctness lemma with the Gaussian bound (default), "
                             "uniqueness: only p_u <= 2^-kappa, the rule of the first version of the paper")
    parser.add_argument("-q", "--quiet", action="store_true", help="do not report progress")
    parser.add_argument("-v", "--verbose", action="store_true", help="also report every call to the lattice estimator")
    args = parser.parse_args(argv)
    unknown = sorted(set(args.batch) - set(LABRADOR_PROOF_KB))
    if unknown:
        parser.error(f"no LaBRADOR proof size for batch size {unknown}, known: {sorted(LABRADOR_PROOF_KB)}")
    # Sage integers everywhere, so that divisions are exact as in the original script.
    for name in ("kappa", "batch", "ring_degree"):
        setattr(args, name, [Integer(x) for x in getattr(args, name)])
    return args


def main(argv=None):
    args = parse_args(argv)
    level = logging.WARNING if args.quiet else logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(level=level, format="%(message)s", stream=sys.stderr)

    target_rhf = TARGET_RHF[args.security]
    dimensions = MLWEDimensions()
    rows = [COLUMNS]
    for mode, batch, kappa, prf, d in itertools.product(args.mode, args.batch, args.kappa, args.prf, args.ring_degree):
        LOG.info("%s, batch %s, kappa %s, %s, d = %s", mode, batch, kappa, prf, d)
        params = find_parameters(prf, mode, kappa, d, target_rhf, dimensions, rule=args.modulus)
        check_parameters(params, batch)
        rows.append(table_row(params, batch))
    print(table(rows))


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError) as error:
        sys.exit(f"error: {error}")
