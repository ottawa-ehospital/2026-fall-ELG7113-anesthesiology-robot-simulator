"""Run the synthetic elective case and render its replay and traces."""

from collections import deque
from dataclasses import replace
from math import exp

import numpy as np

from anesthesia_mpc.controller import MPCConfig, PropofolMPC
from anesthesia_mpc.pkpd import PDParams, SchniderPatient
from decisions import CORE, RULES, RULE_BY_ID
from scenario import (
    AIRWAY, AIRWAY_REVIEW, CLOSURE, DISSECTION, DT, EMERGENCE,
    INCISION, INDUCTION, INSUFFLATE, RECOVERY, RELEASE, RANGES, Profile,
)
FIELD = {
    "BIS measured": ("bis", "", 1),
    "BIS target": ("bis_target", "", 0),
    "EtCO₂": ("etco2", "mmHg", 1),
    "Peak pressure": ("peak", "cmH₂O", 1),
    "IAP": ("iap", "mmHg", 1),
    "Ventilator rate": ("rr_before", "breaths/min", 0),
    "Cuff MAP": ("map_cuff", "mmHg", 1),
    "HR": ("hr", "bpm", 1),
    "SpO₂": ("spo2", "%", 1),
    "FiO₂": ("fio2_before", "", 2),
    "Temperature": ("temp", "°C", 3),
    "TOF count": ("tof_count", "twitches", 0),
    "TOF ratio": ("tof_ratio", "", 3),
    "Pain": ("pain", "/10", 0),
    "Nausea": ("nausea", "/10", 0),
}


def approach(value, target, tau_s):
    return target + (value - target) * exp(-DT / tau_s)


