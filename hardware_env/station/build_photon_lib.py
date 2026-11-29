"""Build a photon-only OpenMC HDF5 library from ENDF/B-VIII.0 photoatomic + atomic relaxation files.
Runs inside the openmc docker image. /data is the host dir C:\\pn_data (kept outside git).
Also writes minimal placeholder neutron files (never used: photon-only transport) if OpenMC insists on nuclide data.
Source: https://www.nndc.bnl.gov/endf-b8.0/zips/ENDF-B-VIII.0_photoat.zip and ..._atomic_relax.zip (fetched 2026-11-02).
"""
import glob
import os
import sys

import numpy as np
import openmc
import openmc.data

DATA = "/data"
OUT = os.path.join(DATA, "photon_lib")
ELEMS = ["H", "C", "N", "O", "Na", "Mg", "Al", "Si", "K", "Ca", "Mn", "Fe", "Ar", "Ge", "W", "Pb"]
os.makedirs(OUT, exist_ok=True)
lib = openmc.data.DataLibrary()
relax = {os.path.basename(p).split("_")[1]: p for p in glob.glob(f"{DATA}/endf/ENDF-B-VIII.0_atomic_relax/atom-*.endf")}
photo = {os.path.basename(p).split("_")[1]: p for p in glob.glob(f"{DATA}/endf/ENDF-B-VIII.0_photoat/photoat-*.endf")}
for el in ELEMS:
    ph = openmc.data.IncidentPhoton.from_endf(photo[el], relax[el])
    f = os.path.join(OUT, f"{el}.h5")
    ph.export_to_hdf5(f, "w")
    lib.register_file(f)
    print("photon", el)
# placeholder neutron data for natural isotopes (cross sections are dummy; never sampled in photon-only runs)
from openmc.data import NATURAL_ABUNDANCE, atomic_mass, ATOMIC_NUMBER
if "--neutron-dummy" in sys.argv:
    for el in ELEMS:
        for iso in [n for n in NATURAL_ABUNDANCE if n.rstrip("0123456789") == el]:
            A = int("".join(ch for ch in iso if ch.isdigit()))
            nuc = openmc.data.IncidentNeutron(iso, ATOMIC_NUMBER[el], A, 0, atomic_mass(iso) / openmc.data.NEUTRON_MASS, [294.0 * openmc.data.K_BOLTZMANN])
            E = np.array([1e-5, 2e7])
            rx = openmc.data.Reaction(2)
            rx.xs["294K"] = openmc.data.Tabulated1D(E, np.array([1.0, 1.0]))
            nuc.energy["294K"] = E
            nuc.reactions[2] = rx
            f = os.path.join(OUT, f"{iso}.h5")
            nuc.export_to_hdf5(f, "w")
            lib.register_file(f)
lib.export_to_xml(os.path.join(OUT, "cross_sections.xml"))
print("done")
