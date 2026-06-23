#!/usr/bin/env python3
"""
Klann Linkage .linkage2 File Generator (Zone 1 / 2 / 3)

Linkage Mechanism Designer 소프트웨어용 .linkage2 파일을
링크 길이 파라미터로부터 생성합니다.

구역 1: 독립 모터 2다리
구역 2: 공유 모터 4다리 (2쌍)
구역 3: 기어 구동 4다리 + 기어 트레인
"""

import math
import os
import sys


# ===========================================================================
# input.txt parser
# ===========================================================================

def parse_input_file(filepath):
    params = {}
    with open(filepath, "r", encoding="utf-8") as f:
        for line_no, raw in enumerate(f, 1):
            line = raw.split("#")[0].strip()
            if not line:
                continue
            if "=" not in line:
                continue
            key, val = line.split("=", 1)
            key, val = key.strip(), val.strip()
            try:
                params[key] = float(val)
            except ValueError:
                params[key] = val
    return params


def build_params_from_input(inp):
    p = {}
    FLOAT_KEYS = [
        "AB_dist", "AB_angle_deg",
        "AC_len", "AD_len", "ground_angle_deg", "CAD_angle_deg",
        "BE_len", "crank_angle_deg",
        "CH_len", "EH_len", "EF_len",
        "DF_len", "DG_len", "FG_len",
        "GI_len", "HI_len",
        "H_sign", "F_sign", "G_sign", "I_sign",
        "rpm", "mirror_offset", "crank_phase",
        "zone2_pair1_x", "zone2_pair1_y",
        "zone2_pair2_x", "zone2_pair2_y",
        "zone3_gear_x", "zone3_gear_y",
        "zone3_left_x", "zone3_left_y",
        "zone3_right_x", "zone3_right_y",
        "gear_spacing", "motor_height", "gear_ratio_num", "gear_ratio_den",
    ]
    for k in FLOAT_KEYS:
        if k in inp:
            p[k] = float(inp[k])
    p["A_pos"] = (float(inp.get("A_x", 0)), float(inp.get("A_y", 0)))
    p["output"] = inp.get("output", "output_klann.linkage2")
    p["zone"] = inp.get("zone", "1")
    return p


# ===========================================================================
# Geometry
# ===========================================================================

def dist(p1, p2):
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


def circle_intersection(c1, r1, c2, r2, sign=1):
    dx, dy = c2[0] - c1[0], c2[1] - c1[1]
    d = math.sqrt(dx * dx + dy * dy)
    if d < 1e-9:
        raise ValueError("두 원의 중심이 동일합니다")
    if d > r1 + r2 + 0.5:
        raise ValueError(f"원이 교차하지 않음 (d={d:.2f}, r1+r2={r1+r2:.2f})")
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(0, r1 * r1 - a * a))
    mx = c1[0] + a * dx / d
    my = c1[1] + a * dy / d
    return (mx + sign * (-dy * h / d), my + sign * (dx * h / d))


def point_on_line(p1, p2, distance):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    d = math.sqrt(dx * dx + dy * dy)
    return (p1[0] + distance * dx / d, p1[1] + distance * dy / d)


# ===========================================================================
# Position calculation
# ===========================================================================

def compute_klann_positions(params):
    """Klann 링키지 조인트 위치 계산. Returns dict A~I."""
    A = params.get("A_pos", (0.0, 0.0))
    ab_a = math.radians(params["AB_angle_deg"])
    B = (A[0] + params["AB_dist"] * math.cos(ab_a),
         A[1] + params["AB_dist"] * math.sin(ab_a))

    ga = math.radians(params["ground_angle_deg"])
    cad = math.radians(params.get("CAD_angle_deg", 180.0))
    C = (A[0] + params["AC_len"] * math.cos(ga),
         A[1] + params["AC_len"] * math.sin(ga))
    D = (A[0] + params["AD_len"] * math.cos(ga + cad),
         A[1] + params["AD_len"] * math.sin(ga + cad))

    ca = math.radians(params["crank_angle_deg"])
    E = (B[0] + params["BE_len"] * math.cos(ca),
         B[1] + params["BE_len"] * math.sin(ca))

    H = circle_intersection(C, params["CH_len"], E, params["EH_len"],
                             params.get("H_sign", -1))
    F = circle_intersection(E, params["EF_len"], D, params["DF_len"],
                             params.get("F_sign", 1))

    dg, fg, df = params["DG_len"], params["FG_len"], params["DF_len"]
    G = (point_on_line(D, F, dg) if abs(dg - (df + fg)) < 0.5
         else circle_intersection(D, dg, F, fg, params.get("G_sign", -1)))

    I_pos = circle_intersection(G, params["GI_len"], H, params["HI_len"],
                                 params.get("I_sign", -1))

    return {"A": A, "B": B, "C": C, "D": D, "E": E,
            "F": F, "G": G, "H": H, "I": I_pos}


