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
#include "../../sd/cardreader.h"

static char q5_prompt_msg[32];
static bool q5_prompt_waiting, q5_prompt_cancel;

bool q5_prompt_open() { return q5_prompt_waiting; }

static void q5_prompt_screen() {
  MenuItem_confirm::select_screen(
    GET_TEXT_F(MSG_BUTTON_CONTINUE), GET_TEXT_F(MSG_BUTTON_CANCEL),
    []{ q5_prompt_waiting = false; },
    []{ q5_prompt_cancel = true; q5_prompt_waiting = false; },
    F(Q5_MENU_TITLE), q5_prompt_msg
  );
}

/**
 * M1852 [!]<message>: Continue / Cancel prompt on the display. FLSUN Q5 fork.
 *
 * Waits for moves to finish, shows the message with Continue and Cancel, and waits.
 * Continue goes on with the next command. Cancel replaces the rest of the running
 * wizard with Q5_WIZARD_ABORT (heaters off, job timer stopped). M108 from the host
 * is the same as Continue, unless the message starts with '!' (not shown): then only
 * the display can confirm. Used where the clip-on probe must be removed, as the nozzle
 * would crush it. An abort (M524, "Interrompi taratura") closes any prompt.
 *
 * It does not use marlin.wait_for_user: while that is set, the Color UI turns any
 * touch into a plain click (Continue) and the Cancel button is never seen.
 * For M108 it uses the heating wait flag instead, cleared again on the way out.
 */
void GcodeSuite::M1852() {
  planner.synchronize();
  if (q5_abort_pending()) return;             // Stopped while waiting for the moves: no prompt

  const char *msg = parser.string_arg ?: "";
  const bool display_only = *msg == '!';      // M108 can't confirm this one
  if (display_only) ++msg;
  strncpy(q5_prompt_msg, msg, sizeof(q5_prompt_msg) - 1);   // Last byte stays 0
  q5_prompt_cancel = false;
  q5_prompt_waiting = true;
  marlin.heatup_start();                      // Cleared by M108

  ui.selection = false;                       // Encoder UIs: Cancel preselected
  ui.goto_screen(q5_prompt_screen);

  KEEPALIVE_STATE(PAUSED_FOR_USER);
  while (q5_prompt_waiting) {
    // Print aborted, with no wizard running: the main loop does the rest
    if (TERN0(HAS_MEDIA, card.flag.abort_sd_printing) && !q5_wizard_running()) break;
    if (!marlin.is_heating()) {               // M108 or abort
      if (!display_only || q5_abort_pending()) break;
      marlin.heatup_start();                  // Ignore M108
    }
    if (ui.currentScreen != q5_prompt_screen) ui.goto_screen(q5_prompt_screen); // Keep the prompt up
    marlin.idle(true);                        // Keep the steppers on while the probe is handled
  }
  q5_prompt_waiting = false;
  marlin.heatup_done();
  ui.return_to_status();

  if (q5_prompt_cancel) q5_inject(F(Q5_WIZARD_ABORT), true);
}

#endif // Q5_CALIBRATION_MENU
