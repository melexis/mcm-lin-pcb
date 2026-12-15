// ============================================================================
// Melexis Compact Master LIN (MCM-LIN v1.2) — 3D Printable Enclosure
// Parametric OpenSCAD Model (Bottom Tray + Solid Top Cover)
//
// Coordinates match KiCad 3D export origin (PCB Top-Left = [60.0, -45.0, 0.0])
// when `center_for_printing = false`. When `center_for_printing = true`
// (default), parts are centered and oriented flat on the Z=0 build plate
// for 100% support-free FDM/SLA 3D printing.
// ============================================================================

/* [Render Selection] */
// Which part(s) to render: "print_plate" (both ready to print), "bottom", "top", "assembly"
part = "print_plate"; // ["print_plate", "bottom", "top", "assembly"]

// Fastener type in top cover bosses: "self_tap" (Ø2.25mm for M2.5 screws) or "heat_insert" (Ø3.5mm for M2.5 inserts)
fastener_mode = "self_tap"; // ["self_tap", "heat_insert"]

/* [PCB Reference Dimensions (mm) - Do Not Modify for v1.2] */
pcb_x0 = 60.00;
pcb_x1 = 95.00;   // 35.00 mm width
pcb_y0 = -91.00;  // Bottom (South) edge
pcb_y1 = -45.00;  // Top (North) edge (46.00 mm length)
pcb_z_bot = 0.00;
pcb_z_top = 1.60;

// Mounting holes (3x Ø2.90 mm for M2.5 screws)
hole_bl = [62.50, -88.50];
hole_br = [92.50, -88.50];
hole_c  = [77.50, -68.50];

// Key Component Coordinates
esp32_y_max = -39.168; // Overhangs top edge (-45.0) by 5.832 mm
usbc_y_center = -60.70;
usbc_width = 9.50;     // 8.94 mm body + clearance
usbc_z_top = 5.20;     // 4.91 mm body + clearance

dc_jack_y_min = -85.65;
dc_jack_y_max = -76.05; // 9.00 mm body + 0.30 mm clearance per side
dc_jack_z_top = 12.60;  // 12.30 mm body + 0.30 mm clearance

lin_hdr_x_min = 87.80;  // 1.50 mm clearance West of J4 body (89.30 mm)
lin_hdr_y_min = -86.20; // Expanded 0.50 mm South for easy plug insertion/extraction
lin_hdr_y_max = -74.50; // Expanded 0.40 mm North for easy plug insertion/extraction
lin_latch_finger_y0 = -87.20; // East wall finger recess South bound (13.20 mm wide)
lin_latch_finger_y1 = -74.00; // East wall finger recess North bound
lin_latch_finger_z0 = 5.00;   // Finger access cutout starts 3.40 mm above PCB split

// Status LEDs (0603 SMD, top at Z=2.70 mm)
led_d1  = [65.573, -46.293]; // +3.3V (Red)
led_d10 = [92.574, -46.800]; // LED2 (Red)
led_d7  = [94.100, -46.800]; // LED1 (Green)
led_d6  = [93.125, -73.700]; // VOUT (Green)

/* [Enclosure Parameters (mm)] */
pcb_xy_clearance = 0.35;
north_antenna_ext = 6.65; // Clears 5.83 mm ESP32 antenna overhang by 0.82 mm
wall_thickness = 2.00;
floor_thickness = 2.80;   // 2.80 mm base floor for recessed M2.5 screw heads
roof_thickness = 2.00;
standoff_height = 3.00;   // Clears -2.31 mm THT pins by 0.69 mm
internal_top_height = 11.50; // Z=1.60 to Z=13.10 mm (clears 12.30 mm DC jack)
corner_radius = 3.20;
top_edge_fillet = 1.60;   // Rounded top perimeter edge radius on Top Cover
screw_cbore_d = 5.40;     // Ø5.40 mm counterbore for M2.5 socket/pan/countersunk heads
screw_cbore_depth = 2.60; // 2.60 mm counterbore depth + 1.30 mm 45-deg print-friendly cone (3.90 mm total recess)
lip_height = 1.20;
lip_width = 0.85;
lip_clearance = 0.25; // 0.25 mm per side (0.50 mm total XY clearance for Ultimaker S3 FDM fit)
lip_z_clearance = 0.25;

// Derived Enclosure Bounds in KiCad Frame
in_x0 = pcb_x0 - pcb_xy_clearance;                 // 59.65
in_x1 = pcb_x1 + pcb_xy_clearance;                 // 95.35
in_y0 = pcb_y0 - pcb_xy_clearance;                 // -91.35
in_y1 = pcb_y1 + north_antenna_ext;                // -38.35

