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

//
// FLSUN Q5 fork: "Funzioni Q5" menu (Q5_CALIBRATION_MENU)
//
// << Main menu
//   Tarature automatiche >   Numbered wizards (Q5_AUTO_<N>_DESC / _GCODE in Configuration_adv.h)
//   Tarature manuali >       Numbered screens to set each calibration by hand
//   Sblocca motori           M84 X Y Z, with confirmation
//

#include "../../inc/MarlinConfigPre.h"

#if ALL(HAS_MARLINUI_MENU, Q5_CALIBRATION_MENU)

#include "menu_item.h"
#include "../../MarlinCore.h"
#include "../../gcode/queue.h"
#include "../../module/planner.h"
#include "../../module/delta.h"
#include "../../module/settings.h"
#include "../../sd/cardreader.h"
#include "../../feature/bedlevel/bedlevel.h"

void menu_advanced_temperature();   // menu_advanced.cpp

// The Q5 script injected last. Other injected commands are not a wizard: Pause, for one,
// leaves "M24" queued while it waits, and Stop must then abort the print as usual.
static const char *q5_script_start, *q5_script_end;    // PROGMEM
static bool q5_script_is_abort;

// A Q5 script still has commands to run. Injecting another one would replace them.
bool q5_wizard_running() {
  const char * const p = queue.injected_commands_P;
  return p && q5_script_start && p >= q5_script_start && p <= q5_script_end;
}

// Abort commands are queued and wait for the command in progress to end
bool q5_abort_pending() {
  return q5_script_is_abort && q5_script_start && queue.injected_commands_P == q5_script_start;
}

// Inject a Q5 script (wizard or abort commands), replacing any injected commands still queued
void q5_inject(FSTR_P const fgcode, const bool is_abort/*=false*/) {
  q5_script_start = FTOP(fgcode);
  q5_script_end = q5_script_start + strlen_P(q5_script_start);
  q5_script_is_abort = is_abort;
  queue.inject(fgcode);
}

// Replace the rest of the running script with Q5_WIZARD_ABORT. M303, M190 and M109 stop at
// once (as with M108), G33 and G29 P1 after the current point and M1853 within a
// second (q5_abort_pending). Also called for M524 from a host, which can be repeated: abort
// commands already queued or running go on, they don't start over.
void q5_abort_wizard() {
  if (!q5_wizard_running()) return ui.return_to_status();   // Already over: nothing to stop
  if (!q5_script_is_abort) {
    q5_inject(F(Q5_WIZARD_ABORT), true);
    ui.set_status(F("Interruzione in corso..."));
  }
  marlin.end_waiting();
  ui.return_to_status();
}

// Queue a script and follow it on the status screen. Never over a running one, nor while a stopped
// print waits for a long command to end: its G28XY would run after the script, over the -/+ screen.
static void q5_run(FSTR_P const fgcode) {
  if (TERN0(HAS_MEDIA, card.flag.abort_sd_printing))
    ui.set_status(F("Arresto in corso, riprova"));
  else if (!q5_wizard_running())
    q5_inject(fgcode);
  ui.return_to_status();
}

static void q5_no_mesh(FSTR_P const fmsg) {
  ui.set_status(fmsg);
  ui.return_to_status();
}

// Items that need a mesh only start with a mesh slot in use. After M502 none is: edits can't be
// saved, and slot 0 still holds the old mesh, measured with other settings. The delta values
// are the defaults too, so point to the full flow and not just to a new mesh.
static void q5_run_with_mesh(FSTR_P const fgcode) {
  if (bedlevel.storage_slot < 0) return q5_no_mesh(F("Nessuna mesh: fai 2 Completo"));
  q5_run(fgcode);
}

