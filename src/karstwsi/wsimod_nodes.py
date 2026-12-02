"""KARST-WSI nodes for WSIMOD (Dobson et al., 2024, GMD 17, 4495).

``ConceptualSoil``   - soil-moisture accounting node (HBV-type) that splits
                       effective rainfall into quickflow and groundwater recharge.
``KarstGroundwater`` - the new karst module: epikarst, conduit and matrix stores,
                       conduit-matrix exchange, a turlough overflow store and an
                       inter-catchment groundwater exchange term.

Quickflow and the *baseline* groundwater both use WSIMOD's own ``Groundwater``
node (a residence-time tank), so the baseline model is standard WSIMOD.
Volumes inside WSIMOD are m3; parameters are given in mm and days and converted
with the catchment area.
"""
from wsimod.core import constants
from wsimod.nodes.nodes import Node


def _vqip(volume):
    v = {p: 0.0 for p in constants.ADDITIVE_POLLUTANTS}
    v.update({p: 10.0 for p in constants.NON_ADDITIVE_POLLUTANTS})
    v["volume"] = volume
    return v


class ConceptualSoil(Node):
    """Soil bucket. Reads P and PET (mm/day) from ``data_input_dict``.

    Each timestep: R = P*(S/Smax)^beta; ET = PET*min(1, S/(0.7*Smax)); overflow
    above Smax joins R. A fraction ``phi`` of R is pushed along the arc named
    ``<name>-to-quick`` and the rest along ``<name>-to-gw``.
    """

    def __init__(self, name, area_m2, Smax, beta, phi, data_input_dict=None, S0=None):
        super().__init__(name, data_input_dict=data_input_dict)
        self.area, self.Smax, self.beta, self.phi = area_m2, Smax, beta, phi
        self.S = 0.5 * Smax if S0 is None else S0
        self.mass_out = 0.0

    def mm(self, x):
        return x * self.area / 1000.0

    def run(self):
        P = self.get_data_input("precipitation")
        PET = self.get_data_input("et0")
        sw = min(self.S / self.Smax, 1.0)
        R = P * sw ** self.beta
        self.S += P - R
        et = min(PET * min(1.0, self.S / (0.7 * self.Smax)), self.S)
        self.S -= et
        if self.S > self.Smax:
            R += self.S - self.Smax
            self.S = self.Smax
        self.out_arcs[f"{self.name}-to-quick"].send_push_request(_vqip(self.mm(self.phi * R)))
        self.out_arcs[f"{self.name}-to-gw"].send_push_request(_vqip(self.mm((1 - self.phi) * R)))


class KarstGroundwater(Node):
    """Dual-porosity karst groundwater node.

    Parameters (mm, days): ke epikarst residence time; fc fraction of epikarst
    drainage routed to conduits; kc conduit and km matrix residence times; alpha
    conduit-matrix exchange coefficient (1/day); Cth conduit storage above which
    water spills to the turlough store; kt turlough drainage residence time;
    gamma fraction of matrix recharge exchanged across the topographic divide
    (+ = export to neighbouring catchments, - = import).

    Receives recharge by push; ``distribute()`` sends conduit + matrix outflow
    downstream and records turlough storage and inter-catchment loss.
    """

    def __init__(self, name, area_m2, ke, fc, kc, km, alpha, Cth, kt, gamma,
                 E0=5.0, C0=5.0, M0=50.0, T0=0.0):
        super().__init__(name)
        self.area = area_m2
        self.ke, self.fc, self.kc, self.km = ke, fc, kc, km
        self.alpha, self.Cth, self.kt, self.gamma = alpha, Cth, kt, gamma
        self.E, self.C, self.M, self.T = E0, C0, M0, T0  # mm
        self.inflow_mm = 0.0
        self.igf_mm = 0.0
        self.push_set_handler["default"] = self.receive_recharge

    def receive_recharge(self, vqip):
        self.inflow_mm += vqip["volume"] * 1000.0 / self.area
        return _vqip(0.0)

    def distribute(self):
        self.E += self.inflow_mm
        self.inflow_mm = 0.0
        qe = self.E / self.ke
        self.E -= qe
        self.C += self.fc * qe
        mrech = (1 - self.fc) * qe
        igf = self.gamma * mrech
        self.M += mrech - igf
        self.igf_mm = igf
        qt = self.T / self.kt
        self.T -= qt
        self.C += qt
        x = self.alpha * (self.M - self.C)
        x = min(x, self.M) if x > 0 else max(x, -self.C)
        self.M -= x
        self.C += x
        qc = self.C / self.kc
        self.C -= qc
        if self.C > self.Cth:
            self.T += self.C - self.Cth
            self.C = self.Cth
        qm = self.M / self.km
        self.M -= qm
        out = (qc + qm) * self.area / 1000.0
        not_pushed = self.push_distributed(_vqip(out))
        if not_pushed["volume"] > constants.FLOAT_ACCURACY:
            raise RuntimeError("KarstGroundwater could not discharge")
