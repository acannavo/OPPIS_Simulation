# Quick Start Guide - Refactored Proton Simulation

## 🎯 What Changed?

Your code went from **1 giant file** → **7 focused modules**

```
BEFORE: NewNinoClaude_4.py (1,735 lines - everything mixed together)
AFTER:  proton_simulation/ (clean modular package)
```

## 📦 Package Structure

```
proton_simulation/
├── config.py          # Constants & settings
├── profiles.py        # Rb density profiles
├── physics.py         # Cross-sections & interactions
├── plotting.py        # All visualization
├── simulation.py      # Main ProtonSimulation class
├── analysis.py        # ParameterSweep class
└── __init__.py        # Package entry point
```

## 🚀 How to Use

### Option 1: Run the Examples (Easiest!)

```bash
# Open Anaconda Prompt or Terminal
cd C:\Users\acannavo\Desktop\FirstPythonPriject

# Run the example script
python run_simulation.py
```

This will:
1. Create a simulation with 100,000 protons
2. Set up uniform Rb profile
3. Load your cross-section data
4. Run the simulation
5. Generate plots
6. Export results to CSV

### Option 2: Import in Your Own Script

Create a new file `my_simulation.py`:

```python
from proton_simulation import ProtonSimulation

# Create and run simulation with method chaining
sim = (ProtonSimulation(n_protons=100_000)
       .setup_uniform_rb_profile(rb_max=1e13)
       .load_cross_section_data('CrossSectionData_2.csv')
       .set_initial_beam_configuration([
           {"energy": 2.5, "charge": "plus", "percentage": 100}
       ])
       .run_simulation_null_collision())

# Visualize results
sim.plot_results()
sim.export_results('my_results.csv')
```

### Option 3: Interactive Python/Jupyter

```python
# Start Python or Jupyter
import numpy as np
from proton_simulation import ProtonSimulation

# Create simulation
sim = ProtonSimulation(n_protons=50_000)

# Set up Gaussian profile
sim.setup_gaussian_rb_profile(
    areal_density=1e13,
    sigma_rb=5.0,
    center=15.0
)

# Load cross-sections (update path!)
sim.load_cross_section_data(
    'C:/Users/acannavo/OneDrive - Brookhaven National Laboratory/RBCell Simulation/CrossSectionData_2.csv'
)

# Configure beam
sim.set_initial_beam_configuration([
    {"energy": 2.5, "charge": "plus", "percentage": 60},
    {"energy": 6.5, "charge": "0", "percentage": 40}
])

# Run simulation (null collision method recommended)
sim.run_simulation_null_collision(progress_interval=5000)

# Analyze results
stats = sim.get_summary_stats()
print(stats)

# Plot
sim.plot_density_profile()
sim.plot_cross_sections()
sim.plot_results()
```

## 📊 Comparison: Old vs New

### Creating a Simulation

**BEFORE (Old monolithic file):**
```python
# In NewNinoClaude_4.py, line by line:
sim = ProtonSimulation(n_protons=100_000, z_max=30.0, z_points=7500)
sim.setup_uniform_rb_profile(rb_max=1e13)
sim.load_cross_section_data(CROSS_SECTION_FILE)
sim.set_initial_beam_configuration([{"energy": 2.5, "charge": "plus", "percentage": 100}])
sim.run_simulation()
sim.plot_results()
```

**AFTER (New modular package):**
```python
# Import from clean package
from proton_simulation import ProtonSimulation

# Same code works! But now you can also use method chaining:
sim = (ProtonSimulation(n_protons=100_000)
       .setup_uniform_rb_profile(rb_max=1e13)
       .load_cross_section_data('CrossSectionData_2.csv')
       .set_initial_beam_configuration([
           {"energy": 2.5, "charge": "plus", "percentage": 100}
       ])
       .run_simulation_null_collision()
       .plot_results())
```

### Parameter Sweeps

**BEFORE:**
```python
# Everything in one file, had to scroll through 1735 lines
# to find ParameterSweep class around line 1075
```

**AFTER:**
```python
# Clean import
from proton_simulation import ParameterSweep
import numpy as np

# Create sweep
sweep = ParameterSweep({
    'n_protons': 50_000,
    'z_max': 30,
    'z_points': 7500
})

# Run sweep
thickness_values = np.logspace(12, 15, 20)
results = sweep.run_thickness_sweep(
    thickness_values,
    'CrossSectionData_2.csv',
    output_dir='Output',
    use_null_collision=True
)

# Plot
sweep.plot_comparison()
```

## 🔧 Common Tasks

### Change Rb Profile Type

