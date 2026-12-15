# Hollow-waveguide port decisions

Inputs: inner aperture, wall/fill model, band, propagation direction, requested TE/TM channels including polarizations, and impedance convention. Use modal `WavePort` on a uniform section with the complete aperture and physical enclosing walls. A hollow guide has no ordinary TEM terminal pair.

Read the matching geometry and, for multiple modes, the shared protocol:

| Decision | Reference |
| --- | --- |
| Rectangular cutoffs and TE/TM identities | [Rectangular guide](hollow/rectangular.md) |
| Circular roots and polarization groups | [Circular guide](hollow/circular.md) |
| Multimode identification, impedance and 3D termination | [Multimode protocol](hollow/multimode.md) |
| Numerical evidence and known SDK limits | [Five/eight-mode study](hollow/sizing-study.md) |

The study validates five rectangular and eight circular physical channels at sampled qualification frequencies. A returned mode count alone does not prove completeness, identity or convergence. A five-mode 2D result also does not establish five-mode matched absorption in 3D.
