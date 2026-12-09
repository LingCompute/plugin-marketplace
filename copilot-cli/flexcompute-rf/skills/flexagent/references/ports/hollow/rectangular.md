# Rectangular hollow guides

Use the inner PEC aperture `a by b`, homogeneous isotropic fill and an axis-normal uniform launch. Include/contact the enclosing walls without cutting into the aperture. Changing the window within sufficiently thick metal should leave the interior modes stable; inspect the actual snapped boundary and refine the aperture mesh independently.

For nonmagnetic fill, `fc_mn=C_0/(2*sqrt(eps_r))*sqrt((m/a)^2+(n/b)^2)`. TE permits nonnegative `m,n` except `0,0`; TM requires both positive. There is no propagating TE00/TEM mode. Above cutoff, `beta=sqrt(k^2-kc^2)`; below it the mode is evanescent. Count propagating physical channels at every requested frequency and include newly entering modes as the band crosses their cutoffs.

For the study's air-filled WR-90 aperture (`a=22.86 mm`, `b=10.16 mm`):

| Physical channel | Cutoff GHz | Identity |
| --- | ---: | --- |
| TE10 | 6.55714 | Dominant mode |
| TE20 | 13.11428 | Two broad-wall lobes |
| TE01 | 14.75357 | Orthogonal transverse orientation |
| TE11, TM11 | 16.14509 each | Complete two-dimensional equal-cutoff group |
| TE30, first omitted | 19.67142 | Check when extending the band |

The deliberate five-channel study uses 17.8, 18.2 and 18.6 GHz, above all five cutoffs and below TE30. This is an overmoded analytical fixture, not the conventional WR-90 operating-band recommendation. At ordinary single-mode frequencies, several listed modes are evanescent and must not be called five propagating channels.

TE11 and TM11 have the same propagation constant but different transverse field-wave impedances. A numerical eigensolver can rotate their joint subspace. Check the complete group and recover a pure TE/TM basis from analytic/longitudinal fields before reporting separate family impedances. Sorting by index or by transverse x/y polarization is insufficient.

For a TE10 PV path convention in the centered aperture, a y-directed full-height line at `x=0` has a nonzero voltage integral. That line is a TE20 node and cancels across the full height for TE11/TM11; TE01 needs the orthogonal orientation. These examples explain why one TE10 path cannot define all higher-mode impedances. A nonzero path integral still needs its own analytic convention and band checks.

Use the [multimode protocol](multimode.md) for construction, path conventions, candidate buffers and termination. The [study](sizing-study.md) qualifies all five modes with four explicit wall boxes and records a non-subpixel Boolean-shell sensitivity control. A stable mesh sweep on one wall representation alone is insufficient.

Primary sources: [Ellingson TE modes](https://eng.libretexts.org/Bookshelves/Electrical_Engineering/Electro-Optics/Book%3A_Electromagnetics_II_(Ellingson)/06%3A_Waveguides/6.09%3A_Rectangular_Waveguide-_TE_Modes), [TM modes](https://eng.libretexts.org/Bookshelves/Electrical_Engineering/Electro-Optics/Book%3A_Electromagnetics_II_(Ellingson)/06%3A_Waveguides/6.08%3A_Rectangular_Waveguide-_TM_Modes).
