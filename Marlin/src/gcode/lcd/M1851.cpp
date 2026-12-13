/**
 * Marlin 3D Printer Firmware
 * Copyright (c) 2026 MarlinFirmware [https://github.com/MarlinFirmware/Marlin]
 *
 * Based on Sprinter and grbl.
 * Copyright (c) 2011 Camiel Gubbels / Erik van der Zalm
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <https://www.gnu.org/licenses/>.
 *
 */

#include "../../inc/MarlinConfig.h"

#if ENABLED(Q5_CALIBRATION_MENU)

#include "../gcode.h"
#include "../../module/planner.h"
#include "../../lcd/marlinui.h"
#include "../../lcd/menu/menu.h"

/**
 * M1851: Open the nozzle height (probe Z offset) -/+ screen. FLSUN Q5 fork.
 *
 * Waits for moves to finish, then shows the -/+ screen. OK asks whether to save:
 * Yes runs Q5_ZOFFSET_SAVE_GCODE, No turns the bed off. Both return to the status screen.
 */
void GcodeSuite::M1851() {
  planner.synchronize();
  ui.goto_screen(lcd_babystep_zoffset_save);
}

#endif // Q5_CALIBRATION_MENU
