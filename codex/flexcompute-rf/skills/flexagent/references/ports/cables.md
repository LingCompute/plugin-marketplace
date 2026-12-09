# Cable port selection

Inputs: conductor cross sections, dielectric fill, shield continuity, frequency band, launch plane, and single-ended/differential measurement. Read only the relevant family:

| Cable | Setup and validation |
| --- | --- |
| Circular coax | [Coaxial setup](cables/coaxial.md): WavePort first; matching coaxial lumped source only as a justified approximation |
| Balanced two-wire / twisted pair | [Balanced and twisted pairs](cables/balanced-pairs.md): differential reference, exact straight-line benchmark, and separate full-helix validation |
| Shielded multiconductor | [Shielded cables](cables/shielded-multiconductor.md): reference shield, terminal matrix, coupling, and runtime capability checks |

For numerical evidence and literature, conditionally read the [cable-port study](cables/sizing-study.md). A successful constructor or a chosen 50/100 ohm S-parameter reference does not establish the physical line impedance.
