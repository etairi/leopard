"""Size of an LNP22 proof, as an alternative to LaBRADOR. Not used for the paper.

Adapted from proving_mlwe_sample.sage of [LNP22] (github.com/khanhcrypto/LBZKP,
fetched into deps/lbzkp by fetch_deps.sh), which computes the proof size for
knowledge of an MLWE sample (Section 6.2 of [LNP22]). That code is
Copyright (c) 2022 khalvador and MIT licensed, see extras/LICENSE-LBZKP.
The changes are:

* the modulus, the ring degree and the message lengths are inputs,
* the MLWE rank of the commitment randomness comes from the table of
  data/mlwe_dimensions.csv at log q = 80, plus 39 dimensions per bit of log q,
* the challenge constants kappa and eta depend on d (see lnp22_challenge_norm.py).

The original parameter scripts compared this estimate with LaBRADOR, but the
comparison was switched off, and the paper uses LaBRADOR. Example:

    sage -python extras/lnp22_proof_size.py -d 64 --log-q 44 --ajtai 120 --binary 120
"""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

from sage.all import RR, Integer, ceil, divisors, exp, is_even, is_prime, log, round, sqrt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # for the leopard package
from leopard.hardness import MLWEDimensions, msis_root_hermite_factor  # noqa: E402

TARGET_RHF = RR("1.0045")
SECURITY = 128

#: Challenges c have coefficients in [-kappa, kappa], and eta bounds
#: ||sigma_{-1}(c^k) c^k||_1^(1/(2k)) for k = 32 (heuristically).
CHALLENGE_CONSTANTS = {256: (2, 59), 128: (2, 59), 64: (8, 138)}

#: Dimensions added per bit of log q when extrapolating from the table entry at log q = 80.
LWE_DIMENSION_STEP = {RR("1.0070"): 25, RR("1.0045"): 39, RR("1.00427"): RR("40.5")}


def extrapolated_mlwe_rank(dimensions, target_rhf, d, log_q, noise=1):
    """MLWE rank from the table entry at log q = 80, or 2^20 if there is none."""
    key = (round(target_rhf, 5), 80, noise)
    step = LWE_DIMENSION_STEP.get(round(target_rhf, 5))
    if step is None or key not in dimensions.table["uniform"]:
        return 2**20
    return int(ceil((dimensions.table["uniform"][key] + (log_q - 80) * step) / d))


@dataclass
class LNP22Proof:
    q: object                # proof system modulus (prime)
    gamma: object            # low-order bits of w that are dropped
    D: object                # low-order bits of t_A that are dropped
    n: object                # MSIS rank
    mlwe: object             # MLWE rank
    m2: object               # length of the randomness s2
    stdev1: object
    stdev2: object
    stdeve: object
    repetition_rate: object
    log_soundness_error: object
    msis_rhf: object
    full_size: object        # bits of full-size polynomials
    challenge: object        # bits of the challenge
    short_size: object       # bits of short polynomials and the hint
    total_bits: object

    @property
    def total_kb(self):
        return round(self.total_bits / 2**13, 2)


