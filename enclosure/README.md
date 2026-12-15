# MCM-LIN v1.2 — 3D Printable Enclosure

This directory contains a custom two-piece, support-free 3D-printable enclosure designed for the **Melexis Compact Master LIN (MCM-LIN v1.2)** PCB.

![MCM-LIN Enclosure Preview](MCM-LIN-enclosure-preview.png)

## Files Included

| File | Description |
| :--- | :--- |
| `MCM-LIN-enclosure-bottom.stl` | **Bottom Tray** — pre-oriented flat on the `Z = 0` print bed (`39.7 × 57.0 × 8.6 mm`) with recessed `Ø5.4 mm` M2.5 screw counterbores. |
| `MCM-LIN-enclosure-top.stl` | **Top Cover (Rounded Top Roof)** — pre-oriented upside-down on the `Z = 0` print bed (`39.7 × 57.0 × 13.5 mm`) for support-free printing. |
| `mcm_lin_enclosure.scad` | Parametric **OpenSCAD** source model (supports switching between `self_tap` and `heat_insert` M2.5 bosses, wall thickness, and tolerances). |
| `generate_enclosure.py` | Standalone Python generator that builds the binary STL meshes, verifies 3D clearances against the KiCad 3D PCB model, and renders the preview sheet. |

---

## Key Design Features

* **Compact Benchtop Footprint**: **`39.7 mm (W) × 57.0 mm (L) × 20.9 mm (H)`** (`2.0 mm` wall/roof thickness, `2.8 mm` base floor, `3.2 mm` vertical corner radius, and **`1.6 mm` rounded top perimeter edge**).
* **Overhanging ESP32-S3 Antenna Bay**: Extends the internal cavity **`6.65 mm`** past the top PCB edge to enclose and protect the `5.83 mm` overhanging `ESP32-S3-WROOM-1` (`U5`) PCB antenna with `0.82 mm` tip clearance and zero nearby metal fasteners.
* **PCB-Level Split Line with Interlocking Lip**:
  * Splitting the shell at the PCB top surface (`Z = 1.60 mm`) allows the populated PCB to drop straight into the **Bottom Tray** onto `3.0 mm` standoffs (`0.70 mm` clearance below the longest through-hole solder joints on `J10` and `J4`).
  * The **Top Cover** drops straight over the board with U-shaped cutouts for the **USB-C receptacle (`J1`)** (including an external `12.6 × 6.5 × 1.1 mm` plug-overmold relief) and **5.5–27 V DC Barrel Jack (`J10`)**, plus an **expanded top-right cutout and East finger-pinch recess** for the vertical **4-pin WR-WTB LIN connector (`J4`)** so the friction-lock release tab is easily accessible to extract the cable.
* **Recessed M2.5 Screw Counterbores + Anti-Flex Edge Supports**:
  * Uses the three existing `Ø2.9 mm` PCB mounting holes (`Bottom-Left`, `Bottom-Right`, and `Center`) with **recessed `Ø5.40 × 2.60 mm` counterbores** (plus a `45°` self-supporting conical transition for support-free 3D printing) on the underside of the Bottom Tray so M2.5 screw heads sit completely sunk below the bottom surface.
  * Adds dedicated **Bottom Tray support ledges and north stop ribs** (all extending solidly down to the base floor) and matching **Top Cover hold-down pillars** along the unpopulated upper-left, mid-left, and mid-right PCB margins so the top of the board cannot flex when plugging in a USB-C cable.
* **Collimated Status LED Viewing Ports**:
  * Four top viewing ports aligned with `D1` (`+3.3V`), `D10` (`LED2`), `D7` (`LED1`), and `D6` (`VOUT`), backed by internal light-baffle chimneys extending down to `0.8 mm` above the 0603 LED lenses to prevent cross-bleed.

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
* **3× `M2.5 × 12 mm` socket-head or pan-head machine screws** (thread directly into the `Ø2.25 mm` self-tapping bores in the Top Cover; if using brass M2.5 heat-set inserts, set `fastener_mode = "heat_insert"` in `mcm_lin_enclosure.scad` for `Ø3.50 mm` bores).
* *(Optional)* **4× short lengths (`~11.5 mm`) of `1.75 mm` clear 3D printer filament** pressed into the `D1` / `D6` / `D10` / `D7` top cover holes as flush light pipes.

### Assembly Steps
1. Place the populated **MCM-LIN v1.2 PCB** straight down into the **Bottom Tray**, aligning the 3 mounting holes with the `3.0 mm` standoffs and resting the upper PCB edges on the corner cradle ledges.
2. Lower the **Top Cover** straight down over the PCB until the perimeter alignment lip seats flush.
3. Insert the **3× M2.5 × 12 mm screws** from the underside of the Bottom Tray through the standoffs and tighten snugly into the Top Cover bosses (do not over-torque into plastic).
