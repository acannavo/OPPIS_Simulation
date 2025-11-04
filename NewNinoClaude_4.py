# -*- coding: utf-8 -*-
"""
Created on Fri Aug 22 12:10:30 2025

@author: acannavo
"""

# -*- coding: utf-8 -*-
"""
Monte Carlo Simulation of Proton-Rubidium Interactions
Refactored into class-based structure by claude AI - original file was NewNino 
9-7-2025 Added the Null-collision method - exponential sampling was a biased method 

@author: acannavo
"""

import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Union


class ProtonSimulation:
    """
    Monte Carlo simulation of proton interactions with rubidium vapor.
    
    Handles proton transport, charge state changes, and interaction statistics
    in a rubidium cell with configurable density profiles.
    """
    
    # Class constants
    CHARGE_STATES = ['plus', '0', 'minus']
    DEFAULT_CONFIG = {
        'n_protons': 100_000,
        'z_max': 30.0,
        'z_points': 7500,
    }
    
    def __init__(self, n_protons: int = 100_000, z_max: float = 30.0, z_points: int = 7500):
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
        self.rb_density = None
        self.areal_density = None
        
        # Cross-section data
        self.cross_section_data = None
        self.df_interpolated = None
        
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
        
        self.charge_abundances = {state: 0 for state in self.CHARGE_STATES}
        self.proton_interaction_counts = None
        self.non_interacting_count = 0
        
        self.final_charges = []
        self.final_energies = []
        
        # Configuration tracking
        self.initial_config = None
        self.rb_profile_type = None
        self.rb_parameters = {}
    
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
        self.rb_density = np.full_like(self.z, rb_max)
        self.areal_density = np.trapz(self.rb_density, self.z)
        
        self.rb_profile_type = 'uniform'
        self.rb_parameters = {'rb_max': rb_max}
        
        print(f"Uniform Rb profile set up:")
        print(f"Density: {rb_max:.2e} atoms/cm³")
        print(f"Areal density: {self.areal_density:.2e} atoms/cm²")
        
        return self

    def setup_gaussian_rb_profile(self, rb_max: Optional[float] = None, 
                                  areal_density: Optional[float] = None,
                                  sigma_rb: float = 5.0, 
                                  center: float = 15.0) -> 'ProtonSimulation':
        """
        Set up Gaussian rubidium density profile with EXACT areal density matching.
        
        Parameters:
        -----------
        rb_max : float, optional
            Peak rubidium density (atoms/cm³). Either this or areal_density must be specified.
        areal_density : float, optional
            Target areal density (atoms/cm²). Either this or rb_max must be specified.
        sigma_rb : float
            Standard deviation of Gaussian profile (cm)
        center : float
            Center position of Gaussian (cm)
            
        Returns:
        --------
        ProtonSimulation
            Self for method chaining
        """
        if rb_max is None and areal_density is None:
            raise ValueError("Either rb_max or areal_density must be specified")
        if rb_max is not None and areal_density is not None:
            raise ValueError("Only one of rb_max or areal_density should be specified")
        
        if areal_density is not None:
            # ITERATIVE METHOD: Ensures numerical integration matches target exactly
            
            # Initial guess using analytical formula
            analytical_integral = sigma_rb * np.sqrt(2 * np.pi)
            rb_max_guess = areal_density / analytical_integral
            
            # Iterative correction to account for finite domain effects
            max_iterations = 20
            tolerance = 1e-12  # Very tight tolerance
            
            for i in range(max_iterations):
                # Create test profile
                test_profile = rb_max_guess * np.exp(-((self.z - center) ** 2) / (2 * sigma_rb ** 2))
                actual_areal = np.trapz(test_profile, self.z)
                
                # Check if we've reached the target
                error = abs(actual_areal - areal_density) / areal_density
                if error < tolerance:
                    print(f"Converged after {i+1} iterations (error: {error*100:.2e}%)")
                    break
                    
                # Adjust rb_max with improved correction
                correction_factor = areal_density / actual_areal
                rb_max_guess *= correction_factor
                
                if i == max_iterations - 1:
                    print(f"Warning: Maximum iterations reached. Final error: {error*100:.6f}%")
            
            rb_max = rb_max_guess
        
        # Create the final Gaussian profile
        self.rb_density = rb_max * np.exp(-((self.z - center) ** 2) / (2 * sigma_rb ** 2))
        
        # Calculate actual areal density for verification
        self.areal_density = np.trapz(self.rb_density, self.z)
        
        self.rb_profile_type = 'gaussian'
        self.rb_parameters = {
            'rb_max': rb_max,
            'sigma_rb': sigma_rb,
            'center': center,
            'target_areal_density': areal_density if areal_density is not None else self.areal_density,
            'actual_areal_density': self.areal_density
        }
        
        print(f"Gaussian Rb profile set up:")
        print(f"Peak density: {rb_max:.2e} atoms/cm³")
        print(f"Sigma: {sigma_rb} cm, Center: {center} cm")
        if areal_density is not None:
            print(f"Target areal density: {areal_density:.2e} atoms/cm²")
        print(f"Actual areal density: {self.areal_density:.2e} atoms/cm²")
        if areal_density is not None:
            error_percent = 100 * abs(self.areal_density - areal_density) / areal_density
            print(f"Areal density error: {error_percent:.2e}%")
        
        return self
    
    def setup_custom_rb_profile(self, z_data: Union[np.ndarray, List], 
                               density_data: Union[np.ndarray, List],
                               profile_name: str = "custom") -> 'ProtonSimulation':
        """
        Set up custom rubidium density profile from data arrays.
        
        Parameters:
        -----------
        z_data : array-like
            Position coordinates (cm) - must be 1D array
        density_data : array-like  
            Density values (atoms/cm³) corresponding to z_data
        profile_name : str
            Name for this custom profile (for tracking)
            
        Returns:
        --------
        ProtonSimulation
            Self for method chaining
        """
        z_data = np.asarray(z_data)
        density_data = np.asarray(density_data)
        
        # Validation
        if z_data.ndim != 1 or density_data.ndim != 1:
            raise ValueError("z_data and density_data must be 1D arrays")
        if len(z_data) != len(density_data):
            raise ValueError("z_data and density_data must have the same length")
        if np.any(density_data < 0):
            raise ValueError("Density values cannot be negative")
        
        # Interpolate onto simulation grid
        # Extrapolate with zero density outside the data range
        self.rb_density = np.interp(self.z, z_data, density_data, left=0, right=0)
        self.areal_density = np.trapz(self.rb_density, self.z)
        
        self.rb_profile_type = 'custom'
        self.rb_parameters = {
            'profile_name': profile_name,
            'original_data_points': len(z_data),
            'z_range': [float(np.min(z_data)), float(np.max(z_data))],
            'density_range': [float(np.min(density_data)), float(np.max(density_data))]
        }
        
        print(f"Custom Rb profile '{profile_name}' set up:")
        print(f"Data points: {len(z_data)}")
        print(f"Z range: {np.min(z_data):.2f} - {np.max(z_data):.2f} cm")
        print(f"Density range: {np.min(density_data):.2e} - {np.max(density_data):.2e} atoms/cm³")
        print(f"Areal density: {self.areal_density:.2e} atoms/cm²")
        
        return self


    def load_rb_profile_from_csv(self, csv_file_path: Union[str, Path], 
                                z_column: str = "z", density_column: str = "density",
                                profile_name: Optional[str] = None) -> 'ProtonSimulation':
        """
        Load rubidium density profile from CSV file.
        
        Parameters:
        -----------
        csv_file_path : str or Path
            Path to CSV file containing density profile data
        z_column : str
            Name of column containing z positions (cm)
        density_column : str
            Name of column containing density values (atoms/cm³)
        profile_name : str, optional
            Name for this profile. If None, uses filename.
            
        Returns:
        --------
        ProtonSimulation
            Self for method chaining
        """
        csv_path = Path(csv_file_path)
        if not csv_path.exists():
            raise FileNotFoundError(f"Density profile file not found: {csv_file_path}")
        
        # Load data
        try:
            df = pd.read_csv(csv_path)
        except Exception as e:
            raise ValueError(f"Error reading CSV file: {e}")
        
        # Check columns exist
        if z_column not in df.columns:
            raise ValueError(f"Column '{z_column}' not found in CSV. Available columns: {list(df.columns)}")
        if density_column not in df.columns:
            raise ValueError(f"Column '{density_column}' not found in CSV. Available columns: {list(df.columns)}")
        
        # Extract data
        z_data = df[z_column].values
        density_data = df[density_column].values
        
        # Remove any NaN values
        mask = ~(np.isnan(z_data) | np.isnan(density_data))
        z_data = z_data[mask]
        density_data = density_data[mask]
        
        if len(z_data) == 0:
            raise ValueError("No valid data points found after removing NaN values")
        
        # Sort by z position (important for interpolation)
        sort_idx = np.argsort(z_data)
        z_data = z_data[sort_idx]
        density_data = density_data[sort_idx]
        
        # Use filename as profile name if not provided
        if profile_name is None:
            profile_name = csv_path.stem
        
        print(f"Loaded density profile from: {csv_file_path}")
        print(f"Columns used: z='{z_column}', density='{density_column}'")
        
        # Set up the profile
        return self.setup_custom_rb_profile(z_data, density_data, profile_name)

    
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
        if not Path(csv_file_path).exists():
            raise FileNotFoundError(f"Cross section data file not found: {csv_file_path}")
        
        self.cross_section_data = pd.read_csv(csv_file_path)
        
        # Interpolate missing values
        self.df_interpolated = self.cross_section_data.interpolate(method='linear', axis=0)
        
        print(f"Cross-section data loaded from: {csv_file_path}")
        print(f"Energy range: {self.df_interpolated.Energy.min():.1f} - {self.df_interpolated.Energy.max():.1f} eV")
        
        return self
    
    def set_initial_beam_configuration(self, config: List[Dict]) -> 'ProtonSimulation':
        """
        Set initial proton beam configuration.
        
        Parameters:
        -----------
        config : List[Dict]
            Configuration list with format: [{"energy": float, "charge": str, "percentage": float}, ...]
            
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
    
    def interpolate_sigma(self, energy: float, charge: str) -> Tuple[float, float]:
        """
        Interpolate cross-section values based on energy and charge state.
        
        Parameters:
        -----------
        energy : float
            Proton energy (keV)
        charge : str
            Proton charge state ("plus", "0", or "minus")
            
        Returns:
        --------
        Tuple[float, float]
            (sigma_1, sigma_2) - cross-sections for different reactions
        """
        if self.df_interpolated is None:
            raise ValueError("Cross-section data not loaded. Call load_cross_section_data() first.")
        
        sigma_plus_0 = np.interp(energy, self.df_interpolated.Energy, self.df_interpolated.sigma_plus_0)
        sigma_plus_minus = np.interp(energy, self.df_interpolated.Energy, self.df_interpolated.sigma_plus_minus)
        sigma_0_minus = np.interp(energy, self.df_interpolated.Energy, self.df_interpolated.sigma_0_minus)
        sigma_0_plus = np.interp(energy, self.df_interpolated.Energy, self.df_interpolated.sigma_0_plus)
        
        if charge == "plus":
            return sigma_plus_0, sigma_plus_minus
        elif charge == "0":
            return sigma_0_plus, sigma_0_minus
        else:  # "minus" state does not change charge
            return 0, 0
    
    def run_simulation(self, progress_interval: int = 1000000) -> 'ProtonSimulation':
        """
        Run the Monte Carlo simulation.
        
        Parameters:
        -----------
        progress_interval : int
            Print progress every N protons
            
        Returns:
        --------
        ProtonSimulation
            Self for method chaining
        """
        if self.rb_density is None:
            raise ValueError("Rb density profile not set. Call setup_uniform_rb_profile() or setup_gaussian_rb_profile() first.")
        
        if self.proton_energies is None:
            raise ValueError("Initial beam not configured. Call set_initial_beam_configuration() first.")
        
        if self.df_interpolated is None:
            raise ValueError("Cross-section data not loaded. Call load_cross_section_data() first.")
        
        # Reset results
        self._reset_results()
        
        # Initialize interaction counter
        self.proton_interaction_counts = np.zeros(self.n_protons, dtype=int)
        
        print("Starting Monte Carlo simulation...")
        
        for i in range(self.n_protons):
            if i % progress_interval == 0:
                print(f"Progress: {i/self.n_protons*100:.1f}% ({i}/{self.n_protons})")
            
            self._simulate_single_proton(i)
        
        print("Simulation completed!")
        self._calculate_final_statistics()
        
        return self
    
    def _reset_results(self):
        """Reset all result arrays for a new simulation."""
        for key in self.interaction_positions:
            self.interaction_positions[key] = []
        
        self.charge_abundances = {state: 0 for state in self.CHARGE_STATES}
        self.non_interacting_count = 0
        self.final_charges = []
        self.final_energies = []
    
    
    # Add these methods to your existing ProtonSimulation class:
    
    def get_max_cross_section(self) -> float:
        """Calculate maximum cross-section across all energies and charge states."""
        if self.df_interpolated is None:
            raise ValueError("Cross-section data not loaded.")
        
        max_sigma = 0.0
        energies = self.df_interpolated.Energy.values
        
        for energy in energies:
            for charge in ["plus", "0", "minus"]:
                sigma_1, sigma_2 = self.interpolate_sigma(energy, charge)
                total_sigma = sigma_1 + sigma_2
                max_sigma = max(max_sigma, total_sigma)
        
        return max_sigma
    
    def get_max_density(self) -> float:
        """Get maximum density in the Rb profile."""
        if self.rb_density is None:
            raise ValueError("Rb density profile not set.")
        return np.max(self.rb_density)
    
    def _simulate_single_proton_null_collision(self, proton_idx: int):
        """Simulate single proton using null collision method."""
        z_pos = 0.0
        charge = self.proton_charges[proton_idx]
        energy = self.proton_energies[proton_idx]
        first_interaction = True
        interacted = False
        interactions = 0
        
        # Get maximum values for fictitious uniform medium
        n_max = self.get_max_density()
        sigma_max = self.get_max_cross_section()
        
        if n_max <= 0 or sigma_max <= 0:
            # No interactions possible
            self.charge_abundances[charge] += 1
            self.final_charges.append(charge)
            self.final_energies.append(energy)
            self.non_interacting_count += 1
            self.proton_interaction_counts[proton_idx] = 0
            return
        
        # Fictitious mean free path
        lambda_fictitious = 1 / (n_max * sigma_max)
        
        while z_pos < self.z_max:
            # Sample collision site in fictitious uniform medium
            step = np.random.exponential(lambda_fictitious)
            z_pos += step
            
            if z_pos >= self.z_max:
                break
            
            # Get real local conditions
            n_local = np.interp(z_pos, self.z, self.rb_density)
            sigma_1, sigma_2 = self.interpolate_sigma(energy, charge)
            sigma_local = sigma_1 + sigma_2
            
            # Probability of real collision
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
                    charge = self._process_interaction(charge, sigma_1, sigma_2, z_pos, True)
                    first_interaction = False
                else:
                    charge = self._process_interaction(charge, sigma_1, sigma_2, z_pos, False)
            
            # If null collision, just continue (do nothing)
        
        # Record final state
        if not interacted:
            self.non_interacting_count += 1
        
        self.charge_abundances[charge] += 1
        self.final_charges.append(charge)
        self.final_energies.append(energy)
        self.proton_interaction_counts[proton_idx] = interactions
    
    def run_simulation_null_collision(self, progress_interval: int = 10000):
        """Run simulation using null collision method."""
        if self.rb_density is None:
            raise ValueError("Rb density profile not set.")
        if self.proton_energies is None:
            raise ValueError("Initial beam not configured.")
        if self.df_interpolated is None:
            raise ValueError("Cross-section data not loaded.")
        
        # Reset results
        self._reset_results()
        self.proton_interaction_counts = np.zeros(self.n_protons, dtype=int)
        
        print("Starting Monte Carlo simulation using null collision method...")
        
        for i in range(self.n_protons):
            if i % progress_interval == 0:
                print(f"Progress: {i/self.n_protons*100:.1f}% ({i}/{self.n_protons})")
            
            self._simulate_single_proton_null_collision(i)
        
        print("Simulation completed!")
        self._calculate_final_statistics()
        
        return self    
   
    def _simulate_single_proton(self, proton_idx: int):
        """Simulate the transport of a single proton through the Rb cell."""
        z_pos = 0.0
        charge = self.proton_charges[proton_idx]
        energy = self.proton_energies[proton_idx]
        first_interaction = True
        interacted = False
        interactions = 0
        
        while z_pos < self.z_max:
            # Get local Rb density
            n_Rb = np.interp(z_pos, self.z, self.rb_density)
            
            # Get cross-sections
            sigma_1, sigma_2 = self.interpolate_sigma(energy, charge)
            
            # Calculate mean free path
            if n_Rb > 0 and (sigma_1 + sigma_2) > 0:
                lambda_mfp = 1 / (n_Rb * (sigma_1 + sigma_2))
                # Move the proton
                step = np.random.exponential(lambda_mfp)
                z_pos += step

                # Check if interaction occurs within the cell
                if z_pos < self.z_max:
                    # Interaction occurs!
                    interacted = True
                    interactions += 1

                    # Record ALL interactions
                    self.interaction_positions['all'].append(z_pos)
                    # Record FIRST interaction and determine reaction type
                    if first_interaction:
                        self.first_interaction_positions['all'].append(z_pos)
                        charge = self._process_interaction(charge, sigma_1, sigma_2, z_pos, True)
                        first_interaction = False  # ← Set to False AFTER processing
                    else:
                        charge = self._process_interaction(charge, sigma_1, sigma_2, z_pos, False)
            else:
                # No interaction possible (no Rb atoms or zero cross-section)
                # Jump to end of cell
                break            
            
        # Record final state
        if not interacted:
            self.non_interacting_count += 1
        
        self.charge_abundances[charge] += 1
        self.final_charges.append(charge)
        self.final_energies.append(energy)
        self.proton_interaction_counts[proton_idx] = interactions
    
    
    def _process_interaction(self, current_charge: str, sigma_1: float, sigma_2: float, 
                            z_pos: float, is_first_interaction: bool) -> str:
        """Process an interaction and return the new charge state."""
        if current_charge == "plus":
            if np.random.rand() < sigma_1 / (sigma_1 + sigma_2):
                # Charge exchange: H+ -> H0
                self.interaction_positions['charge_exchange'].append(z_pos)
                if is_first_interaction:
                    self.first_interaction_positions['charge_exchange'].append(z_pos)
                return "0"
            else:
                # Electron capture: H+ -> H-
                self.interaction_positions['electron_capture'].append(z_pos)
                if is_first_interaction:
                    self.first_interaction_positions['electron_capture'].append(z_pos)
                return "minus"
        
        elif current_charge == "0":
            if np.random.rand() < sigma_1 / (sigma_1 + sigma_2):
                # Ionization: H0 -> H+
                self.interaction_positions['ionization'].append(z_pos)
                if is_first_interaction:
                    self.first_interaction_positions['ionization'].append(z_pos)
                return "plus"
            else:
                # Electron capture: H0 -> H-
                self.interaction_positions['electron_capture'].append(z_pos)
                if is_first_interaction:
                    self.first_interaction_positions['electron_capture'].append(z_pos)
                return "minus"
        
        # "minus" state doesn't change (no reactions implemented)
        return current_charge    
    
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
        
        # Print mean free paths for initial beam components
        print(f"\nMean Free Paths (at areal density = {self.areal_density:.2e}):")
        if self.initial_config:
            for cfg in self.initial_config:
                sigma_1, sigma_2 = self.interpolate_sigma(cfg["energy"], cfg["charge"])
                if (sigma_1 + sigma_2) > 0:
                    lambda_mfp = 1 / (self.areal_density/self.z_max * (sigma_1 + sigma_2))
                    print(f"  {cfg['charge']} ({cfg['energy']} keV): {lambda_mfp:.2f} cm")
    
    def plot_density_profile(self, show_cumulative: bool = True) -> None:
        """Plot the rubidium density profile."""
        if self.rb_density is None:
            raise ValueError("Rb density profile not set.")
        
        fig, axes = plt.subplots(1, 2 if show_cumulative else 1, figsize=(15, 6))
        if not show_cumulative:
            axes = [axes]
        
        # Density profile
        axes[0].plot(self.z, self.rb_density, label="Rb Density Profile", color="blue", linewidth=2)
        axes[0].set_xlabel("z Position (cm)")
        axes[0].set_ylabel("Density (atoms/cm³)")
        axes[0].set_title(f"{self.rb_profile_type.title()} Rubidium Density Profile")
        axes[0].grid(True)
        axes[0].legend()
        
        if show_cumulative:
            # Cumulative density
            cumulative_density = np.cumsum(self.rb_density) * (self.z[1] - self.z[0])
            axes[1].plot(self.z, cumulative_density, label="Cumulative Areal Density", color="purple", linewidth=2)
            axes[1].set_xlabel("z Position (cm)")
            axes[1].set_ylabel("Cumulative Areal Density (atoms/cm²)")
            axes[1].set_title("Cumulative Areal Density")
            axes[1].grid(True)
            axes[1].legend()
        
        plt.tight_layout()
        plt.show()
    
    def plot_cross_sections(self) -> None:
        """Plot the loaded cross-section data."""
        if self.df_interpolated is None:
            raise ValueError("Cross-section data not loaded.")
        
        plt.figure(figsize=(12, 8))
        
        # Plot interpolated lines
        plt.plot(self.df_interpolated.Energy, self.df_interpolated.sigma_plus_0, 
                label=r"$\sigma_{+ \to 0}$ (Charge Exchange)", color="blue", linewidth=2)
        plt.plot(self.df_interpolated.Energy, self.df_interpolated.sigma_plus_minus, 
                label=r"$\sigma_{+ \to -}$ (Electron Capture)", color="green", linewidth=2)
        plt.plot(self.df_interpolated.Energy, self.df_interpolated.sigma_0_minus, 
                label=r"$\sigma_{0 \to -}$ (Electron Capture)", color="purple", linewidth=2)
        plt.plot(self.df_interpolated.Energy, self.df_interpolated.sigma_0_plus, 
                label=r"$\sigma_{0 \to +}$ (Ionization)", color="orange", linewidth=2)
        plt.plot(self.df_interpolated.Energy, self.df_interpolated.sigma_minus_0, 
                label=r"$\sigma_{- \to 0}$ (Electron Detachment)", color="tab:cyan", linewidth=2)
        plt.plot(self.df_interpolated.Energy, self.df_interpolated.sigma_minus_plus, 
                label=r"$\sigma_{- \to +}$ (Double electron loss)", color="tab:olive", linewidth=2)
        
        # Plot original data points
        plt.scatter(self.cross_section_data.Energy, self.cross_section_data.sigma_plus_0, 
                   color="blue", marker="o", s=50, alpha=0.7)
        plt.scatter(self.cross_section_data.Energy, self.cross_section_data.sigma_plus_minus, 
                   color="green", marker="s", s=50, alpha=0.7)
        plt.scatter(self.cross_section_data.Energy, self.cross_section_data.sigma_0_minus, 
                   color="purple", marker="^", s=50, alpha=0.7)
        plt.scatter(self.cross_section_data.Energy, self.cross_section_data.sigma_0_plus, 
                   color="orange", marker="o", s=50, alpha=0.7)
        plt.scatter(self.cross_section_data.Energy, self.cross_section_data.sigma_minus_0, 
                   color="tab:cyan", marker="x", s=50, alpha=0.7)
        plt.scatter(self.cross_section_data.Energy, self.cross_section_data.sigma_minus_plus, 
                   color="tab:olive", marker="x", s=50, alpha=0.7)
        
        plt.xlabel("Energy (eV)")
        plt.ylabel("Cross Section (cm²)")
        plt.yscale("log")
        plt.xscale("log")
        plt.title("Interpolated Cross Sections with Original Data Points")
        plt.legend()
        plt.grid(True, which="both", linestyle="--", linewidth=0.5)
        plt.show()
    
    def plot_results(self) -> None:
        """Generate comprehensive result plots."""
        if not self.final_charges:
            raise ValueError("No simulation results available. Run simulation first.")
        
        fig = plt.figure(figsize=(16, 12))
        
        # 1. Interaction count histogram
        plt.subplot(2, 3, 1)
        max_interactions = np.max(self.proton_interaction_counts)
        bins = np.arange(-0.5, max_interactions + 1.5, 1)  # Bins centered on integers
        plt.hist(self.proton_interaction_counts, bins=bins, 
                alpha=0.7, color='blue', edgecolor='black')
        plt.title("Proton Interaction Count Distribution")
        plt.xlabel("Number of Interactions")
        plt.ylabel("Proton Count")
        plt.xticks(range(0, max_interactions + 1))  # Integer ticks only
        plt.grid(axis='y', linestyle='--', alpha=0.7)
        
        # 2. First interaction positions by mechanism
        plt.subplot(2, 3, 2)
        plt.hist(self.first_interaction_positions['electron_capture'], bins=50, alpha=0.7, 
                label="First Electron Capture", color="purple")
        plt.hist(self.first_interaction_positions['charge_exchange'], bins=50, alpha=0.7, 
                label="First Charge Exchange", color="blue")
        plt.hist(self.first_interaction_positions['ionization'], bins=50, alpha=0.7, 
                label="First Ionization", color="orange")
        plt.xlabel("First Interaction Position (z)")
        plt.ylabel("Number of Protons")
        plt.title("First Interaction Positions by Mechanism")
        plt.legend()
        plt.grid(True, linestyle="--", linewidth=0.5)
        
        # 3. Comparison of first vs all interaction positions
        plt.subplot(2, 3, 3)
        plt.hist(self.interaction_positions['all'], bins=50, alpha=0.6, 
                label=f"All Interactions (n={len(self.interaction_positions['all'])})", 
                color="lightblue", density=True)
        plt.hist(self.first_interaction_positions['all'], bins=50, alpha=0.8, 
                label=f"First Interactions (n={len(self.first_interaction_positions['all'])})", 
                color="darkblue", density=True)
        plt.xlabel("Interaction Position (z)")
        plt.ylabel("Probability Density")
        plt.title("First vs All Interaction Positions")
        plt.legend()
        plt.grid(True, linestyle="--", linewidth=0.5)
        
        # 4. Final charge state distribution
        plt.subplot(2, 3, 4)
        charge_states = list(self.charge_abundances.keys())
        counts = list(self.charge_abundances.values())
        colors = plt.cm.viridis(np.linspace(0, 1, len(charge_states)))
        
        bars = plt.bar(charge_states, counts, color=colors, alpha=0.8, edgecolor='black')
        for bar, count in zip(bars, counts):
            plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + max(counts)*0.02,
                    str(count), ha='center', fontsize=12, fontweight='bold')
        
        plt.xlabel("Charge State")
        plt.ylabel("Abundance")
        plt.title("Final Charge State Distribution")
        plt.xticks(charge_states)
        
        # 5. Charge distribution by energy
        plt.subplot(2, 3, 5)
        energies = np.unique(self.final_energies)
        x = np.arange(len(energies))
        bar_width = 0.25
        colors = plt.cm.viridis(np.linspace(0, 1, len(self.CHARGE_STATES)))
        
        # Calculate counts matrix
        counts_matrix = np.zeros((len(self.CHARGE_STATES), len(energies)))
        for i, charge in enumerate(self.CHARGE_STATES):
            for j, energy in enumerate(energies):
                counts_matrix[i, j] = np.sum((np.array(self.final_charges) == charge) & 
                                           (np.array(self.final_energies) == energy))
        
        total_protons = np.sum(counts_matrix)
        for i, charge in enumerate(self.CHARGE_STATES):
            bars = plt.bar(x + i * bar_width, counts_matrix[i], bar_width, 
                          label=charge, color=colors[i], edgecolor='black', alpha=0.8)
            
            for bar, count in zip(bars, counts_matrix[i]):
                percentage = (count / total_protons) * 100
                plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + total_protons*0.002,
                        f"{percentage:.2f}%", ha='center', fontsize=9, fontweight='bold')
        
        plt.xticks(x + bar_width, labels=[f"{e} keV" for e in energies])
        plt.xlabel("Energy (keV)")
        plt.ylabel("Count")
        plt.title("Final Charge State by Energy")
        plt.legend(title="Charge State")
        plt.grid(axis='y', linestyle='--', alpha=0.7)
        
        # 6. First interaction statistics
        plt.subplot(2, 3, 6)
        interacting_protons = len(self.first_interaction_positions['all'])
        non_interacting_protons = self.non_interacting_count
        total_protons = interacting_protons + non_interacting_protons
        
        labels = ['Interacting', 'Non-interacting']
        sizes = [interacting_protons, non_interacting_protons]
        colors = ['lightcoral', 'lightblue']
        explode = (0.1, 0)  # explode interacting slice
        
        plt.pie(sizes, explode=explode, labels=labels, colors=colors, autopct='%1.1f%%',
                shadow=True, startangle=90)
        plt.title(f'Proton Interaction Statistics\n(Total: {total_protons} protons)')
        
        plt.tight_layout()
        plt.show()


    def export_results(self, filename: Union[str, Path], directory: Optional[Union[str, Path]] = None) -> Path:
        """
        Export simulation results to CSV files.
        
        Parameters:
        -----------
        filename : str or Path
            Output filename (can include or exclude .csv extension)
        directory : str or Path, optional
            Output directory. If None, uses current directory.
            
        Returns:
        --------
        Path
            Full path to the main exported file
        """
        if not self.final_charges:
            raise ValueError("No results to export. Run simulation first.")
        
        # Prepare filename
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
        
        # Save main results to CSV
        df_export.to_csv(full_path, index=False)
        print(f"Results exported to: {full_path}")
        
        # Create energy-charge-counts DataFrame
        df_combined = pd.DataFrame({
            'energy': self.final_energies,
            'charge': self.final_charges
        })
        
        # Group by energy and charge, count occurrences
        df_counts = df_combined.groupby(['energy', 'charge']).size().reset_index(name='counts')
        
        # Create counts filename
        counts_filename = full_path.stem + '_counts' + full_path.suffix
        counts_path = full_path.parent / counts_filename
        
        # Save counts to CSV
        df_counts.to_csv(counts_path, index=False)
        print(f"Energy-charge counts exported to: {counts_path}")
        
        return full_path
    
    def get_summary_stats(self) -> Dict:
        """Return a dictionary of summary statistics."""
        if not self.final_charges:
            raise ValueError("No results available. Run simulation first.")
        
        return {
            'n_protons': self.n_protons,
            'areal_density': self.areal_density,
            'charge_distribution': self.charge_abundances.copy(),
            'avg_interactions': np.mean(self.proton_interaction_counts),
            'non_interacting_fraction': self.non_interacting_count / self.n_protons,
            'rb_profile_type': self.rb_profile_type,
            'rb_parameters': self.rb_parameters.copy(),
            'initial_config': self.initial_config
        }


# class ParameterSweep:
#     """Class for running parameter sweeps and comparing with experimental data."""
    
#     def __init__(self, base_simulation_config: Dict):
#         """
#         Initialize parameter sweep.
        