def lnp22_proof(log_q, d, ajtai_len, bdlop_len, binary_len, factors=2, dimensions=None):
    """LNP22 proof size for an Ajtai part of length ``ajtai_len``, a BDLOP part of length
    ``bdlop_len`` and ``binary_len`` coefficients proven binary, all over R_q of degree d.

    ``factors`` is the number l of irreducible factors of X^d + 1 modulo q, with q = 2l + 1 mod 4l.
    """
    log_q, d = Integer(log_q), Integer(d)
    ajtai_len, bdlop_len, binary_len = Integer(ajtai_len), Integer(bdlop_len), Integer(binary_len)
    dimensions = dimensions or MLWEDimensions()
    if d not in CHALLENGE_CONSTANTS:
        raise ValueError(f"no challenge constants for d = {d}, known: {sorted(CHALLENGE_CONSTANTS)}")
    kappa, eta = CHALLENGE_CONSTANTS[d]

    repetitions = 2 * ceil(SECURITY / (2 * log_q))   # lambda in [LNP22], even
    m1, ell = ajtai_len, bdlop_len
    alpha = sqrt(1024)                                # norm of s1
    bounds_to_prove = [sqrt(2048)]                    # exact norm bounds (none are proven here)
    alpha_e = sqrt(2048)
    c_e = 16                                          # length of the vector e^(e)
    gamma1, gamma2, gamma_e = 19, 2, 2                # rejection sampling constants
    nu = 1                                            # s2 has coefficients in [-nu, nu]

    stdev1 = gamma1 * eta * sqrt(alpha**2)
    stdeve = gamma_e * sqrt(337) * alpha_e
    mlwe = extrapolated_mlwe_rank(dimensions, TARGET_RHF, d, log_q, nu)

    def extracted_msis_bound(n, m2, stdev2, D, gamma):
        bound1 = 2 * stdev1 * sqrt(2 * m1 * d)
        bound2 = 2 * stdev2 * sqrt(2 * m2 * d) + Integer(2) ** D * eta * sqrt(n * d) + gamma * sqrt(n * d)
        return 4 * eta * sqrt(bound1**2 + bound2**2)

    def secure(bound, n):
        return msis_root_hermite_factor(bound, n, d, log_q) < TARGET_RHF and bound < Integer(2) ** log_q

    # The MSIS rank n, with the packing optimization of Section 5.3 of [LNP22].
    n = Integer(0)
    while True:
        n += 1
        m2 = mlwe + n + ell + repetitions / 2 + 256 / d + 1 + 1
        stdev2 = gamma2 * eta * nu * sqrt(m2 * d)
        if secure(extracted_msis_bound(n, m2, stdev2, 0, 0), n):
            break

    # The largest power of two gamma that keeps the MSIS solution short.
    gamma = Integer(2) ** log_q
    while True:
        gamma /= 2
        if secure(extracted_msis_bound(n, m2, stdev2, 0, gamma), n):
            break

    # The prime modulus q = 2l + 1 mod 4l below 2^log_q, and an even divisor of q - 1 close to gamma.
    q = Integer(2) ** log_q + (2 * factors + 1)
    gamma_found = False
    while not gamma_found:
        q -= 4 * factors
        while not is_prime(q):
            q -= 4 * factors
        for divisor in divisors(q - 1):
            if gamma * 4 / 5 < divisor <= gamma and is_even(divisor):
                gamma = divisor
                gamma_found = True

    # The largest D that keeps the MSIS solution short.
    D = log_q
    while True:
        D -= 1
        if secure(extracted_msis_bound(n, m2, stdev2, D, gamma), n) and Integer(2) ** (D - 1) * kappa * d < gamma:
            break

    # Knowledge soundness conditions of Theorem 5.3 of [LNP22].
    b_e = 2 * sqrt(Integer(256) / 26) * RR("1.64") * stdeve
    if q < 41 * c_e * d * b_e:
        raise ValueError("Lemma 2.9 of [LNP22] does not apply")
    if q <= b_e**2 + b_e * sqrt(binary_len * d):
        raise ValueError("cannot prove that the vector has binary coefficients")
    if q <= b_e**2:
        raise ValueError("cannot prove that all x_i have binary coefficients")
    for bound in bounds_to_prove:
        if q <= 3 * bound**2 + b_e**2:
            raise ValueError("cannot prove the norm bounds")

    repetition_rate = 2 * exp(RR(14) / gamma1 + RR(1) / (2 * gamma1**2)) \
        * exp(RR(1) / (2 * gamma2**2)) * exp(RR(1) / (2 * gamma_e**2))
    soundness_error = 2 / (2 * kappa + 1) ** (d / 2) + q ** (-d / factors) + q ** (-repetitions) + Integer(2) ** -128

    # Proof size in bits, summed in the order of the original script.
    full_size = n * d * (log_q - D) + (ell + 256 / d + 1 + repetitions + 1) * d * log_q
    challenge = ceil(log(2 * kappa + 1, 2)) * d
    short_size1 = m1 * d * ceil(log(stdev1, 2) + RR("2.57")) + (m2 - n) * d * ceil(log(stdev2, 2) + RR("2.57"))
    short_size2 = 256 * ceil(log(stdeve, 2) + RR("2.57"))
    hint = RR("2.25") * n * d
    return LNP22Proof(
        q=q, gamma=gamma, D=D, n=n, mlwe=mlwe, m2=m2,
        stdev1=stdev1, stdev2=stdev2, stdeve=stdeve,
        repetition_rate=repetition_rate,
        log_soundness_error=ceil(log(soundness_error, 2)),
        msis_rhf=msis_root_hermite_factor(extracted_msis_bound(n, m2, stdev2, D, gamma), n, d, log_q),
        full_size=full_size, challenge=challenge, short_size=short_size1 + short_size2 + hint,
        total_bits=full_size + challenge + short_size1 + short_size2 + hint,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-d", "--ring-degree", type=int, default=64, choices=sorted(CHALLENGE_CONSTANTS))
    parser.add_argument("--log-q", type=int, required=True)
    parser.add_argument("--ajtai", type=int, required=True, help="length of the Ajtai part s1")
    parser.add_argument("--bdlop", type=int, default=0, help="length of the BDLOP part m")
    parser.add_argument("--binary", type=int, default=0, help="coefficients proven to be binary")
    args = parser.parse_args(argv)

    proof = lnp22_proof(args.log_q, args.ring_degree, args.ajtai, args.bdlop, args.binary)
    print(f"proof system modulus q        {proof.q}")
    print(f"dropped bits gamma, D         {proof.gamma}, {proof.D}")
    print(f"MSIS rank, MLWE rank, m2      {proof.n}, {proof.mlwe}, {proof.m2}")
    print(f"log2 of stdev1, stdev2, stdeve {round(log(proof.stdev1, 2), 2)}, "
          f"{round(log(proof.stdev2, 2), 2)}, {round(log(proof.stdeve, 2), 2)}")
    print(f"repetition rate               {round(proof.repetition_rate, 2)}")
    print(f"log2 of the soundness error   {proof.log_soundness_error}")
    print(f"RHF of the MSIS instance      {round(proof.msis_rhf, 6)}")
    print(f"proof size                    {proof.total_kb} KB "
          f"(full-size {round(proof.full_size / 2**13, 2)}, challenge {round(proof.challenge / 2**13, 2)}, "
          f"short {round(proof.short_size / 2**13, 2)})")


if __name__ == "__main__":
    main()
