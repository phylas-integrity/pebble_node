"""parse the saved NIST X-ray mass energy-absorption tables (refs/*.html) into mu_en_rho.json"""
import re, json, html
out = {"scale": "toy", "source": "NIST PML X-Ray Mass Attenuation Coefficients, Hubbell and Seltzer; https://physics.nist.gov/PhysRefData/XrayMassCoef/ComTab/air.html and ElemTab/z14.html (saved in refs/)",
       "units": "E MeV, mu_en/rho cm2/g"}
for name, f in (("air", "refs/nist_air.html"), ("silicon", "refs/nist_z14.html")):
    t = html.unescape(re.sub(r"<[^>]*>", " ", open(f).read()))
    nums = re.findall(r"(?<![\w.])\d\.\d+E[+-]\d\d", t)
    v = [float(x) for x in nums]
    assert len(v) % 3 == 0, (name, len(v))
    rows = [v[i:i + 3] for i in range(0, len(v), 3)]
    k = next((i for i in range(1, len(rows)) if rows[i][0] < rows[i-1][0]), len(rows)); rows = rows[:k]
    # drop trailing header junk: energies must be non-decreasing
    E = [r[0] for r in rows]; assert all(b >= a for a, b in zip(E, E[1:])), name
    out[name] = {"E_MeV": E, "mu_en_rho": [r[2] for r in rows]}
json.dump(out, open("mu_en_rho.json", "w"), indent=1)
print({k: len(v["E_MeV"]) for k, v in out.items() if isinstance(v, dict)})