#         Parameters:
#         -----------
#         base_simulation_config : Dict
#             Base configuration for simulations
#         """
#         self.base_config = base_simulation_config
#         self.results = {}
#         self.experimental_data = None
    
#     def run_thickness_sweep(self, thickness_values: np.ndarray, 
#                            cross_section_file: Union[str, Path],
#                            output_dir: Optional[Union[str, Path]] = None,
#                            profile_type: Optional[str] = None) -> Dict:
#         """
#         Run simulations for different Rb areal density values.
        
#         Parameters:
#         -----------
#         thickness_values : np.ndarray
#             Array of AREAL DENSITY values to simulate (atoms/cm²)
#         cross_section_file : str or Path
#             Path to cross-section data file
#         output_dir : str or Path, optional
#             Directory to save individual simulation results
#         profile_type : str
#             'uniform' or 'gaussian'
            
#         Returns:
#         --------
#         Dict
#             Dictionary mapping areal density values to simulation results
#         """
#         print(f"Running thickness sweep for {len(thickness_values)} areal density values...")
        
#         # Determine profile type
#         if profile_type is None:
#             # Try to get from base_config
#             profile_type = self.base_config.get('density_profile', 'uniform')
        
#         print(f"Profile type: {profile_type}")
        
#         for i, areal_density in enumerate(thickness_values):
#             print(f"\nSweep progress: {i+1}/{len(thickness_values)} (areal density = {areal_density:.2e} atoms/cm²)")
            
