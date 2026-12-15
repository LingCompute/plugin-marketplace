# Circular hollow guides

Use the authoritative **inner radius** `R`, fill and wall model. The window must cover the complete circular aperture and preserve its enclosing metal. Refinement must resolve the curved inner surface. A square outer computational window is acceptable when its perimeter lies inside the surrounding metal and its interior solution passes the same checks.

TM cutoffs use positive zeros of `J_m`; TE cutoffs use positive nonzero zeros of `J'_m`, with `kc=root/R` and `fc=C_0*kc/(2*pi*sqrt(eps_r))` for nonmagnetic fill. Exclude the derivative zero at the origin. In DLMF indexing `J'_0(0)` counts as a zero; SciPy's first positive order-zero derivative root is the physical TE01 root.

| Family | Positive root | Physical channels |
| --- | ---: | ---: |
| TE11 | 1.841183781 | 2 angular polarizations |
| TM01 | 2.404825558 | 1 |
| TE21 | 3.054236928 | 2 angular polarizations |
| TE01 | 3.831705970 | 1 |
| TM11 | 3.831705970 | 2 angular polarizations |

Thus the first **five physical channels** are TE11×2, TM01 and TE21×2. Covering the first **five families** requires eight channels. TE01 and TM11 form a three-channel equal-cutoff group; retain all three when that group enters the band, rather than stopping at six or seven returned vectors.

For `m>0`, define an angular basis such as `cos(m*phi),sin(m*phi)`, including angular origin and phase. These labels refer to the longitudinal generating field (`Hz` for TE, `Ez` for TM), not automatically to transverse x/y polarization. A numerical basis can rotate within a group; compare its complete span and align bases before comparing polarized outputs at different ports/frequencies.

A Cartesian grid can split the TE21 axis/diagonal orientations even when TE11 remains degenerate. Check both groups' eigenvalue splitting and field subspaces as mesh refines. The TE01/TM11 equal-cutoff group additionally requires pure TE/TM basis recovery for separate wave impedances.

The [study](sizing-study.md) validates eight channels for an air-filled `R=10 mm` fixture at 19, 19.25 and 19.5 GHz with initialized local subpixel calculations. The next family, TE31, cuts on near 20.05 GHz; extending the band needs another complete polarization group. These dimensions and mesh settings are fixture results, not a general accuracy guarantee.

Apply the [multimode protocol](multimode.md) for field identification, impedance and 3D launch/termination checks. Sources: [NIST cutoff table](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=32453), [DLMF Bessel zeros](https://dlmf.nist.gov/10.21), [SciPy positive derivative roots](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.jnp_zeros.html).
