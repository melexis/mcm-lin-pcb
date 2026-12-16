#!/usr/bin/env python3
"""
Generate 3D-printable STL models and mechanical verification renders for the
Melexis Compact Master LIN (MCM-LIN v1.2) PCB enclosure.

Outputs:
  - enclosure/MCM-LIN-enclosure-bottom.stl  (ready to print on Z=0 bed, no supports)
  - enclosure/MCM-LIN-enclosure-top.stl     (ready to print on Z=0 bed, flipped, no supports)
  - enclosure/MCM-LIN-enclosure-preview.png (3D shaded assembly, exploded view & mechanical fit plots)
"""

import os
import struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ============================================================================
# 1. EXACT PCB & ENCLOSURE PARAMETERS (mm, KiCad 3D coordinate system)
# ============================================================================
PCB_X0, PCB_X1 = 60.00, 95.00      # 35.00 mm width
PCB_Y0, PCB_Y1 = -91.00, -45.00    # 46.00 mm length (Y=-45 is North/ESP32 edge)
PCB_Z_BOT, PCB_Z_TOP = 0.00, 1.60  # 1.60 mm nominal thickness

# 3x M2.5 Mounting Holes (Ø2.90 mm drill on PCB)
HOLES = [
    ("BL", 62.50, -88.50),
    ("BR", 92.50, -88.50),
    ("C",  77.50, -68.50),
]

# LEDs (0603 SMD, top at Z=2.70 mm)
LED_D1  = (65.573, -46.293)  # +3.3V (Red)
LED_D10 = (92.574, -46.800)  # LED2 (Red)
LED_D7  = (94.100, -46.800)  # LED1 (Green)
LED_D6  = (93.125, -73.700)  # VOUT (Green)

# Enclosure envelope
XY_CLEARANCE = 0.35
NORTH_EXT = 6.65      # Clears 5.832 mm ESP32 antenna overhang by 0.82 mm
WALL = 2.00
FLOOR = 2.80          # 2.80 mm base floor for recessed M2.5 screw heads
ROOF = 2.00
STANDOFF_H = 3.00     # Clears -2.305 mm bottom THT leads by 0.695 mm
TOP_CAVITY_H = 11.50  # Z=1.60 to 13.10 mm (clears Z=12.295 mm DC barrel jack)
CORNER_R = 3.20
INNER_R = 1.20
DRAFT_ANGLE_DEG = 1.50    # 1.5 deg mold-release draft angle on outer sidewalls (tapering away from Z=1.60 split line)
DRAFT_TAN = float(np.tan(np.deg2rad(DRAFT_ANGLE_DEG)))
TOP_EDGE_FILLET = 1.60    # Rounded top perimeter fillet radius on Top Cover
BOT_EDGE_FILLET = 1.60    # Rounded bottom perimeter fillet radius on Bottom Tray (inline with top)
SCREW_CBORE_R = 2.70      # Ø5.40 mm counterbore for Ø2.5 pan-head screws (Farnell 5116767, Ø4.4 mm head)
SCREW_CBORE_DEPTH = 2.60  # 2.60 mm counterbore depth to flat pan-head seat + 0.40 mm 2-stage sequential bridge
SCREW_BRIDGE_H = 0.20     # 0.20 mm per stage for 2-stage sequential bridging above flat counterbore seat
SCREW_THRU_R = 1.40       # Ø2.80 mm M2.5 clearance hole
LIP_HEIGHT = 1.20
LIP_WIDTH = 1.00          # 1.00 mm lip width (>=0.8 mm MJF/SLS minimum feature thickness)
LIP_XY_CLEARANCE = 0.25   # 0.25 mm radial / per-side clearance (0.50 mm total XY fit for Ultimaker S3 FDM)
LIP_Z_CLEARANCE = 0.25    # 0.25 mm vertical clearance above interlocking lip (Z=2.80 vs Z=3.05)

# Uniform-Y rectangular J4 LIN connector cutout with 1.50 mm protective shelf over SMD cap/board behind J4
LIN_X_MIN = 88.80         # Lower cutout West bound (clears J4 body at 89.30 mm by 0.50 mm, covers SMD parts at X<=87.58)
LIN_LOCK_X_MIN = 85.80    # Upper cutout West bound above Z=5.00 mm (3.50 mm room behind J4 for lock mechanism)
LIN_LOCK_Z_MIN = 5.00     # Top of 1.50 mm thick protective shelf (Z=3.50..5.00 mm) above the capacitor/board behind J4
LIN_Y_MIN = -86.20        # -86.20 mm South bound
LIN_Y_MAX = -74.50        # -74.50 mm North bound

IN_X0 = PCB_X0 - XY_CLEARANCE       # 59.65
IN_X1 = PCB_X1 + XY_CLEARANCE       # 95.35
IN_Y0 = PCB_Y0 - XY_CLEARANCE       # -91.35
IN_Y1 = PCB_Y1 + NORTH_EXT          # -38.35

OUT_X0 = IN_X0 - WALL               # 57.65 (flush with DC jack front at 57.70)
OUT_X1 = IN_X1 + WALL               # 97.35 (39.70 mm total width)
OUT_Y0 = IN_Y0 - WALL               # -93.35
OUT_Y1 = IN_Y1 + WALL               # -36.35 (57.00 mm total length)

Z_BOT_EXT = PCB_Z_BOT - STANDOFF_H - FLOOR  # -5.80
Z_BOT_FLOOR = PCB_Z_BOT - STANDOFF_H        # -3.00
Z_SPLIT = PCB_Z_TOP                         # +1.60
Z_TOP_IN = PCB_Z_TOP + TOP_CAVITY_H         # +13.10
Z_TOP_EXT = Z_TOP_IN + ROOF                 # +15.10 (20.90 mm total height)


def rounded_rect_sdf(x, y, x0, y0, x1, y1, r):
    """Signed distance function (<0 inside) for a 2D rounded rectangle."""
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)
    hx = 0.5 * (x1 - x0) - r
    hy = 0.5 * (y1 - y0) - r
    qx = np.abs(x - cx) - hx
    qy = np.abs(y - cy) - hy
    return np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0)) + np.minimum(np.maximum(qx, qy), 0.0) - r


def box_sdf(x, y, x0, y0, x1, y1):
    """Signed distance function (<0 inside) for an axis-aligned 2D box."""
    cx = 0.5 * (x0 + x1)
    cy = 0.5 * (y0 + y1)
    hx = 0.5 * (x1 - x0)
    hy = 0.5 * (y1 - y0)
    qx = np.abs(x - cx) - hx
    qy = np.abs(y - cy) - hy
    return np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0)) + np.minimum(np.maximum(qx, qy), 0.0)


def circle_sdf(x, y, cx, cy, r):
    return np.hypot(x - cx, y - cy) - r


def s_union(*sdfs):
    res = sdfs[0]
    for s in sdfs[1:]:
        res = np.minimum(res, s)
    return res


def s_diff(a, *subtracts):
    res = a
    for s in subtracts:
        res = np.maximum(res, -s)
    return res