#             # Create simulation
#             # Filter out non-ProtonSimulation parameters from base_config
#             sim_config = {k: v for k, v in self.base_config.items() 
#                          if k not in ['density_profile', 'beam_config']}
#             sim = ProtonSimulation(**sim_config)
            
#             # Setup profile based on type - keeping AREAL DENSITY constant
#             if profile_type == 'uniform':
#                 # For uniform: rb_max = areal_density / length
#                 rb_max = areal_density / sim.z_max
#                 sim.setup_uniform_rb_profile(rb_max=rb_max)
                
#             elif profile_type == 'gaussian':
#                 # Use the improved method that accepts areal_density
#                 sim.setup_gaussian_rb_profile(
#                     areal_density=areal_density,
#                     sigma_rb=5.0,  # You can make this configurable
#                     center=15.0    # You can make this configurable
#                 )
#             else:
#                 raise ValueError(f"Unknown profile type: {profile_type}")
            
#             # Continue with rest of simulation setup
#             sim.load_cross_section_data(cross_section_file)
#             sim.set_initial_beam_configuration([
#                 {"energy": 2.5, "charge": "plus", "percentage": 100}
#             ])
#             sim.run_simulation(progress_interval=20000)
            
#             # Store results using areal_density as key
#             self.results[areal_density] = sim.get_summary_stats()
            
