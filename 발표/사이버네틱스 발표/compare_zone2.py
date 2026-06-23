"""
Compare Zone 2 connector coordinates between the original (4족보행.linkage2)
and the generated (output_klann_zone2.linkage2) files.

Joint names for each Klann leg: A, B, C, D, E, F, G, H, I
"""

import xml.etree.ElementTree as ET
import math
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

ORIGINAL_FILE = os.path.join(SCRIPT_DIR, "linkage", "4족보행.linkage2")
GENERATED_FILE = os.path.join(SCRIPT_DIR, "output_klann_zone2.linkage2")

JOINT_NAMES = ["A", "B", "C", "D", "E", "F", "G", "H", "I"]

# ---- Mapping: joint_name -> connector id ----

# Original file (4족보행.linkage2) Zone 2 connectors
ORIG_LEG_C = {"A": 16, "E": 17, "C": 19, "D": 20, "F": 21, "G": 24, "I": 25, "H": 26, "B": 36}
ORIG_LEG_D = {"A": 27, "E": 28, "C": 30, "D": 31, "F": 32, "G": 33, "I": 34, "H": 35, "B": 36}
ORIG_LEG_E = {"A": 18, "E": 37, "C": 38, "D": 39, "F": 40, "G": 41, "I": 42, "H": 43, "B": 52}
ORIG_LEG_F = {"A": 44, "E": 45, "C": 46, "D": 47, "F": 48, "G": 49, "I": 50, "H": 51, "B": 52}

# Generated file (output_klann_zone2.linkage2) connectors
GEN_B_PAIR1 = 0   # shared B for Leg C & D
GEN_LEG_C = {"A": 1, "C": 2, "D": 3, "E": 4, "F": 5, "G": 6, "H": 7, "I": 8, "B": GEN_B_PAIR1}
GEN_LEG_D = {"A": 9, "C": 10, "D": 11, "E": 12, "F": 13, "G": 14, "H": 15, "I": 16, "B": GEN_B_PAIR1}
GEN_B_PAIR2 = 17   # shared B for Leg E & F
GEN_LEG_E = {"A": 18, "C": 19, "D": 20, "E": 21, "F": 22, "G": 23, "H": 24, "I": 25, "B": GEN_B_PAIR2}
GEN_LEG_F = {"A": 26, "C": 27, "D": 28, "E": 29, "F": 30, "G": 31, "H": 32, "I": 33, "B": GEN_B_PAIR2}


def parse_connectors(filepath):
    """Parse an XML linkage2 file and return dict of {connector_id: (x, y)}."""
    # The generated file may have a stray </output> tag; strip it
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    content = content.replace("</output>", "").strip()

    root = ET.fromstring(content)
    connectors = {}
    for elem in root.findall("connector"):
        cid = int(elem.get("id"))
        x = float(elem.get("x"))
        y = float(elem.get("y"))
        connectors[cid] = (x, y)
    return connectors


def compare_leg(leg_name, orig_map, gen_map, orig_conns, gen_conns):
    """Compare joints of one leg between original and generated, return list of diffs."""
    results = []
    for joint in JOINT_NAMES:
        orig_id = orig_map[joint]
        gen_id = gen_map[joint]

        if orig_id not in orig_conns:
            results.append((joint, orig_id, gen_id, None, None, None, None, None))
            continue
        if gen_id not in gen_conns:
            results.append((joint, orig_id, gen_id, None, None, None, None, None))
            continue

        ox, oy = orig_conns[orig_id]
        gx, gy = gen_conns[gen_id]
        dx = gx - ox
        dy = gy - oy
        dist = math.sqrt(dx * dx + dy * dy)
        results.append((joint, orig_id, gen_id, ox, oy, gx, gy, dist))
    return results