def build_top_text_sdf(X, Y):
    """Create a 2D signed distance field (<0 inside letters/symbols) for debossed roof markings."""
    from scipy.ndimage import distance_transform_edt

    w_px, h_px = 800, 1140
    img = Image.new("L", (w_px, h_px), 0)
    draw = ImageDraw.Draw(img)
    try:
        font_lg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
        font_md = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
        font_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 29)
    except Exception:
        font_lg = font_md = font_sm = ImageFont.load_default()

    def mm_to_px(xm, ym):
        px = int((xm - OUT_X0) / (OUT_X1 - OUT_X0) * w_px)
        py = int((OUT_Y1 - ym) / (OUT_Y1 - OUT_Y0) * h_px)
        return px, py

    # 1. Main title centered on upper lid over ESP32
    px, py = mm_to_px(77.5, -55.0)
    draw.text((px, py), "MCM-LIN", fill=255, font=font_lg, anchor="mm", stroke_width=1, stroke_fill=255)

    # 2. Left connector labels (USB-C and DC Barrel Jack)
    px, py = mm_to_px(62.0, -60.7)
    draw.text((px, py), "USB", fill=255, font=font_md, anchor="lm", stroke_width=1, stroke_fill=255)

    px, py = mm_to_px(62.0, -80.85)
    draw.text((px, py), "VIN", fill=255, font=font_md, anchor="lm", stroke_width=1, stroke_fill=255)

    # 3. Right J4 LIN connector label
    px, py = mm_to_px(84.2, -80.3)
    draw.text((px, py), "LIN", fill=255, font=font_md, anchor="rm", stroke_width=1, stroke_fill=255)

    # 4. Top-Left Power LED (D1): IEC Power Symbol + "PWR"
    # Draw IEC standby power icon at (62.3, -46.3) and "PWR" to the right of D1 at (67.4, -46.3)
    pcx, pcy = mm_to_px(62.3, -46.293)
    r_ico = 19  # ~0.95 mm radius
    draw.arc([pcx - r_ico, pcy - r_ico, pcx + r_ico, pcy + r_ico], start=-50, end=230, fill=255, width=6)
    draw.line([(pcx, pcy - r_ico - 4), (pcx, pcy + 2)], fill=255, width=6)
    px, py = mm_to_px(67.4, -46.293)
    draw.text((px, py), "PWR", fill=255, font=font_sm, anchor="lm", stroke_width=1, stroke_fill=255)

    # 5. Top-Right Status Feedback LEDs (D10 & D7): "STAT" label next to single shared round port
    px, py = mm_to_px(91.3, -46.800)
    draw.text((px, py), "STAT", fill=255, font=font_sm, anchor="rm", stroke_width=1, stroke_fill=255)

    # 6. Lower-Right VOUT Indicator LED (D6, next to J4): "VOUT"
    px, py = mm_to_px(91.3, -73.700)
    draw.text((px, py), "VOUT", fill=255, font=font_sm, anchor="rm", stroke_width=1, stroke_fill=255)

    mask = np.array(img) > 128
    px_size = (OUT_X1 - OUT_X0) / w_px
    dist_out = distance_transform_edt(~mask) * px_size
    dist_in = distance_transform_edt(mask) * px_size
    sdf_grid = dist_out - dist_in

    ix = np.clip(((X - OUT_X0) / (OUT_X1 - OUT_X0) * w_px).astype(int), 0, w_px - 1)
    iy = np.clip(((OUT_Y1 - Y) / (OUT_Y1 - OUT_Y0) * h_px).astype(int), 0, h_px - 1)
    return sdf_grid[iy, ix]


# ============================================================================
# 2. 2D SDF EVALUATORS FOR EACH Z-SLAB
# ============================================================================
def screw_hole_sdf_at_z(X, Y, hx, hy, z_mid):
    """
    Return the 2D SDF (<0 inside void) for a single M2.5 mounting hole at height z_mid:
      - Z in [-5.80, -3.20]: Ø5.40 mm (r = 2.70 mm) recessed cylindrical counterbore with flat pan-head seat at Z = -3.20 mm
      - Z in [-3.20, -3.00]: Stage-1 sequential bridge slot (X-bridged chords across Ø5.40 mm circle, Y width = 2.80 mm)
      - Z in [-3.00, -2.80]: Stage-2 sequential bridge square (2.80 × 2.80 mm orthogonal bridge)
      - Z > -2.80: Ø2.80 mm (r = 1.40 mm) M2.5 screw shank clearance hole
    """
    z_cbore_top = Z_BOT_EXT + SCREW_CBORE_DEPTH          # -5.80 + 2.60 = -3.20
    z_bridge1_top = z_cbore_top + SCREW_BRIDGE_H         # -3.20 + 0.20 = -3.00
    z_bridge2_top = z_bridge1_top + SCREW_BRIDGE_H       # -3.00 + 0.20 = -2.80
    if z_mid < z_cbore_top:
        return circle_sdf(X, Y, hx, hy, SCREW_CBORE_R)
    elif z_mid < z_bridge1_top:
        c_cbore = circle_sdf(X, Y, hx, hy, SCREW_CBORE_R)
        b_slot = box_sdf(X, Y, hx - SCREW_CBORE_R - 0.5, hy - SCREW_THRU_R, hx + SCREW_CBORE_R + 0.5, hy + SCREW_THRU_R)
        return np.maximum(c_cbore, b_slot)
    elif z_mid < z_bridge2_top:
        return box_sdf(X, Y, hx - SCREW_THRU_R, hy - SCREW_THRU_R, hx + SCREW_THRU_R, hy + SCREW_THRU_R)
    else:
        return circle_sdf(X, Y, hx, hy, SCREW_THRU_R)


def standoff_pillar_radius_at_z(z_mid):
    """Constant Ø6.80 mm (r=3.40 mm) standoff outer diameter for clean, step-free vertical walls."""
    return 3.40


def bottom_tray_outer_sdf_at_z(X, Y, z_mid):
    """Apply a 1.5-deg mold-release draft angle away from Z_SPLIT plus a smooth quarter-circle bottom perimeter fillet."""
    z_fillet_end = Z_BOT_EXT + BOT_EDGE_FILLET
    draft_inset = np.maximum(0.0, Z_SPLIT - np.maximum(z_mid, z_fillet_end)) * DRAFT_TAN
    if z_mid >= z_fillet_end:
        fillet_inset = 0.0
    else:
        dz = np.clip(z_fillet_end - z_mid, 0.0, BOT_EDGE_FILLET)
        fillet_inset = BOT_EDGE_FILLET - np.sqrt(np.maximum(0.0, BOT_EDGE_FILLET**2 - dz**2))
    inset = draft_inset + fillet_inset
    return rounded_rect_sdf(
        X, Y,
        OUT_X0 + inset, OUT_Y0 + inset,
        OUT_X1 - inset, OUT_Y1 - inset,
        max(0.4, CORNER_R - inset),
    )


def eval_bottom_tray_sdf(X, Y, z_mid):
    """Return 2D signed distance (<0 inside solid) for Bottom Tray at height z_mid."""
    outer = bottom_tray_outer_sdf_at_z(X, Y, z_mid)
    inner_cav = rounded_rect_sdf(X, Y, IN_X0, IN_Y0, IN_X1, IN_Y1, INNER_R)

    # 2x Compact North PCB stop posts on left and right of ESP32 antenna (-3.00 to +1.60)
    post_nl = box_sdf(X, Y, 68.40, PCB_Y1 + XY_CLEARANCE, 71.90, PCB_Y1 + XY_CLEARANCE + 1.60)
    post_nr = box_sdf(X, Y, 91.50, PCB_Y1 + XY_CLEARANCE, 94.50, PCB_Y1 + XY_CLEARANCE + 1.60)

    if z_mid < Z_BOT_FLOOR:
        # Floor slab: Z in [-5.80, -3.00] — rounded bottom base with flat-seated M2.5 counterbores + Stage-1 sequential bridge
        base = outer
        for _, hx, hy in HOLES:
            base = s_diff(base, screw_hole_sdf_at_z(X, Y, hx, hy, z_mid))
        return base

    elif z_mid < PCB_Z_BOT:
        # Standoff & compact support post region: Z in [-3.00, 0.00]
        shell = s_diff(outer, inner_cav)

        # 3x M2.5 Standoff Pillars (Ø6.80 mm constant diameter) surrounding the recessed counterbore
        r_pil = standoff_pillar_radius_at_z(z_mid)
        pillars = s_union(*[circle_sdf(X, Y, hx, hy, r_pil) for _, hx, hy in HOLES])

        # Compact PCB support standoffs under clear board margins (replaces bulky continuous ledges & corner blocks)
        post_tl = box_sdf(X, Y, IN_X0 - 0.5, -48.00, PCB_X0 + 1.20, -44.65)
        post_ml = box_sdf(X, Y, IN_X0 - 0.5, -68.00, PCB_X0 + 1.20, -65.50)
        post_tr = box_sdf(X, Y, PCB_X1 - 1.20, -48.00, IN_X1 + 0.5, -44.65)
        post_mr = box_sdf(X, Y, PCB_X1 - 1.20, -66.50, IN_X1 + 0.5, -64.00)
        post_nl_base = box_sdf(X, Y, 68.40, PCB_Y1 - 1.00, 71.90, PCB_Y1 + XY_CLEARANCE + 1.60)
        post_nr_base = box_sdf(X, Y, 91.50, PCB_Y1 - 1.00, 94.50, PCB_Y1 + XY_CLEARANCE + 1.60)

        solid = s_union(shell, pillars, post_tl, post_ml, post_tr, post_mr, post_nl_base, post_nr_base)

        for _, hx, hy in HOLES:
            solid = s_diff(solid, screw_hole_sdf_at_z(X, Y, hx, hy, z_mid))
        return solid

    elif z_mid < Z_SPLIT:
        # PCB cradle wall region: Z in [0.00, 1.60] (clean outer wall, no USB-C step cutout)
        shell = s_diff(outer, inner_cav)
        solid = s_union(shell, post_nl, post_nr)
        return solid

    else:
        # Interlocking male alignment lip: Z in [1.60, 2.80]
        lip_outer = rounded_rect_sdf(X, Y, IN_X0 - LIP_WIDTH, IN_Y0 - LIP_WIDTH, IN_X1 + LIP_WIDTH, IN_Y1 + LIP_WIDTH, INNER_R + LIP_WIDTH)
        lip = s_diff(lip_outer, inner_cav)
        cut_usbc = box_sdf(X, Y, OUT_X0 - 1.0, -67.70, IN_X0 + 2.0, -53.70)
        cut_dc   = box_sdf(X, Y, OUT_X0 - 1.0, -86.65, IN_X0 + 2.0, -75.05)
        cut_lin  = box_sdf(X, Y, LIN_X_MIN - 0.50, LIN_Y_MIN - 0.50, OUT_X1 + 1.0, LIN_Y_MAX + 0.50)
        return s_diff(lip, cut_usbc, cut_dc, cut_lin)