#             # Export individual results if directory specified
#             if output_dir is not None:
#                 filename = f"{areal_density:.2e}.csv"
#                 sim.export_results(filename, output_dir)
        
#         print("Thickness sweep completed!")
#         return self.results    

# Updated ParameterSweep class with null collision support
class ParameterSweep:
    """Class for running parameter sweeps with null collision method support."""
    
    def __init__(self, base_simulation_config: Dict):
        """
        Initialize parameter sweep.
        
        Parameters:
        -----------
        base_simulation_config : Dict
            Base configuration for simulations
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
        Run simulations for different Rb areal density values using null collision method.
        
        Parameters:
        -----------
        thickness_values : np.ndarray
            Array of AREAL DENSITY values to simulate (atoms/cm²)
        cross_section_file : str or Path
            Path to cross-section data file
        output_dir : str or Path, optional
            Directory to save individual simulation results
        profile_type : str, optional
            'uniform' or 'gaussian'. If None, uses base_config setting
        use_null_collision : bool, default True
            If True, use null collision method (recommended for accuracy)
            If False, use original exponential sampling method
        progress_interval : int, default 20000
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
            
            # Setup profile based on type - keeping AREAL DENSITY constant
            if profile_type == 'uniform':
                # For uniform: rb_max = areal_density / length
                rb_max = areal_density / sim.z_max
                sim.setup_uniform_rb_profile(rb_max=rb_max)
                
            elif profile_type == 'gaussian':
                # Use the improved method that accepts areal_density
                sim.setup_gaussian_rb_profile(
                    areal_density=areal_density,
                    sigma_rb=5.0,  # You can make this configurable
                    center=15.0    # You can make this configurable
                )
            else:
                raise ValueError(f"Unknown profile type: {profile_type}")
            
            # Continue with rest of simulation setup
            sim.load_cross_section_data(cross_section_file)
            sim.set_initial_beam_configuration([
                {"energy": 2.5, "charge": "plus", "percentage": 100}
            ])
            
            # Run simulation with chosen method
            if use_null_collision:
                sim.run_simulation_null_collision(progress_interval=progress_interval)
            else:
                sim.run_simulation(progress_interval=progress_interval)
            
            # Store results using areal_density as key
            self.results[areal_density] = sim.get_summary_stats()
            
            # Add method information to results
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
            Number of test points to compare (taken from thickness_values)
            
        Returns:
        --------
        Dict
            Comparison results
        """
        print(f"Comparing transport methods for {profile_type} profiles...")
        
        # Select test points
        test_indices = np.linspace(0, len(thickness_values)-1, n_test_points, dtype=int)
        test_values = thickness_values[test_indices]
        
        comparison = {}
        
        for areal_density in test_values:
            print(f"\nTesting areal density: {areal_density:.2e}")
            
            results_comparison = {}
            
            for use_null_collision in [True, False]:
                method_name = "null_collision" if use_null_collision else "exponential_sampling"
                print(f"  Running {method_name}...")
                
                # Create simulation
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
                
                # Setup and run simulation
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
            
            # Print comparison for this areal density
            null_stats = results_comparison['null_collision']
            exp_stats = results_comparison['exponential_sampling']
            
            print(f"  Results comparison:")
            print(f"    Null collision - Interactions: {null_stats['avg_interactions']:.3f}")
            print(f"    Exponential   - Interactions: {exp_stats['avg_interactions']:.3f}")
            
            diff_pct = 100 * abs(null_stats['avg_interactions'] - exp_stats['avg_interactions']) / null_stats['avg_interactions']
            print(f"    Relative difference: {diff_pct:.2f}%")
        
        return comparison
    
    def run_profile_comparison_sweep(self, thickness_values: np.ndarray,
                                   cross_section_file: Union[str, Path],
                                   output_dir: Optional[Union[str, Path]] = None) -> Dict:
        """
        Compare uniform vs Gaussian profiles with same areal densities using null collision.
        This validates that the null collision method gives consistent results.
        
        Parameters:
        -----------
        thickness_values : np.ndarray
            Array of areal density values to test
        cross_section_file : str or Path
            Path to cross-section data file  
        output_dir : str or Path, optional
            Directory to save results
            
        Returns:
        --------
        Dict
            Comparison results
        """
        print(f"Running profile comparison sweep for {len(thickness_values)} areal density values...")
        print("This validates null collision method consistency across profile shapes")
        
        comparison_results = {}
        
        for i, areal_density in enumerate(thickness_values):
            print(f"\nProfile comparison {i+1}/{len(thickness_values)}: {areal_density:.2e} atoms/cm²")
            
            profile_results = {}
            
            for profile_type in ['uniform', 'gaussian']:
                print(f"  Testing {profile_type} profile...")
                
                # Create simulation
                sim_config = {k: v for k, v in self.base_config.items() 
                             if k not in ['density_profile', 'beam_config']}
                sim = ProtonSimulation(**sim_config)
                
                # Setup profile with same areal density
                if profile_type == 'uniform':
                    rb_max = areal_density / sim.z_max
                    sim.setup_uniform_rb_profile(rb_max=rb_max)
                else:  # gaussian
                    sim.setup_gaussian_rb_profile(
                        areal_density=areal_density,
                        sigma_rb=5.0,
                        center=15.0
                    )
                
                # Setup and run with null collision
                sim.load_cross_section_data(cross_section_file)
                sim.set_initial_beam_configuration([
                    {"energy": 2.5, "charge": "plus", "percentage": 100}
                ])
                sim.run_simulation_null_collision(progress_interval=50000)
                
                profile_results[profile_type] = sim.get_summary_stats()
            
            comparison_results[areal_density] = profile_results
            
            # Print comparison
            uniform_interactions = profile_results['uniform']['avg_interactions']
            gaussian_interactions = profile_results['gaussian']['avg_interactions']
            diff_pct = 100 * abs(uniform_interactions - gaussian_interactions) / uniform_interactions
            
            print(f"  Uniform interactions:  {uniform_interactions:.4f}")
            print(f"  Gaussian interactions: {gaussian_interactions:.4f}")
            print(f"  Difference: {diff_pct:.2f}% (should be <5% for good null collision implementation)")
        
        return comparison_results
    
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
            Conditions for counting specific protons, e.g.:
            {"energy": 2.5, "charge": "0"} or {"charge": "0"}
        """
        if not self.results:
            raise ValueError("No simulation results available.")
        
        # Extract simulation data
        thicknesses = sorted(self.results.keys())
        counts = []
        
        if count_condition is not None:
            # Count specific protons based on condition
            # This requires access to individual proton data - would need to modify
            # the export/storage to include this capability
            print("Custom counting conditions not yet implemented in this version.")
            counts = [self.results[t]['charge_distribution'].get('0', 0) for t in thicknesses]
        else:
            # Default: count neutral protons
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
            
            # Add legends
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
            If specified, only plot counts for this specific energy value
        """
        output_dir = Path(output_dir)
        
        if not output_dir.exists():
            raise ValueError(f"Output directory does not exist: {output_dir}")
        
        # Find all count files
        count_files = list(output_dir.glob("*_counts.csv"))
        
        if not count_files:
            raise ValueError(f"No count files found in {output_dir}")
        
        print(f"Found {len(count_files)} count files")
        
        # Dictionary to store results
        thickness_data = {}
        
        # Read each count file
        for file_path in count_files:
            # Extract thickness from filename (e.g., "1.23e+15_counts.csv" -> 1.23e+15)
            thickness_str = file_path.stem.replace('_counts', '')
            try:
                thickness = float(thickness_str)
            except ValueError:
                print(f"Warning: Could not parse thickness from filename {file_path.name}")
                continue
            
            # Read the CSV file
            df = pd.read_csv(file_path)
            
            # Filter by energy if specified
            if energy_filter is not None:
                df = df[df['energy'] == energy_filter]
            
            # Convert to dictionary (no grouping needed since data is already grouped)
            charge_counts = dict(zip(df['charge'], df['counts']))
            
            # Store results
            thickness_data[thickness] = {
                'plus': charge_counts.get('plus', 0),
                '0': charge_counts.get('0', 0),
                'minus': charge_counts.get('minus', 0)
            }
        
        if not thickness_data:
            raise ValueError("No valid data found in count files")
        
        # Sort by thickness
        sorted_thicknesses = sorted(thickness_data.keys())
        
        # Extract data for plotting
        plus_counts = [thickness_data[t]['plus'] for t in sorted_thicknesses]
        neutral_counts = [thickness_data[t]['0'] for t in sorted_thicknesses]
        minus_counts = [thickness_data[t]['minus'] for t in sorted_thicknesses]
        
        # Create the plot
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # Plot each charge state
        ax.plot(sorted_thicknesses, plus_counts, marker='o', linestyle='-', 
                color='red', linewidth=2, markersize=6, label='H⁺ (plus)')
        ax.plot(sorted_thicknesses, neutral_counts, marker='s', linestyle='-', 
                color='blue', linewidth=2, markersize=6, label='H⁰ (neutral)')
        ax.plot(sorted_thicknesses, minus_counts, marker='^', linestyle='-', 
                color='green', linewidth=2, markersize=6, label='H⁻ (minus)')
        
        # Set labels and formatting
        ax.set_xlabel('Rb Thickness [atoms/cm²]', fontsize=14)
        ax.set_ylabel('Proton Counts', fontsize=14)
        ax.set_xscale('log')
        #ax.set_yscale('log')  # Often useful for count data
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=12)
        
        # Add title
        title = 'Proton Charge State Counts vs Rb Thickness'
        if energy_filter is not None:
            title += f' (Energy = {energy_filter} keV)'
        ax.set_title(title, fontsize=16)
        
        # Improve layout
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

