# -*- coding: utf-8 -*-
"""
Rubidium density profile management.

@author: acannavo
"""

import numpy as np
import pandas as pd
from pathlib import Path
from typing import Union, Optional, List

from .config import (
    DEFAULT_GAUSSIAN,
    AREAL_DENSITY_TOLERANCE,
    MAX_ITERATIONS_AREAL_DENSITY
)


class DensityProfile:
    """Base class for rubidium density profiles."""

    def __init__(self, z_grid: np.ndarray):
        """
        Initialize density profile.

        Parameters:
        -----------
        z_grid : np.ndarray
            Spatial grid for density values (cm)
        """
        self.z = z_grid
        self.density = None
        self.areal_density = None
        self.profile_type = None
        self.parameters = {}

    def get_density(self) -> np.ndarray:
        """Return the density array."""
        if self.density is None:
            raise ValueError("Density profile not set up.")
        return self.density

    def get_areal_density(self) -> float:
        """Return the areal density."""
        if self.areal_density is None:
            raise ValueError("Density profile not set up.")
        return self.areal_density


def setup_uniform_profile(z_grid: np.ndarray, rb_max: float) -> DensityProfile:
    """
    Create uniform rubidium density profile.

    Parameters:
    -----------
    z_grid : np.ndarray
        Spatial grid (cm)
    rb_max : float
        Uniform rubidium density (atoms/cm³)

    Returns:
    --------
    DensityProfile
        Configured density profile
    """
    profile = DensityProfile(z_grid)
    profile.density = np.full_like(z_grid, rb_max)
    profile.areal_density = np.trapz(profile.density, z_grid)
    profile.profile_type = 'uniform'
    profile.parameters = {'rb_max': rb_max}

    print(f"Uniform Rb profile set up:")
    print(f"  Density: {rb_max:.2e} atoms/cm³")
    print(f"  Areal density: {profile.areal_density:.2e} atoms/cm²")

    return profile


def setup_gaussian_profile(z_grid: np.ndarray,
                          rb_max: Optional[float] = None,
                          areal_density: Optional[float] = None,
                          sigma_rb: float = DEFAULT_GAUSSIAN['sigma_rb'],
                          center: float = DEFAULT_GAUSSIAN['center']) -> DensityProfile:
    """
    Create Gaussian rubidium density profile with exact areal density matching.

    Parameters:
    -----------
    z_grid : np.ndarray
        Spatial grid (cm)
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
    DensityProfile
        Configured density profile
    """
    if rb_max is None and areal_density is None:
        raise ValueError("Either rb_max or areal_density must be specified")
    if rb_max is not None and areal_density is not None:
        raise ValueError("Only one of rb_max or areal_density should be specified")

    if areal_density is not None:
        # Iterative method to ensure numerical integration matches target exactly
        analytical_integral = sigma_rb * np.sqrt(2 * np.pi)
        rb_max_guess = areal_density / analytical_integral

        for i in range(MAX_ITERATIONS_AREAL_DENSITY):
            test_profile = rb_max_guess * np.exp(-((z_grid - center) ** 2) / (2 * sigma_rb ** 2))
            actual_areal = np.trapz(test_profile, z_grid)

            error = abs(actual_areal - areal_density) / areal_density
            if error < AREAL_DENSITY_TOLERANCE:
                print(f"  Converged after {i+1} iterations (error: {error*100:.2e}%)")
                break

            correction_factor = areal_density / actual_areal
            rb_max_guess *= correction_factor

            if i == MAX_ITERATIONS_AREAL_DENSITY - 1:
                print(f"  Warning: Maximum iterations reached. Final error: {error*100:.6f}%")

        rb_max = rb_max_guess

    # Create the final Gaussian profile
    profile = DensityProfile(z_grid)
    profile.density = rb_max * np.exp(-((z_grid - center) ** 2) / (2 * sigma_rb ** 2))
    profile.areal_density = np.trapz(profile.density, z_grid)
    profile.profile_type = 'gaussian'
    profile.parameters = {
        'rb_max': rb_max,
        'sigma_rb': sigma_rb,
        'center': center,
        'target_areal_density': areal_density if areal_density is not None else profile.areal_density,
        'actual_areal_density': profile.areal_density
    }

    print(f"Gaussian Rb profile set up:")
    print(f"  Peak density: {rb_max:.2e} atoms/cm³")
    print(f"  Sigma: {sigma_rb} cm, Center: {center} cm")
    if areal_density is not None:
        print(f"  Target areal density: {areal_density:.2e} atoms/cm²")
    print(f"  Actual areal density: {profile.areal_density:.2e} atoms/cm²")
    if areal_density is not None:
        error_percent = 100 * abs(profile.areal_density - areal_density) / areal_density
        print(f"  Areal density error: {error_percent:.2e}%")

    return profile


def setup_custom_profile(z_grid: np.ndarray,
                        z_data: Union[np.ndarray, List],
                        density_data: Union[np.ndarray, List],
                        profile_name: str = "custom") -> DensityProfile:
    """
    Create custom rubidium density profile from data arrays.

    Parameters:
    -----------
    z_grid : np.ndarray
        Simulation spatial grid (cm)
    z_data : array-like
        Position coordinates from data (cm) - must be 1D array
    density_data : array-like
        Density values corresponding to z_data (atoms/cm³)
    profile_name : str
        Name for this custom profile

    Returns:
    --------
    DensityProfile
        Configured density profile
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
    profile = DensityProfile(z_grid)
    profile.density = np.interp(z_grid, z_data, density_data, left=0, right=0)
    profile.areal_density = np.trapz(profile.density, z_grid)
    profile.profile_type = 'custom'
    profile.parameters = {
        'profile_name': profile_name,
        'original_data_points': len(z_data),
        'z_range': [float(np.min(z_data)), float(np.max(z_data))],
        'density_range': [float(np.min(density_data)), float(np.max(density_data))]
    }

    print(f"Custom Rb profile '{profile_name}' set up:")
    print(f"  Data points: {len(z_data)}")
    print(f"  Z range: {np.min(z_data):.2f} - {np.max(z_data):.2f} cm")
    print(f"  Density range: {np.min(density_data):.2e} - {np.max(density_data):.2e} atoms/cm³")
    print(f"  Areal density: {profile.areal_density:.2e} atoms/cm²")

    return profile


def load_profile_from_csv(z_grid: np.ndarray,
                          csv_file_path: Union[str, Path],
                          z_column: str = "z",
                          density_column: str = "density",
                          profile_name: Optional[str] = None) -> DensityProfile:
    """
    Load rubidium density profile from CSV file.

    Parameters:
    -----------
    z_grid : np.ndarray
        Simulation spatial grid (cm)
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
    DensityProfile
        Configured density profile
    """
    csv_path = Path(csv_file_path)
    if not csv_path.exists():
        raise FileNotFoundError(f"Density profile file not found: {csv_file_path}")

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
    print(f"  Columns used: z='{z_column}', density='{density_column}'")

    return setup_custom_profile(z_grid, z_data, density_data, profile_name)
