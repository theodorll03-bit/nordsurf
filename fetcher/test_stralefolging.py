"""Tester for strålefølgingen (fetcher/stralefolging.py) mot kjente analytiske tilfeller. Prototype. I CI fra
24.12.2026 (test.yml, trenger bare numpy). Kjør: python3 fetcher/test_stralefolging.py   (ingen nett, 70-80 s lokalt)

1. Dispersjonsrelasjonen: dypt vann L0 = g T^2 / 2 pi, grunt vann c = sqrt(g h), og omega^2 = g k tanh(kh).
2. Konstant dybde: strålene går rett, Kr = 1.
3. Rette, parallelle dybdekoter: vinkelen ved målet følger Snells lov sin(a)/c = konstant, og
   Kr = sqrt(cos a0 / cos a) (energifluks mellom to stråler er bevart).
4. Grunnhetsfaktoren Ks: 1 på dypt vann, og sqrt(cg0/cg) på grunt.
5. Retningskonvensjonen: fra-retning 270 (vest) gir forplantning mot øst, og tilbake."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stralefolging as sf  # noqa: E402

G = 9.81


def close(a, b, tol, what):
    assert abs(a - b) <= tol, f"{what}: {a} mot {b} (toleranse {tol})"


# 1. dispersjon
for T in (8, 10, 12, 14, 16):
    L0 = G * T * T / (2 * math.pi)
    k = sf.wavenumber(T, np.array([5000.0]))[0]
    close(2 * math.pi / k, L0, 1e-6 * L0, f"dypt vann L0, T={T}")
    for h in (0.5, 2.0, 10.0, 50.0, 300.0):
        k = sf.wavenumber(T, np.array([h]))[0]
        w = 2 * math.pi / T
        close(w * w, G * k * math.tanh(k * h), 1e-9 * w * w, f"dispersjon T={T}, h={h}")
    c = sf.phase_speed(T, np.array([0.2]))[0]
    close(c, math.sqrt(G * 0.2), 0.01 * math.sqrt(G * 0.2), f"grunt vann c, T={T}")
assert np.isnan(sf.wavenumber(10, np.array([0.0]))[0]), "h = 0 skal gi nan, ikke 0"
print("1: dispersjonsrelasjonen OK")


def plane_case(depth_of_y, theta_deg, T, L=600.0, b0=5.0, y_start=9000.0, y_target=600.0, dx=25.0):
    """Syntetisk bunn som bare varierer med y (kysten mot sør, y liten). Stråler fra y_start med vinkelen
    theta_deg mellom forplantningen og -y (normalen mot land). Returnerer (Kr, a_ved_mål, c0, c1, a0)."""
    xs = np.arange(-45000, 30001, dx)
    ys = np.arange(0, 12001, dx)
    X, Y = np.meshgrid(xs, ys)
    h = depth_of_y(Y)
    g = sf.Grid(xs[0], ys[0], dx, h.astype(float))
    field = sf.Field([g], T, sigma_m=(0.0,))
    a0 = math.radians(theta_deg)
    phi = -math.pi / 2 + a0                       # forplantning: -y rotert a0 mot +x
    # startlinje langs koten y = y_start (alle starter på samme dybde), avstand b0 vinkelrett på strålene
    dxl = b0 / math.cos(a0)
    x0 = np.arange(-40000, 30000, dxl)
    y0 = np.full(len(x0), y_start)
    tg = sf.Target("t", 0.0, y_target, (0.0, -1.0), L)
    r = sf.trace(field, x0, y0, np.full(len(x0), phi), [tg], ds_coarse=10.0, ds_fine=10.0)
    hits = r["hits"]["t"]
    Kr = sf.kr_from_hits(hits, b0, L)  # b0 = avstand vinkelrett på strålene
    a_hit = float(np.mean([math.acos(min(1.0, h_[1])) for h_ in hits]))
    c0 = sf.phase_speed(T, np.array([depth_of_y(np.array([y_start]))[0]]))[0]
    c1 = sf.phase_speed(T, np.array([depth_of_y(np.array([y_target]))[0]]))[0]
    return Kr, a_hit, c0, c1, a0, len(hits)


# 2. konstant dybde
Kr, a1, c0, c1, a0, n = plane_case(lambda Y: np.full(Y.shape, 40.0), 30.0, 10)
close(Kr, 1.0, 0.03, "konstant dybde, Kr")
close(math.degrees(a1), 30.0, 0.2, "konstant dybde, vinkel")
print(f"2: konstant dybde OK (Kr {Kr:.3f}, {n} stråler)")

# 3. rette parallelle koter: lineær skråning fra 2 m (y=0) til 242 m (y=12 km)
slope = lambda Y: 2.0 + 0.02 * Y  # noqa: E731
for T in (8, 12, 16):
    for th in (20.0, 45.0, 60.0):
        Kr, a1, c0, c1, a0, n = plane_case(slope, th, T)
        a_snell = math.asin(math.sin(a0) * c1 / c0)
        close(math.degrees(a1), math.degrees(a_snell), 0.5, f"Snell T={T} a0={th}")
        Kr_an = math.sqrt(math.cos(a0) / math.cos(a_snell))
        close(Kr, Kr_an, 0.03 * Kr_an, f"Kr T={T} a0={th}")
        print(f"3: T={T} s, a0={th:.0f}: vinkel {math.degrees(a1):.2f} (Snell {math.degrees(a_snell):.2f}), "
              f"Kr {Kr:.3f} (analytisk {Kr_an:.3f}), {n} stråler")
print("3: Snells lov og Kr over parallelle koter OK")

# 4. grunnhet
close(float(sf.shoaling(12, np.array([4000.0]))[0]), 1.0, 1e-6, "Ks dypt")
h = 3.0
T = 12
cg = sf.group_speed(T, np.array([h]))[0]
close(float(sf.shoaling(T, np.array([h]))[0]), math.sqrt(G * T / (4 * math.pi) / cg), 1e-9, "Ks grunt")
print("4: grunnhetsfaktoren OK")

# 5. retninger
phi = sf.from_dir_to_prop_angle(270)
close(math.cos(phi), 1.0, 1e-12, "fra vest går mot øst")
for d in (0, 45, 180, 225, 290, 350):
    close(float(sf.prop_angle_to_from_dir(sf.from_dir_to_prop_angle(d))) % 360, d % 360, 1e-9, f"retning {d}")
print("5: retningskonvensjonen OK")
print("Alle tester ok")