# Example usage and utility functions
def create_standard_simulation() -> ProtonSimulation:
    """Create a simulation with standard parameters."""
    return (ProtonSimulation(n_protons=100_000, z_max=30)
            .setup_gaussian_rb_profile(rb_max=0.08e15, sigma_rb=45.0, center=15.0)
            .set_initial_beam_configuration([
                {"energy": 2.5, "charge": "plus", "percentage": 60},
                {"energy": 6.5, "charge": "0", "percentage": 40}
            ]))


def run_quick_comparison_study(cross_section_file: str, experimental_file: str, 
                              output_dir: str = "Output") -> ParameterSweep:
    """
    Run a complete comparison study with experimental data.
    
    Parameters:
    -----------
    cross_section_file : str
        Path to cross-section CSV file
    experimental_file : str
        Path to experimental data CSV file
    output_dir : str
        Output directory for results
        
    Returns:
    --------
    ParameterSweep
        Completed parameter sweep object
    """
    # Define thickness values to sweep
    thickness_values = np.logspace(12, 15, 15)  # 15 points from 1e12 to 1e15
    
    # Base simulation configuration
    base_config = {
        'n_protons': 100_000,
        'z_max': 30,
        'z_points': 7500
    }
    
    # Create and run parameter sweep
    sweep = ParameterSweep(base_config)
    sweep.load_experimental_data(experimental_file)
    sweep.run_thickness_sweep(thickness_values, cross_section_file, output_dir)
    
    # Plot comparison
    sweep.plot_comparison()
    
    return sweep

