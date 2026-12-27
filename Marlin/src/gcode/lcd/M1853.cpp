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
#include "../../module/motion.h"
#include "../../module/temperature.h"
#include "../../lcd/menu/menu_item.h"
#include "../../sd/cardreader.h"

// Same layer as the Cura profile "Q5 PLA 0.2"
constexpr float test_layer_height = 0.2f,     // (mm)
                test_line_width   = 0.4f,     // (mm)
                test_bar_width    = 0.56f,    // (mm) Lines that join the squares: wider, so slower
                test_retract      = 5.0f;     // (mm)
constexpr feedRate_t test_print_fr   = 20.0f, // (mm/s)
                     test_travel_fr  = 60.0f,
                     test_z_fr       = 20.0f,
                     test_retract_fr = 40.0f;

constexpr float test_purge_radius = 95.0f,    // (mm) Purge arc at the front, clear of the border...
                test_purge_e      = 14.0f,    // (mm) ...and its filament
                test_pitch        = 57.0f,    // (mm) Distance between the squares
                test_half_side    = 7.2f,     // (mm) Outer line of a square, from its center
                test_border       = 70.0f,    // (mm) Outer line of the border, from the bed center
                test_corner       = 64.4f;    // (mm) Centers of its rounded corners

static_assert(HYPOT(test_corner, test_corner) + test_border - (test_corner) < PRINTABLE_RADIUS, "M1853 pattern outside the bed.");

// Filament for each mm of a line
constexpr float test_e_per_mm(const float width) {
  return width * test_layer_height / (float(M_PI) * sq(DEFAULT_NOMINAL_FILAMENT_DIA) * 0.25f);
}

// Stopped from the display or with M524. It stays true until this command ends.
static bool test_stopped() {
  return q5_abort_pending() || TERN0(HAS_MEDIA, card.flag.abort_sd_printing);
}

// Go to a point in short steps, so a stop acts at once
static void test_move(const xy_pos_t &to, const feedRate_t fr, const float e_per_mm=0) {
  const xy_pos_t from = motion.position;
  const xy_pos_t dist = to - from;
  const float length = HYPOT(dist.x, dist.y);
  const uint8_t steps = 1 + uint8_t(length * 0.1f);
  for (uint8_t i = 1; i <= steps; ++i) {
    if (test_stopped()) return;
    motion.destination = motion.position;
    motion.destination.x = from.x + dist.x * i / steps;
    motion.destination.y = from.y + dist.y * i / steps;
    motion.destination.e += e_per_mm * length / steps;
    motion.prepare_internal_move_to_destination(fr);
  }
}

static void test_line(const float x, const float y, const float width=test_line_width) {
  test_move(xy_pos_t({ x, y }), width > test_line_width ? test_print_fr * 0.7f : test_print_fr, test_e_per_mm(width));
}

static void test_e_move(const float length) {
  motion.destination = motion.position;
  motion.destination.e += length;
  motion.prepare_internal_move_to_destination(test_retract_fr);
}

static void test_z_move(const float z) {
  if (test_stopped()) return;
  motion.destination = motion.position;
  motion.destination.z = z;
  motion.prepare_internal_move_to_destination(test_z_fr);
}

// Travel to the start of a line. Retract unless it's close.
static void test_travel(const float x, const float y) {
  if (test_stopped()) return;
  const bool retract = HYPOT(x - motion.position.x, y - motion.position.y) > 1.5f;
  if (retract) test_e_move(-test_retract);
  test_move(xy_pos_t({ x, y }), test_travel_fr);
  if (retract) test_e_move(test_retract);
}

// Square of side 2 * h around a point, from its front right corner
static void test_square(const xy_pos_t &c, const float h) {
  test_travel(c.x + h, c.y - h);
  test_line(c.x + h, c.y + h);
  test_line(c.x - h, c.y + h);
  test_line(c.x - h, c.y - h);
  test_line(c.x + h, c.y - h);
}