def mirror_within_pair(params, crank_phase=177.0):
    """같은 쌍 내에서 대칭 다리 (ground 각도 반전, 크랭크 위상 오프셋)"""
    m = dict(params)
    m["ground_angle_deg"] = -params["ground_angle_deg"]
    m["crank_angle_deg"] = params["crank_angle_deg"] + crank_phase
    return m


def horizontal_mirror(params, crank_phase=177.0):
    """수평 반전 (Pair2 = Pair1의 좌우 대칭)"""
    m = dict(params)
    m["AB_angle_deg"] = -(180 + params["AB_angle_deg"])
    m["ground_angle_deg"] = -(180 + params["ground_angle_deg"])
    m["crank_angle_deg"] = -(180 + params["crank_angle_deg"])
    m["H_sign"] = -params.get("H_sign", -1)
    m["F_sign"] = -params.get("F_sign", 1)
    m["I_sign"] = -params.get("I_sign", -1)
    return m


# ===========================================================================
# LinkageBuilder
# ===========================================================================

CONNECTOR_COLORS = {
    "A": 2146336, "B": 16711680, "C": 6579300, "D": 16711680,
    "E": 6324288, "F": 223719, "G": 13123648, "H": 4243584, "I": 12615935,
}
LINK_COLORS = {
    "ground": 4259584, "link5": 11012476, "link0": 32768,
    "crank": 32768, "link3": 33023, "link6": 10485760, "link9": 8453888,
    "gear": 8855748,
}