```python
from proton_simulation import ProtonSimulation

sim = ProtonSimulation(n_protons=100_000)

# Option 1: Uniform
sim.setup_uniform_rb_profile(rb_max=1e13)

# Option 2: Gaussian (specify peak density)
sim.setup_gaussian_rb_profile(rb_max=1e13, sigma_rb=5.0, center=15.0)

# Option 3: Gaussian (specify areal density - recommended!)
sim.setup_gaussian_rb_profile(areal_density=1e13, sigma_rb=5.0, center=15.0)

# Option 4: Custom from arrays
z_data = [0, 5, 10, 15, 20, 25, 30]
density_data = [1e12, 2e12, 3e12, 3e12, 2e12, 1e12, 0.5e12]
sim.setup_custom_rb_profile(z_data, density_data, profile_name="my_profile")

# Option 5: Load from CSV
sim.load_rb_profile_from_csv('my_density_profile.csv')
```

### Use Different Simulation Method

```python
# Method 1: Exponential sampling (original, faster but may have bias)
sim.run_simulation(progress_interval=10000)

# Method 2: Null collision (recommended, more accurate)
sim.run_simulation_null_collision(progress_interval=10000)
```

### Export Results

```python
# After running simulation
sim.export_results('my_results.csv', directory='Output')

# This creates two files:
# - my_results.csv (individual proton data)
# - my_results_counts.csv (summary by energy/charge)
```

### Get Statistics Without Plots

```python
# Run simulation
sim.run_simulation_null_collision()

# Get summary statistics
stats = sim.get_summary_stats()

print(f"Total protons: {stats['n_protons']}")
print(f"Areal density: {stats['areal_density']:.2e}")
print(f"Charge distribution: {stats['charge_distribution']}")
print(f"Average interactions: {stats['avg_interactions']:.2f}")
print(f"Non-interacting fraction: {stats['non_interacting_fraction']:.2%}")
```

## 🛠️ Customization

### Modify Plotting
Edit `proton_simulation/plotting.py` to customize:
- Colors, markers, line styles
- Plot layouts
- Labels and titles
- Additional plots

### Add New Profile Type
Edit `proton_simulation/profiles.py` to add:
- Exponential profiles
- Multi-Gaussian profiles
- Step functions
- Custom analytical functions

### Modify Physics
Edit `proton_simulation/physics.py` to:
- Add energy loss
- Add new interaction types
- Modify cross-section handling

### Change Constants
Edit `proton_simulation/config.py` to change:
- Default number of protons
- Default z_max
- Default Gaussian parameters
- Progress reporting frequency

## ⚠️ Important Notes

### File Paths
Update the paths in `run_simulation.py` to match your system:
```python
CROSS_SECTION_FILE = "C:/Users/acannavo/OneDrive - Brookhaven National Laboratory/RBCell Simulation/CrossSectionData_2.csv"
EXPERIMENTAL_FILE = "C:/Users/acannavo/OneDrive - Brookhaven National Laboratory/RBCell Simulation/CurrentVsRbThick.csv"
OUTPUT_DIR = "C:/Users/acannavo/OneDrive - Brookhaven National Laboratory/RBCell Simulation/Output"
```

### Dependencies
You need these packages:
```bash
pip install numpy pandas matplotlib
```

Or if using Anaconda (recommended):
```bash
conda install numpy pandas matplotlib
```

## 🐛 Troubleshooting

### Import Error
```
ImportError: No module named 'proton_simulation'
```
**Solution:** Make sure you're in the project directory:
```bash
cd C:\Users\acannavo\Desktop\FirstPythonPriject
python your_script.py
```

### File Not Found Error
```
FileNotFoundError: Cross section data file not found
```
**Solution:** Update the file path or copy data files to current directory:
```python
sim.load_cross_section_data('CrossSectionData_2.csv')  # Local file
```

## 📚 Next Steps

1. **Test the code:**
   ```bash
   python quick_test.py
   ```

2. **Run a simulation:**
   ```bash
   python run_simulation.py
   ```

3. **Customize for your needs:**
   - Edit `run_simulation.py` with your parameters
   - Create your own scripts using the examples

4. **Optimize (Future):**
   - Add Numba JIT for 20-100x speedup
   - Add multiprocessing for parallel runs
   - Implement energy loss physics

## 🎓 Learning the Code

**Start here:** `run_simulation.py` - Complete examples

**Main class:** `proton_simulation/simulation.py` - ProtonSimulation class

**For sweeps:** `proton_simulation/analysis.py` - ParameterSweep class

**For physics:** `proton_simulation/physics.py` - Cross-sections & interactions

**For profiles:** `proton_simulation/profiles.py` - Density profiles

**For plotting:** `proton_simulation/plotting.py` - Visualization

## 💡 Tips

1. **Use method chaining** for cleaner code
2. **Use null collision method** for accuracy with variable density
3. **Start with small n_protons** (1,000-10,000) for testing
4. **Export results** to CSV for analysis in Excel/Matlab
5. **Check the README.md** for more details

---

**Questions?** Check the other documentation files:
- `README.md` - Overview and features
- `REFACTORING_SUMMARY.md` - What changed and why
- `VERIFICATION_CHECKLIST.md` - Code verification details
