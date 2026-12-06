"""Parameter selection for LeOPaRd.

The modules follow the order in which the paper chooses the parameters:

* ``widths``      Gaussian widths from Theorem 2,
* ``modulus``     the modulus q from the uniqueness bound p_u,
* ``hardness``    MSIS and MLWE hardness, i.e. the ranks n_s, n_c, m and ell,
* ``parameters``  the fixed-point search that ties these together,
* ``sizes``       communication and public-key sizes.

Numbers such as Theorem 2 or Equation (25) refer to the current version of the paper.
"""