class LinkageBuilder:
    def __init__(self):
        self._connectors = []
        self._links = []
        self._ratios = []
        self._cid = 0
        self._lid = 0

    def add_connector(self, x, y, anchor=False, input_=False,
                      draw=False, rpm=None, color=0):
        cid = self._cid
        self._cid += 1
        self._connectors.append({
            "id": cid, "x": x, "y": y,
            "anchor": anchor, "input": input_,
            "draw": draw, "rpm": rpm, "color": color,
        })
        return cid

    def add_link(self, cids, locked=False, gear=False,
                 linesize=4, color=32768):
        lid = self._lid
        self._lid += 1
        self._links.append({
            "id": lid, "cids": cids,
            "locked": locked, "gear": gear,
            "linesize": linesize, "color": color,
        })
        return lid

    def add_ratio(self, lid1, size1, lid2, size2):
        self._ratios.append((lid1, size1, lid2, size2))

    # --- Leg helper ---
    def add_leg(self, pos, rpm=-15.0, shared=None, with_crank=True):
        """
        Klann 다리 1개를 추가합니다.

        pos: compute_klann_positions 반환값
        rpm: 모터 RPM (B를 새로 만들 때만 사용)
        shared: {"B": cid, "E": cid, ...} 기존 커넥터 재사용
        with_crank: False면 크랭크 링크 생략 (Zone 3)
        Returns: {joint_name: connector_id}
        """
        s = shared or {}
        cc = CONNECTOR_COLORS
        c = {}
        # Connectors
        if "A" in s:
            c["A"] = s["A"]
        else:
            c["A"] = self.add_connector(*pos["A"], anchor=True, color=cc["A"])
        if "B" in s:
            c["B"] = s["B"]
        elif with_crank:
            c["B"] = self.add_connector(*pos["B"], anchor=True, input_=True,
                                        rpm=rpm, color=cc["B"])
        c["C"] = self.add_connector(*pos["C"], color=cc["C"])
        c["D"] = self.add_connector(*pos["D"], color=cc["D"])
        if "E" in s:
            c["E"] = s["E"]
        else:
            c["E"] = self.add_connector(*pos["E"], draw=True, color=cc["E"])
        c["F"] = self.add_connector(*pos["F"], color=cc["F"])
        c["G"] = self.add_connector(*pos["G"], color=cc["G"])
        c["H"] = self.add_connector(*pos["H"], color=cc["H"])
        c["I"] = self.add_connector(*pos["I"], draw=True, color=cc["I"])

        lc = LINK_COLORS
        self.add_link([c["A"], c["C"], c["D"]], locked=True, color=lc["ground"])
        self.add_link([c["C"], c["H"], c["E"]], linesize=1, color=lc["link5"])
        self.add_link([c["E"], c["F"]], color=lc["link0"])
        if with_crank and "B" in c:
            self.add_link([c["E"], c["B"]], color=lc["crank"])
        self.add_link([c["D"], c["F"], c["G"]], color=lc["link3"])
        self.add_link([c["I"], c["G"]], color=lc["link6"])
        self.add_link([c["H"], c["I"]], color=lc["link9"])
        return c

    # --- XML output ---
    def to_xml(self):
        lines = ['<linkage2>']
        lines.append(
            '\t<program zoom="0.769231" xoffset="0" yoffset="0" '
            'scalefactor="1.000000" units="Millimeters" '
            'backgroundtransparency="0.000000" backgroundscale="1.000000" '
            'xgrid="" ygrid=""/>'
        )
        for cn in self._connectors:
            p = [f'\t<connector id="{cn["id"]}" selected="false" layer="16"']
            p.append(f' x="{cn["x"]:.6f}" y="{cn["y"]:.6f}"')
            if cn["anchor"]:
                p.append(' anchor="true"')
            if cn["input"]:
                p.append(' input="true"')
            if cn["rpm"] is not None:
                p.append(f' rpm="{cn["rpm"]:.6f}"')
            if cn["draw"]:
                p.append(' draw="true"')
            p.append(f' color="{cn["color"]}" usercolor="false"/>')
            lines.append("".join(p))

        for lk in self._links:
            a = [f'\t<Link id="{lk["id"]}" selected="false" layer="16"']
            a.append(f' linesize="{lk["linesize"]}"')
            if lk["locked"]:
                a.append(' locked="true"')
            a.append(' shapetype="hull"')
            if lk["gear"]:
                a.append(' gear="true"')
            a.append(f' color="{lk["color"]}" usercolor="true">')
            lines.append("".join(a))
            for cid in lk["cids"]:
                lines.append(f'\t\t<connector id="{cid}"/>')
            lines.append("\t</Link>")

        lines.append("\t<selected/>")
        if self._ratios:
            lines.append("\t<ratios>")
            for lid1, s1, lid2, s2 in self._ratios:
                lines.append(
                    f'\t\t<ratio type="gears" sizeassize="false" internal="false">')
                lines.append(f'\t\t\t<link id="{lid1}" size="{s1:.6f}"/>')
                lines.append(f'\t\t\t<link id="{lid2}" size="{s2:.6f}"/>')
                lines.append('\t\t</ratio>')
            lines.append("\t</ratios>")
        else:
            lines.append("\t<ratios/>")
        lines.append("\t<background></background>")
        lines.append("</linkage2>")
        return "\n".join(lines) + "\n"


# ===========================================================================
# Zone generators
# ===========================================================================

def add_zone1(builder, params, rpm=-15.0):
    """구역 1: 독립 모터 2다리"""
    offset = params.get("mirror_offset", 812.6)
    phase = params.get("crank_phase", 177.0)

    pos1 = compute_klann_positions(params)
    builder.add_leg(pos1, rpm)

    m = mirror_within_pair(params, phase)
    m["A_pos"] = (params.get("A_pos", (0, 0))[0] + offset,
                  params.get("A_pos", (0, 0))[1])
    pos2 = compute_klann_positions(m)
    builder.add_leg(pos2, rpm)
    print("  구역 1: 독립 2다리 추가")