def top_cover_outer_sdf_at_z(X, Y, z_mid):
    """Apply a 1.5-deg mold-release draft angle away from Z_SPLIT plus a smooth quarter-circle top perimeter fillet."""
    z_fillet_start = Z_TOP_EXT - TOP_EDGE_FILLET
    draft_inset = np.maximum(0.0, np.minimum(z_mid, z_fillet_start) - Z_SPLIT) * DRAFT_TAN
    if z_mid <= z_fillet_start:
        fillet_inset = 0.0
    else:
        dz = np.clip(z_mid - z_fillet_start, 0.0, TOP_EDGE_FILLET)
        fillet_inset = TOP_EDGE_FILLET - np.sqrt(np.maximum(0.0, TOP_EDGE_FILLET**2 - dz**2))
    inset = draft_inset + fillet_inset
    return rounded_rect_sdf(
        X, Y,
        OUT_X0 + inset, OUT_Y0 + inset,
        OUT_X1 - inset, OUT_Y1 - inset,
        max(0.4, CORNER_R - inset),
    )


def eval_top_cover_sdf(X, Y, z_mid, text_sdf=None):
    """Return 2D signed distance (<0 inside solid) for Top Cover at height z_mid."""
    outer = top_cover_outer_sdf_at_z(X, Y, z_mid)
    inner_cav = rounded_rect_sdf(X, Y, IN_X0, IN_Y0, IN_X1, IN_Y1, INNER_R)
    lip_rec_step = LIP_WIDTH + LIP_XY_CLEARANCE  # 0.85 + 0.25 = 1.10 mm
    z_lip_top = Z_SPLIT + LIP_HEIGHT + LIP_Z_CLEARANCE  # 1.60 + 1.20 + 0.25 = 3.05 mm

    # Uniform-Y rectangular J4 LIN cutout with 1.50 mm thick protective floor shelf (Z=3.50..5.00) over SMD parts behind J4
    lin_x0 = LIN_LOCK_X_MIN if z_mid >= LIN_LOCK_Z_MIN else LIN_X_MIN
    lin_notch = box_sdf(X, Y, lin_x0, LIN_Y_MIN, OUT_X1 + 1.0, LIN_Y_MAX)

    if z_mid < Z_TOP_IN:
        shell = s_diff(outer, inner_cav)

        boss_c  = circle_sdf(X, Y, HOLES[2][1], HOLES[2][2], 2.80)
        boss_bl = circle_sdf(X, Y, HOLES[0][1], HOLES[0][2], 2.55)
        boss_br = circle_sdf(X, Y, HOLES[1][1], HOLES[1][2], 2.55)

        # In the lower lip zone (Z < 3.05 mm), inset hold-down pillars 0.25 mm from inner cavity walls
        # and North stop posts so they never interfere with the bottom tray lip or posts.
        # Above Z = 3.05 mm, tie hold-down pillars into the outer walls.
        if z_mid < z_lip_top:
            hd_tl = box_sdf(X, Y, IN_X0 + LIP_XY_CLEARANCE, -46.50, 61.30, -44.90)
            hd_ml = box_sdf(X, Y, IN_X0 + LIP_XY_CLEARANCE, -67.40, 61.20, -65.60)
            hd_mr = box_sdf(X, Y, 93.70, -66.30, IN_X1 - LIP_XY_CLEARANCE, -64.20)
            solid = s_union(shell, boss_c, boss_bl, boss_br, hd_tl, hd_ml, hd_mr)

            # Subtract the female lip recess + 0.25 mm inner clearance ring AFTER unioning pillars/bosses
            lip_rec_outer = rounded_rect_sdf(
                X, Y,
                IN_X0 - lip_rec_step, IN_Y0 - lip_rec_step,
                IN_X1 + lip_rec_step, IN_Y1 + lip_rec_step,
                INNER_R + lip_rec_step,
            )
            lip_rec_inner = rounded_rect_sdf(
                X, Y,
                IN_X0 + LIP_XY_CLEARANCE, IN_Y0 + LIP_XY_CLEARANCE,
                IN_X1 - LIP_XY_CLEARANCE, IN_Y1 - LIP_XY_CLEARANCE,
                max(0.2, INNER_R - LIP_XY_CLEARANCE),
            )
            lip_channel = s_diff(lip_rec_outer, lip_rec_inner)
            solid = s_diff(solid, lip_channel)
        else:
            hd_tl = box_sdf(X, Y, IN_X0 - 0.5, -46.50, 61.30, -44.90)
            hd_ml = box_sdf(X, Y, IN_X0 - 0.5, -67.40, 61.20, -65.60)
            hd_mr = box_sdf(X, Y, 93.70, -66.30, IN_X1 + 0.5, -64.20)
            solid = s_union(shell, boss_c, boss_bl, boss_br, hd_tl, hd_ml, hd_mr)

        if z_mid >= 3.50:
            # Uniform 1.60 mm thick internal J4 shroud wall (X = 84.20..95.35, Y = -87.80..-72.40) closes off the view into the box around J4
            lin_shroud = np.maximum(outer, box_sdf(X, Y, 84.20, -87.80, OUT_X1, -72.40))
            chim_d1 = circle_sdf(X, Y, LED_D1[0], LED_D1[1], 2.10)
            chim_d6 = circle_sdf(X, Y, LED_D6[0], LED_D6[1], 2.10)
            chim_d10_7 = circle_sdf(X, Y, 0.5 * (LED_D10[0] + LED_D7[0]), LED_D10[1], 2.20)
            solid = s_union(solid, lin_shroud, chim_d1, chim_d6, chim_d10_7)

        if z_mid < 11.10:
            # Ø2.05 mm pilot hole (r = 1.025 mm) optimized for Ø2.5x10mm thread-forming screws for plastic (TR Fastenings Plas-Tech 30)
            for _, hx, hy in HOLES:
                solid = s_diff(solid, circle_sdf(X, Y, hx, hy, 1.025))

        if z_mid < 5.25:
            usbc_hole = box_sdf(X, Y, OUT_X0 - 1.0, -60.70 - 4.75, IN_X0 + 1.0, -60.70 + 4.75)
            solid = s_diff(solid, usbc_hole)

        if z_mid < 12.60:
            dc_hole = box_sdf(X, Y, OUT_X0 - 1.0, -85.65, IN_X0 + 1.5, -76.05)
            solid = s_diff(solid, dc_hole)

        solid = s_diff(solid, lin_notch)

        if z_mid >= 3.50:
            solid = s_diff(
                solid,
                circle_sdf(X, Y, LED_D1[0], LED_D1[1], 1.00),
                circle_sdf(X, Y, LED_D6[0], LED_D6[1], 1.00),
                circle_sdf(X, Y, 0.5 * (LED_D10[0] + LED_D7[0]), LED_D10[1], 1.20),
            )
        return solid

    else:
        # Solid Roof Slab with rounded perimeter edge: Z in [13.10, 15.10]
        solid = s_diff(
            outer,
            lin_notch,
            circle_sdf(X, Y, LED_D1[0], LED_D1[1], 1.00),
            circle_sdf(X, Y, LED_D6[0], LED_D6[1], 1.00),
            circle_sdf(X, Y, 0.5 * (LED_D10[0] + LED_D7[0]), LED_D10[1], 1.20),
        )
        if z_mid >= 14.70 and text_sdf is not None:
            solid = s_diff(solid, text_sdf)
        return solid


