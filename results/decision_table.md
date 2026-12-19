# Executable decision table

Rules are grouped by the panel that shows the main response.

## Hypnosis

BIS and propofol infusion rate.

| Rule | Action | Reassess | When | Evidence and model choices |
|---|---|---|---|---|
| Start propofol infusion | Start the modeled propofol infusion at the MPC command. | Review measured BIS, filtered BIS, and infusion at the next 10-second sample. | If induction starts at 00:30, then start the modeled propofol infusion. | The trial supports BIS-guided titration. The MPC architecture, start time, sample time, and rate are simulator choices. [Liu et al.](#source-liu), [Schnider PK study](#source-pk), [Schnider PD study](#source-pd) |
| Adjust or hold propofol infusion | Set or hold the modeled propofol infusion at the MPC command. | Review subsequent BIS against the maintenance band of 40–60 and the simulated target of 50. | If an active 10-second interval starts and delayed BIS is ≥30, then set or hold the infusion at the MPC command. | The trial used a 40–60 range. The target, controller gains, PK/PD mismatch, delay, and constraints are project parameters. [Liu et al.](#source-liu), [Schnider PK study](#source-pk), [Schnider PD study](#source-pd) |
| Pause propofol for low BIS | Command zero modeled propofol for this interval. | Review the next measured BIS and MPC command. | If delayed BIS is <30 while the MPC is active, then pause the infusion for that interval. | This is the inherited controller guard. The threshold and zero-rate action are simulator design choices. [Liu et al.](#source-liu) |
| Stop propofol at skin closure | Stop the modeled propofol infusion. | Observe BIS during emergence and assess airway readiness separately. | If skin closure is complete at 65:00 and emergence begins, then stop the infusion. | BIS feedback supports the hypnosis loop. The stop time is a scenario landmark. [Liu et al.](#source-liu), [CAS guideline](#source-cas) |

## Ventilation

End-tidal CO₂, respiratory rate, and peak airway pressure.

| Rule | Action | Reassess | When | Evidence and model choices |
|---|---|---|---|---|
| Postpone elective case for aspiration risk | Flag for clinician review. The simulator records the postponement without running any controls. | Reassess fasting history, type of intake, and clinical risk before rescheduling. | If the case is elective and any aspiration-risk flag is present, then postpone before running the case. | The project uses an 8 h teaching threshold or a reported reflux or aspiration-risk flag. Actual elective fasting guidance varies with the type of intake and individual risk. [ASA fasting guideline](#source-asa-fast), [CAS guideline](#source-cas) |
| Review aspiration precautions before the urgent case | Review urgency and airway strategy with the team. Prepare suction and a protected airway plan. Consider rapid-sequence induction when clinically appropriate. | Confirm the team has a plan for airway protection, suction, and unexpected regurgitation. | If the case is urgent and any aspiration-risk flag is present, then record the airway precautions review and proceed with the urgent teaching case. | Urgent care balances the risks of delaying surgery and of aspiration. The project proceeds with the modeled timeline. Airway planning is a documented consideration. [CAS guideline](#source-cas), [Swiss consensus on aspiration risk](#source-ssapm) |
| Respond to witnessed aspiration during ventilation | Alert the surgeon and ask for a pause. Give 100% oxygen (FiO₂ 1.00), confirm the cuffed tracheal tube, and promptly suction visible material from the mouth and through the tube as indicated. Consider bronchoscopy for substantial or particulate material. | Reassess SpO₂, EtCO₂, airway pressures, and hemodynamics. The clinical team decides whether surgery can resume after stabilization. | If gastric material is seen in the airway or tracheal tube during ventilation, then call for help, clear and protect the airway, and support oxygenation. | Reference response for witnessed or strongly suspected aspiration. A pre-op risk flag or desaturation alone does not trigger it. Aspiration itself is outside the current dynamic model. [Aspiration crisis-management study](#source-aspiration), [Swiss consensus on aspiration risk](#source-ssapm) |
| Confirm tracheal tube and start ventilation | Confirm the modeled tracheal tube by capnography and begin mechanical ventilation at 12 breaths/min. | Observe EtCO₂ and airway pressure once circuit readings become available. | If scheduled airway placement is reached at 03:00, then confirm the tube with capnography and start mechanical ventilation. | Capnography supports tracheal tube confirmation and ventilation monitoring. Placement, rate, and tidal volume are scenario inputs. [CAS guideline](#source-cas), [Wahba and Mamazza](#source-wahba) |
| Check airway and circuit for elevated pressure | Check the tube, breathing circuit, and airway-pressure trend. The simulated checks are clear and pressure tracks insufflation. | Follow peak pressure and reassess when insufflation pressure changes. | If peak airway pressure first exceeds 25 cmH₂O during insufflation or dissection, then check the tube, circuit, and pressure trend. | CO₂ insufflation can elevate airway pressure. The threshold and findings are case assumptions. [Quick Reference Handbook](#source-qrh), [Wahba and Mamazza](#source-wahba) |
| Increase ventilator rate | Increase ventilator rate from 12 to 14 breaths/min at fixed tidal volume. | Observe EtCO₂ and peak pressure over the next 90 seconds. | If EtCO₂ exceeds 45 mmHg on two consecutive valid samples during insufflation or dissection and the rate is 12 breaths/min, then increase it to 14 breaths/min. | The procedure-specific study supports increasing minute ventilation. The case uses rate as the actuator. Trigger, sample count, increment, and response time are model choices. [Wahba and Mamazza](#source-wahba), [CAS guideline](#source-cas) |
| Return to the baseline ventilator rate | Return ventilator rate from 14 to 12 breaths/min. | Observe EtCO₂ as the excess CO₂ load falls. | If EtCO₂ is ≤40 mmHg after abdominal CO₂ release and the rate is still 14 breaths/min before emergence, then return to 12 breaths/min. | The model returns toward the preinsufflation setting as the CO₂ load resolves. The trigger and step size are model choices. [Wahba and Mamazza](#source-wahba) |

## Blood pressure

Cuff MAP and intra-abdominal pressure.

| Rule | Action | Reassess | When | Evidence and model choices |
|---|---|---|---|---|
| Repeat a low cuff reading | Repeat the cuff reading in 20 seconds. Review the pulse, bleeding assessment, position, and insufflation pressure. | Use the repeat reading and the scenario’s findings to choose a response. | If a scheduled cuff MAP is <65 mmHg during head-up dissection, measured IAP is ≥12 mmHg, HR is ≥55 bpm, and the insufflator is still set to 14 mmHg, then schedule one repeat reading. | POQI recommends cause-directed assessment and treatment. The 65 mmHg checkpoint, cuff timing, and background findings are model choices. [POQI consensus](#source-poqi), [CAS guideline](#source-cas), [Echocardiography study](#source-tte) |
| Lower insufflation pressure for persistent low MAP | Ask the surgeon to lower CO₂ insufflation pressure from 14 to 10 mmHg. The simulated surgical team accepts. | Review subsequent cuff MAP, measured IAP, and adequacy of exposure. | If repeat cuff MAP is still <65 mmHg with a perfusing rhythm, HR ≥55 bpm, and measured IAP ≥12 mmHg in this pressure-sensitive case, then request a lower insufflation setting. | POQI supports mechanism-based treatment. Laparoscopic studies support pressure-dependent haemodynamics and use of lower insufflation pressures. This patient’s direction and size of response are assumptions. [POQI consensus](#source-poqi), [Echocardiography study](#source-tte), [Insufflation pressure study](#source-iap) |

## Oxygenation

SpO₂ and inspired oxygen fraction.

| Rule | Action | Reassess | When | Evidence and model choices |
|---|---|---|---|---|
| O2-INCREASE · Increase inspired oxygen | Increase modeled FiO₂ from 0.50 to 1.00 while checking the probe, airway, and circuit. | Follow SpO₂ and reassess the clinical context before reducing FiO₂. | If SpO₂ falls below 94% on a valid signal during insufflation or dissection while mechanically ventilated at FiO₂ 0.50, then increase inspired oxygen and check the probe, airway, and circuit. | The Association of Anaesthetists checklist supports increasing oxygen and checking the measurement and breathing system. The 94% trigger and degree of response are scenario choices. [Quick Reference Handbook](#source-qrh), [CAS guideline](#source-cas) |
| O2-DECREASE · Reduce inspired oxygen | Titrate modeled FiO₂ from 1.00 to 0.50 after the simulated reassessment. | Continue pulse oximetry and check for recurrent desaturation. | If SpO₂ stays ≥97% for three samples after abdominal CO₂ release and FiO₂ is 1.00, then reduce inspired oxygen after reassessment. | Monitoring and reassessment are grounded in the standards. The cut-off, stability window, and oxygen settings define this simulation. [CAS guideline](#source-cas), [Quick Reference Handbook](#source-qrh) |

## Heart rate

ECG heart rate and intra-abdominal pressure during CO₂ inflow.

| Rule | Action | Reassess | When | Evidence and model choices |
|---|---|---|---|---|
| Pause CO₂ insufflation for low heart rate | Ask the surgeon to stop carbon dioxide (CO₂) inflow and release CO₂ from the abdomen. Recheck the pulse and rhythm. | Observe heart rate, pulse, arterial pressure, and measured IAP during recovery. | If sinus HR falls below 50 bpm and at least 5 bpm below the preinflation reading during initial CO₂ inflow, with a pulse confirmed, then ask the surgeon to stop inflow and release abdominal CO₂. | A procedure-specific case report illustrates a plausible vagal mechanism and stopping gas inflow. The cutoff, waveform interpretation, and pressure-response coefficients are model choices. [Heyba et al.](#source-brady), [CAS guideline](#source-cas) |
| Restart CO₂ insufflation after heart rate recovers | Ask the surgeon to restart CO₂ insufflation toward 14 mmHg with a slower pressure rise. | Follow heart rate and abdominal pressure during the slower ramp. | If insufflation is paused, HR meets the recovery checkpoint for three samples, IAP is <2 mmHg, and the team agrees before dissection, then restart CO₂ inflow more slowly. | A case report describes slower reinflation after recovery and team review. The HR checkpoint is 65 bpm or 4 bpm below the observed HR immediately before insufflation, whichever is lower. It and the ramp rate are model choices. [Heyba et al.](#source-brady) |

## Temperature

Core temperature and forced-air warmer setting.

| Rule | Action | Reassess | When | Evidence and model choices |
|---|---|---|---|---|
| Continue high forced-air warming | Continue forced-air warming on the modeled high setting. | Trend core temperature and step down the heater once temperature reaches the case target. | If the case starts with prewarming underway and planned anesthesia exceeds 30 minutes, then continue high forced-air warming. | NICE supports active warming before and throughout surgery and adjustment to maintain at least 36.5°C. The timeline starts during preoperative warming. [NICE CG65](#source-nice), [CAS guideline](#source-cas) |
| Switch warming to maintenance | Switch forced-air warming from high to maintenance. | Continue core temperature monitoring and restore high warming if temperature falls below the case checkpoint. | If core temperature reaches 36.5°C while forced-air warming is on high, then switch the warmer to maintenance. | NICE supports adjusting active warming to maintain at least 36.5°C. Heater levels and thermal coefficients are simulator parameters. [NICE CG65](#source-nice) |
| Return warming to high | Return forced-air warming to the modeled high setting. | Follow core temperature as warming takes effect. | If core temperature drops below 36.4°C on maintenance warming, then return the warmer to high. | NICE supports active warming. The offset from the target is a model hysteresis choice. [NICE CG65](#source-nice) |

## Neuromuscular block

Train-of-four count and ratio, and extubation readiness.

| Rule | Action | Reassess | When | Evidence and model choices |
|---|---|---|---|---|
| Give the initial rocuronium bolus | Administer one modeled rocuronium induction bolus. | Follow the quantitative monitor during onset and later recovery. | If induction reaches the scheduled 01:20 landmark, then give the modeled rocuronium bolus. | The drug class and quantitative monitoring come from guidance. Timing, drug effect, and TOF mapping are synthetic. The bolus is modeled as a standardized input. [ASA neuromuscular blockade guideline](#source-asa-nmb), [CAS guideline](#source-cas) |
| Give a rocuronium top-up | Administer one modeled rocuronium top-up and continue quantitative monitoring. | Follow the twitch count and reassess residual block at emergence. | If three TOF twitches return at least 90 seconds after prior rocuronium and dissection still requires relaxation, then give the modeled top-up. | Quantitative monitoring informs assessment of block. The scenario chooses three twitches, a surgical request, and a time cutoff for this standardized top-up. [ASA neuromuscular blockade guideline](#source-asa-nmb) |
| Reverse residual rocuronium block | Administer one modeled sugammadex reversal intervention. | Confirm quantitative adductor pollicis TOF ratio ≥0.90 before the scripted extubation checks can pass. | If the patient remains intubated at emergence and has either two or three TOF twitches or a four-twitch TOF ratio <0.90, then give the modeled reversal once. | ASA guidance supports sugammadex for moderate or shallow rocuronium block and quantitative TOF ≥0.90. The reversal input and its time course are synthetic. [ASA neuromuscular blockade guideline](#source-asa-nmb) |
| Extubate after readiness checks | Extubate after the simulated readiness checks. Switch the ventilation display to spontaneous breathing. | Observe spontaneous respiratory rate, SpO₂, and recovery reports. | If the scheduled airway review is reached, TOF ratio is ≥0.90, SpO₂ is ≥96%, and the independent wakefulness and airway checks pass, then extubate. | The TOF criterion is sourced. Other readiness checks are scripted scenario inputs and include wakefulness, ventilation, and airway assessment. [ASA neuromuscular blockade guideline](#source-asa-nmb), [CAS guideline](#source-cas) |

## Comfort

Patient-reported pain and nausea.

| Rule | Action | Reassess | When | Evidence and model choices |
|---|---|---|---|---|
| Start multimodal pain relief | Give modeled paracetamol, an NSAID, and dexamethasone. | Reassess analgesia and nausea once patient reports are available. | If the scheduled induction step at 00:50 is reached and the case has no contraindications, then give the planned multimodal medicines. | PROSPECT supports the nonopioid combination and dexamethasone. The case represents administration by a standardized input. [PROSPECT recommendations](#source-prospect), [PONV consensus](#source-ponv) |
| Coordinate local anesthetic at port sites | Coordinate modeled port-site local anesthetic infiltration with the surgeon. | Assess incisional pain in recovery. | If port-site closure begins at 60:00, then coordinate local anesthetic infiltration with the surgeon. | PROSPECT supports port-site infiltration. The case uses a fixed closure landmark and an abstract analgesic effect. [PROSPECT recommendations](#source-prospect) |
| Give the second anti-nausea medicine | Give modeled ondansetron as the second prophylactic class. | Assess nausea and prior prophylactic classes in recovery. | If closure reaches the scheduled PONV prevention step at 64:00, then give modeled ondansetron. | PONV consensus supports multimodal prevention for at-risk adults. Timing and model effect are scenario parameters. [PONV consensus](#source-ponv), [Full PONV guideline](#source-ponv-full) |
| Give rescue pain relief | Give one modeled opioid rescue intervention and continue respiratory observation. | Reassess patient-reported pain and respiratory status. | If the patient reports pain ≥4/10 during early recovery despite the multimodal plan, then give one modeled rescue analgesic intervention. | PROSPECT reserves opioids for rescue. The pain trigger and analgesic response are model parameters. The rescue input is dimensionless. [PROSPECT recommendations](#source-prospect), [CAS guideline](#source-cas) |
| Give rescue anti-nausea medicine | Give one modeled rescue antiemetic from a different class than the prophylactic agents. | Reassess patient-reported nausea. | If the patient reports nausea ≥4/10 during early recovery after prophylaxis, then give one modeled rescue antiemetic from a different class. | Consensus guidance supports switching drug class for early breakthrough PONV. The trigger and effect size are simulation parameters. [PONV consensus](#source-ponv), [Full PONV guideline](#source-ponv-full) |

## Acronyms and abbreviations

- **ACC** — American College of Cardiology
- **AHA** — American Heart Association
- **ASA** — American Society of Anesthesiologists
- **BIS** — Bispectral index, a processed EEG measure used for hypnosis monitoring
- **bpm** — Beats per minute
- **CAS** — Canadian Anesthesiologists’ Society
- **CG65** — NICE guideline identifier for perioperative hypothermia
- **cmH₂O** — Centimeters of water, a pressure unit
- **CO₂** — Carbon dioxide, the gas used to inflate the abdomen in this case
- **ECG** — Electrocardiogram
- **EEG** — Electroencephalogram
- **ESC** — European Society of Cardiology
- **EtCO₂** — End-tidal carbon dioxide, measured at the end of an exhaled breath
- **FiO₂** — Fraction of inspired oxygen
- **h** — Hours
- **HR** — Heart rate
- **IAP** — Intra-abdominal pressure
- **IV** — Intravenous
- **L/min/m²** — Liters per minute per square meter of body surface area
- **MAP** — Mean arterial pressure
- **mmHg** — Millimeters of mercury, a pressure unit
- **MPC** — Model predictive control
- **NICE** — National Institute for Health and Care Excellence
- **NSAID** — Nonsteroidal anti-inflammatory drug
- **O2 / O₂** — Oxygen
- **PaCO₂** — Arterial partial pressure of carbon dioxide
- **PD** — Pharmacodynamics, how a drug concentration relates to its effect
- **PK** — Pharmacokinetics, how drug concentrations change over time
- **PONV** — Postoperative nausea and vomiting
- **POQI** — PeriOperative Quality Initiative
- **PROSPECT** — Procedure-Specific Postoperative Pain Management
- **QRH** — Quick Reference Handbook
- **SpO₂** — Peripheral oxygen saturation measured by pulse oximetry
- **TOF** — Train-of-four, a pattern of four stimuli used to measure neuromuscular block

## Sources

<a id="source-asa-fast"></a>

### ASA 2023 · Modular update of preoperative fasting guidelines

Elective fasting recommendations depend on intake type and apply to otherwise healthy patients. The simulator’s 8 h gate is a teaching requirement. [Read source](https://doi.org/10.1097/ALN.0000000000004381)

<a id="source-ssapm"></a>

### Swiss consensus on anesthesiologic management of pulmonary aspiration risk

Addresses pre-op risk assessment, airway and suction preparation, and consideration of bronchoscopy after major aspiration. [Read source](https://link.springer.com/article/10.1186/s12871-026-03835-7)

<a id="source-aspiration"></a>

### Crisis management during anaesthesia · Regurgitation, vomiting and aspiration

Analysis of anesthesia incident reports supports prompt recognition, airway protection and suction, oxygenation support, and reassessment. [Read source](https://qualitysafety.bmj.com/content/14/3/e4)

<a id="source-choles"></a>

### CholeS cohort · Elective laparoscopic cholecystectomy operative duration

The cohort of 7,227 cases had a median of 60 minutes from skin incision to the end of skin closure. The individual stage landmarks in the simulator are teaching choices. [Read source](https://pmc.ncbi.nlm.nih.gov/articles/PMC5988776/)

<a id="source-aha-periop"></a>

### AHA/ACC 2024 · Perioperative cardiovascular management for noncardiac surgery

Personal heart failure, symptoms, functional status and objective findings inform perioperative assessment. Family history alone is recorded as context in this teaching case. [Read source](https://doi.org/10.1161/cir.0000000000001285)

<a id="source-esc-cm"></a>

### ESC 2023 · Guidelines for the management of cardiomyopathies

A history of unexplained heart failure or premature sudden death may suggest inherited cardiomyopathy. The guideline discusses screening first-degree relatives of patients with established cardiomyopathy. [Read source](https://academic.oup.com/eurheartj/article/44/37/3503/7246608)

<a id="source-liu"></a>

### Liu et al. 2006 · BIS-guided propofol, multicentre randomized study

Supports BIS as feedback for propofol titration. The study compared a proportional-differential system with manual target-controlled infusion. The project uses its own MPC. [Read source](https://pubmed.ncbi.nlm.nih.gov/16571963/)

<a id="source-pk"></a>

### Schnider et al. 1998 · Propofol pharmacokinetics in adult volunteers

Underlies the three-compartment model and covariate effects. The inherited implementation includes its own numerical bounds. [Read source](https://pubmed.ncbi.nlm.nih.gov/9605675/)

<a id="source-pd"></a>

### Schnider et al. 1999 · Age and propofol pharmacodynamics

Supports an effect-site model with concentration-dependent hypnotic effect. The BIS Hill parameters and simulated patient mismatch are project choices. [Read source](https://pubmed.ncbi.nlm.nih.gov/10360845/)

<a id="source-cas"></a>

### Canadian Anesthesiologists’ Society · Guidelines to the Practice of Anesthesia, 2026

Canadian monitoring and practice context for circulation, capnography, oxygenation, temperature, neuromuscular function, and recovery. [Read source](https://www.cas.ca/CASAssets/Documents/Practice-Resources/Guidelines/CAS_Guidelines_Anesthesia_2026.pdf)

<a id="source-wahba"></a>

### Wahba and Mamazza 1993 · Ventilatory requirements during laparoscopic cholecystectomy

In 28 healthy adults, minute ventilation rose from 3.75 to 4.19 L/min/m² to maintain near-baseline PaCO₂. The study increased breath size and found that EtCO₂ was an imperfect estimate of PaCO₂. The simulation uses a rate change with fixed breath size. [Read source](https://link.springer.com/content/pdf/10.1007/BF03037031.pdf)

<a id="source-poqi"></a>

### Saugel et al. 2024 · POQI consensus on perioperative arterial pressure

Supports treating the presumed cause of hypotension and taking elevated compartment pressures into account. Its recommendation for at-risk patients is MAP ≥60 mmHg. The project uses 65 mmHg as a case-specific check and action threshold. [Read source](https://pmc.ncbi.nlm.nih.gov/articles/PMC11282474/)

<a id="source-tte"></a>

### Banerjee et al. 2021 · Echocardiographic haemodynamics during laparoscopic cholecystectomy

Shows that position and pneumoperitoneum affect cardiac output and blood pressure differently. The study observed an increase in cohort MAP after insufflation. This simulation stipulates a pressure-sensitive individual who develops hypotension. [Read source](https://pmc.ncbi.nlm.nih.gov/articles/PMC8562441/)

<a id="source-iap"></a>

### Dexter et al. 1999 · Haemodynamic consequences of high- and low-pressure capnoperitoneum

Randomized comparison in laparoscopic cholecystectomy supports pressure as a relevant input to haemodynamics. The 14 to 10 mmHg adjustment and assumed surgical exposure are case choices. [Read source](https://pubmed.ncbi.nlm.nih.gov/10094751/)

<a id="source-qrh"></a>

### Association of Anaesthetists · Quick Reference Handbook, sections 2-2 and 2-3

Provides checklist context for desaturation and elevated airway pressure, including oxygen delivery and airway/equipment assessment. [Read source](https://anaesthetists.org/Guidelines-and-publications/Quick-reference-handbook/PDF-version)

<a id="source-brady"></a>

### Heyba et al. 2020 · Severe bradycardia after rapid peritoneal insufflation

A lap-chole case report documents a plausible vagal mechanism, interruption of gas inflow and deflation, and later lower-flow reinflation. The simulator models a perfusing episode with recovery after gas release. [Read source](https://pmc.ncbi.nlm.nih.gov/articles/PMC7294365/)

<a id="source-nice"></a>

### NICE CG65 · Perioperative hypothermia in adults

Supports active warming before and during surgery and adjustment of forced-air warming to maintain a temperature of at least 36.5°C. [Read source](https://www.nice.org.uk/guidance/cg65/chapter/Recommendations)

<a id="source-asa-nmb"></a>

### Thilen et al. 2023 · ASA guideline on monitoring and antagonism of neuromuscular block

Supports quantitative adductor pollicis monitoring and verification of TOF ratio ≥0.90 before extubation. Supports sugammadex for moderate rocuronium-induced block. [Read source](https://pubmed.ncbi.nlm.nih.gov/36520073/)

<a id="source-prospect"></a>

### Bourgeois et al. 2024 · PROSPECT recommendations for pain after laparoscopic cholecystectomy

Supports paracetamol plus an NSAID or COX-2 inhibitor when appropriate, IV dexamethasone, port-site infiltration or intraperitoneal local anaesthetic, and reserving opioids for rescue. [Read source](https://pubmed.ncbi.nlm.nih.gov/39129451/)

<a id="source-ponv"></a>

### Gan et al. · Fifth Consensus Guidelines for Postoperative Nausea and Vomiting

Supports preventing PONV with multiple classes and using a different agent or class for early rescue. The linked full guideline discusses the combination and early rescue in guideline sections 3 and 5. [Read source](https://pubmed.ncbi.nlm.nih.gov/41237407/)

<a id="source-ponv-full"></a>

### Gan et al. · Fifth Consensus Guidelines, full text supplement

See the combination therapy and adult pharmacological rescue sections for the evidence behind the prophylaxis and rescue choices. [Read source](https://cdn-links.lww.com/permalink/aa/f/aa_1_1_2025_09_14_gan_aa-d-25-00465_sdc1.pdf)