def add_zone2(builder, params, rpm=-15.0):
    """구역 2: 공유 모터 4다리 (2쌍)"""
    phase = params.get("crank_phase", 177.0)

    # --- Pair 1 ---
    p1 = dict(params)
    p1["A_pos"] = (params.get("zone2_pair1_x", 25.0),
                   params.get("zone2_pair1_y", -675.0))
    pos_c = compute_klann_positions(p1)

    cid_B1 = builder.add_connector(*pos_c["B"], anchor=True, input_=True,
                                    rpm=rpm, color=CONNECTOR_COLORS["B"])
    builder.add_leg(pos_c, rpm, shared={"B": cid_B1})

    m1 = mirror_within_pair(p1, phase)
    m1["A_pos"] = p1["A_pos"]  # same anchor position
    pos_d = compute_klann_positions(m1)
    builder.add_leg(pos_d, rpm, shared={"B": cid_B1})

    # --- Pair 2 (horizontal mirror of Pair 1) ---
    p2 = horizontal_mirror(params, phase)
    p2["A_pos"] = (params.get("zone2_pair2_x", 1150.0),
                   params.get("zone2_pair2_y", -680.0))
    pos_e = compute_klann_positions(p2)

    cid_B2 = builder.add_connector(*pos_e["B"], anchor=True, input_=True,
                                    rpm=rpm, color=CONNECTOR_COLORS["B"])
    builder.add_leg(pos_e, rpm, shared={"B": cid_B2})

    m2 = mirror_within_pair(p2, 360.0 - phase)
    m2["A_pos"] = p2["A_pos"]
    pos_f = compute_klann_positions(m2)
    builder.add_leg(pos_f, rpm, shared={"B": cid_B2})
    print("  구역 2: 공유모터 4다리 (2쌍) 추가")


def add_zone3(builder, params, rpm=-15.0):
    """구역 3: 기어 구동 4다리 + 기어 트레인"""
    phase = params.get("crank_phase", 177.0)
    gear_sp = params.get("gear_spacing", 188.976)
    motor_h = params.get("motor_height", 151.181)
    gr_num = params.get("gear_ratio_num", 3.0)
    gr_den = params.get("gear_ratio_den", 2.0)

    cx = params.get("zone3_gear_x", -1978.0)
    cy = params.get("zone3_gear_y", -1323.0)

    # Gear pivot positions
    pivot_L = (cx - gear_sp, cy)       # gear arm left (drives legs G, H)
    pivot_C = (cx, cy)                 # intermediate gear
    pivot_M = (cx, cy + motor_h)       # motor gear
    pivot_R = (cx + gear_sp, cy)       # gear arm right (drives legs I, J)

    # Leg anchor positions
    left_A = (params.get("zone3_left_x", -2456.0),
              params.get("zone3_left_y", -1098.0))
    right_A = (params.get("zone3_right_x", -1500.0),
               params.get("zone3_right_y", -1098.0))

    crank_len = params["BE_len"]
    crank_ang1 = math.radians(params["crank_angle_deg"])
    crank_ang2 = math.radians(params["crank_angle_deg"] + phase)

    # --- Gear connectors ---
    gc = LINK_COLORS["gear"]

    cid_pL = builder.add_connector(*pivot_L, anchor=True, color=gc)
    cid_pC = builder.add_connector(*pivot_C, anchor=True, color=gc)
    cid_pM = builder.add_connector(*pivot_M, anchor=True, input_=True,
                                    rpm=rpm, color=CONNECTOR_COLORS["B"])
    cid_pR = builder.add_connector(*pivot_R, anchor=True, color=gc)

    # Crank tips on left gear arm
    E_g = (pivot_L[0] + crank_len * math.cos(crank_ang1),
           pivot_L[1] + crank_len * math.sin(crank_ang1))
    E_h = (pivot_L[0] + crank_len * math.cos(crank_ang2),
           pivot_L[1] + crank_len * math.sin(crank_ang2))

    cid_Eg = builder.add_connector(*E_g, draw=True, color=CONNECTOR_COLORS["E"])
    cid_pL2 = builder.add_connector(*pivot_L, color=gc)  # pivot duplicate
    cid_Eh = builder.add_connector(*E_h, draw=True, color=CONNECTOR_COLORS["E"])

    # Crank tips on right gear arm (horizontal mirror angles)
    hr_crank1 = math.radians(-(180 + params["crank_angle_deg"]))
    hr_crank2 = math.radians(-(180 + params["crank_angle_deg"]) + (360 - phase))

    E_i = (pivot_R[0] + crank_len * math.cos(hr_crank1),
           pivot_R[1] + crank_len * math.sin(hr_crank1))
    E_j = (pivot_R[0] + crank_len * math.cos(hr_crank2),
           pivot_R[1] + crank_len * math.sin(hr_crank2))

    cid_Ei = builder.add_connector(*E_i, draw=True, color=CONNECTOR_COLORS["E"])
    cid_pR2 = builder.add_connector(*pivot_R, color=gc)  # pivot duplicate
    cid_Ej = builder.add_connector(*E_j, draw=True, color=CONNECTOR_COLORS["E"])

    # --- Gear links ---
    lid_armL = builder.add_link([cid_pL, cid_Eg, cid_pL2, cid_Eh],
                                 gear=True, linesize=1, color=gc)
    lid_mid = builder.add_link([cid_pC],
                                gear=True, linesize=1, color=gc)
    lid_motor = builder.add_link([cid_pM],
                                  gear=True, linesize=1, color=gc)
    lid_armR = builder.add_link([cid_pR, cid_Ei, cid_pR2, cid_Ej],
                                 gear=True, linesize=1, color=gc)

    # --- Gear ratios ---
    builder.add_ratio(lid_armL, 1.0, lid_mid, 1.0)
    builder.add_ratio(lid_armR, 1.0, lid_mid, 1.0)
    builder.add_ratio(lid_mid, gr_num, lid_motor, gr_den)

    # --- 4 legs (no crank links, E from gear) ---
    # Leg G (left pair, normal)
    pg = dict(params)
    pg["A_pos"] = left_A
    pg["crank_angle_deg"] = params["crank_angle_deg"]
    pos_g = compute_klann_positions(pg)
    builder.add_leg(pos_g, with_crank=False, shared={"E": cid_Eg})

    # Leg H (left pair, mirror)
    ph = mirror_within_pair(params, phase)
    ph["A_pos"] = left_A
    pos_h = compute_klann_positions(ph)
    builder.add_leg(pos_h, with_crank=False, shared={"E": cid_Eh})

    # Leg I (right pair, horizontal mirror)
    pi_p = horizontal_mirror(params, phase)
    pi_p["A_pos"] = right_A
    pos_i = compute_klann_positions(pi_p)
    builder.add_leg(pos_i, with_crank=False, shared={"E": cid_Ei})

    # Leg J (right pair, horizontal mirror + within-pair mirror)
    pj = mirror_within_pair(pi_p, 360.0 - phase)
    pj["A_pos"] = right_A
    pos_j = compute_klann_positions(pj)
    builder.add_leg(pos_j, with_crank=False, shared={"E": cid_Ej})

    print("  구역 3: 기어구동 4다리 + 기어트레인 추가")


