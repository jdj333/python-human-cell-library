"""
simulate_test.py
----------------
A scenario test runner for cell_sim.py.

Goals:
- Provide regression-style "use case" tests that exercise the library
- Make it easy to compare how long the cell survives (time-to-APOPTOSIS)
- Validate that outputs are in expected shapes and values stay in sane ranges

Run:
    python simulate_test.py
"""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from typing import Callable, Dict, Any, Optional, List, Tuple

# Import your library
from cell_sim import Cell


# ============================================================
# Utilities
# ============================================================

@dataclass
class ScenarioResult:
    name: str
    steps_run: int
    final_status: str
    time_to_apoptosis: Optional[int]
    last_snapshot: Optional[Dict[str, Any]]
    notes: str = ""


def is_snapshot(x: Any) -> bool:
    """Cell.step() returns either dict snapshot or string status."""
    return isinstance(x, dict)


def clamp01(v: float) -> float:
    return max(0.0, min(1.0, v))


def assert_snapshot_sanity(snapshot: Dict[str, Any], scenario_name: str) -> None:
    """
    Basic sanity checks to catch broken math.
    These are not scientific validations; they're "does the sim behave like a sim" checks.
    """
    for k in ["ATP", "ROS", "DNA_damage", "Misfolded", "Sirtuins"]:
        if k not in snapshot:
            raise AssertionError(f"[{scenario_name}] snapshot missing key: {k}")

    atp = snapshot["ATP"]
    ros = snapshot["ROS"]
    dna = snapshot["DNA_damage"]
    mis = snapshot["Misfolded"]
    s = snapshot["Sirtuins"]

    if not (0 <= ros < 1e6):
        raise AssertionError(f"[{scenario_name}] ROS out of range: {ros}")
    if not (-1e3 < atp < 1e6):
        raise AssertionError(f"[{scenario_name}] ATP out of range: {atp}")
    if not (0 <= dna < 1e6):
        raise AssertionError(f"[{scenario_name}] DNA_damage out of range: {dna}")
    if not (0 <= mis < 1e6):
        raise AssertionError(f"[{scenario_name}] Misfolded out of range: {mis}")

    # Check 7 sirtuins exist and remain bounded-ish
    for i in range(1, 8):
        key = f"SIRT{i}"
        if key not in s:
            raise AssertionError(f"[{scenario_name}] missing {key} in Sirtuins")
        if not (-1e-6 <= s[key] <= 1.000001):
            # In our library, outputs are Hill-based so should be ~0..1
            raise AssertionError(f"[{scenario_name}] {key} out of expected 0..1 range: {s[key]}")


def run_cell(
    scenario_name: str,
    step_fn: Callable[[Cell, int], Any],
    max_steps: int = 1000,
    sanity_check_every: int = 25,
) -> ScenarioResult:
    """
    Runs a cell simulation with a scenario-specific step function.

    step_fn(cell, t) should call cell.step(...) and may mutate internal state (e.g., ROS spikes).
    """
    cell = Cell()
    last_snapshot: Optional[Dict[str, Any]] = None

    for t in range(max_steps):
        out = step_fn(cell, t)

        # If scenario returns raw output from cell.step(), handle both shapes.
        if out == "APOPTOSIS":
            return ScenarioResult(
                name=scenario_name,
                steps_run=t + 1,
                final_status="APOPTOSIS",
                time_to_apoptosis=t,
                last_snapshot=last_snapshot,
                notes="Cell reached apoptosis.",
            )

        if is_snapshot(out):
            last_snapshot = out
            if sanity_check_every and (t % sanity_check_every == 0):
                assert_snapshot_sanity(out, scenario_name)

        elif isinstance(out, str):
            # "SENESCENT" or other strings
            if out != "SENESCENT":
                # still allow unknown statuses, but note them
                return ScenarioResult(
                    name=scenario_name,
                    steps_run=t + 1,
                    final_status=out,
                    time_to_apoptosis=None,
                    last_snapshot=last_snapshot,
                    notes=f"Ended with status {out}.",
                )

    # Max steps reached
    return ScenarioResult(
        name=scenario_name,
        steps_run=max_steps,
        final_status="MAX_STEPS_REACHED",
        time_to_apoptosis=None,
        last_snapshot=last_snapshot,
        notes="No apoptosis within max steps.",
    )


# ============================================================
# Scenario definitions
# ============================================================

def baseline(cell: Cell, t: int):
    """Steady nutrients and oxygen."""
    return cell.step(nutrients=10, oxygen=10)


def feast_fast_cycle(cell: Cell, t: int):
    """
    Feast/Fast cycle:
    - 25 steps feast (higher nutrients)
    - 25 steps fast  (lower nutrients)
    """
    nutrients = 14 if (t % 50) < 25 else 4
    return cell.step(nutrients=nutrients, oxygen=10)


def constant_overfeeding(cell: Cell, t: int):
    """Chronic high nutrients, representing growth pressure."""
    return cell.step(nutrients=18, oxygen=10)


def low_oxygen(cell: Cell, t: int):
    """Reduced oxygen availability; should reduce ATP and increase stress."""
    return cell.step(nutrients=10, oxygen=4)


def high_ros_environment(cell: Cell, t: int):
    """
    External oxidative environment.
    After stepping, we spike ROS to represent environmental insult.
    """
    out = cell.step(nutrients=10, oxygen=10)
    # If still alive, increase ROS post-step
    if is_snapshot(out):
        cell.mito.ros += 3.0
    return out