#if (defined(Q5_AUTO_1_DESC) && defined(Q5_AUTO_1_GCODE)) || (defined(Q5_AUTO_3_DESC) && defined(Q5_AUTO_3_GCODE))
  // Flows that reload the mesh in slot 0 (G29 L0) also need a valid one there. The quick flow
  // re-tilts it (G29 J) and saves it again: without one it would save a plane from 3 points.
  // Check the slot, not the mesh in use. Slots have no checksum, so also refuse absurd heights.
  static void q5_run_with_saved_mesh(FSTR_P const fgcode) {
    bed_mesh_t saved;
    GRID_LOOP(x, y) saved[x][y] = NAN;    // Stays invalid if the slot can't be read
    settings.load_mesh(0, &saved);
    if (bedlevel.storage_slot >= 0)       // With no slot in use q5_run_with_mesh() shows its own message
      GRID_LOOP(x, y) if (!(ABS(saved[x][y]) < 10.0f)) return q5_no_mesh(F("Nessuna mesh: fai prima 4 Mesh"));
    q5_run_with_mesh(fgcode);
  }
#endif

// Delta geometry. Unlike the stock screen, a change keeps the mesh (recalc only): small
// corrections stay usable, after a large one redo the mesh.
static void menu_q5_delta() {
  START_MENU();
  BACK_ITEM_F(F("Tarature manuali"));
  EDIT_ITEM(float52sign, MSG_DELTA_HEIGHT, &delta_height, delta_height - 10, delta_height + 10, recalc_delta_settings);
  #define Q5_EDIT_ENDSTOP_ADJ(LABEL,N) EDIT_ITEM_F(float43, F(LABEL), &delta_endstop_adj.N, -5, 0, recalc_delta_settings)
  Q5_EDIT_ENDSTOP_ADJ("Ex", a);
  Q5_EDIT_ENDSTOP_ADJ("Ey", b);
  Q5_EDIT_ENDSTOP_ADJ("Ez", c);
  EDIT_ITEM(float52sign, MSG_DELTA_RADIUS, &delta_radius, delta_radius - 5, delta_radius + 5, recalc_delta_settings);
  #define Q5_EDIT_ANGLE_TRIM(LABEL,N) EDIT_ITEM_F(float43, F(LABEL), &delta_tower_angle_trim.N, -5, 5, recalc_delta_settings)
  Q5_EDIT_ANGLE_TRIM("Tx", a);
  Q5_EDIT_ANGLE_TRIM("Ty", b);
  Q5_EDIT_ANGLE_TRIM("Tz", c);
  EDIT_ITEM(float52sign, MSG_DELTA_DIAG_ROD, &delta_diagonal_rod, delta_diagonal_rod - 5, delta_diagonal_rod + 5, recalc_delta_settings);
  END_MENU();
}

// Save the mesh to slot 0 only when a valid mesh is loaded (not after M502 or a reset mesh)
static void q5_save_mesh() {
  if (bedlevel.storage_slot < 0 || !bedlevel.mesh_is_valid()) {
    ui.set_status(F("Nessuna mesh valida: non salvata"));
    return ui.return_to_status();
  }
  q5_run(F("G29 S0\nM500\nM117 Mesh salvata"));
}

/**
 * Tarature automatiche: each wizard starts with an M1852 prompt (Continue / Cancel),
 * so no extra confirmation is needed here.
 */
static void menu_q5_auto() {
  START_MENU();
  BACK_ITEM_F(F(Q5_MENU_TITLE));
  #define Q5_AUTO_ITEM(N) ACTION_ITEM_F(F(Q5_AUTO_##N##_DESC), []{ q5_run(F(Q5_AUTO_##N##_GCODE)); })
  #if defined(Q5_AUTO_1_DESC) && defined(Q5_AUTO_1_GCODE)
    ACTION_ITEM_F(F(Q5_AUTO_1_DESC), []{ q5_run_with_saved_mesh(F(Q5_AUTO_1_GCODE)); });
  #endif
  #if defined(Q5_AUTO_2_DESC) && defined(Q5_AUTO_2_GCODE)
    Q5_AUTO_ITEM(2);
  #endif
  #if defined(Q5_AUTO_3_DESC) && defined(Q5_AUTO_3_GCODE)
    ACTION_ITEM_F(F(Q5_AUTO_3_DESC), []{ q5_run_with_saved_mesh(F(Q5_AUTO_3_GCODE)); });
  #endif
  #if defined(Q5_AUTO_4_DESC) && defined(Q5_AUTO_4_GCODE)
    Q5_AUTO_ITEM(4);
  #endif
  #if defined(Q5_AUTO_5_DESC) && defined(Q5_AUTO_5_GCODE)
    Q5_AUTO_ITEM(5);
  #endif
  #if defined(Q5_AUTO_6_DESC) && defined(Q5_AUTO_6_GCODE)
    Q5_AUTO_ITEM(6);
  #endif
  #if defined(Q5_AUTO_7_DESC) && defined(Q5_AUTO_7_GCODE)
    Q5_AUTO_ITEM(7);
  #endif
  #if defined(Q5_AUTO_8_DESC) && defined(Q5_AUTO_8_GCODE)
    Q5_AUTO_ITEM(8);
  #endif
  #if defined(Q5_AUTO_9_DESC) && defined(Q5_AUTO_9_GCODE)
    ACTION_ITEM_F(F(Q5_AUTO_9_DESC), []{ q5_run_with_mesh(F(Q5_AUTO_9_GCODE)); });
  #endif
  END_MENU();
}

