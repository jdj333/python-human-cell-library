# Cell System Simulator

A conceptual biological systems simulator that models a single cell as a coordinated organization of roles — similar to a software system.

Instead of modeling chemistry at the atom level, this project models **biological decision logic**:

Builder vs Tester vs Repair vs Monitor vs Decommission

The goal is to explore how aging-like behavior emerges from coordination imbalance rather than single failure.

---

## What This Is

This project is a systems-biology inspired simulator that treats a cell like an operational platform.

It includes:

* Major organelles (mitochondria, nucleus, cytoplasm)
* ATP production dynamics
* Reactive oxygen species (ROS)
* Protein damage accumulation
* DNA damage accumulation
* All 7 sirtuin pathways (SIRT1–SIRT7)
* Cellular roles (growth, validation, repair, monitoring, shutdown)
* Failure and apoptosis behavior
* Scenario testing framework

This is a **behavior simulator**, not a medical or biochemical predictor.

---

## Conceptual Model

The cell is organized into roles:

| System Role  | Biological Equivalent         |
| ------------ | ----------------------------- |
| Builder      | Growth / anabolism            |
| Modifier     | Epigenetic regulation         |
| Tester       | Protein & DNA quality control |
| Operator     | Metabolism / ATP generation   |
| Monitor      | Stress sensing                |
| Repair       | Autophagy & repair pathways   |
| Decommission | Apoptosis & senescence        |

Aging emerges when:

Builder > Tester > Repair

Instead of any single system failing.

---

## Files

cell_sim.py
Core simulation engine containing organelles, sirtuins, and cellular roles.

simulate_test.py
Scenario test runner that executes multiple environmental conditions and compares outcomes.

---

## Requirements

Python 3.9+

No external dependencies required.

---

## Running the Simulator

Basic single cell run:

```
python cell_sim.py
```

You will see a step-by-step evolution of the cell state until apoptosis occurs.

---

## Running Scenario Tests

Run multiple environmental conditions:

```
python simulate_test.py
```

The script prints a summary showing:

* Time until apoptosis
* Final system state
* Relative survival across scenarios

---

## Example Scenarios Tested

Baseline steady conditions
Feast-fast cycles
Chronic overfeeding
Low oxygen
High oxidative stress
Exercise-like pulses
Broken repair systems
Broken quality control
Disabled monitoring
Enhanced genome repair (SIRT6-like)
Enhanced mitochondrial maintenance (SIRT3-like)

---

## What You Can Learn From This

This simulator helps explore questions like:

* Why cycles outperform constant conditions
* Why repair capacity matters more than antioxidants
* Why metabolic stability affects aging
* Why multiple small failures accumulate into collapse
* Why stress signaling can improve survival
* Why monitoring accuracy matters as much as repair

---

## Important Disclaimer

This project is **not a biological predictor**.

It does NOT model:

* Real drug effects
* Supplement dosing
* Human lifespan
* Clinical outcomes

It models **system behavior patterns**, similar to how traffic simulators model cities without predicting individual drivers.

Use it for reasoning, education, and conceptual experimentation only.

---

## Extending the Project

Good next additions:

* Circadian rhythm oscillation
* Multi-cell population simulation
* Mutation accumulation
* Cancer emergence modeling
* Adaptive repair capacity
* Environmental variability

---

## Why This Exists

Biology is often taught as memorization.
But organisms behave like coordinated systems.

This project lets you run experiments on ideas:

Instead of asking
“what molecule causes aging?”

You can explore
“what system failure produces aging-like behavior?”

---

## License

Free to use, modify, and experiment.

No warranty — biological or computational.

---