def exercise_pulses(cell: Cell, t: int):
    """
    Simulate exercise pulses that transiently raise ROS (stress),
    but also can improve mitochondrial efficiency in real life.

    Here, we pulse ROS then allow SIRT3 to respond naturally.
    """
    out = cell.step(nutrients=9, oxygen=10)
    if is_snapshot(out) and (t % 40) < 5:  # short burst
        cell.mito.ros += 4.0
        # also increase ADP demand to encourage ATP cycling realism
        cell.mito.adp += 3.0
    return out


def broken_repair(cell: Cell, t: int):
    """Repair system disabled: autophagy/DNA repair coordination fails."""
    if t == 0:
        cell.repair.act = lambda s: 0.0
    return cell.step(nutrients=10, oxygen=10)


def broken_tester(cell: Cell, t: int):
    """Quality control disabled: misfolded proteins should accumulate faster."""
    if t == 0:
        cell.tester.act = lambda mis: 0.0
    return cell.step(nutrients=10, oxygen=10)


def broken_monitor(cell: Cell, t: int):
    """
    Monitoring disabled: danger signal becomes muted, reducing repair response indirectly.
    Here we force detect() to under-report stress.
    """
    if t == 0:
        cell.monitor.detect = lambda atp, ros: 0.0
    return cell.step(nutrients=10, oxygen=10)


def forced_sirt6_boost(cell: Cell, t: int):
    """
    Emulate strong genome repair signaling (like upregulated SIRT6).
    We monkeypatch nucleus.step to apply extra repair.
    """
    if t == 0:
        original_step = cell.nucleus.step

        def boosted_step(sirt6, oxidants):
            # Call original behavior
            original_step(sirt6, oxidants)
            # Add extra repair (bounded)
            cell.nucleus.damage = max(0.0, cell.nucleus.damage - 0.01)

        cell.nucleus.step = boosted_step

    return cell.step(nutrients=10, oxygen=10)


def forced_sirt3_boost(cell: Cell, t: int):
    """
    Emulate improved mitochondrial maintenance (SIRT3-like) by reducing ROS generation.
    """
    out = cell.step(nutrients=10, oxygen=10)
    if is_snapshot(out):
        cell.mito.ros *= 0.92  # damp ROS accumulation
    return out


def glucose_spikes(cell: Cell, t: int):
    """
    Normal baseline, with periodic nutrient spikes to simulate glycemic volatility.
    """
    nutrients = 10
    if (t % 30) == 0:
        nutrients = 20
    return cell.step(nutrients=nutrients, oxygen=10)


SCENARIOS: List[Tuple[str, Callable[[Cell, int], Any]]] = [
    ("baseline", baseline),
    ("feast_fast_cycle", feast_fast_cycle),
    ("constant_overfeeding", constant_overfeeding),
    ("low_oxygen", low_oxygen),
    ("high_ros_environment", high_ros_environment),
    ("exercise_pulses", exercise_pulses),
    ("glucose_spikes", glucose_spikes),
    ("broken_repair", broken_repair),
    ("broken_tester", broken_tester),
    ("broken_monitor", broken_monitor),
    ("forced_sirt6_boost", forced_sirt6_boost),
    ("forced_sirt3_boost", forced_sirt3_boost),
]


# ============================================================
# Reporting
# ============================================================

def format_last_snapshot(snapshot: Optional[Dict[str, Any]]) -> str:
    if not snapshot:
        return "None"
    s = snapshot["Sirtuins"]
    return (
        f"ATP={snapshot['ATP']}, ROS={snapshot['ROS']}, DNA={snapshot['DNA_damage']}, "
        f"Misfolded={snapshot['Misfolded']}, "
        f"SIRT1={s['SIRT1']:.2f}, SIRT3={s['SIRT3']:.2f}, SIRT6={s['SIRT6']:.2f}"
    )


def main():
    results: List[ScenarioResult] = []

    print("Running cell_sim scenario suite...\n")

    for name, fn in SCENARIOS:
        try:
            r = run_cell(name, fn, max_steps=800)
            results.append(r)
        except AssertionError as e:
            results.append(
                ScenarioResult(
                    name=name,
                    steps_run=0,
                    final_status="ASSERTION_FAILED",
                    time_to_apoptosis=None,
                    last_snapshot=None,
                    notes=str(e),
                )
            )

    # Summary
    print("=== SUMMARY ===")
    for r in results:
        tta = r.time_to_apoptosis if r.time_to_apoptosis is not None else "-"
        print(
            f"{r.name:22}  status={r.final_status:16}  steps={r.steps_run:4}  "
            f"t_apoptosis={tta:>4}  last=({format_last_snapshot(r.last_snapshot)})"
        )

    # Simple ranking by time-to-apoptosis (if present)
    survivals = [(r.name, r.time_to_apoptosis) for r in results if r.time_to_apoptosis is not None]
    if survivals:
        survivals.sort(key=lambda x: x[1], reverse=True)
        print("\n=== LONGEST SURVIVAL (time-to-apoptosis) ===")
        for name, tta in survivals[:5]:
            print(f"{name:22}  {tta} steps")

        print("\n=== SHORTEST SURVIVAL (time-to-apoptosis) ===")
        for name, tta in survivals[-5:]:
            print(f"{name:22}  {tta} steps")

    # Exit hint
    print("\nDone. If you want this to behave like a proper unit test suite,")
    print("I can convert it to pytest with parameterized scenarios and thresholds.")


if __name__ == "__main__":
    main()