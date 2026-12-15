# 2026-fall-anesthesiology-robot-simulator

Gabriel Kronfeld - 8781794

Glaury Lumbayi - 300444765



# AnesthesiologySim

This course simulator follows a laparoscopic cholecystectomy through early recovery. Eight charts show the patient's readings and the modeled anesthesia actions on a shared clock.

## Open the pre-made replay

If you want to immediately see what the results are like without spinning up a python server, just do this:

- Open the [offline replay](results/replay.html) at results/replay.html for the default patient. 

Use **Play**, the slider, **Next milestone**, or a phase button to inspect the case. Expand **Supporting graphs** for infusion rate, respiratory rate, peak airway pressure, abdominal pressure, inspired oxygen, heater setting, or twitch count.


- To change the patient from the browser, run `python3 serve.py` from this folder with the NumPy environment active as described immediately below. Open the local URL printed in the terminal, expand **Pre-op patient profile**, and choose **Run new patient case** after editing. The new case starts at 00:00 and its plot and CSV links follow the selected patient. The service binds to this computer only, holds recent cases in memory, and stops with Ctrl-C.


## Project generation, files and regeneration


 TO BUILD THE PROJECT: Use Python 3.10 or later with NumPy. The exported HTML and SVG require only a browser.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 serve.py
```

To regenerate files instead of starting the editor, run `python3 simulate.py` for the default case. A custom case can go to a separate directory.

```sh
python3 simulate.py --age 68 --height 180 --weight 85 --sex male --baseline-map 98 --baseline-hr 68 --family-hf --out custom-results
python3 simulate.py --fasting-hours 6 --out postponed-results
python3 simulate.py --urgency urgent --fasting-hours 6 --reflux --out urgent-results
python3 simulate.py --core --out core-results
```

`scenario.py` defines the supported profiles and timing. `simulate.py` integrates the case. `decisions.py` supplies executable rules, and `evidence.py` links their clinical sources.

Results are generated as the following data:

- [Static plots](results/plots.svg)
- [Variables and units](results/variables.md)
- [Executable decision table and sources](results/decision_table.md)
- [Case transcript](results/transcript.md), [actions CSV](results/actions.csv), and [trace CSV](results/trace.csv)
- [Project log](PROJECT_LOG.md)


## Default timing

Times are elapsed from modeled case entry. A multicenter cohort measured a median of 60 minutes between skin incision and the end of skin closure. The separate stage landmarks are teaching assumptions. [CholeS operative-duration study](https://pmc.ncbi.nlm.nih.gov/articles/PMC5988776/)

| Stage | Elapsed interval |
|---|---|
| Pre-op and prewarming | 00:00–00:30 |
| Induction through modeled airway placement | 00:30–03:00 |
| Pre-incision maintenance | 03:00–05:00 |
| Surgery from first incision through skin closure | **05:00–65:00** |
| Emergence through modeled extubation | 65:00–70:00 |
| Early recovery | 70:00–80:00 |

During surgery, insufflation begins at 06:00, dissection at 09:00, gas release at 58:00, and port closure at 60:00. The model stops propofol at completed skin closure. The recovery clock starts at simulated extubation and runs for 10 minutes. This covers early observation only.

## Pre-op inputs

| Input | Role in the case |
|---|---|
| Age (years), height (cm), weight (kg), sex (female / male PK parameter set) | Configure the inherited Schnider-based propofol patient model and controller. Sex selects one of the two parameter sets in that implementation. The BIS concentration–effect assumptions are held constant across these profiles. |
| Fasting (h), reflux (yes/no), reported aspiration risk (yes/no), urgency (elective / urgent) | Determine the pre-op review and whether the teaching case starts. |
| Resting MAP (mmHg) and heart rate (beats/min) | Set the initial readings and resting levels in the circulation model. The case still applies the same pressure, position and propofol effect equations. |
| Reported family history of heart failure (yes/no) | Appears in the pre-op profile and transcript for review. It leaves ECG/heart-rate and pressure trajectories, drug sensitivity, and treatment rules unchanged. |

Family history is most informative when the affected relative, age of onset, and known cause are recorded. Unexplained early heart failure, known inherited cardiomyopathy, or premature sudden death can warrant further assessment. For a future cardiac scenario, use the patient’s own diagnosis, symptoms, functional capacity, and objective findings such as ejection fraction when available. Resting vital signs alone cannot represent reduced cardiac reserve. [ESC cardiomyopathy guideline](https://academic.oup.com/eurheartj/article/44/37/3503/7246608) · [AHA/ACC perioperative guideline](https://doi.org/10.1161/cir.0000000000001285)

Other useful extensions include baseline oxygenation plus diagnosed lung disease for the respiratory model, and current medications that could affect haemodynamic responses. The default profile is an elective adult with 8 h of fasting and without a modeled major cardiopulmonary condition. [Canadian Anesthesiologists’ Society guidelines](https://www.cas.ca/CASAssets/Documents/Practice-Resources/Guidelines/CAS_Guidelines_Anesthesia_2026.pdf)

## Aspiration screening

An elective profile is flagged and postponed if fasting is under 8 h, reflux is reported, or aspiration risk is reported. The postponed case has a status-only replay and a Markdown transcript with no simulated readings or actions. The 8 h cutoff is a course setting. Clinical fasting guidelines consider intake type and individual risk. [ASA fasting guideline](https://doi.org/10.1097/ALN.0000000000004381)

Urgent profiles proceed in the teaching model. If flagged, the decision log records a pre-op airway and suction review. The decision table also describes the emergency response to witnessed aspiration during ventilation. The urgent case uses the same case dynamics. Clinical decisions weigh urgency against individual aspiration risk. [CAS guideline](https://www.cas.ca/CASAssets/Documents/Practice-Resources/Guidelines/CAS_Guidelines_Anesthesia_2026.pdf) · [Swiss aspiration consensus](https://link.springer.com/article/10.1186/s12871-026-03835-7)


## Model scope

- Measurements precede actions. Commanded settings apply during the next 10-second interval. Cuff readings update each minute, with one conditional repeat. BIS is delayed by 20 seconds and includes seeded noise. Infusion amounts equal rate multiplied by the command interval in minutes.
- The ventilation and blood pressure comparison traces each suppress one intervention and rerun the selected patient with other rules enabled. Differences later in the case can include effects mediated by those rules.
- The inherited propofol model and the simplified physiological models are for teaching. Non-propofol drug inputs remain standardized. Measured blood pressure and heart rate inputs do not estimate the effects of cardiovascular disease or medication. The neuromuscular model uses a teaching top-up rule during dissection and gates extubation on quantitative TOF plus stipulated awake and airway checks.
- Clinician review and calibration against patient traces remain outstanding.
