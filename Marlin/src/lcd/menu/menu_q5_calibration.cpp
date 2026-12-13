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
#include "../../gcode/queue.h"
#include "../../module/planner.h"

void lcd_delta_settings();          // menu_delta_calibrate.cpp
void _ubl_goto_map_screen();        // menu_ubl.cpp
void menu_advanced_temperature();   // menu_advanced.cpp

// Queue a script and follow it on the status screen
static void q5_run(FSTR_P const fgcode) {
  queue.inject(fgcode);
  ui.return_to_status();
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
    Q5_AUTO_ITEM(1);
  #endif
  #if defined(Q5_AUTO_2_DESC) && defined(Q5_AUTO_2_GCODE)
    Q5_AUTO_ITEM(2);
  #endif
  #if defined(Q5_AUTO_3_DESC) && defined(Q5_AUTO_3_GCODE)
    Q5_AUTO_ITEM(3);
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
  END_MENU();
}

/**
 * Tarature manuali: values change in RAM, "Salva impostazioni" stores them (M500),
 * "Annulla modifiche" reloads the saved ones (M501).
 */
static void menu_q5_manual() {
  START_MENU();
  BACK_ITEM_F(F(Q5_MENU_TITLE));

  // Delta geometry (M665 H R L, M666 X Y Z, tower angles). A change clears the mesh in RAM.
  SUBMENU_F(F("1 Delta: parametri"), lcd_delta_settings);

  // Mesh points with the nozzle and a sheet of paper (G29 P4), then save them to slot 0
  YESNO_ITEM_F(F("2 Mesh: modifica punti"), _ubl_goto_map_screen, nullptr, F("Sonda tolta?"));
  YESNO_ITEM_F(F("3 Mesh: salva"), []{ q5_run(F("G29 S0\nM500\nM117 Mesh salvata")); }, nullptr, F("Salva mesh in slot 0?"));

  // Nozzle height: home, nozzle to Z0 at the center, -/+ screen (OK asks to save)
  YESNO_ITEM_F(F("4 Altezza ugello -/+"), []{ q5_run(F("G28\nG0 X0 Y0 Z5 F3000\nG0 Z0 F600\nM1851")); }, nullptr, F("Sonda tolta?"));

  // PID values (Kp Ki Kd for nozzle and bed)
  SUBMENU_F(F("5 PID: valori"), menu_advanced_temperature);

  // Extruder steps per mm (M92 E)
  EDIT_ITEM_FAST_F(float72, F("6 E-steps"), &planner.settings.axis_steps_per_mm[E_AXIS], 5, 9999, []{ planner.refresh_positioning(); });

  ACTION_ITEM_F(F("7 Salva impostazioni"), ui.store_settings);
  YESNO_ITEM_F(F("8 Annulla modifiche"), ui.load_settings, nullptr, F("Ricarica i valori salvati?"));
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