# ===========================================================================
# Preset (원본 파일 역산 치수)
# ===========================================================================

ORIGINAL_PARAMS = {
    "A_pos": (0.0, 0.0),
    "AB_dist": 366.548, "AB_angle_deg": -37.877,
    "AC_len": 303.342, "AD_len": 74.611,
    "ground_angle_deg": -20.857, "CAD_angle_deg": 180.0,
    "BE_len": 147.595, "crank_angle_deg": -129.806,
    "CH_len": 292.500, "EH_len": 114.950,
    "EF_len": 421.135,
    "DF_len": 229.250, "DG_len": 304.798, "FG_len": 75.548,
    "GI_len": 304.791, "HI_len": 340.396,
    "H_sign": -1, "F_sign": 1, "G_sign": -1, "I_sign": -1,
}


# ===========================================================================
# Main
# ===========================================================================

if __name__ == "__main__":
    script_dir = os.path.dirname(os.path.abspath(__file__))
    input_path = os.path.join(script_dir, "input.txt")

    if not os.path.exists(input_path):
        print(f"[ERROR] input.txt 파일을 찾을 수 없습니다: {input_path}")
        try:
            input("아무 키나 누르면 종료...")
        except EOFError:
            pass
        sys.exit(1)

    print("=== Klann 링키지 생성기 ===")
    print(f"    입력: {input_path}")

    raw = parse_input_file(input_path)
    cfg = build_params_from_input(raw)

    rpm = cfg.pop("rpm", -15.0)
    output = cfg.pop("output", "output_klann.linkage2")
    zone = str(cfg.pop("zone", "1")).strip()

    base, ext = os.path.splitext(output)
    zone_funcs = {"1": add_zone1, "2": add_zone2, "3": add_zone3}
    active = [z for z in "123" if z in zone]

    for z in active:
        builder = LinkageBuilder()
        zone_funcs[z](builder, cfg, rpm)

        fname = f"{base}_zone{z}{ext}" if len(active) > 1 else output
        out_path = os.path.join(script_dir, fname)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(builder.to_xml())

        nc = len(builder._connectors)
        nl = len(builder._links)
        print(f"  -> {fname}  (커넥터 {nc}개, 링크 {nl}개)")

    print(f"\n[OK] {len(active)}개 파일 생성 완료")

    try:
        input("\n아무 키나 누르면 종료...")
    except EOFError:
        pass
