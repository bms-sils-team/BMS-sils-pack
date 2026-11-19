"""Write plugins/m50t_pack/data/m50t_thermal.json: the M50T thermal parameters with their provenance.

Every number comes from a source that names the cell LG INR21700-M50T (or from a stated physical property of the gap
medium, which is not cell data), or is computed here from such numbers by a stated method. The block `identified`
stays empty until identify_thermal.py --write fills it from the Imperial M50T measurements; until then the plugin
must treat the thermal model as a prior (see docs/thermal_model.md).

Run from the pack clone root (rewrites the file; keeps an existing `identified` block):

    py -3.12 -P plugins/m50t_pack/thermal_ref/make_thermal_params.py

The output is deterministic (no time stamps, no paths) because files under plugins/ are pinned by SHA-256.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "m50t_thermal.json"

# --- sources (every entry: source, citation, licence, what is taken) -------------------------------------------------
SOURCES = {
    "lg_spec": {
        "source": "LG Chem, Product Specification INR21700 M50T 18.2Wh, LRB-PS-CY18.2Wh-M50T, Rev.0, 2018-07-16",
        "citation": "kept in the platform repository, references/LG_Chem_INR21700_M50T_Product_Specification_2018-07-16_Rev0.pdf (never copied here)",
        "licence": "manufacturer document; only the numbers are used here",
        "used_for": "diameter <= 21.44 mm and height <= 70.80 mm (page 5, tentative); maximum weight 70.0 g (page 5)",
    },
    "piombo2024": {
        "source": "Piombo G. et al. (2024), full factorial design of experiments dataset for parallel-connected lithium-ion cells, Data in Brief",
        "citation": "https://pmc.ncbi.nlm.nih.gov/articles/PMC10907183/ ; data https://doi.org/10.17632/zh58byr53c.2",
        "licence": "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
        "used_for": "cell weight 69.25 g of the INR21700-M50T (Table 1)",
    },
    "li2024": {
        "source": "Li S., Patel A.N., Zhang C., Amietszajew T., Kirkaldy N., Offer G.J., Marinescu M. (2024), Internal temperature estimation for lithium-ion batteries through distributed equivalent circuit network model, J. Power Sources 611, 234701",
        "citation": "https://doi.org/10.1016/j.jpowsour.2024.234701",
        "licence": "CC BY 4.0 (open access article)",
        "used_for": "LG M50T jelly-roll effective thermal conductivity, radial 1.17 and axial 37.91 W/(m K); layer thickness, density and specific heat (Table 1, values the paper takes from literature); side convection 30 W/(m2 K) as the paper's own simulation setting",
    },
    "marzook2022": {
        "source": "Marzook M.W., Hales A., Patel Y., Offer G., Marinescu M. (2022), Thermal evaluation of lithium-ion batteries: defining the cylindrical cell cooling coefficient, J. Energy Storage 54, 105217; data: Cell Cooling Coefficient Data for Base Cooled LG M50T & Samsung 30Q",
        "citation": "https://doi.org/10.5281/zenodo.6421061",
        "licence": "CC BY 4.0",
        "used_for": "base cell cooling coefficient of the LG M50T, CCC_base = 0.139 W/K",
    },
    "kirkaldy": {
        "source": "Kirkaldy N., Samieian M.A., Offer G.J., Marinescu M., Patel Y. (2022, 2024), LG M50T ageing data (LG GBM50T2170)",
        "citation": "https://doi.org/10.5281/zenodo.7235858 ; https://doi.org/10.5281/zenodo.10637534",
        "licence": "CC BY 4.0",
        "used_for": "surface temperature, voltage and current records from which identify_thermal.py identifies the heat capacity and the resistance to ambient (block `identified`)",
    },
}

# Li et al. 2024, Table 1 (thickness um, specific heat J/(kg K), density kg/m3), jelly-roll layers only.
LI2024_LAYERS = {
    "aluminium_foil": (16.33, 903.0, 2702.0),
    "copper_foil": (27.00, 385.0, 8933.0),
    "anode": (86.15, 1437.0, 1555.0),
    "cathode": (77.03, 1270.0, 2895.0),
    "separator": (14.00, 1978.0, 1017.0),
}

DIAMETER_M = 0.02144
HEIGHT_M = 0.07080
MASS_KG = 0.06925
K_RADIAL = 1.17
K_AXIAL = 37.91
H_SIDE_PRIOR = 30.0
CCC_BASE = 0.139
K_AIR = 0.026


def sig(x: float, digits: int = 6) -> float:
    """Round to significant digits so the file holds no float noise."""
    if x == 0:
        return 0.0
    return round(x, digits - 1 - int(math.floor(math.log10(abs(x)))))


def build(identified: dict | None) -> dict:
    mass_weight = sum(t * rho for t, _, rho in LI2024_LAYERS.values())
    cp_prior = sum(t * rho * c for t, c, rho in LI2024_LAYERS.values()) / mass_weight
    area = math.pi * DIAMETER_M * HEIGHT_M + 2 * math.pi * (DIAMETER_M / 2) ** 2
    r_amb_prior = 1.0 / (H_SIDE_PRIOR * area)
    r_core_prior = 1.0 / (4 * math.pi * K_RADIAL * HEIGHT_M)
    return {
        "format": "m50t_pack-thermal-params-draft/1",
        "format_note": "draft of this plugin; the platform's thermal-params contract (bms-sils/thermal-params/1) is not defined yet and wins once it exists",
        "cell": "LG INR21700-M50T",
        "coupling": "one-way: temperatures are computed from the electrical losses and reported; they do not change the electrical model",
        "model": "one lumped node per cell; quasi-steady core estimate T_surface + Q r_core_surface; conduction between neighbouring cans through the gap medium; optional base cooling plate (plugins/m50t_pack/thermal_ref/thermal_model.py)",
        "geometry": {
            "diameter_m": {"value": DIAMETER_M, "source": "lg_spec", "note": "datasheet maximum, tentative"},
            "height_m": {"value": HEIGHT_M, "source": "lg_spec", "note": "datasheet maximum, tentative"},
            "mass_kg": {"value": MASS_KG, "source": "piombo2024",
                        "cross_checks": "datasheet maximum 70.0 g (lg_spec); Batemo cell page reports 68.9 g measured (reference only)"},
        },
        "jellyroll_conductivity_w_mk": {
            "radial": {"value": K_RADIAL, "source": "li2024"},
            "axial": {"value": K_AXIAL, "source": "li2024"},
        },
        "base_cooling": {
            "ccc_base_w_k": {"value": CCC_BASE, "source": "marzook2022",
                             "note": "heat rejected through the base per kelvin between positive cap and base; used as the conductance of a base cooling plate path"},
        },
        "gap_medium": {
            "k_w_mk": {"value": K_AIR, "source": "property of still air near 300 K",
                       "note": "not cell data; a filler or potting compound needs its own value"},
        },
        "priors": {
            "note": "starting values and fallbacks, not measurements of an M50T cell; identify_thermal.py replaces heat capacity and resistance to ambient",
            "specific_heat_j_kgk": {
                "value": sig(cp_prior),
                "method": "mass-weighted mean of the jelly-roll layer values of li2024 Table 1 (one layer each; electrolyte, can and tabs not included)",
            },
            "heat_capacity_j_k": {"value": sig(MASS_KG * cp_prior), "method": "mass_kg x specific_heat_j_kgk"},
            "r_ambient_k_w": {
                "value": sig(r_amb_prior),
                "method": "1 / (h A): h = 30 W/(m2 K), the forced-air setting of li2024; A = side and both ends of the cylinder",
            },
            "r_core_surface_k_w": {
                "value": sig(r_core_prior),
                "method": "1 / (4 pi k_radial L): centre-to-surface rise of a solid cylinder with uniform heat; L = height_m; hollow core and can neglected",
            },
        },
        "entropic_coefficient": {
            "value": None,
            "note": "no public measurement of the LG INR21700-M50T found; reversible heat is left out and stated as a limit",
        },
        "acceptance": {
            "surface_rmse_k": 1.0,
            "surface_max_abs_k": 2.0,
            "note": "proposal for the hold-out records of identify_thermal.py; the team fixes it before looking at results",
        },
        "identified": identified,
        "sources": SOURCES,
    }


def write(params: dict, path: Path = OUT) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(params, indent=2, ensure_ascii=False) + "\n"
    path.write_bytes(text.encode("utf-8"))


def main() -> int:
    identified = None
    if OUT.exists():
        identified = json.loads(OUT.read_text(encoding="utf-8")).get("identified")
    write(build(identified))
    print(f"wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
