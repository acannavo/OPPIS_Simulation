# -*- coding: utf-8 -*-
"""
Visualization functions for proton simulation results.

@author: acannavo
"""

import numpy as np
import matplotlib.pyplot as plt
from typing import Dict, List
from .config import CHARGE_STATES


def plot_density_profile(z: np.ndarray, density: np.ndarray,
                         profile_type: str, show_cumulative: bool = True) -> None:
    """
    Plot the rubidium density profile.

    Parameters:
    -----------
    z : np.ndarray
        Position array (cm)
    density : np.ndarray
        Density values (atoms/cm³)
    profile_type : str
        Type of profile ('uniform', 'gaussian', 'custom')
    show_cumulative : bool
        Whether to show cumulative density plot
    """
    fig, axes = plt.subplots(1, 2 if show_cumulative else 1, figsize=(15, 6))
    if not show_cumulative:
        axes = [axes]

    # Density profile
    axes[0].plot(z, density, label="Rb Density Profile", color="blue", linewidth=2)
    axes[0].set_xlabel("z Position (cm)")
    axes[0].set_ylabel("Density (atoms/cm³)")
    axes[0].set_title(f"{profile_type.title()} Rubidium Density Profile")
    axes[0].grid(True)
    axes[0].legend()

    if show_cumulative:
        # Cumulative density
        cumulative_density = np.cumsum(density) * (z[1] - z[0])
        axes[1].plot(z, cumulative_density, label="Cumulative Areal Density",
                    color="purple", linewidth=2)
        axes[1].set_xlabel("z Position (cm)")
        axes[1].set_ylabel("Cumulative Areal Density (atoms/cm²)")
        axes[1].set_title("Cumulative Areal Density")
        axes[1].grid(True)
        axes[1].legend()

    plt.tight_layout()
    plt.show()


def plot_cross_sections(raw_data, interpolated_data) -> None:
    """
    Plot the loaded cross-section data.

    Parameters:
    -----------
    raw_data : pd.DataFrame
        Original cross-section data
    interpolated_data : pd.DataFrame
        Interpolated cross-section data
    """
    plt.figure(figsize=(12, 8))

    # Plot interpolated lines
    plt.plot(interpolated_data.Energy, interpolated_data.sigma_plus_0,
            label=r"$\sigma_{+ \to 0}$ (Charge Exchange)", color="blue", linewidth=2)
    plt.plot(interpolated_data.Energy, interpolated_data.sigma_plus_minus,
            label=r"$\sigma_{+ \to -}$ (Electron Capture)", color="green", linewidth=2)
    plt.plot(interpolated_data.Energy, interpolated_data.sigma_0_minus,
            label=r"$\sigma_{0 \to -}$ (Electron Capture)", color="purple", linewidth=2)
    plt.plot(interpolated_data.Energy, interpolated_data.sigma_0_plus,
            label=r"$\sigma_{0 \to +}$ (Ionization)", color="orange", linewidth=2)
    plt.plot(interpolated_data.Energy, interpolated_data.sigma_minus_0,
            label=r"$\sigma_{- \to 0}$ (Electron Detachment)", color="tab:cyan", linewidth=2)
    plt.plot(interpolated_data.Energy, interpolated_data.sigma_minus_plus,
            label=r"$\sigma_{- \to +}$ (Double electron loss)", color="tab:olive", linewidth=2)

    # Plot original data points
    plt.scatter(raw_data.Energy, raw_data.sigma_plus_0,
               color="blue", marker="o", s=50, alpha=0.7)
    plt.scatter(raw_data.Energy, raw_data.sigma_plus_minus,
               color="green", marker="s", s=50, alpha=0.7)
    plt.scatter(raw_data.Energy, raw_data.sigma_0_minus,
               color="purple", marker="^", s=50, alpha=0.7)
    plt.scatter(raw_data.Energy, raw_data.sigma_0_plus,
               color="orange", marker="o", s=50, alpha=0.7)
    plt.scatter(raw_data.Energy, raw_data.sigma_minus_0,
               color="tab:cyan", marker="x", s=50, alpha=0.7)
    plt.scatter(raw_data.Energy, raw_data.sigma_minus_plus,
               color="tab:olive", marker="x", s=50, alpha=0.7)

    plt.xlabel("Energy (eV)")
    plt.ylabel("Cross Section (cm²)")
    plt.yscale("log")
    plt.xscale("log")
    plt.title("Interpolated Cross Sections with Original Data Points")
    plt.legend()
    plt.grid(True, which="both", linestyle="--", linewidth=0.5)
    plt.show()