class Case:
    def __init__(self, core_only=False, suppressed=(), profile=None):
        self.profile = profile or Profile()
        self.end = AIRWAY_REVIEW + RECOVERY
        self.core_only = core_only
        self.suppressed = set(suppressed)
        self.control = {
            "rr": 12, "fio2": 0.50, "iap_limit": 14, "repeat_at": None,
            "airway_placed": False, "airway_checked": False, "gas_hold": False, "gas_paused_once": False,
            "slow_inflow": False, "warming": 0, "rocuronium_at": None, "reversed": False,
            "extubated_at": None, "multimodal": False, "port_local": False,
            "ondansetron": False, "analgesia_rescue": False, "antiemetic_rescue": False,
        }
        self.t = 0
        self.bis_delay = deque([100.0, 100.0])
        self.rng = np.random.default_rng(7)
        cov = self.profile.covariates
        self.mpc = PropofolMPC(covariates=cov, config=MPCConfig(dt_s=DT))
        self.pk = SchniderPatient(covariates=cov, pd=PDParams(ce50=4.0, gamma=2.6), dt_s=DT)
        self.rate = self.total_propofol = self.iap = self.block = 0.0
        self.map_actual, self.hr, self.spo2, self.temp = self.profile.baseline_map, self.profile.baseline_hr, 99.0, 36.49
        self.co2, self.peak_actual, self.co2_load = 38.0, 17.0, 0.0
        self.pain_state, self.nausea_state = 0.0, 0.0
        self.cuff = self.cuff_at = self.pain_report = self.nausea_report = None
        self.co2_high = self.o2_stable = self.hr_stable = 0
        self.hr_preinflation = self.hr
        self.events = []
        self.frames = []

    @property
    def intubated(self):
        return self.control["airway_placed"] and self.control["extubated_at"] is None

    @property
    def inflating(self):
        return INSUFFLATE <= self.t < RELEASE

    @property
    def peak(self):
        return self.peak_actual if self.intubated else None

    @property
    def repeat_now(self):
        return self.control["repeat_at"] == self.t

    @property
    def stage(self):
        if self.control["extubated_at"] is not None:
            return "Early recovery"
        for start, name in (
            (EMERGENCE, "Emergence"), (CLOSURE, "Closure"), (RELEASE, "Gas release"),
            (DISSECTION, "Dissection"), (INSUFFLATE, "Insufflation"),
            (INCISION, "Incision"),
            (AIRWAY, "Early maintenance"), (INDUCTION, "Induction"),
        ):
            if self.t >= start:
                return name
        return "Pre-op"

    def sense(self):
        self.cuff_now = self.t % 60 == 0 or self.repeat_now
        if self.cuff_now:
            self.cuff = round(self.map_actual, 1)
            self.cuff_at = self.t
        self.co2_high = self.co2_high + 1 if self.intubated and self.co2 > 45 else 0
        self.o2_stable = self.o2_stable + 1 if self.spo2 >= 97 else 0
        if self.t == INSUFFLATE:
            self.hr_preinflation = self.hr
        restart_hr = min(65, self.hr_preinflation - 4)
        self.hr_stable = self.hr_stable + 1 if self.hr >= restart_hr else 0
        self.tof_count = sum(self.block < threshold for threshold in (0.50, 0.70, 0.84, 0.94))
        self.tof_ratio = max(0.0, 1 - 1.8 * self.block) if self.tof_count == 4 else None
        extubated_at = self.control["extubated_at"]
        if extubated_at is not None and self.t >= extubated_at + 30:
            self.pain_report = round(self.pain_state)
            self.nausea_report = round(self.nausea_state)
        # Short stimulus windows keep individual disturbances on their original time scale.
        stimulus = sum(
            amplitude * max(0.0, min(1.0, (self.t - start) / 40, (stop - self.t) / 40))
            for start, stop, amplitude in (
                (INCISION, INSUFFLATE, 8), (INSUFFLATE, DISSECTION + 180, 14),
                (RELEASE - 180, RELEASE, 8),
            )
        )
        true_bis = self.pk.bis(stimulus)
        self.bis_delay.append(float(np.clip(true_bis + self.rng.normal(0, 1.2), 0, 100)))
        bis = self.bis_delay.popleft()
        return {
            "t": self.t, "stage": self.stage, "bis": bis, "bis_true": true_bis,
            "bis_target": 50 if INDUCTION <= self.t < EMERGENCE else None,
            "ce": self.pk.effect_site, "plasma": self.pk.plasma, "propofol_total": self.total_propofol,
            "etco2": self.co2 if self.intubated else None, "peak": self.peak,
            "rr_before": self.control["rr"] if self.intubated else None,
            "map_cuff": self.cuff, "cuff_at": self.cuff_at, "map_actual": self.map_actual,
            "iap": self.iap, "hr": self.hr, "spo2": self.spo2,
            "fio2_before": self.control["fio2"], "temp": self.temp,
            "tof_count": self.tof_count, "tof_ratio": self.tof_ratio,
            "pain": self.pain_report, "nausea": self.nausea_report,
            "head_up": DISSECTION <= self.t < RELEASE,
        }

    def record(self, rule, sample, *, action=None, rate=None, before=None, after=None):
        observed = []
        for label in rule.fields:
            field, unit, precision = FIELD[label]
            value = sample[field]
            gap = "" if not unit or unit == "%" or unit.startswith("/") else " "
            rendered = "unavailable" if value is None else f"{value:.{precision}f}{gap}{unit}"
            observed.append(f"{label} {rendered}")
        self.events.append({
            "t": self.t, "stage": sample["stage"], "loop": rule.loop, "rule": rule.id,
            "observed": " · ".join(self.profile.aspiration_flags if rule.id == "ASP-URGENT" else observed)
            or "Scheduled case event",
            "action": action or rule.action, "reassess": rule.reassess, "sources": rule.sources,
            "rate": rate, "before": before, "after": after,
            "amount": None if rate is None else rate * DT / 60,
        })

    def hypnosis(self, sample):
        if not INDUCTION <= self.t <= EMERGENCE:
            return
        previous = self.rate
        if self.t == EMERGENCE:
            self.rate = 0.0
            rule_id, verb = "BIS-STOP", "Stop"
        else:
            self.rate = self.mpc.infusion(sample["bis"], 50)
            if self.t == INDUCTION:
                rule_id, verb = "BIS-START", "Start"
            elif sample["bis"] < self.mpc.config.bis_floor:
                rule_id, verb = "BIS-FLOOR", "Pause"
            else:
                rule_id, verb = "BIS-MPC", "Set"
        action = (
            f"{verb} modeled propofol infusion. "
            f"{previous:.2f} → {self.rate:.2f} mg/min. "
            f"Deliver {self.rate * DT / 60:.2f} mg over the next {DT} s."
        )
        self.record(RULE_BY_ID[rule_id], sample, action=action, rate=self.rate,
                    before={"propofol_rate": previous}, after={"propofol_rate": self.rate})

    def decide(self, sample):
        self.hypnosis(sample)
        # Evaluate each rule once against the recorded readings and current settings.
        for rule in RULES:
            if rule.when is None or rule.id in self.suppressed:
                continue
            if self.core_only and rule.loop not in CORE:
                continue
            if rule.when(self):
                updates = {key: value(self) if callable(value) else value
                           for key, value in (rule.updates or {}).items()}
                before = {key: self.control[key] for key in updates}
                self.control.update(updates)
                self.record(rule, sample, before=before, after=updates)

    def integrate(self):
        c = self.control
        # Gas pressure and its rate of change feed circulation and respiration.
        requested_iap = c["iap_limit"] if self.inflating and not c["gas_hold"] else 0.0
        old_iap = self.iap
        delta = max(-6.0, min(requested_iap - old_iap, 1.5 if c["slow_inflow"] else 4.7))
        self.iap = old_iap + delta
        head_up = DISSECTION <= self.t < RELEASE
        effort = 14 if not self.intubated else c["rr"]
        self.co2_load = approach(self.co2_load, self.iap / 14, 45)
        self.co2 = approach(self.co2, (38 + 13.5 * self.co2_load) * (12 / effort) ** 0.76, 45)
        self.peak_actual = approach(self.peak_actual, 17 + 0.83 * self.iap, 14)
        vagal = self.inflating and delta > 4 and not self.core_only
        incision = DISSECTION <= self.t < RELEASE
        hr_target = 40 if vagal else self.profile.baseline_hr - 1.2 * self.pk.effect_site + 3.5 * incision
        self.hr = approach(self.hr, hr_target, 6 if vagal else 20)
        map_target = (self.profile.baseline_map - 2.2 * self.pk.effect_site - 8 * head_up - 2.5 * self.iap / 14
                      - 4.0 * max(self.iap - 10, 0) - 0.32 * max(65 - self.hr, 0))
        self.map_actual = approach(self.map_actual, map_target, 24)
        reduced_reserve = 6.5 if DISSECTION + 180 <= self.t < DISSECTION + 340 and not self.core_only else 0.0
        oxygen_target = 99.1 - 0.095 * self.iap - reduced_reserve + 9 * (c["fio2"] - 0.5)
        self.spo2 = approach(self.spo2, min(100.0, oxygen_target), 26)
        thermal_load = 35.05 if INDUCTION <= self.t < EMERGENCE else 36.05
        if INCISION <= self.t < DISSECTION + 120:
            thermal_load -= 0.4   # case redistribution and exposure load
        warming = (0.0, 1.49, 2.15)[c["warming"]]
        self.temp = approach(self.temp, min(37.0, thermal_load + warming), 640)

        if c["rocuronium_at"] is not None and self.t < c["rocuronium_at"] + 90:
            self.block = approach(self.block, 1.0, 20)
        else:
            self.block = approach(self.block, 0.0, 51 if c["reversed"] else 3300)
        elapsed = self.t - c["extubated_at"] if c["extubated_at"] is not None else -1
        wound_drive = 7.7 if self.t >= RELEASE else 0.0
        analgesia = 1.3 * c["multimodal"] + 1.0 * c["port_local"] + 3.4 * c["analgesia_rescue"]
        self.pain_state = approach(self.pain_state, max(0.0, wound_drive - analgesia), 48)
        nausea_drive = 7.4 if elapsed >= 45 else 0.0
        protection = 1.1 * c["multimodal"] + 1.3 * c["ondansetron"] + 3.7 * c["antiemetic_rescue"]
        self.nausea_state = approach(self.nausea_state, max(0.0, nausea_drive - protection), 40)

        self.pk.step(self.rate)
        self.total_propofol += self.rate * DT / 60

    def run(self):
        if self.profile.postponed:
            return [], []
        c = self.control
        self.t = 0
        while self.t <= self.end:
            sample = self.sense()
            if self.t < self.end:
                self.decide(sample)
            extubated = c["extubated_at"] is not None
            if c["extubated_at"] == self.t:
                self.end = self.t + RECOVERY
            spont_rr = 11 + 3 * (1 - exp(-(self.t - c["extubated_at"]) / 85)) if extubated else None
            sample.update({
                "rr": c["rr"] if self.intubated else None, "spont_rr": spont_rr,
                "minute_vent": c["rr"] * 0.43 if self.intubated else None,
                "fio2": c["fio2"], "warming": c["warming"],
                "iap_setting": (0 if c["gas_hold"] else c["iap_limit"]) if self.inflating else 0,
                "propofol_rate": self.rate if self.t < self.end else None,
                "propofol_interval": self.rate * DT / 60 if self.t < self.end else None,
                "bis_filtered": self.mpc.bis_filtered if INDUCTION <= self.t < EMERGENCE else None,
                "ce_target": self.mpc.ce_ref if INDUCTION <= self.t < EMERGENCE else None,
                "reversed": c["reversed"], "extubated": extubated,
            })
            self.frames.append(sample)
            if self.t < self.end:
                self.integrate()
            self.t += DT
        return self.frames, self.events


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", action="store_true", help="Replay the initial three-loop checkpoint.")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "results")
    for key, (label, unit, _, _) in RANGES.items():
        parser.add_argument("--" + key.replace("_", "-"), dest=key, type=float,
                            help=f"{label} ({unit})")
    parser.add_argument("--sex", choices=("female", "male"))
    parser.add_argument("--family-hf", action="store_true", help="Record reported family history of heart failure.")
    parser.add_argument("--urgency", choices=("elective", "urgent"))
    parser.add_argument("--reflux", action="store_true")
    parser.add_argument("--aspiration-risk", action="store_true")
    args = parser.parse_args()
    overrides = {key: getattr(args, key) for key in (*RANGES, "sex", "family_hf", "urgency", "reflux", "aspiration_risk")
                 if getattr(args, key) is not None}
    try:
        profile = replace(Profile(), **overrides)
    except ValueError as error:
        parser.error(str(error))
    from export import write_outputs

    write_outputs(args.out, args.core, Case, profile)
