# Project log

## November 30, 2026 — Review and scope

- Read the existing Word work plan, README, Python controller, PK/PD model, decision layer and outputs. The work plan identifies eight goals and one example adult. Reused the numerical hypnosis core. The original decision layer computed most vitals from the clock and narrated hypothetical responses. Replaced that layer with rules that update the simulated state and record the resulting interventions.
- Kept the 55-year-old, 70 kg, 170 cm elective case with an endotracheal tube and the original 8, 18 and 25 minute landmarks for insufflation, gas release and emergence. Added early recovery so the patient can report pain and nausea. Used a 10-second integration grid to match the existing MPC. The case includes scripted teaching stressors and a synthetic patient response.
- Built and checked hypnosis, ventilation and arterial pressure first. Extended the same event and state format to oxygenation, heart rate, temperature, neuromuscular block and comfort after the first three loops worked.

## November 30, 2026 — Research approach

- Searched for a BIS feedback trial and the underlying PK/PD work, procedure-specific ventilation and haemodynamic studies, and official practice guidance for monitoring and management. Used the clinical sources to choose actions and qualify their applicability. Logged exact numerical simulator choices separately in each row of the decision table.

- For hypnosis, Liu et al. supports BIS-guided titration. The original controller differs from the trial algorithm, so rates, numerical guards, and the stage stop are reported as simulated commands. The BIS trace now records the delayed noisy observation the controller receives alongside the latent value.
- Wahba and Mamazza measured increased ventilatory requirements during this operation and variable arterial-to-end-tidal CO₂ differences. Kept EtCO₂ as the observed variable and used a respiratory-rate change with fixed tidal volume. A CO₂ load compartment and a delayed clearance response give the loop memory.
- POQI supports cause-directed treatment of hypotension. The lap-chole haemodynamic literature includes increased MAP during insufflation, so the case explicitly assumes an individual response with lower MAP when high pressure and head-up positioning coincide. The rule checks a new cuff reading and repeats it before modelling an agreed surgical reduction in insufflation pressure. Changes in IAP feed ventilation, oxygenation and circulation. [POQI](https://pmc.ncbi.nlm.nih.gov/articles/PMC11282474/) · [Echocardiographic study](https://pmc.ncbi.nlm.nih.gov/articles/PMC8562441/) · [Ventilation study](https://link.springer.com/content/pdf/10.1007/BF03037031.pdf)

## November 30, 2026 — Three-loop checkpoint

- Executed the initial hypnosis, ventilation and pressure case with the other five rule sets disabled. The model applied the rate increase at 09:40, repeated the low cuff reading at 11:20 and reduced insufflation at that time. The repeated MAP was 58.6 mmHg and the next scheduled reading was 68.9 mmHg. In the same teaching scenario with both adaptive actions suppressed, that next reading was 55.3 mmHg.
- Tested a fixed-actuator comparison so the effect is visible even while the underlying surgical phase is changing. The final replay uses separate comparison runs for the two interventions so each comparison suppresses one rule.

## November 30, 2026 — Expansion and modeling choices

- Added oxygenation with a scripted desaturation challenge and an inspired-oxygen response. Used the Association of Anaesthetists checklist for the direction of the intervention and the checks recorded alongside it. The oxygenation target is a simplified saturation response, with no arterial blood gas prediction. [Quick Reference Handbook](https://anaesthetists.org/Guidelines-and-publications/Quick-reference-handbook/PDF-version)
- Added a transient, perfusing sinus bradycardia branch during initial insufflation. The patient’s modeled heart rate responds to a pressure-rate trigger and recovers after gas release. The case report provides support for the mechanism and surgeon communication. The branch requires a present pulse by construction. [Heyba et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC7294365/)
- Added a core-temperature state and forced-air warming adjustment. Chose 36.5°C as the case target from NICE and used 36.4°C as the model’s return-to-high threshold. Heater settings are qualitative. [NICE CG65](https://www.nice.org.uk/guidance/cg65/chapter/Recommendations)
- Replaced twitch-count-only emergence with a count and a quantitative TOF ratio. The ratio is reported only after four responses in this model. Added a separate scripted readiness check for extubation. The induction and reversal effects are synthetic standardized inputs. [ASA guideline](https://pubmed.ncbi.nlm.nih.gov/36520073/)
- Kept the work plan’s comfort loop as one panel with patient-reported pain and nausea. Used procedure-specific multimodal analgesia and risk-based antiemetic prophylaxis, followed by separate triggered rescue interventions. Scores appear only after the awake patient can report them. Drug effects outside the propofol model are simplified. [PROSPECT](https://pubmed.ncbi.nlm.nih.gov/39129451/) · [Fifth PONV consensus](https://cdn-links.lww.com/permalink/aa/f/aa_1_1_2025_09_14_gan_aa-d-25-00465_sdc1.pdf)

## November 30, 2026 — Playback and verification

- Published the case as a self-contained HTML replay, static plots, a decision table and source register, a readable transcript, and two CSV files. Reporting and plots draw from the same timestamped data. The replay exposes the elapsed time, active phase, observed values and the latest applied rule under each plot.
- Reran the full case twice with a single intervention suppressed in each comparison. At 12:20 the modeled EtCO₂ is 45.2 mmHg with the prior rate increase and 49.3 mmHg with the rate held. At 13:00 cuff MAP is 68.1 mmHg with the pressure reduction and 54.6 mmHg without it. These are results of the synthetic case.
- Checked all eight loops for an applied event and a consistent later response. Verified the 10-second grid, the propofol rate-to-amount conversion and total, source IDs, cuff sampling, unavailable signal intervals, TOF gating, timestamps, and that each comparison agrees with the main trace up to its intervention. Exercised the inherited BIS floor with a low input in a separate check. Regenerated the three-loop checkpoint using the documented command.
- Opened the browser replay in Chrome. Tested playback and pause, the scrubber, phase jumps, intervention stepping, comparison traces, loop filtering, supporting plots, and evidence links. Checked the desktop and mobile layouts. The numerical and interface checks establish internal consistency. Clinician review and comparison with patient traces are outside this project.

## November 30, 2026 — Operating time and pre-op profiles

- Used the CholeS cohort’s 60-minute incision-to-closure median for the surgical window. Moved incision to 05:00, initial insufflation to 06:00, dissection to 09:00, gas release to 58:00, and completed skin closure to 65:00. Induction runs 00:30–03:00. The default emergence ends with extubation at 70:00, which starts a separate 10-minute early-recovery window. Stage landmarks outside the 60-minute surgical duration are scenario assumptions. [CholeS operative-duration study](https://pmc.ncbi.nlm.nih.gov/articles/PMC5988776/)
- Kept the integration and monitor sample times. Used short periods of surgical stimulation at incision, insufflation and extraction. Added case-specific rocuronium top-ups during dissection to represent residual block and reassessment during the longer operation. The default case records top-ups at 22:00 and 43:00, reversal at 65:00, and a quantitative TOF check at extubation. [ASA neuromuscular blockade guideline](https://pubmed.ncbi.nlm.nih.gov/36520073/)
- Added age, height, weight and sex to both PK models. Added resting MAP and heart rate to the circulation model and used the observed pre-insufflation HR for the bradycardia recovery rule so lower resting HR profiles can recover relative to their own measured baseline. The profile editor starts a new run from time zero and generates its associated replay and outputs from the same Python model.
- Added reported family history of heart failure as pre-op context. It has no effect on numerical traces or intraoperative actions. A future cardiac profile would use evidence about the patient’s own phenotype and functional status. Familial cardiomyopathy or unexplained early heart failure can prompt clinical assessment. [ESC cardiomyopathy guideline](https://academic.oup.com/eurheartj/article/44/37/3503/7246608) · [AHA/ACC perioperative guideline](https://doi.org/10.1161/cir.0000000000001285)
- Regenerated the offline HTML, static plots, data and decision table. Checked the separate clocks, eight default control loops, dose integration, supported profile ranges, and that each PK input changes the modeled infusion. Verified numerically that toggling family history leaves observations and actions identical. Exercised offline playback, browser profile submission, invalid-input handling, and profile-specific exports in Chrome.

## November 30, 2026 — Decision table wording

- Ordered the exported and browser tables as Rule, Action, Reassess, When, and Evidence and model choices. Rephrased all 26 When entries as conditions followed by actions. Moved the source references into the evidence column and added a shared list of acronyms and abbreviations above the sources.
- Used readable labels in the decision table, replay captions, and transcript. The heart-rate rule specifies that the surgeon pauses carbon dioxide inflow and releases gas from the abdomen. The warming rule specifies the switch from high forced-air warming to maintenance.
- Compared the regenerated case with the previous outputs. The traces, plots, event times, and measured values match.

## November 30, 2026 — Decision rule groups

- Grouped the rules by the output panels in the Markdown export and browser replay. Each header names the readings or settings to look for. The browser uses the matching plot color on each group and its rules.

## Pre-op screening and units

- Aligned the profile with the Word plan by adding fasting hours, surgical urgency, and two yes/no flags for reflux and reported aspiration risk. Kept resting MAP, heart rate, and family history as optional context.
- Applied the course rule before running any control loops. Any flag postpones an elective case. The Markdown transcript records the reason and the CSV exports contain headers only. The default case uses 8 h and neither flag.
- Urgent profiles still run the supported case. With flagged risk the simulator adds a time-zero review of airway strategy, suction, and planning for regurgitation. The ventilation table also describes the response to witnessed aspiration as a reference rule. An aspiration event and the effects of a rapid-sequence induction are outside the patient model. [CAS guidelines](https://www.cas.ca/CASAssets/Documents/Practice-Resources/Guidelines/CAS_Guidelines_Anesthesia_2026.pdf) · [Aspiration consensus](https://link.springer.com/article/10.1186/s12871-026-03835-7)
- Added a variables-and-units export covering every pre-op field and every column in the trace and action CSVs. Added the units to replay legends.
