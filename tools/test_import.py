"""
Quick test to verify the new modular structure works correctly.
Run this to check that all modules import properly.
"""

print("Testing new modular structure...")
print("-" * 60)

try:
    # Test imports
    print("1. Importing package...")
    from proton_simulation import ProtonSimulation, ParameterSweep
    print("   ✓ Main classes imported successfully")

    print("\n2. Importing modules...")
    from proton_simulation import config, profiles, physics, plotting, simulation, analysis
    print("   ✓ All modules imported successfully")

    print("\n3. Checking constants...")
    from proton_simulation import CHARGE_STATES, DEFAULT_CONFIG
    print(f"   ✓ CHARGE_STATES: {CHARGE_STATES}")
    print(f"   ✓ DEFAULT_CONFIG: {DEFAULT_CONFIG}")

    print("\n4. Creating test simulation object...")
    sim = ProtonSimulation(n_protons=1000)
    print(f"   ✓ ProtonSimulation created with {sim.n_protons} protons")

    print("\n" + "=" * 60)
    print("SUCCESS! All modules working correctly.")
    print("=" * 60)
    print("\nYou can now run: python run_simulation.py")

except ImportError as e:
    print(f"\n✗ Import error: {e}")
    print("\nMake sure you're running this from the project directory:")
    print("  cd C:\\Users\\acannavo\\Desktop\\FirstPythonPriject")
    print("  python test_import.py")

except Exception as e:
    print(f"\n✗ Unexpected error: {e}")