out_x0 = in_x0 - wall_thickness;                   // 57.65 (flush with DC jack at 57.70)
out_x1 = in_x1 + wall_thickness;                   // 97.35 (width = 39.70 mm)
out_y0 = in_y0 - wall_thickness;                   // -93.35
out_y1 = in_y1 + wall_thickness;                   // -36.35 (length = 57.00 mm)

z_bot_ext = pcb_z_bot - standoff_height - floor_thickness; // -5.80
z_split   = pcb_z_top;                                     // +1.60
z_top_in  = pcb_z_top + internal_top_height;               // +13.10
z_top_ext = z_top_in + roof_thickness;                     // +15.10 (total H = 20.90 mm)

$fn = 64;

// Helper: 2D Rounded Rectangle from [x0, y0] to [x1, y1]
module rounded_rect_2d(x0, y0, x1, y1, r) {
    hull() {
        translate([x0 + r, y0 + r]) circle(r = r);
        translate([x1 - r, y0 + r]) circle(r = r);
        translate([x1 - r, y1 - r]) circle(r = r);
        translate([x0 + r, y1 - r]) circle(r = r);
    }
}

// Helper: 3D Rounded Box with filleted top edge (radius r_top along top perimeter)
module top_rounded_outer_shell(x0, y0, x1, y1, z0, z1, r_xy, r_top) {
    hull() {
        // Lower section up to z1 - r_top
        translate([0, 0, z0])
            linear_extrude(height = (z1 - r_top) - z0)
                rounded_rect_2d(x0, y0, x1, y1, r_xy);
        // Rounded top cap via vertical slices (quarter-circle profile)
        steps = 8;
        for (i = [1 : steps]) {
            theta = (i / steps) * 90;
            dz = r_top * sin(theta);
            inset = r_top * (1 - cos(theta));
            translate([0, 0, z1 - r_top + dz - 0.02])
                linear_extrude(height = 0.02)
                    rounded_rect_2d(x0 + inset, y0 + inset, x1 - inset, y1 - inset, max(0.2, r_xy - inset));
        }
    }
}

// ============================================================================
// BOTTOM TRAY (Z = -5.80 to +1.60 mm + interlocking lip, Recessed M2.5 Screw Holes)
// ============================================================================
module bottom_tray() {
    difference() {
        union() {
            // 1. Main outer shell from z_bot_ext (-5.80) to z_split (+1.60)
            translate([0, 0, z_bot_ext])
                linear_extrude(height = z_split - z_bot_ext)
                    rounded_rect_2d(out_x0, out_y0, out_x1, out_y1, corner_radius);

            // 2. Inner interlocking alignment lip (Z = +1.60 to +2.80) along North & South walls
            translate([0, 0, z_split])
                linear_extrude(height = lip_height)
                    difference() {
                        rounded_rect_2d(in_x0 - lip_width, in_y0 - lip_width, in_x1 + lip_width, in_y1 + lip_width, max(0.5, corner_radius - wall_thickness + lip_width));
                        rounded_rect_2d(in_x0, in_y0, in_x1, in_y1, max(0.2, corner_radius - wall_thickness));
                        // Clearances at West/East connector zones
                        translate([out_x0 - 1, usbc_y_center - 7, 0]) square([10, 14]);
                        translate([out_x0 - 1, dc_jack_y_min - 1, 0]) square([10, dc_jack_y_max - dc_jack_y_min + 2]);
                        translate([lin_hdr_x_min - 0.5, lin_latch_finger_y0 - 0.5, 0]) square([12, lin_latch_finger_y1 - lin_latch_finger_y0 + 1]);
                    }
        }

        // Subtract main interior cavity above floor (Z = -3.00 to +3.00)
        translate([0, 0, pcb_z_bot - standoff_height])
            linear_extrude(height = standoff_height + (z_split - pcb_z_bot) + lip_height + 1.0)
                rounded_rect_2d(in_x0, in_y0, in_x1, in_y1, max(0.2, corner_radius - wall_thickness));

        // Subtract USB-C overmold relief notch on West outer wall if overlapping split
        translate([out_x0 - 0.5, usbc_y_center - 6.3, pcb_z_top - 0.4])
            cube([1.1 + 0.5, 12.6, 8.0]);
    }