#%%
if __name__ == "__main__":
    """
    Example usage of the refactored simulation classes.
    
    This demonstrates the main workflow:
    1. Create simulation
    2. Configure density profile and beam
    3. Load cross-section data
    4. Run simulation
    5. Analyze results
    """
    
    # File paths (adjust these to your actual file locations)
    CROSS_SECTION_FILE = "C:/Users/acannavo/OneDrive - Brookhaven National Laboratory/RBCell Simulation/CrossSectionData_2.csv"
    EXPERIMENTAL_FILE = "C:/Users/acannavo/OneDrive - Brookhaven National Laboratory/RBCell Simulation/CurrentVsRbThick.csv"
    OUTPUT_DIR = "C:/Users/acannavo/OneDrive - Brookhaven National Laboratory/RBCell Simulation/Output"
    
    print("=== MONTE CARLO PROTON SIMULATION ===")
    print("Refactored Class-Based Version\n")
    
    # Example 1: Single simulation with Gaussian profile
    print("1. Running single simulation with Gaussian Rb profile...")
    try:
        sim = (ProtonSimulation(n_protons=100000)  # Smaller number for demo
               #.setup_gaussian_rb_profile(rb_max=0.5e13, sigma_rb=45.0, center=15.0)
               .setup_uniform_rb_profile(rb_max=1.6e12)
               .load_cross_section_data(CROSS_SECTION_FILE)
               .set_initial_beam_configuration([
                   {"energy": 2.5, "charge": "plus", "percentage": 60},
                   {"energy": 6.5, "charge": "0", "percentage": 40}
               ])
               .run_simulation(progress_interval=10000))
        
        # Generate plots
        print("\nPlotting density profile...")
        sim.plot_density_profile()
        
        print("Plotting cross sections...")
        sim.plot_cross_sections()
        
        print("Plotting simulation results...")
        sim.plot_results()
        
        # Export results
        export_path = sim.export_results("gaussian_simulation.csv", OUTPUT_DIR)
        print(f"Results saved to: {export_path}")
        
    except FileNotFoundError as e:
        print(f"Error: {e}")
        print("Please ensure cross-section data file exists at the specified path.")
    except Exception as e:
        print(f"Simulation error: {e}")
    
    # Example 2: Parameter sweep (uncomment to run)
    """
    print("\n2. Running parameter sweep...")
    try:
        sweep = run_quick_comparison_study(
            CROSS_SECTION_FILE, 
            EXPERIMENTAL_FILE, 
            OUTPUT_DIR
        )
        print("Parameter sweep completed successfully!")
        
        # Print summary of results
        print(f"Sweep covered {len(sweep.results)} thickness values")
        for thickness, result in list(sweep.results.items())[:3]:  # Show first 3
            charge_dist = result['charge_distribution']
            print(f"Thickness {thickness:.2e}: {charge_dist}")
            
    except Exception as e:
        print(f"Parameter sweep error: {e}")
    """
    
    print("\n=== SIMULATION COMPLETE ===")
    print("\nTo run your own simulations:")
    print("1. sim = ProtonSimulation(n_protons=100_000)")
    print("2. sim.setup_gaussian_rb_profile(rb_max=1e13)")  
    print("3. sim.load_cross_section_data('your_file.csv')")
    print("4. sim.set_initial_beam_configuration([config])")
    print("5. sim.run_simulation()")
    print("6. sim.plot_results()")
    print("7. sim.export_results('output.csv')")
    
    print("\nFor parameter sweeps:")
    print("sweep = ParameterSweep(config)")
    print("sweep.run_thickness_sweep(thickness_array, cross_section_file)")
    print("sweep.plot_comparison()")
    