// Solid square: 3 outlines, then diagonal lines
static void test_solid_square(const xy_pos_t &c) {
  for (uint8_t i = 0; i < 3; ++i) test_square(c, test_half_side - i * test_line_width);
  constexpr float h = test_half_side - 3 * test_line_width,
                  step = test_line_width * float(M_SQRT2);
  constexpr uint8_t lines = uint8_t(4 * h / step);
  for (uint8_t i = 0; i < lines; ++i) {
    const float d = (i - 0.5f * (lines - 1)) * step;    // The line y = x + d inside the square
    const xy_pos_t a = { c.x + _MAX(-h, -h - d), c.y + _MAX(-h, -h + d) },
                   b = { c.x + _MIN( h,  h - d), c.y + _MIN( h,  h + d) };
    const xy_pos_t &p = (i & 1) ? b : a, &q = (i & 1) ? a : b;
    if (i) test_line(p.x, p.y); else test_travel(p.x, p.y);
    test_line(q.x, q.y);
  }
}

/**
 * M1853: First layer test. FLSUN Q5 fork.
 *
 * Purge along the bed edge, then draw one layer: a double border around 3 x 3 solid squares
 * joined by thin bars. The homed printer must already be hot, with leveling on: the wizard
 * does it (Q5_AUTO_9_GCODE). At the end, or if stopped, retract and raise to Z50.
 * The heaters stay on.
 */
void GcodeSuite::M1853() {
  if (motion.homing_needed_error()) return;
  if (thermalManager.tooColdToExtrude(motion.extruder)) {   // The wait was skipped with M108
    SERIAL_ERROR_MSG(STR_ERR_COLD_EXTRUDE_STOP);
    if (q5_wizard_running() && !q5_abort_pending()) q5_inject(F(Q5_WIZARD_ABORT), true);
    return;
  }

  motion.set_and_sync_e(0.0f);

  // Purge arc: 70 degrees centered at the front, from left to right
  test_z_move(5);
  for (uint8_t i = 0; i <= 20; ++i) {
    const float a = RADIANS(235 + 3.5f * i);
    const xy_pos_t p = { test_purge_radius * cosf(a), test_purge_radius * sinf(a) };
    if (i)
      test_move(p, test_print_fr, test_purge_e / (test_purge_radius * RADIANS(70)));
    else {
      test_move(p, test_travel_fr);
      test_z_move(0.3f);
    }
  }
  test_z_move(2);

  // Double border with rounded corners, counterclockwise from the front
  for (uint8_t i = 0; i < 2; ++i) {
    const float border = test_border - i * test_line_width, r = border - (test_corner);
    test_travel(0, -border);
    test_z_move(test_layer_height);
    for (uint8_t c = 0; c < 4; ++c)
      for (uint8_t s = 0; s <= 4; ++s) {
        const float a = RADIANS(-90 + 90 * c + 22.5f * s);
        test_line((c < 2 ? test_corner : -(test_corner)) + r * cosf(a),
                  (c == 1 || c == 2 ? test_corner : -(test_corner)) + r * sinf(a));
      }
    test_line(0, -border);
  }

  // Squares, back and forth from the front left one. From each one, a bar to the right and one to the back.
  for (uint8_t i = 0; i < 9; ++i) {
    const int8_t row = i / 3, col = (row & 1) ? 2 - i % 3 : i % 3;
    const xy_pos_t c = { (col - 1) * test_pitch, (row - 1) * test_pitch };
    test_solid_square(c);
    constexpr float w = 0.5f * test_bar_width, near = test_half_side, far = test_pitch - (test_half_side);
    if (col < 2) {
      test_travel(c.x + near, c.y - w);
      test_line(c.x + far, c.y - w, test_bar_width);
      test_line(c.x + far, c.y + w);
      test_line(c.x + near, c.y + w, test_bar_width);
    }
    if (row < 2) {
      test_travel(c.x + w, c.y + near);
      test_line(c.x + w, c.y + far, test_bar_width);
      test_line(c.x - w, c.y + far);
      test_line(c.x - w, c.y + near, test_bar_width);
    }
  }

  // Take the hot nozzle away from the bed. If the wizard was stopped its last moves won't run,
  // and after M501 in the abort commands the axes need homing again.
  test_e_move(-test_retract);
  motion.do_z_clearance(50, false);
}

#endif // Q5_CALIBRATION_MENU