    // 3. Add Standoffs, Anti-Flex Corner Ledges, and PCB Cradle Walls inside cavity
    difference() {
        union() {
            // 3x M2.5 Standoff Pillars (Z = -3.00 to 0.00, Ø6.80 mm base to surround recessed screw counterbore)
            for (pt = [hole_bl, hole_br, hole_c]) {
                translate([pt[0], pt[1], pcb_z_bot - standoff_height])
                    cylinder(d1 = 6.80, d2 = 5.80, h = standoff_height);
            }

            // Corner gussets tying BL and BR standoffs to walls (Z = -3.00 to 0.00)
            translate([in_x0, in_y0, pcb_z_bot - standoff_height])
                cube([hole_bl[0] - in_x0 + 1.5, hole_bl[1] - in_y0 + 1.5, standoff_height]);
            translate([hole_br[0] - 1.5, in_y0, pcb_z_bot - standoff_height])
                cube([in_x1 - (hole_br[0] - 1.5), hole_br[1] - in_y0 + 1.5, standoff_height]);

            // Anti-flex PCB support ledges under Top-Left, Mid-Left, and Top-Right edges (Z = -3.00 to 0.00)
            // Top-Left corner & upper-left edge
            translate([in_x0, -54.50, pcb_z_bot - standoff_height])
                cube([(pcb_x0 + 1.20) - in_x0, (-44.65) - (-54.50), standoff_height]);
            // Top-Left North edge tab (X = 60.0 to 68.0, Y = -45.35 to -43.80)
            translate([pcb_x0, pcb_y1 - 1.20, pcb_z_bot - standoff_height])
                cube([8.00, 1.55, standoff_height]);
            // Mid-Left edge between USB-C and DC Jack
            translate([in_x0, -74.50, pcb_z_bot - standoff_height])
                cube([(pcb_x0 + 1.20) - in_x0, (-66.00) - (-74.50), standoff_height]);
            // Top-Right corner & upper-right edge
            translate([pcb_x1 - 1.20, -66.50, pcb_z_bot - standoff_height])
                cube([in_x1 - (pcb_x1 - 1.20), (-44.65) - (-66.50), standoff_height]);

            // North PCB stop rib (Z = -3.00 to +1.60) extending all the way down to the base floor
            translate([in_x0, pcb_y1 + pcb_xy_clearance, pcb_z_bot - standoff_height])
                cube([(72.40 - in_x0), 1.60, standoff_height + (pcb_z_top - pcb_z_bot)]);
            translate([91.40, pcb_y1 + pcb_xy_clearance, pcb_z_bot - standoff_height])
                cube([(in_x1 - 91.40), 1.60, standoff_height + (pcb_z_top - pcb_z_bot)]);
        }

        // Subtract M2.5 screw clearance holes (Ø2.80 mm) straight through base and standoffs
        for (pt = [hole_bl, hole_br, hole_c]) {
            translate([pt[0], pt[1], z_bot_ext - 0.1])
                cylinder(d = 2.80, h = standoff_height + floor_thickness + 0.5);
        }
    }
}

module bottom_tray_complete() {
    cbore_taper_h = (screw_cbore_d - 2.80) / 2; // 1.30 mm 45-deg self-supporting cone for FDM printing
    difference() {
        bottom_tray();
        for (pt = [hole_bl, hole_br, hole_c]) {
            // 1. Through hole Ø2.80 mm all the way through the base floor and standoff
            translate([pt[0], pt[1], z_bot_ext - 0.1])
                cylinder(d = 2.80, h = standoff_height + floor_thickness + 1.0);
            // 2. Recessed counterbore (Ø5.40 mm x 2.60 mm deep from bottom exterior) so screw heads sit completely flush/sunk
            translate([pt[0], pt[1], z_bot_ext - 0.1])
                cylinder(d = screw_cbore_d, h = screw_cbore_depth + 0.1);
            // 3. 45-degree conical transition above counterbore (Z = -3.20 to -1.90) — prints cleanly without supports and fits countersunk/pan/socket screws
            translate([pt[0], pt[1], z_bot_ext + screw_cbore_depth - 0.01])
                cylinder(d1 = screw_cbore_d, d2 = 2.80, h = cbore_taper_h + 0.02);
        }
    }
}

// ============================================================================
// TOP COVER (Z = +1.60 to +15.10 mm, Rounded Top Perimeter, Expanded LIN Access)
// ============================================================================
module top_cover_complete() {
    boss_bore_d = (fastener_mode == "heat_insert") ? 3.50 : 2.25;
    lip_rec_step = lip_width + lip_clearance; // 0.85 + 0.25 = 1.10 mm
    in_r = max(0.2, corner_radius - wall_thickness);