#%%
 
# # Test 1: Start with uniform profile
# target_areal_density = 1e13  # atoms/cm²

# # Set up uniform profile first to get the right rb_max
# sim.setup_uniform_rb_profile(rb_max=3e11)  # Initial guess
# uniform_areal = sim.areal_density
# print(f"Uniform areal density: {uniform_areal:.2e}")

# # Calculate rb_max needed for target areal density
# length = sim.z_max - sim.z[0]
# rb_max_needed = target_areal_density / length

# # Now set up uniform with correct density
# sim.setup_uniform_rb_profile(rb_max=rb_max_needed)
# print(f"Corrected uniform areal density: {sim.areal_density:.2e}")

# # Run null collision simulation for uniform
# sim.run_simulation_null_collision()
# uniform_interactions = sim.n_protons - sim.non_interacting_count
# uniform_interaction_rate = uniform_interactions / sim.n_protons

# print(f"Uniform - Interactions: {uniform_interactions}, Rate: {uniform_interaction_rate:.4f}")

# # Test 2: Gaussian profile with SAME areal density
# sim.setup_gaussian_rb_profile(areal_density=target_areal_density, sigma_rb=5.0, center=15.0)
# print(f"Gaussian areal density: {sim.areal_density:.2e}")

# # Run null collision simulation for Gaussian
# sim.run_simulation_null_collision()
# gaussian_interactions = sim.n_protons - sim.non_interacting_count
# gaussian_interaction_rate = gaussian_interactions / sim.n_protons

