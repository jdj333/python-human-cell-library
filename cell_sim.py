"""
CELL SYSTEM SIMULATOR
---------------------
This models a living cell as an operational system composed of roles:

Builder        -> Anabolism / growth
Modifier       -> Epigenetic regulation
Tester         -> Quality control
Operator       -> Metabolism
Monitor        -> Sensors
Repair         -> Autophagy & DNA repair
Decommission   -> Apoptosis / senescence

The purpose is NOT medical accuracy.
The purpose is to model coordination failure -> aging.

Units:
Concentrations ~ micromolar (μM)
Time step ~ arbitrary biological minutes
"""

import math
import random

# ============================================================
# BASIC CHEMISTRY
# ============================================================

AVOGADRO = 6.022e23

def hill(conc, EC50, n=1.5):
    """Ligand binding saturation"""
    return (conc**n) / (EC50**n + conc**n + 1e-9)

def michaelis_menten(substrate, vmax, km):
    """Enzyme rate law"""
    return (vmax * substrate) / (km + substrate + 1e-9)

def decay(value, half_life, dt=1.0):
    """Exponential decay"""
    k = math.log(2) / half_life
    return value * math.exp(-k * dt)

# ============================================================
# ORGANELLES
# ============================================================

class Mitochondria:
    """
    Power plant of the cell
    Performs oxidative phosphorylation

    ADP + Pi + NADH + O2 -> ATP + NAD+ + H2O
    """

    def __init__(self):
        self.nadh = 20.0
        self.adp = 50.0
        self.atp = 50.0
        self.ros = 5.0

    def step(self, oxygen, sirt3):
        # ETC efficiency improves with SIRT3
        efficiency = 0.4 + 0.5 * sirt3

        atp_produced = michaelis_menten(self.nadh, vmax=efficiency*20, km=10)
        atp_produced *= oxygen / (oxygen + 5)

        self.atp += atp_produced
        self.adp -= atp_produced
        self.nadh -= atp_produced * 0.5

        # ROS inversely proportional to efficiency
        self.ros += (1-efficiency) * 2
        self.ros = max(self.ros, 0)

        return atp_produced

class Nucleus:
    """
    Genome control center
    DNA damage accumulates over time
    SIRT6 repairs it
    """

    def __init__(self):
        self.damage = 0.1
        self.epigenetic_noise = 0.1

    def step(self, sirt6, oxidants):
        repair = michaelis_menten(sirt6, vmax=0.05, km=0.3)
        self.damage += oxidants * 0.01
        self.damage -= repair
        self.damage = max(self.damage, 0)

        # aging drift
        self.epigenetic_noise += self.damage * 0.002

class Cytoplasm:
    """Protein folding and quality control"""
    def __init__(self):
        self.misfolded_proteins = 0.2

    def step(self, stress, repair_capacity):
        self.misfolded_proteins += stress * 0.05
        self.misfolded_proteins -= repair_capacity * 0.04
        self.misfolded_proteins = max(self.misfolded_proteins, 0)

# ============================================================
# SIRTUIN NETWORK
# ============================================================

class Sirtuins:
    """
    NAD dependent regulatory enzymes
    """

    def __init__(self):
        self.levels = {f"SIRT{i}":0 for i in range(1,8)}

    def compute(self, nad, stress, nutrients, damage):

        self.levels["SIRT1"] = hill(nad, 0.5) * (1-nutrients)
        self.levels["SIRT2"] = hill(stress, 0.5)
        self.levels["SIRT3"] = hill(stress+nad, 0.6)
        self.levels["SIRT4"] = hill(nutrients, 0.5)
        self.levels["SIRT5"] = hill(stress*nutrients, 0.7)
        self.levels["SIRT6"] = hill(damage, 0.3)
        self.levels["SIRT7"] = hill(nutrients, 0.4)

        return self.levels

# ============================================================
# ROLES
# ============================================================

class Builder:
    """Growth processes (mTOR-like)"""
    def act(self, nutrients, atp):
        return michaelis_menten(nutrients*atp, vmax=5, km=20)

class Tester:
    """Quality control"""
    def act(self, misfolded):
        return michaelis_menten(misfolded, vmax=3, km=5)

class Repair:
    """Cleanup systems"""
    def act(self, sirtuins):
        return sirtuins["SIRT1"] + sirtuins["SIRT3"] + sirtuins["SIRT6"]

class Monitor:
    """Sensors"""
    def detect(self, atp, ros):
        energy_low = max(0, 1 - atp/80)
        danger = ros/20
        return energy_low + danger

class Decommission:
    """Apoptosis / senescence"""
    def check(self, damage, misfolded):
        return damage + misfolded > 5

# ============================================================
# CELL
# ============================================================

class Cell:

    def __init__(self):
        self.mito = Mitochondria()
        self.nucleus = Nucleus()
        self.cytoplasm = Cytoplasm()
        self.sirtuins = Sirtuins()

        self.builder = Builder()
        self.tester = Tester()
        self.repair = Repair()
        self.monitor = Monitor()
        self.decommission = Decommission()

        self.age = 0
        self.alive = True

    def step(self, nutrients=10, oxygen=10):

        if not self.alive:
            return "SENESCENT"

        # Compute sirtuins
        levels = self.sirtuins.compute(
            nad=self.mito.atp/100,
            stress=self.mito.ros/20,
            nutrients=nutrients/20,
            damage=self.nucleus.damage
        )

        # Metabolism
        atp = self.mito.step(oxygen, levels["SIRT3"])

        # Monitoring
        danger = self.monitor.detect(self.mito.atp, self.mito.ros)

        # Build / Test / Repair
        growth = self.builder.act(nutrients, self.mito.atp)
        qc = self.tester.act(self.cytoplasm.misfolded_proteins)
        repair_capacity = self.repair.act(levels)

        # Update structures
        self.nucleus.step(levels["SIRT6"], self.mito.ros)
        self.cytoplasm.step(danger, repair_capacity)

        # Aging accumulation
        self.age += 1

        # Death decision
        if self.decommission.check(self.nucleus.damage, self.cytoplasm.misfolded_proteins):
            self.alive = False
            return "APOPTOSIS"

        return {
            "ATP": round(self.mito.atp,2),
            "ROS": round(self.mito.ros,2),
            "DNA_damage": round(self.nucleus.damage,3),
            "Misfolded": round(self.cytoplasm.misfolded_proteins,3),
            "Sirtuins": levels
        }


# ============================================================
# DEMO
# ============================================================

if __name__ == "__main__":

    cell = Cell()

    for t in range(200):
        state = cell.step(nutrients=12 if t<80 else 6)
        print(t, state)
        if state == "APOPTOSIS":
            break