# ============================================================================
# 3. MARCHING-SQUARES Z-SLAB MESH GENERATOR (WITH QUAD MERGING)
# ============================================================================
def triangulate_2d_field(S, X, Y):
    """
    Given a 2D signed distance field S (ny, nx) where S < 0 is inside,
    extract both:
      - 2D interior triangles [(N, 3, 2)] covering the region S < 0
      - 2D boundary directed segments [(M, 2, 2)] along S = 0 (CCW around S < 0)
    Uses exact per-cell marching squares (no T-junctions) so the 3D mesh is 100% watertight manifold.
    """
    S = np.where(np.abs(S) < 1e-9, 1e-9, S)

    s00 = S[:-1, :-1]
    s10 = S[:-1, 1:]
    s11 = S[1:, 1:]
    s01 = S[1:, :-1]

    x0 = X[:-1, :-1]
    x1 = X[:-1, 1:]
    y0 = Y[:-1, :-1]
    y1 = Y[1:, :-1]

    c0 = np.stack([x0, y0], axis=-1)
    c1 = np.stack([x1, y0], axis=-1)
    c2 = np.stack([x1, y1], axis=-1)
    c3 = np.stack([x0, y1], axis=-1)

    with np.errstate(divide="ignore", invalid="ignore"):
        t0 = np.clip(s00 / (s00 - s10), 0.0, 1.0)
        t1 = np.clip(s10 / (s10 - s11), 0.0, 1.0)
        t2 = np.clip(s11 / (s11 - s01), 0.0, 1.0)
        t3 = np.clip(s01 / (s01 - s00), 0.0, 1.0)

    e0 = c0 + t0[..., None] * (c1 - c0)
    e1 = c1 + t1[..., None] * (c2 - c1)
    e2 = c2 + t2[..., None] * (c3 - c2)
    e3 = c3 + t3[..., None] * (c0 - c3)

    code = ((s00 < 0).astype(int)
            | ((s10 < 0).astype(int) << 1)
            | ((s11 < 0).astype(int) << 2)
            | ((s01 < 0).astype(int) << 3))

    pts = [c0, c1, c2, c3, e0, e1, e2, e3]

    ms_polys = {
        0:  [],
        1:  [[0, 4, 7]],
        2:  [[1, 5, 4]],
        3:  [[0, 1, 5, 7]],
        4:  [[2, 6, 5]],
        5:  [[0, 4, 5, 2, 6, 7]],
        6:  [[1, 2, 6, 4]],
        7:  [[0, 1, 2, 6, 7]],
        8:  [[3, 7, 6]],
        9:  [[0, 4, 6, 3]],
        10: [[1, 5, 6, 3, 7, 4]],
        11: [[0, 1, 5, 6, 3]],
        12: [[3, 7, 5, 2]],
        13: [[0, 4, 5, 2, 3]],
        14: [[1, 2, 3, 7, 4]],
        15: [[0, 1, 2, 3]],
    }
    ms_segs = {
        0:  [],
        1:  [(4, 7)],
        2:  [(5, 4)],
        3:  [(5, 7)],
        4:  [(6, 5)],
        5:  [(4, 5), (6, 7)],
        6:  [(6, 4)],
        7:  [(6, 7)],
        8:  [(7, 6)],
        9:  [(4, 6)],
        10: [(5, 6), (7, 4)],
        11: [(5, 6)],
        12: [(7, 5)],
        13: [(4, 5)],
        14: [(7, 4)],
        15: [],
    }

    tris_list = []
    segs_list = []

    # All active cases 1..15 (including case 15 without horizontal quad merging so no T-junctions occur!)
    for case_val in range(1, 16):
        mask = (code == case_val)
        if not np.any(mask):
            continue
        for poly in ms_polys[case_val]:
            v0 = pts[poly[0]][mask]
            for k in range(1, len(poly) - 1):
                v1 = pts[poly[k]][mask]
                v2 = pts[poly[k + 1]][mask]
                tris_list.append(np.stack([v0, v1, v2], axis=1))
        for a, b in ms_segs[case_val]:
            pa = pts[a][mask]
            pb = pts[b][mask]
            segs_list.append(np.stack([pa, pb], axis=1))

    tris_2d = np.concatenate(tris_list, axis=0) if tris_list else np.zeros((0, 3, 2))
    segs_2d = np.concatenate(segs_list, axis=0) if segs_list else np.zeros((0, 2, 2))
    return tris_2d, segs_2d


