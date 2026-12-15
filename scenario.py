"""Elective case landmarks and supported synthetic pre-op inputs."""

from dataclasses import dataclass
from math import isfinite

from anesthesia_mpc.pkpd import Covariates


DT = 10
FASTING_REVIEW_HOURS = 8
INDUCTION = 30
AIRWAY = 3 * 60
INCISION = 5 * 60
INSUFFLATE = INCISION + 60
DISSECTION = INSUFFLATE + 180
RELEASE = 58 * 60
CLOSURE = 60 * 60
EMERGENCE = INCISION + 60 * 60
AIRWAY_REVIEW = EMERGENCE + 5 * 60
RECOVERY = 10 * 60

# The bounds describe the supported teaching profiles.
RANGES = {
    "age": ("Age", "years", 18, 90),
    "height": ("Height", "cm", 140, 205),
    "weight": ("Weight", "kg", 40, 150),
    "fasting_hours": ("Hours fasted", "h", 0, 72),
    "baseline_map": ("Resting MAP", "mmHg", 65, 115),
    "baseline_hr": ("Resting heart rate", "bpm", 55, 105),
}


def clock(seconds):
    return f"{seconds // 60:02}:{seconds % 60:02}"


@dataclass(frozen=True)
class Profile:
    age: float = 55
    height: float = 170
    weight: float = 70
    sex: str = "female"
    baseline_map: float = 92
    baseline_hr: float = 74
    family_hf: bool = False
    fasting_hours: float = FASTING_REVIEW_HOURS
    reflux: bool = False
    aspiration_risk: bool = False
    urgency: str = "elective"

    def __post_init__(self):
        for key, (label, _, low, high) in RANGES.items():
            value = getattr(self, key)
            if not isfinite(value) or not low <= value <= high:
                raise ValueError(f"{label} must be between {low} and {high}.")
        if self.sex not in ("female", "male"):
            raise ValueError("Select a female or male parameter set for the inherited PK model.")
        if self.urgency not in ("elective", "urgent"):
            raise ValueError("Select elective or urgent surgery.")
        if any(type(value) is not bool for value in (self.family_hf, self.reflux, self.aspiration_risk)):
            raise ValueError("History and risk selections must be yes/no.")

    @property
    def aspiration_flags(self):
        flags = []
        if self.fasting_hours < FASTING_REVIEW_HOURS:
            flags.append(f"Fasted {self.fasting_hours:g} h (teaching threshold {FASTING_REVIEW_HOURS} h)")
        if self.reflux:
            flags.append("Reflux reported")
        if self.aspiration_risk:
            flags.append("Aspiration risk reported")
        return flags

    @property
    def postponed(self):
        return self.urgency == "elective" and bool(self.aspiration_flags)

    @property
    def covariates(self):
        return Covariates(age_years=self.age, weight_kg=self.weight, height_cm=self.height, sex=self.sex)
