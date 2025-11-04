# -*- coding: utf-8 -*-
"""
Main script for running proton-rubidium Monte Carlo simulations.

This demonstrates the usage of the refactored modular simulation package.

@author: acannavo
"""

from proton_simulation import ProtonSimulation, ParameterSweep

# Configuration - Update these paths to your actual file locations
CROSS_SECTION_FILE = "C:/Users/acannavo/OneDrive - Brookhaven National Laboratory/RBCell Simulation/CrossSectionData_2.csv"
EXPERIMENTAL_FILE = "C:/Users/acannavo/OneDrive - Brookhaven National Laboratory/RBCell Simulation/CurrentVsRbThick.csv"
OUTPUT_DIR = "C:/Users/acannavo/OneDrive - Brookhaven National Laboratory/RBCell Simulation/Output"


def run_single_simulation():
    """
    Example 1: Single simulation with custom parameters.
    """
    print("=" * 60)
    print("EXAMPLE 1: Single Simulation with Uniform Rb Profile")
    print("=" * 60)

    try:
        # Create and configure simulation using method chaining
        sim = (ProtonSimulation(n_protons=100000)
               .setup_uniform_rb_profile(rb_max=1.6e12)
               .load_cross_section_data(CROSS_SECTION_FILE)
               .set_initial_beam_configuration([
                   {"energy": 2.5, "charge": "plus", "percentage": 60},
                   {"energy": 6.5, "charge": "0", "percentage": 40}
               ])
               .run_simulation(progress_interval=10000))

        # Generate plots
        print("\nGenerating visualizations...")
        sim.plot_density_profile()
        sim.plot_cross_sections()
        sim.plot_results()

        # Export results
        export_path = sim.export_results("single_simulation.csv", OUTPUT_DIR)
        print(f"\nResults exported to: {export_path}")

        # Get summary statistics
        stats = sim.get_summary_stats()
        print(f"\nSummary: {stats['charge_distribution']}")

    except FileNotFoundError as e:
        print(f"Error: {e}")
        print("Please update the file paths in the configuration section.")
    except Exception as e:
        print(f"Simulation error: {e}")


def run_gaussian_simulation():
    """
    Example 2: Simulation with Gaussian density profile.
    """
    print("\n" + "=" * 60)
    print("EXAMPLE 2: Simulation with Gaussian Rb Profile")
    print("=" * 60)

    try:
        sim = (ProtonSimulation(n_protons=50000)
               .setup_gaussian_rb_profile(
                   areal_density=1e13,  # Specify areal density directly
                   sigma_rb=5.0,
                   center=15.0
               )
               .load_cross_section_data(CROSS_SECTION_FILE)
               .set_initial_beam_configuration([
                   {"energy": 2.5, "charge": "plus", "percentage": 100}
               ])
               .run_simulation_null_collision(progress_interval=10000))  # Use null collision method

        sim.plot_results()

    except Exception as e:
        print(f"Simulation error: {e}")


def run_parameter_sweep():
    """
    Example 3: Parameter sweep over different Rb thicknesses.
    """
    print("\n" + "=" * 60)
    print("EXAMPLE 3: Parameter Sweep")
    print("=" * 60)

    try:
        # Define sweep parameters
        import numpy as np
        thickness_values = np.logspace(12, 14, 10)  # 10 points from 1e12 to 1e14

        # Base configuration
        base_config = {
            'n_protons': 50000,  # Smaller for faster sweep
            'z_max': 30,
            'z_points': 7500
        }

        # Create and run sweep
        sweep = ParameterSweep(base_config)

        # Optionally load experimental data for comparison
        # sweep.load_experimental_data(EXPERIMENTAL_FILE)

        # Run the sweep
        results = sweep.run_thickness_sweep(
            thickness_values,
            CROSS_SECTION_FILE,
            output_dir=OUTPUT_DIR,
            profile_type='uniform',
            use_null_collision=True,
            progress_interval=10000
        )

        # Plot comparison
        sweep.plot_comparison()

        # Plot charge counts from exported files
        # sweep.plot_charge_counts(OUTPUT_DIR)

        print(f"\nSweep completed! Processed {len(results)} thickness values.")

    except Exception as e:
        print(f"Parameter sweep error: {e}")


def compare_methods():
    """
    Example 4: Compare null collision vs exponential sampling methods.
    """
    print("\n" + "=" * 60)
    print("EXAMPLE 4: Method Comparison")
    print("=" * 60)

    try:
        import numpy as np
        thickness_values = np.logspace(12, 13, 5)

        base_config = {
            'n_protons': 20000,
            'z_max': 30,
            'z_points': 7500
        }

        sweep = ParameterSweep(base_config)

        comparison = sweep.compare_methods(
            thickness_values,
            CROSS_SECTION_FILE,
            profile_type='gaussian',
            n_test_points=3
        )

        print("\nComparison completed!")
        print("Check the printed statistics above for differences between methods.")

    except Exception as e:
        print(f"Comparison error: {e}")


if __name__ == "__main__":
    print("=" * 60)
    print("MONTE CARLO PROTON-RUBIDIUM SIMULATION")
    print("Modular Version 2.0")
    print("=" * 60)

    # Run examples - comment/uncomment as needed

    # Example 1: Single simulation
    run_single_simulation()

    # Example 2: Gaussian profile with null collision
    # run_gaussian_simulation()

    # Example 3: Parameter sweep
    # run_parameter_sweep()

    # Example 4: Method comparison
    # compare_methods()

    print("\n" + "=" * 60)
    print("SIMULATION COMPLETE")
    print("=" * 60)

    print("\nQuick Reference:")
    print("-" * 60)
    print("Basic usage:")
    print("  sim = ProtonSimulation(n_protons=100_000)")
    print("  sim.setup_gaussian_rb_profile(rb_max=1e13)")
    print("  sim.load_cross_section_data('your_file.csv')")
    print("  sim.set_initial_beam_configuration([config])")
    print("  sim.run_simulation_null_collision()  # Recommended")
    print("  sim.plot_results()")
    print("  sim.export_results('output.csv')")
    print("\nParameter sweeps:")
    print("  sweep = ParameterSweep(config)")
    print("  sweep.run_thickness_sweep(thickness_array, cross_section_file)")
    print("  sweep.plot_comparison()")
    print("=" * 60)