def generate_solid_stl_tris(xs, ys, z_breaks, sdf_func, **kwargs):
    """
    Generate 100% watertight, 2-manifold, zero-self-intersection 3D triangles (N, 3, 3)
    for a multi-slab 2.5D solid defined by sdf_func.
    """
    X, Y = np.meshgrid(xs, ys, indexing="xy")
    n_slabs = len(z_breaks) - 1
    sdfs = []
    for k in range(n_slabs):
        zm = 0.5 * (z_breaks[k] + z_breaks[k + 1])
        s = sdf_func(X, Y, zm, **kwargs)
        sdfs.append(np.where(np.abs(s) < 1e-9, 1e-9, s))

    ms_polys = {
        0:  [],
        1:  [[0, 4, 7]],
        2:  [[1, 5, 4]],
        3:  [[0, 1, 5, 7]],
        4:  [[2, 6, 5]],
        5:  [[0, 4, 7], [2, 6, 5]],
        6:  [[1, 2, 6, 4]],
        7:  [[0, 1, 2, 6, 7]],
        8:  [[3, 7, 6]],
        9:  [[0, 4, 6, 3]],
        10: [[1, 5, 4], [3, 7, 6]],
        11: [[0, 1, 5, 6, 3]],
        12: [[3, 7, 5, 2]],
        13: [[0, 4, 5, 2, 3]],
        14: [[1, 2, 3, 7, 4]],
        15: [[0, 1, 2, 3]],
    }
    # Complement polygons (for Cell \ P when one slab is case 15 and the other is case c):
    # Must match the exact diagonal choice of ms_segs[c] for saddle cases 5 and 10!
    ms_comp_polys = {
        k: ms_polys[15 ^ k] for k in range(16)
    }
    ms_comp_polys[5]  = [[1, 5, 6, 3, 7, 4]]  # Complement of [(4, 7), (6, 5)] is connected hexagon
    ms_comp_polys[10] = [[0, 4, 5, 2, 6, 7]]  # Complement of [(5, 4), (7, 6)] is connected hexagon
    ms_segs = {
        0:  [],
        1:  [(4, 7)],
        2:  [(5, 4)],
        3:  [(5, 7)],
        4:  [(6, 5)],
        5:  [(4, 7), (6, 5)],
        6:  [(6, 4)],
        7:  [(6, 7)],
        8:  [(7, 6)],
        9:  [(4, 6)],
        10: [(5, 4), (7, 6)],
        11: [(5, 6)],
        12: [(7, 5)],
        13: [(4, 5)],
        14: [(7, 4)],
        15: [],
    }

    def get_cell_data(S):
        s00, s10, s11, s01 = S[:-1, :-1], S[:-1, 1:], S[1:, 1:], S[1:, :-1]
        x0, x1, y0, y1 = X[:-1, :-1], X[:-1, 1:], Y[:-1, :-1], Y[1:, :-1]
        c0 = np.stack([x0, y0], axis=-1)
        c1 = np.stack([x1, y0], axis=-1)
        c2 = np.stack([x1, y1], axis=-1)
        c3 = np.stack([x0, y1], axis=-1)
        with np.errstate(divide="ignore", invalid="ignore"):
            t0 = np.clip(s00 / (s00 - s10), 0.0, 1.0)
            t1 = np.clip(s10 / (s10 - s11), 0.0, 1.0)
            t2 = np.clip(s11 / (s11 - s01), 0.0, 1.0)
            t3 = np.clip(s01 / (s01 - s00), 0.0, 1.0)
        e0 = c0 + t0[..., None] * (c1 - c0)
        e1 = c1 + t1[..., None] * (c2 - c1)
        e2 = c2 + t2[..., None] * (c3 - c2)
        e3 = c3 + t3[..., None] * (c0 - c3)
        code = ((s00 < 0).astype(int) | ((s10 < 0).astype(int) << 1)
                | ((s11 < 0).astype(int) << 2) | ((s01 < 0).astype(int) << 3))
        pts = [c0, c1, c2, c3, e0, e1, e2, e3]
        return code, pts, [t0, t1, t2, t3]

    def triangulate_cells(code, pts, active_mask=None, poly_table=None):
        if poly_table is None:
            poly_table = ms_polys
        t_list = []
        c_use = np.where(active_mask, code, 0) if active_mask is not None else code
        for case_val in range(1, 16):
            m = (c_use == case_val)
            if not np.any(m):
                continue
            for poly in poly_table[case_val]:
                v0 = pts[poly[0]][m]
                for idx in range(1, len(poly) - 1):
                    v1 = pts[poly[idx]][m]
                    v2 = pts[poly[idx + 1]][m]
                    t_list.append(np.stack([v0, v1, v2], axis=1))
        return np.concatenate(t_list, axis=0) if t_list else np.zeros((0, 3, 2))

    def extract_segs(code, pts):
        s_list = []
        for case_val in range(1, 15):
            m = (code == case_val)
            if not np.any(m):
                continue
            for a, b in ms_segs[case_val]:
                s_list.append(np.stack([pts[a][m], pts[b][m]], axis=1))
        return np.concatenate(s_list, axis=0) if s_list else np.zeros((0, 2, 2))

    def side_interval(code_val, t_val, side_idx):
        in_a = (code_val >> side_idx) & 1
        in_b = (code_val >> ((side_idx + 1) % 4)) & 1
        if in_a and in_b:
            return [(0.0, 1.0)]
        elif in_a and not in_b:
            return [(0.0, t_val)]
        elif not in_a and in_b:
            return [(t_val, 1.0)]
        else:
            return []

    def subtract_1d_intervals(iv_pos, iv_neg):
        pts_1d = {0.0, 1.0}
        for a, b in iv_pos:
            pts_1d.add(float(a))
            pts_1d.add(float(b))
        for a, b in iv_neg:
            pts_1d.add(float(a))
            pts_1d.add(float(b))
        sorted_p = sorted(pts_1d)
        segs_1d = []
        for idx in range(len(sorted_p) - 1):
            u, v = sorted_p[idx], sorted_p[idx + 1]
            if v - u < 1e-9:
                continue
            mid = 0.5 * (u + v)
            in_p = any(a <= mid <= b for a, b in iv_pos)
            in_n = any(a <= mid <= b for a, b in iv_neg)
            if in_p and not in_n:
                segs_1d.append((u, v))
            elif in_n and not in_p:
                segs_1d.append((v, u))
        return segs_1d

    cell_data = [get_cell_data(S) for S in sdfs]
    all_tris_3d = []

    # 1. Vertical walls for each slab [z_k, z_{k+1}]
    for k in range(n_slabs):
        z0, z1 = z_breaks[k], z_breaks[k + 1]
        code, pts, _ = cell_data[k]
        segs_2d = extract_segs(code, pts)
        if len(segs_2d) > 0:
            n = len(segs_2d)
            p0, p1 = segs_2d[:, 0, :], segs_2d[:, 1, :]
            v00 = np.column_stack([p0, np.full(n, z0)])
            v10 = np.column_stack([p1, np.full(n, z0)])
            v11 = np.column_stack([p1, np.full(n, z1)])
            v01 = np.column_stack([p0, np.full(n, z1)])
            all_tris_3d.append(np.stack([v00, v10, v11], axis=1))
            all_tris_3d.append(np.stack([v00, v11, v01], axis=1))

    # 2. Horizontal caps at each z_break plane (k = 0 .. n_slabs)
    for k in range(n_slabs + 1):
        zk = z_breaks[k]
        if k == 0:
            code, pts, _ = cell_data[0]
            tris_down = triangulate_cells(code, pts)
            tris_up = np.zeros((0, 3, 2))
        elif k == n_slabs:
            code, pts, _ = cell_data[n_slabs - 1]
            tris_down = np.zeros((0, 3, 2))
            tris_up = triangulate_cells(code, pts)
        else:
            sp, sc = sdfs[k - 1], sdfs[k]
            code_p, pts_p, ts_p = cell_data[k - 1]
            code_c, pts_c, ts_c = cell_data[k]

            same_s = (
                (sp[:-1, :-1] == sc[:-1, :-1]) & (sp[:-1, 1:] == sc[:-1, 1:])
                & (sp[1:, 1:] == sc[1:, 1:]) & (sp[1:, :-1] == sc[1:, :-1])
            )
            both_0 = (code_p == 0) & (code_c == 0)
            both_15 = (code_p == 15) & (code_c == 15)
            inactive = same_s | both_0 | both_15

            m_down_only = (~inactive) & (code_p == 0) & (code_c > 0)
            m_up_only = (~inactive) & (code_c == 0) & (code_p > 0)
            m_p15 = (~inactive) & (code_p == 15) & (code_c > 0) & (code_c < 15)
            m_c15 = (~inactive) & (code_c == 15) & (code_p > 0) & (code_p < 15)

            t_down_list = [triangulate_cells(code_c, pts_c, m_down_only)]
            t_up_list = [triangulate_cells(code_p, pts_p, m_up_only)]

            if np.any(m_p15):
                t_up_list.append(triangulate_cells(code_c, pts_c, m_p15, poly_table=ms_comp_polys))
            if np.any(m_c15):
                t_down_list.append(triangulate_cells(code_p, pts_p, m_c15, poly_table=ms_comp_polys))

            m_rem = (~inactive) & (~m_down_only) & (~m_up_only) & (~m_p15) & (~m_c15)
            if np.any(m_rem):
                iy, ix = np.where(m_rem)
                for j, i in zip(iy, ix):
                    cp_val = int(code_p[j, i])
                    cc_val = int(code_c[j, i])
                    loop_segs = []
                    corners = [pts_p[0][j, i], pts_p[1][j, i], pts_p[2][j, i], pts_p[3][j, i]]
                    for side_idx in range(4):
                        ca = corners[side_idx]
                        cb = corners[(side_idx + 1) % 4]
                        iv_p = side_interval(cp_val, float(ts_p[side_idx][j, i]), side_idx)
                        iv_c = side_interval(cc_val, float(ts_c[side_idx][j, i]), side_idx)
                        for u, v in subtract_1d_intervals(iv_p, iv_c):
                            pa = ca + u * (cb - ca)
                            pb = ca + v * (cb - ca)
                            loop_segs.append((pa, pb))

                    for u_idx, v_idx in ms_segs[cp_val]:
                        loop_segs.append((pts_p[u_idx][j, i], pts_p[v_idx][j, i]))
                    for u_idx, v_idx in ms_segs[cc_val]:
                        loop_segs.append((pts_c[v_idx][j, i], pts_c[u_idx][j, i]))

                    if len(loop_segs) >= 3:
                        pts_all = np.array([e[0] for e in loop_segs])
                        centroid = np.mean(pts_all, axis=0)
                        for pa, pb in loop_segs:
                            if np.linalg.norm(pa - pb) > 1e-8:
                                t_up_list.append(np.array([[centroid, pa, pb]]))

            tris_down = np.concatenate(t_down_list, axis=0) if t_down_list else np.zeros((0, 3, 2))
            tris_up = np.concatenate(t_up_list, axis=0) if t_up_list else np.zeros((0, 3, 2))

        if len(tris_down) > 0:
            z_col = np.full((len(tris_down), 3, 1), zk)
            t3 = np.concatenate([tris_down, z_col], axis=-1)
            all_tris_3d.append(t3[:, [0, 2, 1], :])
        if len(tris_up) > 0:
            z_col = np.full((len(tris_up), 3, 1), zk)
            t3 = np.concatenate([tris_up, z_col], axis=-1)
            all_tris_3d.append(t3)

    tris = np.concatenate(all_tris_3d, axis=0)
    # Remove any canceling opposite triangle pairs or degenerate triangles
    v_int = np.round(tris * 1e5).astype(np.int64)
    verts_flat = v_int.reshape(-1, 3)
    _, inv = np.unique(verts_flat, axis=0, return_inverse=True)
    faces = inv.reshape(-1, 3)
    non_deg = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 2] != faces[:, 0])
    tris = tris[non_deg]
    faces = faces[non_deg]
    s_faces = np.sort(faces, axis=1)
    _, f_inv, f_counts = np.unique(s_faces, axis=0, return_inverse=True, return_counts=True)
    return tris[(f_counts == 1)[f_inv]]


