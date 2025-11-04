# -*- coding: utf-8 -*-
"""
Core Monte Carlo simulation of proton-rubidium interactions.

Monte Carlo simulation of proton interactions with rubidium vapor.
Refactored into modular structure.

9-7-2025: Added the Null-collision method - exponential sampling was a biased method

@author: acannavo
"""

import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional, Union

from .config import CHARGE_STATES, DEFAULT_CONFIG, DEFAULT_PROGRESS_INTERVAL
from .physics import CrossSectionData, process_interaction
from .profiles import (
    DensityProfile,
    setup_uniform_profile,
    setup_gaussian_profile,
    setup_custom_profile,
    load_profile_from_csv
)
from .plotting import plot_density_profile, plot_cross_sections, plot_simulation_results


class ProtonSimulation:
    """
    Monte Carlo simulation of proton interactions with rubidium vapor.

    Handles proton transport, charge state changes, and interaction statistics
    in a rubidium cell with configurable density profiles.
    """

    def __init__(self, n_protons: int = DEFAULT_CONFIG['n_protons'],
                 z_max: float = DEFAULT_CONFIG['z_max'],
                 z_points: int = DEFAULT_CONFIG['z_points']):
        """
        Initialize the simulation.

        Parameters:
        -----------
        n_protons : int
            Number of protons to simulate
        z_max : float
            Maximum z position (cm)
        z_points : int
            Number of points for density profile discretization
        """
        self.n_protons = n_protons
        self.z_max = z_max
        self.z_points = z_points

        # Spatial grid
        self.z = np.linspace(0, z_max, z_points)

        # Density profile
        self.density_profile: Optional[DensityProfile] = None

        # Cross-section data
        self.cross_sections = CrossSectionData()

        # Proton arrays
        self.proton_positions = None
        self.proton_charges = None
        self.proton_energies = None

        self.interaction_positions = {
            'charge_exchange': [],
            'ionization': [],
            'electron_capture': [],
            'all': [],
        }

        self.first_interaction_positions = {
            'charge_exchange': [],
            'ionization': [],
            'electron_capture': [],
            'all': [],
        }

        self.charge_abundances = {state: 0 for state in CHARGE_STATES}
        self.proton_interaction_counts = None
        self.non_interacting_count = 0

        self.final_charges = []
        self.final_energies = []

        # Configuration tracking
        self.initial_config = None

    # ========== Density Profile Setup Methods ==========

    def setup_uniform_rb_profile(self, rb_max: float = 1e13) -> 'ProtonSimulation':
        """
        Set up uniform rubidium density profile.

        Parameters:
        -----------
        rb_max : float
            Uniform rubidium density (atoms/cm³)

        Returns:
        --------
        ProtonSimulation
            Self for method chaining
        """
        self.density_profile = setup_uniform_profile(self.z, rb_max)
        return self

    def setup_gaussian_rb_profile(self, rb_max: Optional[float] = None,
                                  areal_density: Optional[float] = None,
                                  sigma_rb: float = 5.0,
                                  center: float = 15.0) -> 'ProtonSimulation':
        """
        Set up Gaussian rubidium density profile.

        Parameters:
        -----------
        rb_max : float, optional
            Peak rubidium density (atoms/cm³)
        areal_density : float, optional
            Target areal density (atoms/cm²)
        sigma_rb : float
            Standard deviation of Gaussian profile (cm)
        center : float
            Center position of Gaussian (cm)

        Returns:
        --------
        ProtonSimulation
            Self for method chaining
        """
        self.density_profile = setup_gaussian_profile(
            self.z, rb_max, areal_density, sigma_rb, center
        )
        return self

    def setup_custom_rb_profile(self, z_data: Union[np.ndarray, List],
                               density_data: Union[np.ndarray, List],
                               profile_name: str = "custom") -> 'ProtonSimulation':
        """
        Set up custom rubidium density profile from data arrays.

        Parameters:
        -----------
        z_data : array-like
            Position coordinates (cm)
        density_data : array-like
            Density values (atoms/cm³)
        profile_name : str
            Name for this custom profile

        Returns:
        --------
        ProtonSimulation
            Self for method chaining
        """
        self.density_profile = setup_custom_profile(
            self.z, z_data, density_data, profile_name
        )
        return self

    def load_rb_profile_from_csv(self, csv_file_path: Union[str, Path],
                                z_column: str = "z",
                                density_column: str = "density",
                                profile_name: Optional[str] = None) -> 'ProtonSimulation':
        """
        Load rubidium density profile from CSV file.

        Parameters:
        -----------
        csv_file_path : str or Path
            Path to CSV file
        z_column : str
            Name of column containing z positions
        density_column : str
            Name of column containing density values
        profile_name : str, optional
            Name for this profile

        Returns:
        --------
        ProtonSimulation
            Self for method chaining
        """
        self.density_profile = load_profile_from_csv(
            self.z, csv_file_path, z_column, density_column, profile_name
        )
        return self

    # ========== Cross-Section Methods ==========

    def load_cross_section_data(self, csv_file_path: Union[str, Path]) -> 'ProtonSimulation':
        """
        Load and interpolate cross-section data from CSV file.

        Parameters:
        -----------
        csv_file_path : str or Path
            Path to cross-section data CSV file

        Returns:
        --------
        ProtonSimulation
            Self for method chaining
        """
        self.cross_sections.load_from_csv(csv_file_path)
        return self

    # ========== Beam Configuration ==========

    def set_initial_beam_configuration(self, config: List[Dict]) -> 'ProtonSimulation':
        """
        Set initial proton beam configuration.

        Parameters:
        -----------
        config : List[Dict]
            Configuration list: [{"energy": float, "charge": str, "percentage": float}, ...]

        Returns:
        --------
        ProtonSimulation
            Self for method chaining
        """
        # Validate configuration
        total_percentage = sum(cfg["percentage"] for cfg in config)
        if abs(total_percentage - 100) > 1e-6:
            raise ValueError(f"Percentages must sum to 100, got {total_percentage}")

        self.initial_config = config

        # Initialize proton arrays
        self.proton_positions = np.zeros(self.n_protons)
        self.proton_charges = np.empty(self.n_protons, dtype=object)
        self.proton_energies = np.empty(self.n_protons)

        # Populate based on configuration
        start_idx = 0
        for cfg in config:
            count = int(self.n_protons * (cfg["percentage"] / 100))
            end_idx = start_idx + count

            self.proton_charges[start_idx:end_idx] = cfg["charge"]
            self.proton_energies[start_idx:end_idx] = cfg["energy"]
            start_idx = end_idx

        print(f"Initial beam configuration set:")
        for cfg in config:
            count = int(self.n_protons * (cfg["percentage"] / 100))
            print(f"  {cfg['energy']} keV, charge '{cfg['charge']}': {count} protons ({cfg['percentage']}%)")

        return self

    # ========== Simulation Execution ==========

    def run_simulation(self, progress_interval: int = DEFAULT_PROGRESS_INTERVAL) -> 'ProtonSimulation':
        """
        Run the Monte Carlo simulation using exponential sampling.

        Parameters:
        -----------
        progress_interval : int
            Print progress every N protons

        Returns:
        --------
        ProtonSimulation
            Self for method chaining
        """
        self._validate_simulation_setup()
        self._reset_results()
        self.proton_interaction_counts = np.zeros(self.n_protons, dtype=int)

        print("Starting Monte Carlo simulation (exponential sampling method)...")

        for i in range(self.n_protons):
            if i % progress_interval == 0:
                print(f"Progress: {i/self.n_protons*100:.1f}% ({i}/{self.n_protons})")

            self._simulate_single_proton(i)

        print("Simulation completed!")
        self._calculate_final_statistics()

        return self

    def run_simulation_null_collision(self, progress_interval: int = DEFAULT_PROGRESS_INTERVAL) -> 'ProtonSimulation':
        """
        Run simulation using null collision method (more accurate for variable density).

        Parameters:
        -----------
        progress_interval : int
            Print progress every N protons

        Returns:
        --------
        ProtonSimulation
            Self for method chaining
        """
        self._validate_simulation_setup()
        self._reset_results()
        self.proton_interaction_counts = np.zeros(self.n_protons, dtype=int)

        print("Starting Monte Carlo simulation (null collision method)...")

        for i in range(self.n_protons):
            if i % progress_interval == 0:
                print(f"Progress: {i/self.n_protons*100:.1f}% ({i}/{self.n_protons})")

            self._simulate_single_proton_null_collision(i)

        print("Simulation completed!")
        self._calculate_final_statistics()

        return self

    # ========== Internal Simulation Methods ==========

    def _validate_simulation_setup(self):
        """Validate that simulation is properly configured."""
        if self.density_profile is None:
            raise ValueError("Rb density profile not set. Call setup_*_rb_profile() first.")
        if self.proton_energies is None:
            raise ValueError("Initial beam not configured. Call set_initial_beam_configuration() first.")
        if self.cross_sections.interpolated_data is None:
            raise ValueError("Cross-section data not loaded. Call load_cross_section_data() first.")

    def _reset_results(self):
        """Reset all result arrays for a new simulation."""
        for key in self.interaction_positions:
            self.interaction_positions[key] = []
        for key in self.first_interaction_positions:
            self.first_interaction_positions[key] = []

        self.charge_abundances = {state: 0 for state in CHARGE_STATES}
        self.non_interacting_count = 0
        self.final_charges = []
        self.final_energies = []

    def _simulate_single_proton(self, proton_idx: int):
        """Simulate single proton using exponential sampling."""
        z_pos = 0.0
        charge = self.proton_charges[proton_idx]
        energy = self.proton_energies[proton_idx]
        first_interaction = True
        interacted = False
        interactions = 0

        rb_density = self.density_profile.get_density()

        while z_pos < self.z_max:
            n_Rb = np.interp(z_pos, self.z, rb_density)
            sigma_1, sigma_2 = self.cross_sections.interpolate_sigma(energy, charge)

            if n_Rb > 0 and (sigma_1 + sigma_2) > 0:
                lambda_mfp = 1 / (n_Rb * (sigma_1 + sigma_2))
                step = np.random.exponential(lambda_mfp)
                z_pos += step

                if z_pos < self.z_max:
                    interacted = True
                    interactions += 1

                    self.interaction_positions['all'].append(z_pos)

                    if first_interaction:
                        self.first_interaction_positions['all'].append(z_pos)
                        charge = process_interaction(
                            charge, sigma_1, sigma_2, z_pos, True,
                            self.interaction_positions,
                            self.first_interaction_positions
                        )
                        first_interaction = False
                    else:
                        charge = process_interaction(
                            charge, sigma_1, sigma_2, z_pos, False,
                            self.interaction_positions,
                            self.first_interaction_positions
                        )
            else:
                break

        if not interacted:
            self.non_interacting_count += 1

        self.charge_abundances[charge] += 1
        self.final_charges.append(charge)
        self.final_energies.append(energy)
        self.proton_interaction_counts[proton_idx] = interactions

    def _simulate_single_proton_null_collision(self, proton_idx: int):
        """Simulate single proton using null collision method."""
        z_pos = 0.0
        charge = self.proton_charges[proton_idx]
        energy = self.proton_energies[proton_idx]
        first_interaction = True
        interacted = False
        interactions = 0

        rb_density = self.density_profile.get_density()
        n_max = np.max(rb_density)
        sigma_max = self.cross_sections.get_max_cross_section()

        if n_max <= 0 or sigma_max <= 0:
            self.charge_abundances[charge] += 1
            self.final_charges.append(charge)
            self.final_energies.append(energy)
            self.non_interacting_count += 1
            self.proton_interaction_counts[proton_idx] = 0
            return

        lambda_fictitious = 1 / (n_max * sigma_max)

        while z_pos < self.z_max:
            step = np.random.exponential(lambda_fictitious)
            z_pos += step

            if z_pos >= self.z_max:
                break

            n_local = np.interp(z_pos, self.z, rb_density)
            sigma_1, sigma_2 = self.cross_sections.interpolate_sigma(energy, charge)
            sigma_local = sigma_1 + sigma_2

            if n_local > 0 and sigma_local > 0:
                prob_real = (n_local * sigma_local) / (n_max * sigma_max)
            else:
                prob_real = 0.0

            if np.random.rand() < prob_real:
                # REAL COLLISION
                interacted = True
                interactions += 1

                self.interaction_positions['all'].append(z_pos)

                if first_interaction:
                    self.first_interaction_positions['all'].append(z_pos)
                    charge = process_interaction(
                        charge, sigma_1, sigma_2, z_pos, True,
                        self.interaction_positions,
                        self.first_interaction_positions
                    )
                    first_interaction = False
                else:
                    charge = process_interaction(
                        charge, sigma_1, sigma_2, z_pos, False,
                        self.interaction_positions,
                        self.first_interaction_positions
                    )

        if not interacted:
            self.non_interacting_count += 1

        self.charge_abundances[charge] += 1
        self.final_charges.append(charge)
        self.final_energies.append(energy)
        self.proton_interaction_counts[proton_idx] = interactions

    def _calculate_final_statistics(self):
        """Calculate and print final simulation statistics."""
        print("\n=== SIMULATION RESULTS ===")
        print("Final Charge Distribution:")
        for charge_state, count in self.charge_abundances.items():
            percentage = (count / self.n_protons) * 100
            print(f"  {charge_state}: {count} ({percentage:.2f}%)")

        avg_interactions = np.mean(self.proton_interaction_counts)
        max_interactions = np.max(self.proton_interaction_counts)
        min_interactions = np.min(self.proton_interaction_counts)

        print(f"\nInteraction Statistics:")
        print(f"  Average interactions per proton: {avg_interactions:.2f}")
        print(f"  Maximum interactions: {max_interactions}")
        print(f"  Minimum interactions: {min_interactions}")

        non_interacting_percentage = (self.non_interacting_count / self.n_protons) * 100
        print(f"  Non-interacting protons: {self.non_interacting_count} ({non_interacting_percentage:.2f}%)")

        # Print mean free paths
        if self.density_profile and self.initial_config:
            print(f"\nMean Free Paths (at areal density = {self.density_profile.areal_density:.2e}):")
            avg_density = self.density_profile.areal_density / self.z_max
            for cfg in self.initial_config:
                sigma_1, sigma_2 = self.cross_sections.interpolate_sigma(cfg["energy"], cfg["charge"])
                if (sigma_1 + sigma_2) > 0:
                    lambda_mfp = 1 / (avg_density * (sigma_1 + sigma_2))
                    print(f"  {cfg['charge']} ({cfg['energy']} keV): {lambda_mfp:.2f} cm")

    # ========== Plotting Methods ==========

    def plot_density_profile(self, show_cumulative: bool = True) -> None:
        """Plot the rubidium density profile."""
        if self.density_profile is None:
            raise ValueError("Rb density profile not set.")

        plot_density_profile(
            self.z,
            self.density_profile.get_density(),
            self.density_profile.profile_type,
            show_cumulative
        )

    def plot_cross_sections(self) -> None:
        """Plot the loaded cross-section data."""
        if self.cross_sections.interpolated_data is None:
            raise ValueError("Cross-section data not loaded.")

        plot_cross_sections(
            self.cross_sections.raw_data,
            self.cross_sections.interpolated_data
        )

    def plot_results(self) -> None:
        """Generate comprehensive result plots."""
        if not self.final_charges:
            raise ValueError("No simulation results available. Run simulation first.")

        plot_simulation_results(
            self.interaction_positions,
            self.first_interaction_positions,
            self.proton_interaction_counts,
            self.charge_abundances,
            self.non_interacting_count,
            self.final_charges,
            self.final_energies,
            self.n_protons
        )

    # ========== Export Methods ==========

    def export_results(self, filename: Union[str, Path],
                      directory: Optional[Union[str, Path]] = None) -> Path:
        """
        Export simulation results to CSV files.

        Parameters:
        -----------
        filename : str or Path
            Output filename
        directory : str or Path, optional
            Output directory

        Returns:
        --------
        Path
            Full path to the main exported file
        """
        if not self.final_charges:
            raise ValueError("No results to export. Run simulation first.")

        filename = Path(filename)
        if filename.suffix != '.csv':
            filename = filename.with_suffix('.csv')

        if directory is not None:
            directory = Path(directory)
            directory.mkdir(parents=True, exist_ok=True)
            full_path = directory / filename
        else:
            full_path = filename

        # Create main DataFrame
        df_export = pd.DataFrame({
            'Final Energy': self.final_energies,
            'Final Charge': self.final_charges
        })

        df_export.to_csv(full_path, index=False)
        print(f"Results exported to: {full_path}")

        # Create energy-charge-counts DataFrame
        df_combined = pd.DataFrame({
            'energy': self.final_energies,
            'charge': self.final_charges
        })

        df_counts = df_combined.groupby(['energy', 'charge']).size().reset_index(name='counts')

        counts_filename = full_path.stem + '_counts' + full_path.suffix
        counts_path = full_path.parent / counts_filename

        df_counts.to_csv(counts_path, index=False)
        print(f"Energy-charge counts exported to: {counts_path}")

        return full_path

    def get_summary_stats(self) -> Dict:
        """Return a dictionary of summary statistics."""
        if not self.final_charges:
            raise ValueError("No results available. Run simulation first.")

        return {
            'n_protons': self.n_protons,
            'areal_density': self.density_profile.areal_density if self.density_profile else None,
            'charge_distribution': self.charge_abundances.copy(),
            'avg_interactions': np.mean(self.proton_interaction_counts),
            'non_interacting_fraction': self.non_interacting_count / self.n_protons,
            'rb_profile_type': self.density_profile.profile_type if self.density_profile else None,
            'rb_parameters': self.density_profile.parameters.copy() if self.density_profile else {},
            'initial_config': self.initial_config
        }
