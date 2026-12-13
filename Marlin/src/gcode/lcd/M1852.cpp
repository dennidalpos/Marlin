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
#include "../queue.h"
#include "../../MarlinCore.h"
#include "../../module/planner.h"
#include "../../lcd/marlinui.h"
#include "../../lcd/menu/menu_item.h"

static char q5_prompt_msg[32];
static bool q5_prompt_cancel;

static void q5_prompt_screen() {
  MenuItem_confirm::select_screen(
    GET_TEXT_F(MSG_BUTTON_CONTINUE), GET_TEXT_F(MSG_BUTTON_CANCEL),
    []{ marlin.user_resume(); },
    []{ q5_prompt_cancel = true; marlin.user_resume(); },
    F(Q5_MENU_TITLE), q5_prompt_msg
  );
}

/**
 * M1852 <message>: Continue / Cancel prompt on the display. FLSUN Q5 fork.
 *
 * Waits for moves to finish, shows the message with Continue and Cancel, and waits.
 * Continue (or M108) goes on with the next command. Cancel replaces the rest of the
 * running wizard with Q5_WIZARD_ABORT (heaters off, job timer stopped).
 */
void GcodeSuite::M1852() {
  planner.synchronize();

  strncpy(q5_prompt_msg, parser.string_arg ?: "", sizeof(q5_prompt_msg) - 1);   // Last byte stays 0
  q5_prompt_cancel = false;

  ui.selection = true;                        // Continue preselected for encoder UIs
  ui.goto_screen(q5_prompt_screen);
  marlin.wait_for_user_response(0, true);     // Keep the steppers on while the probe is handled
  ui.return_to_status();

  if (q5_prompt_cancel) queue.inject(F(Q5_WIZARD_ABORT));
}

#endif // Q5_CALIBRATION_MENU
