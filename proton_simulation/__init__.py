# -*- coding: utf-8 -*-
"""
Proton-Rubidium Interaction Monte Carlo Simulation Package

A modular Monte Carlo simulation for studying proton transport
and charge state evolution in rubidium vapor.

@author: acannavo
"""

from .simulation import ProtonSimulation
from .analysis import ParameterSweep
from .config import CHARGE_STATES, DEFAULT_CONFIG

__version__ = "2.0.0"
__all__ = ['ProtonSimulation', 'ParameterSweep', 'CHARGE_STATES', 'DEFAULT_CONFIG']
