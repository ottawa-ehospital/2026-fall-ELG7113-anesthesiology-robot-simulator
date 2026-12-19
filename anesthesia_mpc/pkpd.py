"""Propofol PK/PD model used by the simulated patient and the MPC.

Pharmacokinetics follow the Schnider three-compartment model plus an effect site.
Pharmacodynamics are a Hill curve from effect-site concentration to BIS.
Both are published population models. This module is for simulation only.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def expm(matrix: np.ndarray) -> np.ndarray:
    """Matrix exponential by scaling and squaring. Accurate for these 4x4 models."""
    a = np.array(matrix, dtype=float)
    n = a.shape[0]
    identity = np.eye(n)
    norm = np.linalg.norm(a, ord=1)
    if norm == 0.0:
        return identity
    # Scale until ||A / 2^s||_1 <= 0.5, then a short Taylor series is enough.
    scales = max(0, int(np.ceil(np.log2(norm / 0.5))))
    scaled = a * (2.0 ** (-scales))
    result = identity.copy()
    term = identity.copy()
    for k in range(1, 18):
        term = term @ scaled / k
        result = result + term
    for _ in range(scales):
        result = result @ result
    return result


def discretize(a: np.ndarray, b: np.ndarray, dt_min: float) -> tuple[np.ndarray, np.ndarray]:
    """Exact zero-order-hold discretization of dx/dt = A x + B u."""
    n = a.shape[0]
    m = b.shape[1]
    augmented = np.zeros((n + m, n + m))
    augmented[:n, :n] = a
    augmented[:n, n:] = b
    discrete = expm(augmented * dt_min)
    return discrete[:n, :n], discrete[:n, n:]


@dataclass(frozen=True)
class Covariates:
    """Preoperative data an anesthesiologist already has. Units are clinical."""

    age_years: float = 55.0
    weight_kg: float = 70.0
    height_cm: float = 170.0
    sex: str = "female"

    def __post_init__(self) -> None:
        if self.sex not in ("female", "male"):
            raise ValueError("sex must be 'female' or 'male'")
        if min(self.age_years, self.weight_kg, self.height_cm) <= 0:
            raise ValueError("age, weight, and height must be positive")


@dataclass(frozen=True)
class PDParams:
    """Hill parameters. BIS is 100 * Ce50^g / (Ce50^g + Ce^g), so BIS(Ce50) = 50."""

    ce50: float = 3.4
    gamma: float = 3.0
    e0: float = 100.0


def lean_body_mass_kg(cov: Covariates) -> float:
    """James formula, the covariate equation used by Schnider. Height is centimetres."""
    ratio = cov.weight_kg / cov.height_cm
    if cov.sex == "male":
        lbm = 1.10 * cov.weight_kg - 128.0 * ratio**2
    else:
        lbm = 1.07 * cov.weight_kg - 148.0 * ratio**2
    # The James equation can collapse for very high BMI. Keep a positive mass.
    return float(max(lbm, 0.3 * cov.weight_kg))


def schnider_constants(cov: Covariates, clearance_scale: float = 1.0) -> dict[str, float]:
    """Schnider volumes (L), clearances (L/min), and rate constants (1/min).

    clearance_scale multiplies all three clearances. 1.0 is the population
    prediction from age, weight, height, and sex. Values other than 1.0 are
    how the simulator represents a patient the covariate model does not fit.
    """
    if clearance_scale <= 0:
        raise ValueError("clearance_scale must be positive")
    lbm = lean_body_mass_kg(cov)
    v1 = 4.27
    v2 = max(18.9 - 0.391 * (cov.age_years - 53.0), 1.0)
    v3 = 238.0
    cl1 = 1.89 + 0.0456 * (cov.weight_kg - 77.0) - 0.0681 * (lbm - 59.0) + 0.0264 * (
        cov.height_cm - 177.0
    )
    cl2 = 1.29 - 0.024 * (cov.age_years - 53.0)
    cl3 = 0.836
    cl1 = max(cl1, 0.2) * clearance_scale
    cl2 = max(cl2, 0.1) * clearance_scale
    cl3 = max(cl3, 0.1) * clearance_scale
    return {
        "lbm": lbm,
        "v1": v1,
        "v2": v2,
        "v3": v3,
        "cl1": cl1,
        "cl2": cl2,
        "cl3": cl3,
        "k10": cl1 / v1,
        "k12": cl2 / v1,
        "k21": cl2 / v2,
        "k13": cl3 / v1,
        "k31": cl3 / v3,
        "ke0": 0.456,
    }


def state_matrices(pk: dict[str, float]) -> tuple[np.ndarray, np.ndarray]:
    """Continuous A, B for x = [C1, C2, C3, Ce] in mg/L and u in mg/min.

    C1 is the central compartment (plasma), C2 and C3 are peripheral
    compartments, and Ce is the effect site that the Hill curve reads.
    """
    k10, k12, k21 = pk["k10"], pk["k12"], pk["k21"]
    k13, k31, ke0 = pk["k13"], pk["k31"], pk["ke0"]
    v1, v2, v3 = pk["v1"], pk["v2"], pk["v3"]
    a = np.array(
        [
            [-(k10 + k12 + k13), k21 * v2 / v1, k31 * v3 / v1, 0.0],
            [k12 * v1 / v2, -k21, 0.0, 0.0],
            [k13 * v1 / v3, 0.0, -k31, 0.0],
            [ke0, 0.0, 0.0, -ke0],
        ]
    )
    b = np.array([[1.0 / v1], [0.0], [0.0], [0.0]])
    return a, b


def hill_bis(ce: float, pd: PDParams) -> float:
    ce = max(float(ce), 0.0)
    num = pd.ce50**pd.gamma
    return float(pd.e0 * num / (num + ce**pd.gamma))


def ce_from_bis(bis: float, pd: PDParams) -> float:
    """Inverse Hill map. Clipped away from BIS 0 and BIS 100, where it diverges."""
    bis = float(np.clip(bis, 5.0, 99.0))
    ratio = pd.e0 / bis - 1.0
    return float(pd.ce50 * ratio ** (1.0 / pd.gamma))


def pd_gain(pd: PDParams, ce: float | None = None) -> float:
    """dBIS/dCe. Negative: more propofol lowers BIS."""
    ce = pd.ce50 if ce is None else max(float(ce), 1e-6)
    ce50_g = pd.ce50**pd.gamma
    ce_g = ce**pd.gamma
    numer = -pd.e0 * ce50_g * pd.gamma * ce ** (pd.gamma - 1.0)
    return float(numer / (ce50_g + ce_g) ** 2)


class SchniderPatient:
    """Simulated adult receiving an intravenous propofol infusion.

    The state is integrated with the same sample time the controller uses,
    under a zero-order hold. Infusion is mg/min of propofol.
    """

    def __init__(
        self,
        covariates: Covariates | None = None,
        pd: PDParams | None = None,
        clearance_scale: float = 1.0,
        dt_s: float = 10.0,
    ) -> None:
        self.covariates = covariates or Covariates()
        self.pd = pd or PDParams()
        self.pk = schnider_constants(self.covariates, clearance_scale)
        self.dt_min = dt_s / 60.0
        a, b = state_matrices(self.pk)
        self.ad, self.bd = discretize(a, b, self.dt_min)
        self.x = np.zeros(4)

    @property
    def plasma(self) -> float:
        return float(self.x[0])

    @property
    def effect_site(self) -> float:
        return float(self.x[3])

    def step(self, infusion_mg_per_min: float) -> None:
        u = max(float(infusion_mg_per_min), 0.0)
        self.x = self.ad @ self.x + self.bd.reshape(-1) * u
        self.x = np.maximum(self.x, 0.0)

    def bis(self, disturbance: float = 0.0) -> float:
        return float(np.clip(hill_bis(self.effect_site, self.pd) + disturbance, 0.0, 100.0))
