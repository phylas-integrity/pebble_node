"""ST.2 item 4: attempt random-ray FW-CADIS on the photon station model; records the failure/success text."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import openmc
from station_params import Params
from openmc_fom import make_model, room_mesh
P = Params()
B, geom, mats, st, tl = make_model(P, 1000, 5, 1)
os.makedirs("xml/fw_try", exist_ok=True); os.chdir("xml/fw_try")
st.run_mode = "fixed source"; st.photon_transport = False
st.source = []
st.random_ray = {"distance_inactive": 10.0, "distance_active": 100.0, "ray_source": openmc.IndependentSource(space=openmc.stats.Box((-420, -230, -140), (470, 230, 260)))}
st.energy_mode = "multi-group"
mesh = room_mesh(P, 200.0)
st.weight_window_generators = [openmc.WeightWindowGenerator(mesh, method="fw_cadis", particle_type="photon", max_realizations=5)]
try:
    geom.export_to_xml(); mats.export_to_xml(); st.export_to_xml(); tl.export_to_xml()
    openmc.run(output=True)
    print("RESULT: ran")
except Exception as e:
    print("RESULT: failed:", repr(e)[:600])
