# Parasitic nonlinear effects at high optical power

## The idea in brief

At high optical power, silicon absorbs two photons at once (**two-photon absorption**, TPA): two 0.8 eV photons together exceed silicon's 1.12 eV band gap. TPA removes light and creates free carriers, which absorb more light (**free-carrier absorption**, FCA) and lower the index. The index also rises with intensity (**Kerr effect**, n2). Absorbed power heats the device. In silicon these effects matter at roughly 100 mW in a single-mode wire. Silicon nitride and oxide show no TPA at 1550 nm.

## Engineering detail

- dI/dz = -alpha_lin I - beta_TPA I^2 - sigma_a N I; dN/dt = beta_TPA I^2 / (2 h nu) - N / tau_eff.
- n = n_0 + n2 I; nonlinear parameter gamma = 2 pi n2 / (lambda A_eff).
- Silicon at about 1.54 um: beta_TPA about 0.8 cm/GW, n2 about 4e-18 m^2/W (Dinu 2003); sigma_a = 1.45e-17 cm^2 at 1550 nm, scaling with lambda^2 (Lin 2007); tau_eff from sub-ns to tens of ns in SOI waveguides (Lin 2007).

Derived order of magnitude (A_eff = 0.1 um^2, tau_eff = 1 ns, CW): 10 mW gives about 0.03 dB/cm TPA and 0.02 dB/cm FCA; 100 mW gives about 0.35 dB/cm TPA and about 2 dB/cm FCA. In CW, FCA from TPA carriers dominates above about 100 mW. A reverse-biased PIN across the waveguide that sweeps carriers out reduces it.

Where it matters: high-power rings (resonance shift, broadening, bistability), Ge photodiodes at high photocurrent (space-charge saturation), phase shifters in high-power links.

## Tidy3D chain

- FDTD only: `NonlinearSpec(models=[KerrNonlinearity(n2), TwoPhotonAbsorption(beta, tau, sigma, ...)], num_iters=...)` on the silicon medium. The TPA model includes FCA from its own carriers. There is no nonlinearity in the mode solver or EME, and the TPA model is not coupled to the charge solver.
- Units are um-based (`TwoPhotonAbsorption.beta` in um/W, `sigma` in um^2); do not mix with cm^-3 charge values.
- For centimeter-long waveguides use the mode solver for A_eff and gamma, then a nonlinear Schrodinger equation outside Tidy3D.
- The official SiWaveguideTPA notebook scales tau down and sigma up by the same factor (and shortens the device while scaling beta) to keep FDTD affordable; this is valid for steady state only.

## Pitfalls

- beta_TPA and n2 change several times between 1.3 and 2.2 um; use values for the operating wavelength.
- Mixing cm^2/W and m^2/W (factor 1e4), or cm/GW and m/W (1 cm/GW = 1e-11 m/W).
- Linear FDTD includes none of these effects unless you add a nonlinear model; state the assumption.
- CW nonlinear runs never meet the field-decay shutoff; that warning is expected.

## Sanity checks

- At low power the output must match the linear loss.
- TPA-limited output against the analytic P_out(P_in).

## Validation targets

SiWaveguideTPA: mode area 1.627 um^2 (matches the reference paper), CW output flux 0.0750 in the notebook's units.

Sources: Dinu 2003 (Appl. Phys. Lett. 82, 2954); Lin 2007 (Opt. Express 15, 16604); SiWaveguideTPA notebook.
