# Material Fit

Use this for tabular n/k or permittivity data that should become a dispersive `td.PoleResidue` medium.

1. **Inspect the data.** Report the columns (wavelength or frequency; n and k, or ε), the units (nm or µm; Hz or THz), whether loss (k) is present, the number of points, and the spectral range. For a standard material (Si, SiO2, Si3N4, Au, Ag, TiO2), offer the fitted `td.material_library` entry first.
2. **Fit** over the user's band when they named one, otherwise over the data range:

   ```python
   from tidy3d.plugins.dispersion import FastDispersionFitter

   fitter = FastDispersionFitter(wvl_um=wvl_um, n_data=n, k_data=k_or_None, wvl_range=(wvl_min, wvl_max))
   medium, rms_error = fitter.fit(min_num_poles=1, max_num_poles=5, tolerance_rms=1e-2)
   ```

   Pass wavelengths in µm. `k_data=None` gives a lossless medium.
3. **Report** the RMS error with its meaning: below 1e-2 the fit is good; from 1e-2 to 0.1 it is usable and more poles (8) or a narrower range may help; above 0.1 it is poor, so add poles, narrow the range, or check the data for spikes. Show the data against `medium.eps_model(freqs)`: a slow drift can hide behind a low RMS.
4. **Use** the medium in the structures. If results already exist for the old material, follow the Existing Results rule. Dispersive media can raise the cloud cost; mention it at the first estimate.

`FastDispersionFitter` is isotropic. Use `Sellmeier`, `Lorentz`, `Drude`, or `Debye` directly when the model is known, and the TCAD docs for semiconductor media.
