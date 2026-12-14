# Robot Hardware Reference: the NW-300 Picker

## Overview

The NW-300 is Northwind's autonomous mobile picker for warehouse aisles. It carries up to 60 kilograms on its lift and reaches shelves up to 2.4 meters high. Top speed is 1.8 meters per second in open areas and 0.8 meters per second in aisles shared with people.

## Sensors

Navigation uses two 2D lidars, front and rear, plus a downward-facing depth camera that detects pallets and objects on the floor. A ring of bump sensors stops the robot within 50 milliseconds of contact. The lift arm has a load cell that rejects any pick heavier than 60 kilograms.

## Battery and charging

The battery is a 48-volt lithium iron phosphate pack. A full charge gives about 9 hours of typical picking work. Robots return to a dock on their own when the charge falls to 20 percent, and a full charge from 20 percent takes 75 minutes.

Battery packs are rated for 3,000 full cycles. A pack is replaced when its measured capacity drops below 80 percent of the original, which on average happens after about four years of two-shift operation.

## Maintenance schedule

Every 500 operating hours: clean lidar windows, inspect drive wheels for wear, and check the lift chain tension.

Every 2,000 operating hours: replace the drive wheel treads and recalibrate the load cell.

Wheel treads are part number NW-WT-112. Lidar window replacement kits are part number NW-LW-040.

## Error codes

E-4127: lidar timeout during docking. Usually caused by a dirty lidar window or reflective tape near the dock.

E-2210: load cell out of range. Recalibrate the load cell; if the error returns, replace the load cell.

E-3301: drive motor overcurrent. Check the wheels for debris such as shrink wrap wound around the axle.