# print(f"Gaussian - Interactions: {gaussian_interactions}, Rate: {gaussian_interaction_rate:.4f}")

# # Compare results
# print("\n=== COMPARISON ===")
# print(f"Uniform interaction rate:  {uniform_interaction_rate:.4f}")
# print(f"Gaussian interaction rate: {gaussian_interaction_rate:.4f}")
# print(f"Absolute difference: {abs(uniform_interaction_rate - gaussian_interaction_rate):.4f}")
# print(f"Relative difference: {100*abs(uniform_interaction_rate - gaussian_interaction_rate)/uniform_interaction_rate:.2f}%")

# # Theoretical expectation
# avg_cross_section = sim.get_max_cross_section() * 0.3  # Rough estimate
# theoretical_rate = 1 - np.exp(-avg_cross_section * target_areal_density)
# print(f"Theoretical estimate: {theoretical_rate:.4f}")   

# #%%




# # Test with more protons to reduce statistical noise
# sim.n_protons = 10000  

# # Recreate the same beam configuration you used before
# # (adjust these values to match what you originally used)
# beam_config = [
#     {"energy": 2.5, "charge": "plus", "percentage": 100.0}  # Example - use your actual config
# ]

# sim.set_initial_beam_configuration(beam_config)  # Now with the config parameter

# # Now continue with your test
# target_areal_density = 1e13

# # Uniform
# length = sim.z_max - sim.z[0]
# rb_max_needed = target_areal_density / length
# sim.setup_uniform_rb_profile(rb_max=rb_max_needed)
# sim.run_simulation_null_collision()
# uniform_rate = (sim.n_protons - sim.non_interacting_count) / sim.n_protons

# # Gaussian  
# sim.setup_gaussian_rb_profile(areal_density=target_areal_density, sigma_rb=5.0, center=15.0)
# sim.run_simulation_null_collision()
# gaussian_rate = (sim.n_protons - sim.non_interacting_count) / sim.n_protons

# print(f"Uniform rate (10k protons):  {uniform_rate:.4f}")
# print(f"Gaussian rate (10k protons): {gaussian_rate:.4f}")
# print(f"Relative difference: {100*abs(uniform_rate - gaussian_rate)/uniform_rate:.2f}%")