/**
 * Tarature manuali: values change in RAM, "Salva impostazioni" stores them (M500),
 * "Annulla modifiche" reloads the saved ones (M501).
 */
static void menu_q5_manual() {
  START_MENU();
  BACK_ITEM_F(F(Q5_MENU_TITLE));

  // Delta geometry (M665 H R L, M666 X Y Z, tower angles)
  SUBMENU_F(F("1 Delta: parametri"), menu_q5_delta);

  // Mesh points with the nozzle and a sheet of paper (G29 P4), then save them to slot 0.
  // Home and ask again for the probe at Z25 before the map, which moves the nozzle near the bed.
  YESNO_ITEM_F(F("2 Mesh: modifica punti"), []{ q5_run_with_mesh(F("G28\n" _Q5_PROBE_OFF("X0 Y0") "M1851 P1")); }, nullptr, F("Sonda tolta?"));
  YESNO_ITEM_F(F("3 Mesh: salva"), q5_save_mesh, nullptr, F("Salva mesh in slot 0?"));

  // Nozzle height: home, ask again for the probe at Z25, nozzle to Z0 at the center, -/+ screen (OK asks to save)
  YESNO_ITEM_F(F("4 Altezza ugello -/+"), []{ q5_run(F("G28\n" _Q5_PROBE_OFF("X0 Y0") "G0 Z0 F600\nM1851")); }, nullptr, F("Sonda tolta?"));

  // PID values (Kp Ki Kd for nozzle and bed)
  SUBMENU_F(F("5 PID: valori"), menu_advanced_temperature);

  // Extruder steps per mm (M92 E)
  EDIT_ITEM_FAST_F(float72, F("6 E-steps"), &planner.settings.axis_steps_per_mm[E_AXIS], 5, 9999, []{ planner.refresh_positioning(); });

  ACTION_ITEM_F(F("7 Salva impostazioni"), ui.store_settings);
  YESNO_ITEM_F(F("8 Annulla modifiche"), ui.load_settings, nullptr, F("Ricarica i valori salvati?"));
  END_MENU();
}

// Main menu while a script runs: nothing that queues G-code, only the way to stop it
void menu_q5_running() {
  START_MENU();
  BACK_ITEM(MSG_INFO_SCREEN);
  YESNO_ITEM_F(F("Interrompi taratura"), q5_abort_wizard, nullptr, F("Interrompere la taratura?"));
  END_MENU();
}

void menu_q5_calibration() {
  START_MENU();
  BACK_ITEM(MSG_MAIN_MENU);
  SUBMENU_F(F("Tarature automatiche"), menu_q5_auto);
  SUBMENU_F(F("Tarature manuali"), menu_q5_manual);
  YESNO_ITEM_F(F("Sblocca motori"), []{ q5_run(F("M84 X Y Z\nM117 Motori sbloccati")); }, nullptr, F("Sblocca motori?"));
  END_MENU();
}

#endif // HAS_MARLINUI_MENU && Q5_CALIBRATION_MENU
