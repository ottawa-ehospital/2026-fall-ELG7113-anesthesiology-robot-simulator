"""Constrained linear MPC for simulated propofol infusion.

Cascade used in the anesthesia MPC literature, specialized to this project:

1. Clinical target is BIS (depth of hypnosis), usually 50 inside a 40–60 band.
2. The Hill curve is inverted so that target becomes an effect-site concentration.
3. A linear MPC drives the Schnider pharmacokinetic model to that concentration.
4. A PI law on BIS error shifts that concentration so mismatch and surgical
   stimulus do not leave a steady offset. The integrator runs only near the
   setpoint, so the awake-to-asleep transient does not wind it up.
5. Hard limits: nonnegative infusion, pump ceiling, predicted plasma cap,
   predicted effect-site cap, and a BIS floor that cuts the infusion.

The pharmacokinetic model is linear, so the QP is convex. The Hill curve is
outside the QP, which avoids a nonlinear program while keeping the clinical
output in the loop.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .pkpd import (
    Covariates,
    PDParams,
    SchniderPatient,
    ce_from_bis,
    pd_gain,
)


@dataclass
class MPCConfig:
    dt_s: float = 10.0
    horizon_s: float = 360.0
    control_steps: int = 5
    q_ce: float = 8.0
    r_delta_u: float = 0.04
    u_max_mg_per_min: float = 200.0
    ce_max: float = 5.5
    ce_ref_max: float = 5.0
    cp_max: float = 8.0
    bis_floor: float = 30.0
    # Outer loop is a PI law on BIS error, scaled into effect-site concentration
    # by the Hill slope. The proportional part is capped so induction does not
    # aim at burst suppression just because the patient is still awake.
    beta: float = 0.5
    ki_per_min: float = 0.9
    integrator_limit: float = 80.0
    integrate_when_abs_error_below: float = 18.0
    p_term_limit: float = 0.6
    i_term_limit: float = 1.8
    bis_filter_tau_s: float = 20.0


def prediction_matrices(
    ad: np.ndarray, bd: np.ndarray, n_p: int, n_c: int, output_index: int
) -> tuple[np.ndarray, np.ndarray]:
    """y(k+1:k+Np) = Phi x(k) + Gamma U, with U held after the control horizon."""
    n = ad.shape[0]
    powers = [np.eye(n)]
    for _ in range(n_p):
        powers.append(ad @ powers[-1])
    phi = np.zeros((n_p, n))
    gamma = np.zeros((n_p, n_c))
    bvec = bd.reshape(-1)
    for i in range(n_p):
        phi[i, :] = powers[i + 1][output_index, :]
        for j in range(i + 1):
            coeff = float(powers[i - j][output_index, :] @ bvec)
            gamma[i, min(j, n_c - 1)] += coeff
    return phi, gamma


def hildreth(h: np.ndarray, f: np.ndarray, ineq_a: np.ndarray, ineq_b: np.ndarray, iterations: int = 400) -> np.ndarray:
    """Minimize 0.5 U' H U + f' U subject to A U <= b. H must be positive definite.

    Hildreth's dual method is the small-scale QP used in standard MPC courses.
    Inactive constraints get a zero multiplier. Active ones are updated one at a time.
    """
    h_inv = np.linalg.inv(h)
    unconstrained = -h_inv @ f
    if ineq_a.size == 0 or np.all(ineq_a @ unconstrained <= ineq_b + 1e-8):
        return unconstrained

    gram = ineq_a @ h_inv @ ineq_a.T
    linear = ineq_a @ h_inv @ f + ineq_b
    multipliers = np.zeros(ineq_a.shape[0])
    for _ in range(iterations):
        previous = multipliers.copy()
        for i in range(multipliers.size):
            pivot = gram[i, i]
            if pivot < 1e-12:
                multipliers[i] = 0.0
                continue
            residual = gram[i, :] @ multipliers - pivot * multipliers[i] + linear[i]
            multipliers[i] = max(0.0, -residual / pivot)
        if np.linalg.norm(multipliers - previous) < 1e-7:
            break
    return -h_inv @ (f + ineq_a.T @ multipliers)


class PropofolMPC:
    """Effect-site MPC with an outer BIS loop. State is the controller's own PK copy.

    Preoperative covariates are assumed known, as they are in target-controlled
    infusion. Pharmacodynamic uncertainty and surgical arousal are handled by
    feeding back measured BIS rather than by trusting the Hill curve alone.
    """

    def __init__(
        self,
        covariates: Covariates | None = None,
        pd: PDParams | None = None,
        config: MPCConfig | None = None,
        clearance_scale: float = 1.0,
    ) -> None:
        self.config = config or MPCConfig()
        self.pd = pd or PDParams()
        self.model = SchniderPatient(
            covariates=covariates,
            pd=self.pd,
            clearance_scale=clearance_scale,
            dt_s=self.config.dt_s,
        )
        self.n_p = int(round(self.config.horizon_s / self.config.dt_s))
        self.n_c = self.config.control_steps
        if self.n_c < 1 or self.n_c > self.n_p:
            raise ValueError("control horizon must be between 1 and the prediction horizon")
        self.phi, self.gamma = prediction_matrices(self.model.ad, self.model.bd, self.n_p, self.n_c, 3)
        self.phi_cp, self.gamma_cp = prediction_matrices(self.model.ad, self.model.bd, self.n_p, self.n_c, 0)
        self.delta = np.eye(self.n_c)
        self.delta[1:, :-1] -= np.eye(self.n_c - 1)
        self.u_prev = 0.0
        self.bis_filtered = 100.0
        self.integrator = 0.0
        self.ce_ref = ce_from_bis(50.0, self.pd)
        self.last_saturated = False
        self.hill_slope = max(-pd_gain(self.pd, ce_from_bis(50.0, self.pd)), 5.0)

    def reset_feedback(self, bis_setpoint: float) -> None:
        """Drop the integrator when the anesthetist changes phase, so it does not fight the new target."""
        self.integrator = 0.0
        self.ce_ref = ce_from_bis(bis_setpoint, self.pd)

    def _bis_to_ce_reference(self, bis_measured: float, bis_setpoint: float) -> float:
        cfg = self.config
        tau = cfg.bis_filter_tau_s
        alpha = 1.0 - np.exp(-(cfg.dt_s / tau))
        self.bis_filtered += alpha * (bis_measured - self.bis_filtered)
        too_light = self.bis_filtered - bis_setpoint
        dt_min = cfg.dt_s / 60.0
        pushing_harder = too_light > 0.0 and self.u_prev >= cfg.u_max_mg_per_min - 1e-3
        holding_zero = too_light < 0.0 and self.u_prev <= 1e-3
        # Integrate only near the setpoint. The big awake-to-asleep error is
        # handled by the proportional term; integrating it would wind up.
        if abs(too_light) < cfg.integrate_when_abs_error_below and not pushing_harder and not holding_zero:
            self.integrator += too_light * dt_min
            self.integrator = float(np.clip(self.integrator, -cfg.integrator_limit, cfg.integrator_limit))
        ce_sp = ce_from_bis(bis_setpoint, self.pd)
        p_term = float(np.clip(cfg.beta * too_light / self.hill_slope, -cfg.p_term_limit, cfg.p_term_limit))
        i_term = float(np.clip(cfg.ki_per_min * self.integrator / self.hill_slope, -cfg.i_term_limit, cfg.i_term_limit))
        self.ce_ref = float(np.clip(ce_sp + p_term + i_term, 0.2, cfg.ce_ref_max))
        return self.ce_ref

    def infusion(self, bis_measured: float, bis_setpoint: float) -> float:
        """One control step. Returns the propofol infusion to hold for dt_s seconds."""
        cfg = self.config
        if bis_measured < cfg.bis_floor:
            self.u_prev = 0.0
            self.model.step(0.0)
            self.last_saturated = True
            self._bis_to_ce_reference(bis_measured, bis_setpoint)
            return 0.0

        ce_ref = self._bis_to_ce_reference(bis_measured, bis_setpoint)
        x = self.model.x
        free_response = self.phi @ x - ce_ref
        h = 2.0 * cfg.q_ce * (self.gamma.T @ self.gamma) + 2.0 * cfg.r_delta_u * (self.delta.T @ self.delta)
        h = h + 1e-6 * np.eye(self.n_c)
        move_origin = np.zeros(self.n_c)
        move_origin[0] = self.u_prev
        f = 2.0 * cfg.q_ce * (self.gamma.T @ free_response) - 2.0 * cfg.r_delta_u * (self.delta.T @ move_origin)

        # Pump bounds, effect-site cap, and a plasma cap. The plasma cap is what
        # stops induction from stacking a high central concentration that the
        # effect site only shows a minute later. Rows that are already violated
        # with the pump off are dropped so the QP stays feasible.
        box = np.vstack([np.eye(self.n_c), -np.eye(self.n_c)])
        box_limit = np.concatenate(
            [
                np.full(self.n_c, cfg.u_max_mg_per_min),
                np.zeros(self.n_c),
            ]
        )
        ce_free = self.phi @ x
        ce_rows = ce_free <= cfg.ce_max + 1e-6
        cp_free = self.phi_cp @ x
        cp_rows = cp_free <= cfg.cp_max + 1e-6
        blocks = [box]
        limits = [box_limit]
        if np.any(ce_rows):
            blocks.append(self.gamma[ce_rows])
            limits.append(cfg.ce_max - ce_free[ce_rows])
        if np.any(cp_rows):
            blocks.append(self.gamma_cp[cp_rows])
            limits.append(cfg.cp_max - cp_free[cp_rows])
        ineq_a = np.vstack(blocks)
        ineq_b = np.concatenate(limits)
        decision = hildreth(h, f, ineq_a, ineq_b)
        if not np.all(np.isfinite(decision)):
            decision = np.full(self.n_c, np.clip(self.model.pk["cl1"] * ce_ref, 0.0, cfg.u_max_mg_per_min))
        u = float(np.clip(decision[0], 0.0, cfg.u_max_mg_per_min))
        self.u_prev = u
        self.last_saturated = u <= 1e-3 or u >= cfg.u_max_mg_per_min - 1e-3
        self.model.step(u)
        return u
