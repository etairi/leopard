# LeOPaRd: Lattice-based Oblivious PRF

This repository accompanies the paper [LeOPaRd: Towards Practical Post-Quantum
Oblivious PRFs via 2HashDH Paradigm](https://eprint.iacr.org/2024/1615). A Rust
implementation of LeOPaRd will be added later. For now it contains the parameter
scripts in `scripts/`, which compute the parameters and communication costs that
appear in Section 5 (Practical Performance Analysis) of the paper.

| Script | What it computes |
| --- | --- |
| `leopard_params.py` | Parameter Tables 4 (128-bit security) and 5 (90-bit security) |
| `mlwe_prf_ru_widths.py` | Gaussian widths of the MLWE-PRF-RU assumption (Section 3) for several choices of delta, eta and eps_p in Theorem 2 |
| `extras/` | Tools that the paper does not use, see below |

## Setup

You need [SageMath](https://www.sagemath.org) (tested with 10.9), `curl` and `tar`.
All commands below are run in `scripts/`, and the paths in this README are
relative to it. The lattice estimator is downloaded once:

```sh
cd scripts
bash fetch_deps.sh
```

It puts two pinned repositories into `deps/` and checks the files the scripts
use against the SHA-256 of the copies used for the paper.

| Directory | Source | Used by |
| --- | --- | --- |
| `deps/lwe-estimator` | [malb/lwe-estimator](https://bitbucket.org/malb/lwe-estimator), commit `c50ab18d53ae` (May 2022) | `leopard_params.py` |
| `deps/lbzkp` | [khanhcrypto/LBZKP](https://github.com/khanhcrypto/LBZKP), commit `f46c2bd`, the scripts of [LNP22] | reference for `extras/lnp22_proof_size.py` |

The estimator is the 2022 version that the paper used. Its successor
[lattice-estimator](https://github.com/malb/lattice-estimator) has a different
interface. To use another copy of the old estimator, set `LWE_ESTIMATOR_DIR`.
The scripts warn if it differs from the pinned version.

## Paper's Parameters

```sh
sage -python leopard_params.py                  # Table 4
sage -python leopard_params.py --security 90    # Table 5
sage -python leopard_params.py --batch 1 64     # also with batches of 64 queries
sage -python mlwe_prf_ru_widths.py              # widths for delta, eta in {1, 1/2, 1/4, 1/8}
```

A table takes one to two minutes, almost all of it in the lattice estimator.
Progress goes to stderr (`-q` silences it, `-v` also lists the estimator calls),
and the table goes to stdout. Other settings are command-line options, see
`--help`, for example `-d 256`, `--kappa 100` or `--prf BLMR13`.

The defaults are those of the paper: d = 64, h = 1, beta_r = 1, root Hermite
factor 1.0045 (128 bits) or 1.0060 (90 bits), Q_x^inf = 2^16 for the partially
oblivious and 2^kappa for the fully oblivious setting (`Q_max` in the code and
in `--help`), and delta = eta = 1, eps_p = 0.02, epsilon = 2^-128 in Theorem 2.

All sizes are in KB. Offline costs are per evaluation, online costs per query.

| Column | Meaning | Column of Tables 4 and 5 |
| --- | --- | --- |
| `mode` | `POPRF` (partially oblivious) or `OPRF` (fully oblivious) | Scheme |
| `Batch` | queries per batch | |
| `PRF` | PRF behind the message mapping H, `BP14` or `BLMR13` | |
| `kappa` | correctness parameter, the error is 2^-kappa | kappa |
| `p`, `d`, `h` | rounding modulus, ring degree, rows of the output | |
| `m`, `ell` | MLWE ranks of the server's key and of the client's randomness | m, ell |
| `n_s`, `n_c` | binding ranks of the commitments c_k and c_r (at least m and ell) | n_s = m, n_c = ell |
| `gamma` | base of the gadget matrix of BP14 | |
| `s0`, `s`, `s1` | Gaussian widths of Theorem 2 | s_0, s, s_1 |
| `D` | low-order bits dropped from the binding rows of the commitments | |
| `logq` | log2 of the modulus | log q |
| `PK` | server public key c_k | Server PK size |
| `S-offline/eval` | v_k | Server Offline |
| `S-proof-type`, `S-proof` | proof system and size of pi_s per batch | |
| `S-online (no pi)` / `(total)` | u_x without / with pi_s | Server Online (w/o NIZK) |
| `C-offline/eval` | c_r | Client Offline |
| `C-proof-type`, `C-proof` | proof system and size of pi_c per batch | |
| `C-online (no pi)` / `(total)` | C_x and d_x without / with pi_c | Client Online (w/o NIZK) |

## Parameter Selection

The search follows Section 5. Starting from m = ell = 1, it repeats

1. the widths s0, s, s1 of Theorem 2 with N = m + ell
   (`leopard/widths.py`),
2. the smallest power-of-two modulus that satisfies both p_u = hd (2 B_f + 1) / (q/p)
   <= 2^-kappa (Theorem 7), with the worst-case bound B_f of Equation (25)
   and beta = 5.6 s, beta_1 = 5.6 s1 (`TAIL_FACTOR` in `leopard/modulus.py`,
   5 in the first version of the paper), and the correctness condition
   q/p >= 2^(kappa+2) hd (2 B_f + 1) of Lemma 7 (Equation (24)) with the
   Gaussian bound B_f of Equation (26) (`leopard/modulus.py`).
   `--modulus uniqueness` imposes only the first condition, the rule of the
   first version of the paper,
3. the smallest m for which MLWE with Gaussian errors of width s0 has root
   Hermite factor at most the target, and the same for ell with errors uniform
   in {-1, 0, 1} (`leopard/hardness.py`),

until m and ell are stable. The binding ranks n_s and n_c then come from MSIS,
and the sizes from `leopard/sizes.py`. The LaBRADOR proof sizes are fixed
estimates, 45 KB for one query and 79 KB for a batch of 64.

MLWE ranks are first looked up in `data/mlwe_dimensions.csv`, a table of earlier
estimator results (dimension n d for a root Hermite factor, log q and noise). A
missing entry is computed with the estimator and memoized for the rest of the run.

## Extras

These were part of the original scripts but do not enter the paper's tables.

* `extras/lnp22_proof_size.py` estimates the size of an LNP22 proof. The
  original scripts compared it with LaBRADOR, but the comparison was switched
  off, so the paper uses LaBRADOR throughout.
* `extras/lnp22_challenge_norm.py` estimates the challenge constant eta of LNP22
  by sampling (`--seed` makes it reproducible, `--output-dir` writes the samples
  and two plots).

## Notes

* The rule p_u <= 2^-kappa alone is two bits below the sufficient condition
  q/p >= 2^(kappa+2) hd (2 B_f + 1) of Lemma 7 (Equation (24)). The Gaussian
  bound makes up for the two bits in all parameter sets except the fully oblivious
  ones with kappa in {32, 64}, where the default rule raises log q from 64 to 65
  and from 112 to 114. With `--modulus uniqueness`, the scripts reproduce the tables
  of the first version of the paper, except the partially oblivious row with
  kappa = 64 of the 90-bit table, which also needs `TAIL_FACTOR = 5` in
  `leopard/modulus.py`. The s0 column of the first version differs from the
  scripts by at most 0.02.
* To reproduce the original numbers exactly, two quirks are kept. log2 of the
  bound on q is rounded to two decimals before rounding up, and table lookups
  round the noise while computed entries use its ceiling. For the paper's
  settings sigma0 is about 3.15, so every Gaussian lookup goes to the estimator.
* In `data/mlwe_dimensions.csv`, the uniform entries for root Hermite factor
  1.0045 with noise 3 and log q from 26 to 50 are smaller than those with noise
  5, although more noise should need a smaller dimension. They are not used by
  any of the settings above.

## License

The scripts are released under the MIT License (`LICENSE` in the top-level
directory), the license of the LNP22 scripts. `extras/lnp22_proof_size.py` is
adapted from those scripts and keeps their copyright notice, see
`extras/LICENSE-LBZKP`. The code that `fetch_deps.sh` downloads keeps its own
license: the lattice estimator is under the LGPLv3+ and LBZKP under the MIT
License. The scripts only import the estimator and do not include it.

## References

[LNP22] V. Lyubashevsky, N. K. Nguyen, M. Plancon. Lattice-Based Zero-Knowledge
Proofs and Applications: Shorter, Simpler, and More General. CRYPTO 2022,
https://eprint.iacr.org/2022/284.