    difference() {
        union() {
            // 1. Main outer shell from z_split (+1.60) to z_top_ext (+15.10) with rounded top perimeter
            difference() {
                top_rounded_outer_shell(out_x0, out_y0, out_x1, out_y1, z_split, z_top_ext, corner_radius, top_edge_fillet);

                // Main interior cavity (Z = +1.60 to +13.10)
                translate([0, 0, z_split - 0.1])
                    linear_extrude(height = internal_top_height + 0.1)
                        rounded_rect_2d(in_x0, in_y0, in_x1, in_y1, in_r);
            }

            // 2. 3x Top M2.5 Screw Bosses (Z = +1.60 to +13.10) clamping PCB
            // Center Boss (Ø5.60 mm)
            translate([hole_c[0], hole_c[1], z_split])
                cylinder(d = 5.60, h = internal_top_height);
            // Bottom-Left & Bottom-Right Bosses (Ø5.10 mm to clear J10 & J4 by >0.55 mm)
            for (pt = [hole_bl, hole_br]) {
                translate([pt[0], pt[1], z_split])
                    cylinder(d = 5.10, h = internal_top_height);
            }
            // Corner gussets to South/Side walls (start above lip_height + lip_z_clearance so they never collide with bottom lip)
            translate([in_x0, in_y0, z_split + lip_height + lip_z_clearance])
                cube([hole_bl[0] - in_x0 + 1.2, (-86.00) - in_y0, internal_top_height - (lip_height + lip_z_clearance)]);
            translate([hole_br[0] - 1.2, in_y0, z_split + lip_height + lip_z_clearance])
                cube([in_x1 - (hole_br[0] - 1.2), (-86.00) - in_y0, internal_top_height - (lip_height + lip_z_clearance)]);

            // 3. Anti-Flex Top Hold-Down Pillars pressing on clear PCB edge zones (Z = +1.60 to +13.10)
            // Inset 0.25 mm from inner cavity walls & North stop rib so they freely clear the bottom tray walls and lip
            // Top-Left corner hold-down (X = 59.90..61.30, Y = -46.50..-44.90)
            translate([in_x0 + lip_clearance, -46.50, z_split])
                cube([61.30 - (in_x0 + lip_clearance), (-44.90) - (-46.50), internal_top_height]);
            // Tie Top-Left hold-down to West wall above lip zone (Z = +3.05 to +13.10)
            translate([in_x0, -46.50, z_split + lip_height + lip_z_clearance])
                cube([61.30 - in_x0, (-44.90) - (-46.50), internal_top_height - (lip_height + lip_z_clearance)]);

            // Mid-Left hold-down between USB-C and DC Jack (X = 59.90..61.20, Y = -67.40..-65.60)
            translate([in_x0 + lip_clearance, -67.40, z_split])
                cube([61.20 - (in_x0 + lip_clearance), (-65.60) - (-67.40), internal_top_height]);
            translate([in_x0, -67.40, z_split + lip_height + lip_z_clearance])
                cube([61.20 - in_x0, (-65.60) - (-67.40), internal_top_height - (lip_height + lip_z_clearance)]);

            // Mid-Right hold-down at FID4 clear zone (X = 93.70..95.10, Y = -66.30..-64.20)
            translate([93.70, -66.30, z_split])
                cube([(in_x1 - lip_clearance) - 93.70, (-64.20) - (-66.30), internal_top_height]);
            translate([93.70, -66.30, z_split + lip_height + lip_z_clearance])
                cube([in_x1 - 93.70, (-64.20) - (-66.30), internal_top_height - (lip_height + lip_z_clearance)]);

            // 4. Downward LED Light-Baffle Chimneys (Z = +3.50 to +13.10)
            translate([led_d1[0], led_d1[1], 3.50])
                cylinder(d = 4.20, h = z_top_in - 3.50);
            translate([led_d6[0], led_d6[1], 3.50])
                cylinder(d = 4.20, h = z_top_in - 3.50);
            // Dual chimney block for D10 & D7
            translate([led_d10[0] - 1.30, led_d10[1] - 1.50, 3.50])
                cube([(led_d7[0] - led_d10[0]) + 2.60, 3.00, z_top_in - 3.50]);
        }

        // --- CUTOUTS IN TOP COVER ---
        // 0. Female interlocking lip recess (Z = +1.60 to +3.05) + 0.25 mm inner wall clearance band
        // Subtracted AFTER internal pillars/gussets so nothing can block the bottom tray lip or side ribs!
        translate([0, 0, z_split - 0.05])
            linear_extrude(height = lip_height + lip_z_clearance + 0.05)
                difference() {
                    rounded_rect_2d(
                        in_x0 - lip_rec_step,
                        in_y0 - lip_rec_step,
                        in_x1 + lip_rec_step,
                        in_y1 + lip_rec_step,
                        in_r + lip_rec_step
                    );
                    rounded_rect_2d(
                        in_x0 + lip_clearance,
                        in_y0 + lip_clearance,
                        in_x1 - lip_clearance,
                        in_y1 - lip_clearance,
                        max(0.2, in_r - lip_clearance)
                    );
                }
        // A. M2.5 Screw Bores in the 3 Bosses (depth 9.5 mm from Z = 1.60 to 11.10)
        for (pt = [hole_bl, hole_br, hole_c]) {
            translate([pt[0], pt[1], z_split - 0.1])
                cylinder(d = boss_bore_d, h = 9.60);
        }

        // B. J1 USB-C Opening (West Wall, Y = -60.70, Z = 1.60 to 5.25)
        translate([out_x0 - 1.0, usbc_y_center - usbc_width/2, z_split - 0.1])
            cube([wall_thickness + 2.5, usbc_width, usbc_z_top - z_split + 0.15]);
        // External USB-C cable overmold recess (12.6 x 6.8 mm, 1.1 mm deep)
        translate([out_x0 - 0.5, usbc_y_center - 6.30, z_split - 0.1])
            cube([1.10 + 0.5, 12.60, 6.50 - z_split + 0.1]);

        // C. J10 DC Barrel Jack U-Cutout (West Wall, Y = -85.65 to -76.05, Z = 1.60 to 12.60)
        translate([out_x0 - 1.0, dc_jack_y_min, z_split - 0.1])
            cube([wall_thickness + 3.0, dc_jack_y_max - dc_jack_y_min, dc_jack_z_top - z_split + 0.1]);

        // D. J4 4-Pin Vertical LIN Header Notch (East Edge + Roof Window + Finger Access Recess)
        // Opens East wall (for overhanging friction lock latch) and Top roof above J4
        translate([lin_hdr_x_min, lin_hdr_y_min, z_split - 0.1])
            cube([out_x1 - lin_hdr_x_min + 1.0, lin_hdr_y_max - lin_hdr_y_min, z_top_ext - z_split + 1.0]);
        // Wide East-wall finger-access recess (Z = 5.00 to top) so the WR-WTB friction lock tab on the East side is easy to pinch and release
        translate([91.20, lin_latch_finger_y0, lin_latch_finger_z0])
            cube([out_x1 - 91.20 + 1.0, lin_latch_finger_y1 - lin_latch_finger_y0, z_top_ext - lin_latch_finger_z0 + 1.0]);
        // Extra West roof finger relief above Z = 8.00 mm (X = 85.80..lin_hdr_x_min) for gripping the mating plug body
        translate([85.80, lin_hdr_y_min, 8.00])
            cube([out_x1 - 85.80 + 1.0, lin_hdr_y_max - lin_hdr_y_min, z_top_ext - 8.00 + 1.0]);

        // E. 4x Status LED Viewing Holes (through roof Z = 3.40 to 15.20)
        translate([led_d1[0], led_d1[1], 3.40])
            cylinder(d = 2.00, h = z_top_ext - 3.00);
        translate([led_d6[0], led_d6[1], 3.40])
            cylinder(d = 2.00, h = z_top_ext - 3.00);
        // Separate 1.05 x 1.80 mm slots for D10 (LED2) and D7 (LED1) with 0.48 mm light-blocking septum
        translate([led_d10[0] - 0.525, led_d10[1] - 0.90, 3.40])
            cube([1.05, 1.80, z_top_ext - 3.00]);
        translate([led_d7[0] - 0.525, led_d7[1] - 0.90, 3.40])
            cube([1.05, 1.80, z_top_ext - 3.00]);
    }
}

// ============================================================================
// RENDER DISPATCH
// ============================================================================
cx = (out_x0 + out_x1) / 2;
cy = (out_y0 + out_y1) / 2;

if (part == "bottom") {
    translate([-cx, -cy, -z_bot_ext])
        bottom_tray_complete();
} else if (part == "top") {
    // Flipped 180 deg around Y so the flat solid roof sits on Z=0 print bed (support-free!)
    translate([0, -cy, z_top_ext])
        rotate([0, 180, 0])
            translate([-cx, 0, 0])
                top_cover_complete();
} else if (part == "print_plate") {
    // Both parts laid out side-by-side on Z=0 build plate
    translate([-24, -cy, -z_bot_ext])
        translate([-cx, 0, 0])
            bottom_tray_complete();
    translate([24, -cy, z_top_ext])
        rotate([0, 180, 0])
            translate([-cx, 0, 0])
                top_cover_complete();
} else if (part == "assembly") {
    color("#2b303a") bottom_tray_complete();
    color("#3d5a80", 0.85) top_cover_complete();
}
