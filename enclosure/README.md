# MCM-LIN v1.2 — 3D Printable Enclosure

This directory contains a custom two-piece, support-free 3D-printable enclosure designed for the **Melexis Compact Master LIN (MCM-LIN v1.2)** PCB.

![MCM-LIN Enclosure Preview](MCM-LIN-enclosure-preview.png)

## Files Included

| File | Description |
| :--- | :--- |
| `MCM-LIN-enclosure-bottom.stl` | **Bottom Tray** — pre-oriented flat on the `Z = 0` print bed (`39.7 × 57.0 × 8.6 mm`) with `1.5°` mold-release draft and recessed `Ø5.4 mm` flat-seat screw counterbores. |
| `MCM-LIN-enclosure-top.stl` | **Top Cover (Rounded Top Roof)** — pre-oriented upside-down on the `Z = 0` print bed (`39.7 × 57.0 × 13.5 mm`) with `1.5°` mold-release draft for support-free printing. |
| `MCM-LIN-enclosure-3d.png` | **3D Isometric Render** — standalone 3D view of the assembled boxed device. |
| `mcm_lin_enclosure.scad` | Parametric **OpenSCAD** source model (supports switching between `plastech_2p5`, `self_tap`, and `heat_insert` M2.5 bosses, `draft_angle_deg`, wall thickness, and tolerances). |
| `generate_enclosure.py` | Standalone Python generator that builds the binary STL meshes, verifies 3D clearances against the KiCad 3D PCB model, and renders the preview sheet and 3D image. |

---

## Key Design Features

* **Compact Benchtop Footprint with `1.5°` Mold-Release Draft**: **`39.7 mm (W) × 57.0 mm (L) × 20.9 mm (H)`** at the `Z = 1.60 mm` parting line (`2.0 mm` wall/roof thickness, `2.8 mm` base floor, `3.2 mm` vertical corner radius, **`1.5°` continuous exterior sidewall draft angle** tapering away from the parting line for clean mold ejection, and matching **`1.6 mm` rounded top and bottom perimeter edges**).
* **Overhanging ESP32-S3 Antenna Bay**: Extends the internal cavity **`6.65 mm`** past the top PCB edge to enclose and protect the `5.83 mm` overhanging `ESP32-S3-WROOM-1` (`U5`) PCB antenna with `0.82 mm` tip clearance and zero nearby metal fasteners.
* **PCB-Level Split Line with Interlocking Lip & Shrouded J4 Pocket**:
  * Splitting the shell at the PCB top surface (`Z = 1.60 mm`) allows the populated PCB to drop straight into the **Bottom Tray** onto `3.0 mm` standoffs (`0.70 mm` clearance below the longest through-hole solder joints on `J10` and `J4`).
  * The **Top Cover** drops straight over the board with clean U-shaped cutouts for the **USB-C receptacle (`J1`)** and **5.5–27 V DC Barrel Jack (`J10`)**, plus a **uniform-width rectangular cutout** (`Y = -86.20..-74.50 mm`) for the vertical **4-pin WR-WTB LIN connector (`J4`)** featuring a **`1.50 mm` thick protective horizontal shelf (`Z = 3.50..5.00 mm`)** over the SMD capacitor and board behind `J4` (`X = 85.80..88.80 mm`), `3.50 mm` of lock-release clearance above `Z = 5.00 mm` (`X = 85.80..97.35 mm`), and a `1.60 mm` **internal shroud wall** (`X = 84.20..85.80 mm`, `Z = 3.50..13.10 mm`) so the connector pocket is completely enclosed and you cannot see or touch the PCB components inside.
* **Recessed Flat-Seat Screw Counterbores + Minimal-Material Support Standoffs**:
  * Uses the three existing `Ø2.9 mm` PCB mounting holes (`Bottom-Left`, `Bottom-Right`, and `Center`) with **recessed `Ø5.40 × 2.60 mm` flat-seat counterbores** (plus a 2-stage `0.20 mm` sequential bridge above the flat bearing shelf for 100% support-free FDM & SLS/MJF 3D printing) on the underside of the Bottom Tray so the flat-underside pan-head screws (`Ø4.4 × 1.7 mm` head) clamp squarely against a flat shelf and sit completely sunk `0.90 mm` below the bottom exterior surface.
  * Uses compact **Bottom Tray edge-support standoffs and two short north stop posts** (optimized for minimal material and easy powder removal in SLS/MJF sintering) paired with **Top Cover hold-down pillars** along the unpopulated upper-left, mid-left, and mid-right PCB margins so the top of the board cannot flex when plugging in a USB-C cable.
* **Collimated Status LED Viewing Ports & Debossed Top Markings**:
  * Three round top viewing ports aligned with `D1` (`PWR` + IEC power symbol), `D10` & `D7` (single shared `Ø2.40 mm` round `STAT` viewing port centered over the red & green status LEDs), and `D6` (`VOUT` indicator next to `J4`), backed by internal light-baffle chimneys extending down to `0.8 mm` above the 0603 LED lenses to prevent cross-bleed.
  * Crisp `0.40 mm` deep debossed top labels for all connectors (`USB`, `VIN`, `LIN`) and LEDs (`PWR`, `STAT`, `VOUT`).

---

## Recommended 3D Print Settings

* **Material**: **PETG**, **ASA**, or **ABS** recommended for lab/automotive environments (**PLA** is also fine for standard indoor bench use).
* **Layer Height**: `0.20 mm` (`0.16 mm` optional for extra-crisp top text).
* **Nozzle**: `0.40 mm` standard.
* **Walls / Perimeters**: `3` perimeters (`1.2 mm`).
* **Top / Bottom Solid Layers**: `5` layers (`1.0 mm`).
* **Infill**: `20%–25%` Gyroid or Grid.
* **Supports**: **None required** (both STL files are already oriented in their optimal support-free print orientation).

---

## Hardware & Assembly

### Required Fasteners
* **3× `Ø2.5 × 10 mm` Pan-Head Thread-Forming Screws for Plastic** (e.g. **TR Fastenings `TR00032221-103` / `2.510PRST30`**, **Farnell `5116767`**) — thread directly into the `Ø2.05 mm` pilot bores in the Top Cover (`fastener_mode = "plastech_2p5"`).
* *(Alternative)* **3× `M2.5 × 10 mm` Pan-Head or Socket-Head Machine Screws** (e.g. **Farnell `2770695`** or **RS `529-689`**; set `fastener_mode = "self_tap"` in `mcm_lin_enclosure.scad` for `Ø2.25 mm` bores, or `fastener_mode = "heat_insert"` for `Ø3.50 mm` brass insert bores).
* *(Optional)* **4× short lengths (`~11.5 mm`) of `1.75 mm` clear 3D printer filament** pressed into the `D1` / `D6` / `D10` / `D7` top cover holes as flush light pipes.

### Assembly Steps
1. Place the populated **MCM-LIN v1.2 PCB** straight down into the **Bottom Tray**, aligning the 3 mounting holes with the `3.0 mm` standoffs and resting the upper PCB edges on the corner cradle ledges.
2. Lower the **Top Cover** straight down over the PCB until the perimeter alignment lip seats flush.
3. Insert the **3× Ø2.5 × 10 mm screws** from the underside of the Bottom Tray through the standoffs and tighten snugly into the Top Cover bosses until the pan heads seat flat inside the counterbores (do not over-torque into plastic).