def plot_simulation_results(interaction_positions: Dict[str, List],
                            first_interaction_positions: Dict[str, List],
                            proton_interaction_counts: np.ndarray,
                            charge_abundances: Dict[str, int],
                            non_interacting_count: int,
                            final_charges: List[str],
                            final_energies: List[float],
                            n_protons: int) -> None:
    """
    Generate comprehensive result plots.

    Parameters:
    -----------
    interaction_positions : dict
        All interaction positions by type
    first_interaction_positions : dict
        First interaction positions by type
    proton_interaction_counts : np.ndarray
        Number of interactions per proton
    charge_abundances : dict
        Final charge state counts
    non_interacting_count : int
        Number of non-interacting protons
    final_charges : list
        Final charge states
    final_energies : list
        Final energies
    n_protons : int
        Total number of protons
    """
    fig = plt.figure(figsize=(16, 12))

    # 1. Interaction count histogram
    plt.subplot(2, 3, 1)
    max_interactions = np.max(proton_interaction_counts)
    bins = np.arange(-0.5, max_interactions + 1.5, 1)
    plt.hist(proton_interaction_counts, bins=bins,
            alpha=0.7, color='blue', edgecolor='black')
    plt.title("Proton Interaction Count Distribution")
    plt.xlabel("Number of Interactions")
    plt.ylabel("Proton Count")
    plt.xticks(range(0, max_interactions + 1))
    plt.grid(axis='y', linestyle='--', alpha=0.7)

    # 2. First interaction positions by mechanism
    plt.subplot(2, 3, 2)
    plt.hist(first_interaction_positions['electron_capture'], bins=50, alpha=0.7,
            label="First Electron Capture", color="purple")
    plt.hist(first_interaction_positions['charge_exchange'], bins=50, alpha=0.7,
            label="First Charge Exchange", color="blue")
    plt.hist(first_interaction_positions['ionization'], bins=50, alpha=0.7,
            label="First Ionization", color="orange")
    plt.xlabel("First Interaction Position (z)")
    plt.ylabel("Number of Protons")
    plt.title("First Interaction Positions by Mechanism")
    plt.legend()
    plt.grid(True, linestyle="--", linewidth=0.5)

    # 3. Comparison of first vs all interaction positions
    plt.subplot(2, 3, 3)
    plt.hist(interaction_positions['all'], bins=50, alpha=0.6,
            label=f"All Interactions (n={len(interaction_positions['all'])})",
            color="lightblue", density=True)
    plt.hist(first_interaction_positions['all'], bins=50, alpha=0.8,
            label=f"First Interactions (n={len(first_interaction_positions['all'])})",
            color="darkblue", density=True)
    plt.xlabel("Interaction Position (z)")
    plt.ylabel("Probability Density")
    plt.title("First vs All Interaction Positions")
    plt.legend()
    plt.grid(True, linestyle="--", linewidth=0.5)

    # 4. Final charge state distribution
    plt.subplot(2, 3, 4)
    charge_states = list(charge_abundances.keys())
    counts = list(charge_abundances.values())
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
    energies = np.unique(final_energies)
    x = np.arange(len(energies))
    bar_width = 0.25
    colors = plt.cm.viridis(np.linspace(0, 1, len(CHARGE_STATES)))

    # Calculate counts matrix
    counts_matrix = np.zeros((len(CHARGE_STATES), len(energies)))
    for i, charge in enumerate(CHARGE_STATES):
        for j, energy in enumerate(energies):
            counts_matrix[i, j] = np.sum((np.array(final_charges) == charge) &
                                       (np.array(final_energies) == energy))

    total_protons = np.sum(counts_matrix)
    for i, charge in enumerate(CHARGE_STATES):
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
    interacting_protons = len(first_interaction_positions['all'])
    non_interacting_protons = non_interacting_count
    total_protons = interacting_protons + non_interacting_protons

    labels = ['Interacting', 'Non-interacting']
    sizes = [interacting_protons, non_interacting_protons]
    colors_pie = ['lightcoral', 'lightblue']
    explode = (0.1, 0)

    plt.pie(sizes, explode=explode, labels=labels, colors=colors_pie, autopct='%1.1f%%',
            shadow=True, startangle=90)
    plt.title(f'Proton Interaction Statistics\n(Total: {total_protons} protons)')

    plt.tight_layout()
    plt.show()
