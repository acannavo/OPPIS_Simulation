# Proton-Rubidium Monte Carlo Simulation

Monte Carlo simulation of proton interactions with rubidium vapor for studying beam transport and charge state evolution.

## Version 2.0 - Modular Structure

This version has been refactored into a clean, modular package structure for better maintainability and extensibility.

## Project Structure

```
FirstPythonProject/
├── proton_simulation/          # Main package
│   ├── __init__.py            # Package initialization
│   ├── config.py              # Constants and configuration
│   ├── profiles.py            # Rb density profile management
│   ├── physics.py             # Cross-sections and interactions
│   ├── plotting.py            # Visualization functions
│   ├── simulation.py          # Core ProtonSimulation class
│   └── analysis.py            # ParameterSweep and analysis tools
│
├── examples/                   # Example scripts
│   ├── run_simulation.py      # Main simulation examples
│   └── comparison_example.py  # Old vs new code comparison
│
├── tools/                      # Utilities and convenience scripts
│   ├── run_with_anaconda.bat  # Easy launcher (Windows)
│   ├── quick_test.py          # Comprehensive test suite
│   ├── test_import.py         # Simple import verification
│   ├── test_python_path.bat   # PATH verification
│   └── add_python_to_path.bat # Add Python to PATH
│
├── docs/                       # Documentation
│   ├── QUICK_START_GUIDE.md   # How to use the package
│   ├── PYTHON_SETUP_GUIDE.md  # Python environment setup
│   ├── SUCCESS_SUMMARY.md     # Complete project summary
│   └── ... (5 more guides)
│
├── NewNinoClaude_4.py         # Original monolithic version (archived)
├── CrossSectionData_2.csv     # Cross-section data
├── CurrentVsRbThick.csv       # Experimental data
└── README.md                  # This file
```

## Installation

### Requirements
Anaconda Python 3.12+ (includes numpy, pandas, matplotlib)

### Quick Test
```bash
# Windows - Easy way (no PATH needed)
tools\run_with_anaconda.bat tools\quick_test.py

# Or if Python is in PATH
python tools/quick_test.py
```

## Quick Start

### Running Examples

**Option 1: Use the launcher (easiest)**
```bash
# Double-click: tools\run_with_anaconda.bat
# Or from command line:
tools\run_with_anaconda.bat examples\run_simulation.py
```

**Option 2: Direct Python (if in PATH)**
```bash
python examples/run_simulation.py
```

### Single Simulation

```python
from proton_simulation import ProtonSimulation

# Create and run simulation with method chaining
sim = (ProtonSimulation(n_protons=100_000)
       .setup_uniform_rb_profile(rb_max=1e13)
       .load_cross_section_data('CrossSectionData.csv')
       .set_initial_beam_configuration([
           {"energy": 2.5, "charge": "plus", "percentage": 100}
       ])
       .run_simulation_null_collision())

# Visualize and export
sim.plot_results()
sim.export_results('results.csv')
```

### Parameter Sweep

```python
from proton_simulation import ParameterSweep
import numpy as np

# Configuration
base_config = {
    'n_protons': 50_000,
    'z_max': 30.0,
    'z_points': 7500
}

# Run sweep
sweep = ParameterSweep(base_config)
thickness_values = np.logspace(12, 15, 20)

results = sweep.run_thickness_sweep(
    thickness_values,
    'CrossSectionData.csv',
    output_dir='Output',
    use_null_collision=True
)

sweep.plot_comparison()
```

## Key Features

### Density Profiles
- **Uniform**: Constant density throughout the cell
- **Gaussian**: Bell-curve distribution (adjustable σ and center)
- **Custom**: Load from CSV or provide arrays

### Simulation Methods
- **Null Collision** (recommended): Accurate for variable density profiles
- **Exponential Sampling**: Faster but may have bias for non-uniform profiles

### Physics
Models the following interactions:
- Charge exchange: H⁺ → H⁰
- Ionization: H⁰ → H⁺
- Electron capture: H⁺ → H⁻, H⁰ → H⁻

### Outputs
- Charge state distributions
- Interaction positions and statistics
- Energy-resolved results
- Comprehensive visualization plots
- CSV export for further analysis

## Module Descriptions

### `config.py`
Constants, default parameters, and configuration settings.

### `profiles.py`
Rubidium density profile creation and management:
- `setup_uniform_profile()`
- `setup_gaussian_profile()`
- `setup_custom_profile()`
- `load_profile_from_csv()`

### `physics.py`
Cross-section data handling and interaction physics:
- `CrossSectionData` class
- `process_interaction()` function

### `plotting.py`
All visualization functions:
- `plot_density_profile()`
- `plot_cross_sections()`
- `plot_simulation_results()`

### `simulation.py`
Core `ProtonSimulation` class with:
- Profile setup methods
- Beam configuration
- Monte Carlo transport algorithms
- Results analysis and export

### `analysis.py`
`ParameterSweep` class for:
- Running multiple simulations
- Comparing methods
- Experimental data comparison
- Batch analysis

## Examples

See `examples/run_simulation.py` for complete examples:
1. Single simulation with uniform profile
2. Gaussian profile with null collision method
3. Parameter sweep over Rb thickness
4. Method comparison (null collision vs exponential)

## Documentation

Comprehensive guides are available in the `docs/` folder:
- **QUICK_START_GUIDE.md** - How to use the package
- **PYTHON_SETUP_GUIDE.md** - Python environment setup
- **SUCCESS_SUMMARY.md** - Complete project summary
- Additional technical documentation and guides

## Improvements from Version 1.0

✅ **Modularity**: Split 1700-line file into focused modules
✅ **Cleanliness**: Removed all commented-out code
✅ **Organization**: Clear separation of concerns
✅ **Documentation**: Comprehensive docstrings
✅ **Maintainability**: Easy to extend and test
✅ **Usability**: Method chaining for cleaner code

## Future Enhancements (Planned)

- [ ] Numba JIT compilation for 20-100x speedup
- [ ] Multiprocessing support for parallel execution
- [ ] Energy loss physics implementation
- [ ] Configuration file support (YAML/JSON)
- [ ] Unit tests and validation
- [ ] Progress bars (tqdm)
- [ ] Checkpointing for long runs
- [ ] Statistical uncertainty calculations

## Author

Antonio Cannavo (acannavo)
Brookhaven National Laboratory

## Version History

- **2.0.0** (2025): Modular refactor, improved organization
- **1.0.0** (2025): Original monolithic version with null collision method added (9-7-2025)