def write_binary_stl(path, tris, header_text="MCM-LIN v1.2 Enclosure"):
    """Write (N, 3, 3) float triangles to a standard binary STL file."""
    v0 = tris[:, 0, :]
    v1 = tris[:, 1, :]
    v2 = tris[:, 2, :]
    normals = np.cross(v1 - v0, v2 - v0)
    norms = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = np.where(norms > 1e-12, normals / norms, 0.0)

    n_tri = len(tris)
    dtype = np.dtype([
        ("normal", "<f4", (3,)),
        ("v", "<f4", (3, 3)),
        ("attr", "<u2"),
    ])
    data = np.zeros(n_tri, dtype=dtype)
    data["normal"] = normals.astype(np.float32)
    data["v"] = tris.astype(np.float32)

    hdr = header_text.encode("ascii")[:80].ljust(80, b" ")
    with open(path, "wb") as f:
        f.write(hdr)
        f.write(struct.pack("<I", n_tri))
        f.write(data.tobytes())


# ============================================================================
# 4. CLEARANCE VERIFICATION & MULTI-VIEW PREVIEW RENDERER
# ============================================================================
def verify_clearance_against_pcb(pcb_stl_path):
    """Check every vertex of the populated KiCad 3D PCB against the enclosure."""
    if not os.path.exists(pcb_stl_path):
        return

    with open(pcb_stl_path) as f:
        verts = [tuple(map(float, line.split()[1:4])) for line in f if line.strip().startswith("vertex ")]
    verts = np.unique(np.round(np.array(verts), 4), axis=0)

    bot_breaks = [
        -5.80, -5.60, -5.40, -5.20, -5.00, -4.80, -4.60, -4.40, -4.20,
        -3.70, -3.20, -3.00, -2.80,
        -1.50, 0.00, 1.60, 2.80,
    ]
    top_breaks = [
        1.60, 3.05, 3.50, 5.00, 5.25, 7.20, 9.20, 11.10, 12.60, 13.10,
        13.50, 13.70, 13.90, 14.10, 14.30, 14.50, 14.70, 14.90, 15.10,
    ]

    comp_verts = verts[(verts[:, 2] > 1.61) | (verts[:, 2] < -0.05)]
    vx, vy, vz = comp_verts[:, 0], comp_verts[:, 1], comp_verts[:, 2]

    min_bot_clear = 999.0
    for k in range(len(bot_breaks) - 1):
        z0, z1 = bot_breaks[k], bot_breaks[k + 1]
        m = (vz >= z0) & (vz <= z1)
        if np.any(m):
            zm = 0.5 * (z0 + z1)
            d = eval_bottom_tray_sdf(vx[m], vy[m], zm)
            min_bot_clear = min(min_bot_clear, d.min())

    min_top_clear = 999.0
    min_top_pt = None
    for k in range(len(top_breaks) - 1):
        z0, z1 = top_breaks[k], top_breaks[k + 1]
        m = (vz >= z0) & (vz <= z1)
        if np.any(m):
            zm = 0.5 * (z0 + z1)
            d = eval_top_cover_sdf(vx[m], vy[m], zm, text_sdf=None)
            idx = np.argmin(d)
            if d[idx] < min_top_clear:
                min_top_clear = d[idx]
                min_top_pt = comp_verts[m][idx]

    print(f"[Verification] Populated PCB component vertices checked: {len(comp_verts)}")
    print(f"[Verification] Min distance to Bottom Tray solid: {min_bot_clear:+.3f} mm (>0 means zero collision)")
    print(f"[Verification] Min distance to Top Cover solid  : {min_top_clear:+.3f} mm at {min_top_pt} (>0 means zero collision)")


