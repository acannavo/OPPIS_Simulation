# -*- coding: utf-8 -*-
"""
Parameter sweep and analysis tools for comparing simulation runs.

@author: acannavo
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from typing import Dict, Optional, Union

from .simulation import ProtonSimulation


class ParameterSweep:
    """Class for running parameter sweeps with null collision method support."""

    def __init__(self, base_simulation_config: Dict):
        """
        Initialize parameter sweep.

        Parameters:
        -----------
        base_simulation_config : Dict
            Base configuration for simulations (n_protons, z_max, z_points)
        """
        self.base_config = base_simulation_config
        self.results = {}
        self.experimental_data = None

    def run_thickness_sweep(self, thickness_values: np.ndarray,
                           cross_section_file: Union[str, Path],
                           output_dir: Optional[Union[str, Path]] = None,
                           profile_type: Optional[str] = None,
                           use_null_collision: bool = True,
                           progress_interval: int = 20000) -> Dict:
        """
        Run simulations for different Rb areal density values.

        Parameters:
        -----------
        thickness_values : np.ndarray
            Array of AREAL DENSITY values to simulate (atoms/cm²)
        cross_section_file : str or Path
            Path to cross-section data file
        output_dir : str or Path, optional
            Directory to save individual simulation results
        profile_type : str, optional
            'uniform' or 'gaussian'
        use_null_collision : bool
            If True, use null collision method (recommended)
        progress_interval : int
            Show progress every N protons

        Returns:
        --------
        Dict
            Dictionary mapping areal density values to simulation results
        """
        method_name = "null collision" if use_null_collision else "exponential sampling"
        print(f"Running thickness sweep for {len(thickness_values)} areal density values using {method_name} method...")

        # Determine profile type
        if profile_type is None:
            profile_type = self.base_config.get('density_profile', 'uniform')

        print(f"Profile type: {profile_type}")

        if use_null_collision:
            print("Using null collision method for accurate variable density transport")
        else:
            print("WARNING: Using original exponential sampling - may have bias for variable density profiles")

        for i, areal_density in enumerate(thickness_values):
            print(f"\nSweep progress: {i+1}/{len(thickness_values)} (areal density = {areal_density:.2e} atoms/cm²)")

            # Create simulation
            sim_config = {k: v for k, v in self.base_config.items()
                         if k not in ['density_profile', 'beam_config']}
            sim = ProtonSimulation(**sim_config)

            # Setup profile based on type
            if profile_type == 'uniform':
                rb_max = areal_density / sim.z_max
                sim.setup_uniform_rb_profile(rb_max=rb_max)

            elif profile_type == 'gaussian':
                sim.setup_gaussian_rb_profile(
                    areal_density=areal_density,
                    sigma_rb=5.0,
                    center=15.0
                )
            else:
                raise ValueError(f"Unknown profile type: {profile_type}")

            # Setup and run simulation
            sim.load_cross_section_data(cross_section_file)
            sim.set_initial_beam_configuration([
                {"energy": 2.5, "charge": "plus", "percentage": 100}
            ])

            if use_null_collision:
                sim.run_simulation_null_collision(progress_interval=progress_interval)
            else:
                sim.run_simulation(progress_interval=progress_interval)

            # Store results
            self.results[areal_density] = sim.get_summary_stats()
            self.results[areal_density]['transport_method'] = method_name
            self.results[areal_density]['profile_type'] = profile_type

            # Export individual results if directory specified
            if output_dir is not None:
                filename = f"{areal_density:.2e}.csv"
                sim.export_results(filename, output_dir)

        print(f"Thickness sweep completed using {method_name} method!")
        return self.results

    def compare_methods(self, thickness_values: np.ndarray,
                       cross_section_file: Union[str, Path],
                       profile_type: str = 'gaussian',
                       n_test_points: int = 3) -> Dict:
        """
        Compare null collision vs exponential sampling methods.

        Parameters:
        -----------
        thickness_values : np.ndarray
            Array of areal density values to test
        cross_section_file : str or Path
            Path to cross-section data file
        profile_type : str
            'uniform' or 'gaussian'
        n_test_points : int
            Number of test points to compare

        Returns:
        --------
        Dict
            Comparison results
        """
        print(f"Comparing transport methods for {profile_type} profiles...")

        test_indices = np.linspace(0, len(thickness_values)-1, n_test_points, dtype=int)
        test_values = thickness_values[test_indices]

        comparison = {}

        for areal_density in test_values:
            print(f"\nTesting areal density: {areal_density:.2e}")

            results_comparison = {}

            for use_null_collision in [True, False]:
                method_name = "null_collision" if use_null_collision else "exponential_sampling"
                print(f"  Running {method_name}...")

                sim_config = {k: v for k, v in self.base_config.items()
                             if k not in ['density_profile', 'beam_config']}
                sim = ProtonSimulation(**sim_config)

                # Setup profile
                if profile_type == 'uniform':
                    rb_max = areal_density / sim.z_max
                    sim.setup_uniform_rb_profile(rb_max=rb_max)
                elif profile_type == 'gaussian':
                    sim.setup_gaussian_rb_profile(
                        areal_density=areal_density,
                        sigma_rb=5.0,
                        center=15.0
                    )

                sim.load_cross_section_data(cross_section_file)
                sim.set_initial_beam_configuration([
                    {"energy": 2.5, "charge": "plus", "percentage": 100}
                ])

                if use_null_collision:
                    sim.run_simulation_null_collision(progress_interval=50000)
                else:
                    sim.run_simulation(progress_interval=50000)

                results_comparison[method_name] = sim.get_summary_stats()

            comparison[areal_density] = results_comparison

            # Print comparison
            null_stats = results_comparison['null_collision']
            exp_stats = results_comparison['exponential_sampling']

            print(f"  Results comparison:")
            print(f"    Null collision - Interactions: {null_stats['avg_interactions']:.3f}")
            print(f"    Exponential   - Interactions: {exp_stats['avg_interactions']:.3f}")

            diff_pct = 100 * abs(null_stats['avg_interactions'] - exp_stats['avg_interactions']) / null_stats['avg_interactions']
            print(f"    Relative difference: {diff_pct:.2f}%")

        return comparison

    def load_experimental_data(self, filepath: Union[str, Path]) -> None:
        """Load experimental data for comparison."""
        self.experimental_data = pd.read_csv(filepath)
        print(f"Experimental data loaded: {filepath}")

    def plot_comparison(self, count_condition: Optional[Dict] = None) -> None:
        """
        Plot simulation results against experimental data.

        Parameters:
        -----------
        count_condition : Dict, optional
            Conditions for counting specific protons
        """
        if not self.results:
            raise ValueError("No simulation results available.")

        # Extract simulation data
        thicknesses = sorted(self.results.keys())

        if count_condition is not None:
            print("Custom counting conditions not yet implemented in this version.")
            counts = [self.results[t]['charge_distribution'].get('0', 0) for t in thicknesses]
        else:
            counts = [self.results[t]['charge_distribution'].get('0', 0) for t in thicknesses]

        # Create plot
        fig, ax1 = plt.subplots(figsize=(10, 6))

        # Plot simulation results
        ax1.plot(thicknesses, counts, marker='o', linestyle='-', color='blue',
                linewidth=2, markersize=6, label='Simulation Results')
        ax1.set_xlabel('Rb Thickness [atoms/cm²]', fontsize=12)
        ax1.set_ylabel('Count of Neutral Protons', color='blue', fontsize=12)
        ax1.set_xscale("log")
        ax1.tick_params(axis='y', labelcolor='blue')
        ax1.grid(True, alpha=0.3)

        # Plot experimental data if available
        if self.experimental_data is not None:
            ax2 = ax1.twinx()
            ax2.plot(self.experimental_data['Rb_Thickness'], self.experimental_data['Current'],
                    marker='s', linestyle='-', color='red', linewidth=2, markersize=6,
                    label='Experimental Data')
            ax2.set_ylabel('Current (Experimental)', color='red', fontsize=12)
            ax2.tick_params(axis='y', labelcolor='red')

            ax1.legend(loc='upper left')
            ax2.legend(loc='upper right')
        else:
            ax1.legend()

        plt.title('Simulation Results vs Rb Thickness', fontsize=14)
        plt.tight_layout()
        plt.show()

    def plot_charge_counts(self, output_dir: Union[str, Path],
                          energy_filter: Optional[float] = None) -> None:
        """
        Plot charge state counts vs Rb thickness from exported count files.

        Parameters:
        -----------
        output_dir : str or Path
            Directory containing the exported count CSV files
        energy_filter : float, optional
            If specified, only plot counts for this energy value
        """
        output_dir = Path(output_dir)

        if not output_dir.exists():
            raise ValueError(f"Output directory does not exist: {output_dir}")

        count_files = list(output_dir.glob("*_counts.csv"))

        if not count_files:
            raise ValueError(f"No count files found in {output_dir}")

        print(f"Found {len(count_files)} count files")

        thickness_data = {}

        for file_path in count_files:
            thickness_str = file_path.stem.replace('_counts', '')
            try:
                thickness = float(thickness_str)
            except ValueError:
                print(f"Warning: Could not parse thickness from filename {file_path.name}")
                continue

            df = pd.read_csv(file_path)

            if energy_filter is not None:
                df = df[df['energy'] == energy_filter]

            charge_counts = dict(zip(df['charge'], df['counts']))

            thickness_data[thickness] = {
                'plus': charge_counts.get('plus', 0),
                '0': charge_counts.get('0', 0),
                'minus': charge_counts.get('minus', 0)
            }

        if not thickness_data:
            raise ValueError("No valid data found in count files")

        sorted_thicknesses = sorted(thickness_data.keys())

        plus_counts = [thickness_data[t]['plus'] for t in sorted_thicknesses]
        neutral_counts = [thickness_data[t]['0'] for t in sorted_thicknesses]
        minus_counts = [thickness_data[t]['minus'] for t in sorted_thicknesses]

        # Create the plot
        fig, ax = plt.subplots(figsize=(12, 8))

        ax.plot(sorted_thicknesses, plus_counts, marker='o', linestyle='-',
                color='red', linewidth=2, markersize=6, label='H⁺ (plus)')
        ax.plot(sorted_thicknesses, neutral_counts, marker='s', linestyle='-',
                color='blue', linewidth=2, markersize=6, label='H⁰ (neutral)')
        ax.plot(sorted_thicknesses, minus_counts, marker='^', linestyle='-',
                color='green', linewidth=2, markersize=6, label='H⁻ (minus)')

        ax.set_xlabel('Rb Thickness [atoms/cm²]', fontsize=14)
        ax.set_ylabel('Proton Counts', fontsize=14)
        ax.set_xscale('log')
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=12)

        title = 'Proton Charge State Counts vs Rb Thickness'
        if energy_filter is not None:
            title += f' (Energy = {energy_filter} keV)'
        ax.set_title(title, fontsize=16)

        plt.tight_layout()

        # Show statistics
        print("\nSummary statistics:")
        print(f"Thickness range: {min(sorted_thicknesses):.2e} - {max(sorted_thicknesses):.2e} atoms/cm²")
        print(f"Total files processed: {len(sorted_thicknesses)}")

        if energy_filter is not None:
            print(f"Energy filter applied: {energy_filter} keV")
        else:
            print("No energy filter applied (all energies included)")

        plt.show()
