# -*- coding: utf-8 -*-
"""
Physics: cross-sections and interaction handling.

@author: acannavo
"""

import numpy as np
import pandas as pd
from pathlib import Path
from typing import Tuple, Union


class CrossSectionData:
    """Manages cross-section data for proton-rubidium interactions."""

    def __init__(self):
        """Initialize empty cross-section data."""
        self.raw_data = None
        self.interpolated_data = None
        self.energy_range = None

    def load_from_csv(self, csv_file_path: Union[str, Path]) -> None:
        """
        Load and interpolate cross-section data from CSV file.

        Parameters:
        -----------
        csv_file_path : str or Path
            Path to cross-section data CSV file
        """
        if not Path(csv_file_path).exists():
            raise FileNotFoundError(f"Cross section data file not found: {csv_file_path}")

        self.raw_data = pd.read_csv(csv_file_path)

        # Interpolate missing values
        self.interpolated_data = self.raw_data.interpolate(method='linear', axis=0)

        self.energy_range = (
            self.interpolated_data.Energy.min(),
            self.interpolated_data.Energy.max()
        )

        print(f"Cross-section data loaded from: {csv_file_path}")
        print(f"  Energy range: {self.energy_range[0]:.1f} - {self.energy_range[1]:.1f} eV")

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
        if self.interpolated_data is None:
            raise ValueError("Cross-section data not loaded. Call load_from_csv() first.")

        # Interpolate all cross-sections
        sigma_plus_0 = np.interp(
            energy,
            self.interpolated_data.Energy,
            self.interpolated_data.sigma_plus_0
        )
        sigma_plus_minus = np.interp(
            energy,
            self.interpolated_data.Energy,
            self.interpolated_data.sigma_plus_minus
        )
        sigma_0_minus = np.interp(
            energy,
            self.interpolated_data.Energy,
            self.interpolated_data.sigma_0_minus
        )
        sigma_0_plus = np.interp(
            energy,
            self.interpolated_data.Energy,
            self.interpolated_data.sigma_0_plus
        )

        # Return appropriate cross-sections based on charge state
        if charge == "plus":
            return sigma_plus_0, sigma_plus_minus
        elif charge == "0":
            return sigma_0_plus, sigma_0_minus
        else:  # "minus" state does not change charge
            return 0.0, 0.0

    def get_max_cross_section(self) -> float:
        """
        Calculate maximum total cross-section across all energies and charge states.

        Returns:
        --------
        float
            Maximum total cross-section (cm²)
        """
        if self.interpolated_data is None:
            raise ValueError("Cross-section data not loaded.")

        max_sigma = 0.0
        energies = self.interpolated_data.Energy.values

        for energy in energies:
            for charge in ["plus", "0", "minus"]:
                sigma_1, sigma_2 = self.interpolate_sigma(energy, charge)
                total_sigma = sigma_1 + sigma_2
                max_sigma = max(max_sigma, total_sigma)

        return max_sigma


def process_interaction(current_charge: str,
                       sigma_1: float,
                       sigma_2: float,
                       z_pos: float,
                       is_first_interaction: bool,
                       interaction_positions: dict,
                       first_interaction_positions: dict) -> str:
    """
    Process an interaction and return the new charge state.

    Parameters:
    -----------
    current_charge : str
        Current proton charge state
    sigma_1 : float
        Cross-section for first reaction type
    sigma_2 : float
        Cross-section for second reaction type
    z_pos : float
        Position where interaction occurs
    is_first_interaction : bool
        Whether this is the first interaction for this proton
    interaction_positions : dict
        Dictionary to store all interaction positions
    first_interaction_positions : dict
        Dictionary to store first interaction positions

    Returns:
    --------
    str
        New charge state after interaction
    """
    if current_charge == "plus":
        if np.random.rand() < sigma_1 / (sigma_1 + sigma_2):
            # Charge exchange: H+ -> H0
            interaction_positions['charge_exchange'].append(z_pos)
            if is_first_interaction:
                first_interaction_positions['charge_exchange'].append(z_pos)
            return "0"
        else:
            # Electron capture: H+ -> H-
            interaction_positions['electron_capture'].append(z_pos)
            if is_first_interaction:
                first_interaction_positions['electron_capture'].append(z_pos)
            return "minus"

    elif current_charge == "0":
        if np.random.rand() < sigma_1 / (sigma_1 + sigma_2):
            # Ionization: H0 -> H+
            interaction_positions['ionization'].append(z_pos)
            if is_first_interaction:
                first_interaction_positions['ionization'].append(z_pos)
            return "plus"
        else:
            # Electron capture: H0 -> H-
            interaction_positions['electron_capture'].append(z_pos)
            if is_first_interaction:
                first_interaction_positions['electron_capture'].append(z_pos)
            return "minus"

    # "minus" state doesn't change (no reactions implemented)
    return current_charge
