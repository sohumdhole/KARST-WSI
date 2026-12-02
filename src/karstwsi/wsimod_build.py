"""Build and run a one-catchment WSIMOD model (baseline or karst)."""
import numpy as np, pandas as pd
from wsimod.core import constants
from wsimod.arcs.arcs import Arc
from wsimod.nodes.storage import Groundwater
from wsimod.nodes.waste import Waste
from .wsimod_nodes import ConceptualSoil, KarstGroundwater


def build_and_run(P, PET, dates, params, kind="karst", area_km2=100.0):
    constants.set_simple_pollutants()
    area = area_km2 * 1e6
    dates = pd.DatetimeIndex(dates)
    data = {}
    for d, p, e in zip(dates, P, PET):
        data[("precipitation", d)] = float(p)
        data[("et0", d)] = float(e)
    big = 1e15
    soil = ConceptualSoil("soil", area, params["Smax"], params["beta"], params["phi"], data_input_dict=data)
    # quickflow tank = WSIMOD Groundwater (residence-time) node
    quick = Groundwater(name="quick", residence_time=params["kq"], capacity=big, area=area, datum=0)
    outlet = Waste(name="outlet")
    if kind == "baseline":
        gw = Groundwater(name="gw", residence_time=params["kg"], capacity=big, area=area, datum=0)
        gw.tank.storage["volume"] = 50.0 * area / 1000.0
    else:
        gw = KarstGroundwater("gw", area, *[params[k] for k in ["ke", "fc", "kc", "km", "alpha", "Cth", "kt", "gamma"]])
    arcs = [Arc(name="soil-to-quick", in_port=soil, out_port=quick),
            Arc(name="soil-to-gw", in_port=soil, out_port=gw),
            Arc(name="quick-to-outlet", in_port=quick, out_port=outlet),
            Arc(name="gw-to-outlet", in_port=gw, out_port=outlet)]
    q = np.empty(len(dates))
    for i, d in enumerate(dates):
        for node in (soil, quick, gw, outlet):
            node.t = d
        soil.run()
        quick.distribute()
        gw.distribute()
        q[i] = (arcs[2].flow_in + arcs[3].flow_in) * 1000.0 / area
        for a in arcs:
            a.end_timestep()
        for n in (quick, outlet):
            if hasattr(n, "end_timestep"):
                n.end_timestep()
    return q
