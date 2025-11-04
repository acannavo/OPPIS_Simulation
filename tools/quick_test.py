#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Quick test of the refactored code structure.
This will import and create a minimal simulation to verify everything works.
"""

import sys
import traceback

print("=" * 70)
print("TESTING REFACTORED PROTON SIMULATION PACKAGE")
print("=" * 70)

# Test 1: Import the package
print("\n[TEST 1] Importing main package...")
try:
    from proton_simulation import ProtonSimulation, ParameterSweep
    print("[OK] SUCCESS: Main classes imported")
except Exception as e:
    print(f"[FAIL] FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 2: Import constants
print("\n[TEST 2] Importing constants...")
try:
    from proton_simulation import CHARGE_STATES, DEFAULT_CONFIG
    print(f"[OK] SUCCESS: CHARGE_STATES = {CHARGE_STATES}")
    print(f"[OK] SUCCESS: DEFAULT_CONFIG = {DEFAULT_CONFIG}")
except Exception as e:
    print(f"[FAIL] FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 3: Create a simulation object
print("\n[TEST 3] Creating ProtonSimulation object...")
try:
    sim = ProtonSimulation(n_protons=1000, z_max=30.0, z_points=100)
    print(f"[OK] SUCCESS: Created simulation with {sim.n_protons} protons")
    print(f"  - z_max: {sim.z_max} cm")
    print(f"  - z_points: {sim.z_points}")
except Exception as e:
    print(f"[FAIL] FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 4: Set up a density profile
print("\n[TEST 4] Setting up uniform Rb profile...")
try:
    sim.setup_uniform_rb_profile(rb_max=1e12)
    print(f"[OK] SUCCESS: Uniform profile created")
    print(f"  - Areal density: {sim.density_profile.areal_density:.2e} atoms/cm²")
except Exception as e:
    print(f"[FAIL] FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 5: Test Gaussian profile
print("\n[TEST 5] Setting up Gaussian Rb profile...")
try:
    sim.setup_gaussian_rb_profile(areal_density=1e13, sigma_rb=5.0, center=15.0)
    print(f"[OK] SUCCESS: Gaussian profile created")
    print(f"  - Areal density: {sim.density_profile.areal_density:.2e} atoms/cm²")
    error_pct = abs(sim.density_profile.areal_density - 1e13) / 1e13 * 100
    print(f"  - Error from target: {error_pct:.4f}%")
except Exception as e:
    print(f"[FAIL] FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 6: Test beam configuration
print("\n[TEST 6] Setting up beam configuration...")
try:
    sim.set_initial_beam_configuration([
        {"energy": 2.5, "charge": "plus", "percentage": 60},
        {"energy": 6.5, "charge": "0", "percentage": 40}
    ])
    print(f"[OK] SUCCESS: Beam configuration set")
    print(f"  - Total protons configured: {len(sim.proton_charges)}")
except Exception as e:
    print(f"[FAIL] FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 7: Import all submodules
print("\n[TEST 7] Testing all submodule imports...")
try:
    from proton_simulation import config
    from proton_simulation import profiles
    from proton_simulation import physics
    from proton_simulation import plotting
    from proton_simulation import simulation
    from proton_simulation import analysis
    print("[OK] SUCCESS: All submodules imported")
    print(f"  - config: {config.__name__}")
    print(f"  - profiles: {profiles.__name__}")
    print(f"  - physics: {physics.__name__}")
    print(f"  - plotting: {plotting.__name__}")
    print(f"  - simulation: {simulation.__name__}")
    print(f"  - analysis: {analysis.__name__}")
except Exception as e:
    print(f"[FAIL] FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 8: Create ParameterSweep object
print("\n[TEST 8] Creating ParameterSweep object...")
try:
    sweep = ParameterSweep({'n_protons': 1000, 'z_max': 30, 'z_points': 100})
    print(f"[OK] SUCCESS: ParameterSweep created")
    print(f"  - Base config: {sweep.base_config}")
except Exception as e:
    print(f"[FAIL] FAILED: {e}")
    traceback.print_exc()
    sys.exit(1)

# Final summary
print("\n" + "=" * 70)
print("ALL TESTS PASSED! [OK]")
print("=" * 70)
print("\nThe refactored code structure is working correctly!")
print("\nYou can now:")
print("  1. Run full simulations with: python run_simulation.py")
print("  2. Import in your own scripts: from proton_simulation import ProtonSimulation")
print("  3. Customize by editing individual modules in proton_simulation/")
print("=" * 70)