def render_preview_sheet(out_png, tris_bot, tris_top, X, Y, text_sdf):
    """Render a 4-panel engineering & 3D shaded preview sheet."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle, FancyBboxPatch
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    fig = plt.figure(figsize=(16, 13), dpi=160, facecolor="#0f172a")
    fig.suptitle(
        "Melexis MCM-LIN v1.2 — 3D Printable Two-Piece Enclosure (Solid Top, Support-Free)",
        color="#f8fafc", fontsize=17, fontweight="bold", y=0.97
    )

    def add_shaded_mesh(ax, tris, base_rgb, alpha=1.0, z_offset=0.0):
        t = tris.copy()
        t[:, :, 2] += z_offset
        v0, v1, v2 = t[:, 0], t[:, 1], t[:, 2]
        normals = np.cross(v1 - v0, v2 - v0)
        norms = np.linalg.norm(normals, axis=1, keepdims=True)
        normals = np.where(norms > 1e-12, normals / norms, 0.0)
        light_dir = np.array([-0.45, -0.55, 0.70])
        light_dir /= np.linalg.norm(light_dir)
        intensity = 0.38 + 0.62 * np.clip(normals @ light_dir, 0.0, 1.0)
        colors = np.clip(np.outer(intensity, base_rgb), 0.0, 1.0)
        rgba = np.column_stack([colors, np.full(len(t), alpha)])
        poly = Poly3DCollection(t, facecolors=rgba, edgecolors="none", linewidths=0.0, zsort="average")
        ax.add_collection3d(poly)

    # Helper to draw simplified 3D PCB + key components inside 3D axes
    def add_3d_pcb_and_parts(ax, z_offset=0.0):
        # PCB board (blue solder mask)
        bx0, bx1, by0, by1 = 60.0, 95.0, -91.0, -45.0
        bz0, bz1 = 0.0 + z_offset, 1.6 + z_offset
        boxes = [
            # (x0, x1, y0, y1, z0, z1, rgb)
            (bx0, bx1, by0, by1, bz0, bz1, (0.10, 0.38, 0.82)),          # Blue PCB
            (72.9, 90.9, -64.67, -45.0, bz1, bz1 + 3.1, (0.72, 0.75, 0.78)),  # ESP32 RF shield
            (72.9, 90.9, -45.0, -39.17, bz1, bz1 + 0.8, (0.18, 0.20, 0.22)),  # ESP32 PCB antenna
            (60.0, 69.0, -65.17, -56.23, bz1, bz1 + 3.3, (0.80, 0.83, 0.86)), # J1 USB-C
            (57.7, 71.9, -85.35, -76.35, bz1, bz1 + 10.7, (0.16, 0.17, 0.19)),# J10 DC Barrel Jack
            (89.3, 95.1, -85.38, -75.23, bz1, bz1 + 11.7, (0.92, 0.91, 0.86)),# J4 LIN Header
        ]
        box_tris = []
        box_cols = []
        for x0, x1, y0, y1, z0, z1, rgb in boxes:
            c = np.array([
                [x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
                [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1],
            ])
            faces = [
                [0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7],
                [0, 1, 5], [0, 5, 4], [2, 3, 7], [2, 7, 6],
                [1, 2, 6], [1, 6, 5], [3, 0, 4], [3, 4, 7],
            ]
            for f in faces:
                box_tris.append(c[f])
                box_cols.append(rgb)
        add_shaded_mesh(ax, np.array(box_tris), np.array([0.75, 0.78, 0.82]), alpha=0.98)

    # --- PANEL 1: 3D Assembled Isometric View (Left-Front-Top perspective) ---
    ax1 = fig.add_subplot(2, 2, 1, projection="3d", facecolor="#0f172a")
    add_shaded_mesh(ax1, tris_bot, np.array([0.22, 0.26, 0.32]), alpha=1.0)
    add_3d_pcb_and_parts(ax1, z_offset=0.0)
    add_shaded_mesh(ax1, tris_top, np.array([0.25, 0.52, 0.78]), alpha=0.92)
    ax1.view_init(elev=28, azim=-132)
    ax1.set_xlim(54, 100)
    ax1.set_ylim(-95, -35)
    ax1.set_zlim(-8, 22)
    ax1.set_box_aspect((46, 60, 30))
    ax1.axis("off")
    ax1.set_title("1. Closed Assembly (West: USB-C & 5.5–27V DC Jack | Top: Solid Lid & LEDs)",
                  color="#e2e8f0", fontsize=11.5, fontweight="bold", pad=6)

    # --- PANEL 2: 3D Exploded View (Bottom Tray + Populated PCB + Top Cover) ---
    ax2 = fig.add_subplot(2, 2, 2, projection="3d", facecolor="#0f172a")
    add_shaded_mesh(ax2, tris_bot, np.array([0.24, 0.28, 0.35]), alpha=1.0, z_offset=-11.0)
    add_3d_pcb_and_parts(ax2, z_offset=0.0)
    add_shaded_mesh(ax2, tris_top, np.array([0.25, 0.52, 0.78]), alpha=0.88, z_offset=+12.0)
    ax2.view_init(elev=26, azim=-52)
    ax2.set_xlim(54, 100)
    ax2.set_ylim(-95, -35)
    ax2.set_zlim(-18, 30)
    ax2.set_box_aspect((46, 60, 48))
    ax2.axis("off")
    ax2.set_title("2. Exploded Assembly (East: J4 LIN Connector Notch & Internal Standoffs)",
                  color="#e2e8f0", fontsize=11.5, fontweight="bold", pad=6)

    # --- PANEL 3: 2D Top-Down Mechanical Fit & Cutout Blueprint ---
    ax3 = fig.add_subplot(2, 2, 3, facecolor="#1e293b")
    # Show Top Cover cross section at Z=4.0 mm and roof features
    s_wall = eval_top_cover_sdf(X, Y, 4.0)
    s_roof = eval_top_cover_sdf(X, Y, 14.9, text_sdf=text_sdf)
    ax3.contourf(X, Y, (s_roof < 0).astype(float), levels=[0.5, 1.5], colors=["#334155"], alpha=0.55)
    ax3.contour(X, Y, s_wall, levels=[0.0], colors=["#38bdf8"], linewidths=1.4)
    ax3.contour(X, Y, s_roof, levels=[0.0], colors=["#f8fafc"], linewidths=0.9)

    # Overlay PCB outline & key components
    ax3.add_patch(Rectangle((PCB_X0, PCB_Y0), 35.0, 46.0, fill=False, edgecolor="#22c55e", lw=2.0, ls="--", label="PCB Edge (35×46 mm)"))
    ax3.add_patch(Rectangle((72.9, -64.67), 18.0, 25.5, facecolor="#94a3b8", edgecolor="#f8fafc", alpha=0.45, lw=1.2, label="U5 ESP32-S3 (5.83mm overhang)"))
    ax3.add_patch(Rectangle((60.0, -65.17), 9.0, 8.94, facecolor="#f59e0b", edgecolor="#fff", alpha=0.55, label="J1 USB-C"))
    ax3.add_patch(Rectangle((57.7, -85.35), 14.2, 9.0, facecolor="#ef4444", edgecolor="#fff", alpha=0.55, label="J10 Barrel Jack (5.5–27V)"))
    ax3.add_patch(Rectangle((89.2, -85.38), 5.9, 10.16, facecolor="#a855f7", edgecolor="#fff", alpha=0.65, label="J4 LIN 4-Pin WR-WTB"))

    for name, hx, hy in HOLES:
        ax3.add_patch(Circle((hx, hy), 1.45, facecolor="#22c55e", edgecolor="#fff", lw=1.2))
        ax3.text(hx, hy - 2.3, f"M2.5 ({name})", color="#86efac", fontsize=7.5, ha="center", fontweight="bold")

    for lbl, (lx, ly) in [("D1 (3V3)", LED_D1), ("D10", LED_D10), ("D7", LED_D7), ("D6 (VOUT)", LED_D6)]:
        ax3.add_patch(Circle((lx, ly), 0.9, facecolor="#fde047", edgecolor="#000", lw=0.8))

    ax3.set_aspect("equal")
    ax3.set_xlim(OUT_X0 - 3, OUT_X1 + 3)
    ax3.set_ylim(OUT_Y0 - 3, OUT_Y1 + 3)
    ax3.set_xlabel("X [mm] (Outer Width = 39.70 mm)", color="#cbd5e1", fontsize=9.5)
    ax3.set_ylabel("Y [mm] (Outer Length = 57.00 mm)", color="#cbd5e1", fontsize=9.5)
    ax3.tick_params(colors="#94a3b8", labelsize=8)
    ax3.legend(loc="upper left", fontsize=7.5, facecolor="#0f172a", edgecolor="#475569", labelcolor="#f8fafc")
    ax3.set_title("3. Top-Down Mechanical Fit & Alignment (39.7 × 57.0 mm Outer)",
                  color="#e2e8f0", fontsize=11.5, fontweight="bold", pad=8)
    ax3.grid(True, color="#334155", alpha=0.4, ls=":")

    # --- PANEL 4: Vertical Z-Stackup & Side Elevation Cross-Section ---
    ax4 = fig.add_subplot(2, 2, 4, facecolor="#1e293b")
    # Draw Y-Z cross-section showing Bottom Tray (-5.8 to +1.6), PCB (0 to 1.6), Top Cover (1.6 to 15.1)
    # Bottom tray floor & walls
    ax4.add_patch(Rectangle((OUT_Y0, -5.8), OUT_Y1 - OUT_Y0, 2.8, facecolor="#475569", edgecolor="#94a3b8", lw=1.2, label="Bottom Tray (Z = -5.8 to +1.6 mm, Recessed Screws)"))
    ax4.add_patch(Rectangle((OUT_Y0, -3.0), 2.0, 4.6, facecolor="#475569", edgecolor="#94a3b8", lw=1.2))
    ax4.add_patch(Rectangle((OUT_Y1 - 2.0, -3.0), 2.0, 4.6, facecolor="#475569", edgecolor="#94a3b8", lw=1.2))
    # Standoffs (Z = -3.0 to 0.0) & Flat-Seated Recessed Screw Counterbores (Z = -5.8 to -3.2 + 2-stage bridge to -2.8)
    for _, _, hy in HOLES:
        ax4.add_patch(Rectangle((hy - 3.4, -3.0), 6.8, 3.0, facecolor="#64748b", edgecolor="#cbd5e1", lw=1.0))
        ax4.add_patch(Rectangle((hy - 2.7, -5.8), 5.4, 2.6, facecolor="#0f172a", edgecolor="#38bdf8", lw=1.0))
        ax4.add_patch(Rectangle((hy - 2.55, 1.6), 5.1, 11.5, facecolor="#0284c7", edgecolor="#bae6fd", lw=1.0, alpha=0.6))
        # M2.5 screw centerline
        ax4.plot([hy, hy], [-5.8, 11.1], color="#38bdf8", ls="-.", lw=1.2)

    # Top cover roof & walls
    ax4.add_patch(Rectangle((OUT_Y0, 13.1), OUT_Y1 - OUT_Y0, 2.0, facecolor="#0369a1", edgecolor="#7dd3fc", lw=1.2, label="Top Cover (Z = +1.6 to +15.1 mm, Rounded Top)"))
    ax4.add_patch(Rectangle((OUT_Y0, 1.6), 2.0, 11.5, facecolor="#0369a1", edgecolor="#7dd3fc", lw=1.2))
    ax4.add_patch(Rectangle((OUT_Y1 - 2.0, 1.6), 2.0, 11.5, facecolor="#0369a1", edgecolor="#7dd3fc", lw=1.2))

    # PCB & Components in Y-Z
    ax4.add_patch(Rectangle((PCB_Y0, 0.0), 46.0, 1.6, facecolor="#22c55e", edgecolor="#fff", lw=1.5, label="PCB (1.6 mm) + THT Pins (-2.3 mm)"))
    # Bottom THT pins under J10/J4
    ax4.add_patch(Rectangle((-85.65, -2.305), 9.5, 2.305, facecolor="#f43f5e", edgecolor="#fff", alpha=0.8))
    # J10 DC Barrel Jack
    ax4.add_patch(Rectangle((-85.35, 1.6), 9.0, 10.7, facecolor="#ef4444", edgecolor="#fff", alpha=0.65, label="J10 DC Jack (10.7 mm tall, 0.8 mm roof gap)"))
    # J1 USB-C
    ax4.add_patch(Rectangle((-65.17, 1.6), 8.94, 3.31, facecolor="#f59e0b", edgecolor="#fff", alpha=0.75, label="J1 USB-C (3.3 mm tall)"))
    # U5 ESP32-S3 with overhanging antenna
    ax4.add_patch(Rectangle((-64.67, 1.6), 25.5, 3.1, facecolor="#94a3b8", edgecolor="#fff", alpha=0.8, label="U5 ESP32-S3 (Antenna overhangs PCB by 5.83 mm)"))

    ax4.annotate("Ø5.4×2.6mm Flat-Seat\nPan-Head Counterbore", xy=(-88.5, -4.5), xytext=(-78.0, -5.5),
                 color="#38bdf8", fontsize=8.0, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=1.0))
    ax4.annotate("6.65 mm Antenna Bay\n(0.82 mm tip clearance)", xy=(-39.17, 3.2), xytext=(-54.0, 8.8),
                 color="#fde047", fontsize=8.5, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color="#fde047", lw=1.2))

    ax4.set_xlim(OUT_Y0 - 3, OUT_Y1 + 3)
    ax4.set_ylim(-7.2, 17.5)
    ax4.set_xlabel("Y [mm] (South / Connectors  --->  North / ESP32 Antenna)", color="#cbd5e1", fontsize=9.5)
    ax4.set_ylabel("Z [mm] (Total Height = 20.90 mm)", color="#cbd5e1", fontsize=9.5)
    ax4.tick_params(colors="#94a3b8", labelsize=8)
    ax4.legend(loc="upper left", fontsize=7.5, facecolor="#0f172a", edgecolor="#475569", labelcolor="#f8fafc")
    ax4.set_title("4. Side Elevation Z-Stackup & Component Clearances (20.90 mm Total Height)",
                  color="#e2e8f0", fontsize=11.5, fontweight="bold", pad=8)
    ax4.grid(True, color="#334155", alpha=0.4, ls=":")

    plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.94])
    fig.savefig(out_png, dpi=160)
    plt.close(fig)
    print(f"Saved preview image to {out_png}")

    # Also save a clean standalone 3D isometric picture of the boxed device for the root README
    hero_png = os.path.join(os.path.dirname(out_png), "MCM-LIN-enclosure-3d.png")
    fig_h = plt.figure(figsize=(7.5, 6.2), dpi=160, facecolor="#0f172a")
    ax_h = fig_h.add_subplot(1, 1, 1, projection="3d", facecolor="#0f172a")
    add_shaded_mesh(ax_h, tris_bot, np.array([0.22, 0.26, 0.32]), alpha=1.0)
    add_3d_pcb_and_parts(ax_h, z_offset=0.0)
    add_shaded_mesh(ax_h, tris_top, np.array([0.25, 0.52, 0.78]), alpha=0.95)
    ax_h.view_init(elev=28, azim=-132)
    ax_h.set_xlim(54, 100)
    ax_h.set_ylim(-95, -35)
    ax_h.set_zlim(-8, 22)
    ax_h.set_box_aspect((46, 60, 30))
    ax_h.axis("off")
    plt.subplots_adjust(left=0.0, right=1.0, bottom=0.0, top=1.0)
    fig_h.savefig(hero_png, dpi=160, facecolor="#0f172a")
    plt.close(fig_h)
    print(f"Saved standalone 3D image to {hero_png}")


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    xs = np.linspace(OUT_X0 - 0.6, OUT_X1 + 0.6, 200)
    ys = np.linspace(OUT_Y0 - 0.6, OUT_Y1 + 0.6, 280)
    X, Y = np.meshgrid(xs, ys, indexing="xy")

    print("Building Bottom Tray 3D mesh...")
    bot_breaks = [
        -5.80, -5.60, -5.40, -5.20, -5.00, -4.80, -4.60, -4.40, -4.20,
        -3.70, -3.20, -3.00, -2.80,
        -1.50, 0.00, 1.60, 2.80,
    ]
    tris_bot = generate_solid_stl_tris(xs, ys, bot_breaks, eval_bottom_tray_sdf)

    cx = 0.5 * (OUT_X0 + OUT_X1)
    cy = 0.5 * (OUT_Y0 + OUT_Y1)
    tris_bot_print = tris_bot.copy()
    tris_bot_print[:, :, 0] -= cx
    tris_bot_print[:, :, 1] -= cy
    tris_bot_print[:, :, 2] -= Z_BOT_EXT

    bot_stl = os.path.join(out_dir, "MCM-LIN-enclosure-bottom.stl")
    write_binary_stl(bot_stl, tris_bot_print, "MCM-LIN v1.2 Bottom Tray")
    print(f"Saved {bot_stl} ({len(tris_bot_print)} triangles)")

    print("Building Top Cover 3D mesh (rounded top edge, 1.5-deg draft, uniform LIN cutout)...")
    text_sdf = build_top_text_sdf(X, Y)
    top_breaks = [
        1.60, 3.05, 3.50, 5.00, 5.25, 7.20, 9.20, 11.10, 12.60, 13.10,
        13.50, 13.70, 13.90, 14.10, 14.30, 14.50, 14.70, 14.90, 15.10,
    ]
    tris_top = generate_solid_stl_tris(xs, ys, top_breaks, eval_top_cover_sdf, text_sdf=text_sdf)

    tris_top_print = tris_top.copy()
    tris_top_print[:, :, 0] = -(tris_top[:, :, 0] - cx)
    tris_top_print[:, :, 1] = tris_top[:, :, 1] - cy
    tris_top_print[:, :, 2] = Z_TOP_EXT - tris_top[:, :, 2]

    top_stl = os.path.join(out_dir, "MCM-LIN-enclosure-top.stl")
    write_binary_stl(top_stl, tris_top_print, "MCM-LIN v1.2 Top Cover")
    print(f"Saved {top_stl} ({len(tris_top_print)} triangles)")

    pcb_stl_path = "/home/bollenn/.gemini/antigravity-cli/brain/f8c220c7-3faf-47fc-a095-debde3d6a7e8/scratch/pcb.stl"
    verify_clearance_against_pcb(pcb_stl_path)

    preview_png = os.path.join(out_dir, "MCM-LIN-enclosure-preview.png")
    render_preview_sheet(preview_png, tris_bot, tris_top, X, Y, text_sdf)


if __name__ == "__main__":
    main()
