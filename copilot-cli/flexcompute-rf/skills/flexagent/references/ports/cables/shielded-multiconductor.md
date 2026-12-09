# Shielded multiconductor ports

The documented `TerminalWavePort` represents coupled conductor-terminal quantities; this makes a uniform multiconductor cross section a supported **modeling candidate**, not proof that every cable, shield or runtime configuration works. Record SDK versions and verify that a solve returns `transmission_line_terminal_data.Z0` with the intended terminal labels. In the study environment, terminal data generation requires the matching optional `tidy3d-extras` package and licensed `terminal_transformation_matrix` feature. Constructor success alone is insufficient.

Retain the continuous enclosing shield, all relevant inner conductors and actual dielectrics. Cover the complete internal dielectric region and include/contact the shield as the reference. Inspect the gridded conductor count, shield continuity and terminal paths with `plot_port()`. Use a uniform lead. Braided shields, seams, transfer impedance, twisted bundles and incomplete enclosures need their own physical model and validation.

First construct and inspect the single-ended terminal port:

```python
terminal_port = rf.TerminalWavePort(
    name="cable", center=(x_launch, y0, z0), size=(0, W, H), direction="+",
)
```

After identifying positive and negative labels from the actual cross section, use `terminal_port.updated_copy(differential_pairs=((positive_label, negative_label),))`. Pair order sets polarity; one terminal cannot belong to multiple pairs. Confirm the returned labels before selecting data. Explicitly choose/check absorption for a later 3D run: terminal and modal ports have different defaults in the verified SDK.

For terminal characteristic matrix `V=Z0 I`, equal/opposite pair currents and **zero currents in other signal terminals** give `Zdiff=Zpp+Znn-Zpn-Znp`. Mutual terms cannot be dropped. Other loads/induced currents require the full network constraints. With `Vd=Vp-Vn`, `Vc=(Vp+Vn)/2`, `Id=(Ip-In)/2`, `Ic=Ip+In`, use the full voltage/current basis transformation, retaining pair-to-pair and common/differential coupling. These coordinates need not be propagation eigenmodes in an asymmetric cable.

Converge every matrix entry using an absolute-plus-relative error scale, including small mutual terms; also check reciprocity where applicable, mode identity, terminations and mixed-mode conversion. Do not certify the matrix from stable diagonal entries or one stable differential mode. A characteristic matrix, finite-line input impedance, per-length series impedance and chosen S-parameter reference are different quantities.

The [study](sizing-study.md) includes locally solved two- and three-signal characteristic matrices, all-entry mesh/window checks and mixed-mode consistency, with explicit license and fixture limits. Its uniform PEC results do not qualify arbitrary shields or full twisted bundles. Primary sources: [Flex RF wave ports](https://docs.flexcompute.com/rf/latest/user_guide/wave_ports/), [NIST multiconductor characterization](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=920448), [Barth/Iyer modal normalization](https://arxiv.org/abs/1702.01771).
