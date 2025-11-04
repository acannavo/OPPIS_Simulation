# -*- coding: utf-8 -*-
"""
Configuration and constants for proton simulation.

@author: acannavo
"""

# Charge states
CHARGE_STATES = ['plus', '0', 'minus']

# Charge state to integer mapping for optimization
CHARGE_TO_INT = {'plus': 0, '0': 1, 'minus': 2}
INT_TO_CHARGE = {0: 'plus', 1: '0', 2: 'minus'}

# Default simulation parameters
DEFAULT_CONFIG = {
    'n_protons': 100_000,
    'z_max': 30.0,
    'z_points': 7500,
}

# Default Gaussian profile parameters
DEFAULT_GAUSSIAN = {
    'sigma_rb': 5.0,
    'center': 15.0,
}

# Physical constants (if needed in future)
# ELECTRON_MASS_EV = 510998.95  # eV/c^2
# PROTON_MASS_EV = 938272088.16  # eV/c^2

# Progress reporting
DEFAULT_PROGRESS_INTERVAL = 10000

# Numerical tolerances
AREAL_DENSITY_TOLERANCE = 1e-12
MAX_ITERATIONS_AREAL_DENSITY = 20