def main():
    print("=" * 90)
    print("Zone 2 Connector Coordinate Comparison")
    print(f"  Original : {ORIGINAL_FILE}")
    print(f"  Generated: {GENERATED_FILE}")
    print("=" * 90)

    orig_conns = parse_connectors(ORIGINAL_FILE)
    gen_conns = parse_connectors(GENERATED_FILE)

    legs = [
        ("Leg C (Pair 1)", ORIG_LEG_C, GEN_LEG_C),
        ("Leg D (Pair 1, mirror)", ORIG_LEG_D, GEN_LEG_D),
        ("Leg E (Pair 2)", ORIG_LEG_E, GEN_LEG_E),
        ("Leg F (Pair 2, mirror)", ORIG_LEG_F, GEN_LEG_F),
    ]

    large_diffs = []   # collect joints with distance > 5 mm

    for leg_name, orig_map, gen_map in legs:
        print(f"\n--- {leg_name} ---")
        header = f"{'Joint':<6} {'Orig ID':>7} {'Gen ID':>6}  {'Orig X':>12} {'Orig Y':>12}  {'Gen X':>12} {'Gen Y':>12}  {'dX':>10} {'dY':>10} {'Dist':>8}"
        print(header)
        print("-" * len(header))

        results = compare_leg(leg_name, orig_map, gen_map, orig_conns, gen_conns)
        for joint, oid, gid, ox, oy, gx, gy, dist in results:
            if ox is None:
                print(f"  {joint:<4}  orig={oid:>3}  gen={gid:>3}   *** MISSING ***")
                continue
            dx = gx - ox
            dy = gy - oy
            flag = "  <<<" if dist > 5.0 else ""
            print(f"  {joint:<4}  {oid:>5}  {gid:>5}  {ox:>12.3f} {oy:>12.3f}  {gx:>12.3f} {gy:>12.3f}  {dx:>10.3f} {dy:>10.3f} {dist:>8.3f}{flag}")
            if dist > 5.0:
                large_diffs.append((leg_name, joint, oid, gid, ox, oy, gx, gy, dx, dy, dist))

    # Summary of large differences
    print("\n")
    print("=" * 90)
    print(f"SUMMARY: Joints with difference > 5 mm  ({len(large_diffs)} found)")
    print("=" * 90)
    if not large_diffs:
        print("  None -- all joints match within 5 mm tolerance.")
    else:
        for leg_name, joint, oid, gid, ox, oy, gx, gy, dx, dy, dist in large_diffs:
            print(f"  {leg_name:30s}  Joint {joint}  orig_id={oid:>3}  gen_id={gid:>3}  "
                  f"orig=({ox:.3f}, {oy:.3f})  gen=({gx:.3f}, {gy:.3f})  "
                  f"delta=({dx:.3f}, {dy:.3f})  dist={dist:.3f} mm")

    # Also check if shared B connectors diverge between legs in the same pair
    print("\n--- Shared B connector consistency ---")
    # Pair 1: Leg C and Leg D share B
    orig_bc = orig_conns[ORIG_LEG_C["B"]]
    orig_bd = orig_conns[ORIG_LEG_D["B"]]
    print(f"  Original Pair 1: Leg C B (id={ORIG_LEG_C['B']}) = {orig_bc}  |  Leg D B (id={ORIG_LEG_D['B']}) = {orig_bd}  |  Same ID: {ORIG_LEG_C['B'] == ORIG_LEG_D['B']}")

    gen_bc = gen_conns[GEN_LEG_C["B"]]
    gen_bd = gen_conns[GEN_LEG_D["B"]]
    print(f"  Generated Pair 1: Leg C B (id={GEN_LEG_C['B']}) = {gen_bc}  |  Leg D B (id={GEN_LEG_D['B']}) = {gen_bd}  |  Same ID: {GEN_LEG_C['B'] == GEN_LEG_D['B']}")

    # Pair 2: Leg E and Leg F share B
    orig_be = orig_conns[ORIG_LEG_E["B"]]
    orig_bf = orig_conns[ORIG_LEG_F["B"]]
    print(f"  Original Pair 2: Leg E B (id={ORIG_LEG_E['B']}) = {orig_be}  |  Leg F B (id={ORIG_LEG_F['B']}) = {orig_bf}  |  Same ID: {ORIG_LEG_E['B'] == ORIG_LEG_F['B']}")

    gen_be = gen_conns[GEN_LEG_E["B"]]
    gen_bf = gen_conns[GEN_LEG_F["B"]]
    print(f"  Generated Pair 2: Leg E B (id={GEN_LEG_E['B']}) = {gen_be}  |  Leg F B (id={GEN_LEG_F['B']}) = {gen_bf}  |  Same ID: {GEN_LEG_E['B'] == GEN_LEG_F['B']}")


if __name__ == "__main__":
    main()
