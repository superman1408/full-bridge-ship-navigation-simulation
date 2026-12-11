import tkinter as tk
from tkinter import ttk, messagebox
import math


# -------------------------------
# Q-Max Ship Canvas - Step 3
# ship and tug drawing; with ship movement and tug movement independent of ship; 
# with zooming and scaling; 
# with ocean current and wind animation
# This version includes the target points and proposed heading direction for the ship to follow.
# -------------------------------
# Stage 3: Ship 3-DOF Manoeuvring Dynamics. 
# Your existing Stage 2 tug-force integration is present, so we should preserve it while introducing the new model gradually.
# Towline physics and tug force integration are retained, but the ship's movement is now governed by a more realistic 3-DOF model.
# - The hard 85 m boundary correction activates.
# - All four tugs recorded a boundary correction.
# - The maximum observed distance remained 85.00 m.
# - The tug force integration is now applied to the ship's movement, and the ship's position and heading are updated accordingly.
# -------------------------------------------------------------------------------


# -------------------------------
# Window and ship dimensions
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 650


#-------------------------------
# Q-Max LNG Carrier Dimensions (metres)
SHIP_LENGTH = 500
SHIP_BEAM = 78


# -------------------------------
# Physical unit conversions 
# -------------------------------
KNOT_TO_MPS = 0.514444 # 1 knot = 0.514444 m/s
MPS_TO_KNOT = 1 / KNOT_TO_MPS # 1 m/s = 1.94384 knots


class QMaxShipCanvas(tk.Tk):

## ==================================================
# STAGE 1: INITIALIZATION
### ==================================================       
    def __init__(self):
        super().__init__()

        # ==================================================
        # 1. MAIN WINDOW SETTINGS
        # ==================================================

        self.title("Q-Max LNG Carrier Maneuvering Simulator")
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.configure(bg="#0b1924")

        # ==================================================
        # 2. CARGO CALCULATOR DEFAULT SETTINGS
        # ==================================================

        self.cargo_capacity = tk.DoubleVar(value=266000.0)
        self.cargo_loading = tk.DoubleVar(value=80.0)
        self.lng_density = tk.DoubleVar(value=450.0)
        self.lng_temperature = tk.DoubleVar(value=-162.0)
        self.max_fill_limit = tk.DoubleVar(value=98.5)
        self.cargo_tank_count = tk.IntVar(value=4)

        # Cargo calculator window and tank variables
        self.cargo_window = None
        self.tank_loading_vars = []
        self.tank_result_labels = []

        # ==================================================
        # 3. MENU BAR
        # ==================================================
        
        menu_bar = tk.Menu(self)

        # Cargo menu
        cargo_menu = tk.Menu(menu_bar, tearoff=0)

        cargo_menu.add_command(
            label="Cargo Calculator",
            command=self.open_cargo_calculator
        )

        menu_bar.add_cascade(
            label="Cargo",
            menu=cargo_menu
        )

        # Tug settings menu
        tug_menu = tk.Menu(menu_bar, tearoff=0)

        tug_menu.add_command(
            label="Tug Settings",
            command=self.open_tug_settings
        )

        menu_bar.add_cascade(
            label="Tugs",
            menu=tug_menu
        )

        self.config(menu=menu_bar)

        # ==================================================
        # 4. ZOOM SETTINGS
        # ==================================================

        self.zoom_level = 1.0
        self.min_zoom = 0.25
        self.max_zoom = 2.0
        self.zoom_step = 0.15

        zoom_frame = tk.Frame(self, bg="#0b1924")
        zoom_frame.pack(side="top", fill="x")

        tk.Button(
            zoom_frame,
            text=" + Zoom In ",
            command=lambda: self.zoom_ship(1 + self.zoom_step),
            bg="#254c60",
            fg="white",
            activebackground="#356b80",
            relief="flat"
        ).pack(side="left", padx=5, pady=5)

        tk.Button(
            zoom_frame,
            text=" - Zoom Out ",
            command=lambda: self.zoom_ship(1 / (1 + self.zoom_step)),
            bg="#254c60",
            fg="white",
            activebackground="#356b80",
            relief="flat"
        ).pack(side="left", padx=5, pady=5)

        tk.Button(
            zoom_frame,
            text=" Reset Zoom ",
            command=self.reset_zoom,
            bg="#37664c",
            fg="white",
            activebackground="#4a805f",
            relief="flat"
        ).pack(side="left", padx=5, pady=5)

        self.zoom_label = tk.Label(
            zoom_frame,
            text="Zoom: 100%",
            bg="#0b1924",
            fg="#b8dce8",
            font=("Arial", 10, "bold")
        )

        self.zoom_label.pack(side="left", padx=10)
        
        
        # ==================================================
        # 7. SHIP INITIAL POSITION AND HEADING
        # ==================================================

        # Initial ship position on canvas
        self.ship_center_x = 250
        self.ship_center_y = 400

        # ==================================================
        # 7A. WORLD POSITION AND TARGET SETTINGS
        # ==================================================

        # Ship's initial position in world coordinates (metres)
        self.ship_x_m = 0.0
        self.ship_y_m = 0.0

        # Fixed canvas reference for the initial world origin
        self.world_origin_canvas_x = self.ship_center_x
        self.world_origin_canvas_y = self.ship_center_y

        # Target position and heading
        self.target_x_m = 500.0
        self.target_y_m = 300.0
        self.target_heading = 90.0

        # Target input variables for the GUI
        self.target_x_var = tk.StringVar(value="500")
        self.target_y_var = tk.StringVar(value="300")
        self.target_heading_var = tk.StringVar(value="90")

        # Direction convention:
        # 0 = North, 90 = East
        # 180 = South, 270 = West
        self.heading = 45.0
        
        
        # ==================================================
        # TARGET POSITION INPUT PANEL
        # ==================================================

        target_frame = tk.LabelFrame(
            self,
            text="Target Position",
            bg="#0b1924",
            fg="white",
            font=("Arial", 10, "bold")
        )

        target_frame.pack(
            side="top",
            fill="x",
            padx=5,
            pady=4
        )

        # Target X coordinate
        tk.Label(
            target_frame,
            text="X (m):",
            bg="#0b1924",
            fg="white"
        ).pack(side="left", padx=(8, 3))

        tk.Entry(
            target_frame,
            textvariable=self.target_x_var,
            width=9
        ).pack(side="left", padx=3)

        # Target Y coordinate
        tk.Label(
            target_frame,
            text="Y (m):",
            bg="#0b1924",
            fg="white"
        ).pack(side="left", padx=(8, 3))

        tk.Entry(
            target_frame,
            textvariable=self.target_y_var,
            width=9
        ).pack(side="left", padx=3)

        # Target heading
        tk.Label(
            target_frame,
            text="Heading (°):",
            bg="#0b1924",
            fg="white"
        ).pack(side="left", padx=(8, 3))

        tk.Entry(
            target_frame,
            textvariable=self.target_heading_var,
            width=7
        ).pack(side="left", padx=3)

        # Apply target button
        tk.Button(
            target_frame,
            text="Apply Target",
            command=self.apply_target_position,
            bg="#37664c",
            fg="white",
            activebackground="#4a805f",
            relief="flat"
        ).pack(side="left", padx=10, pady=4)

        # ==================================================
        # 5. VESSEL DIMENSIONS AND GEOGRAPHIC SCALE
        # ==================================================

        # Actual Q-Max vessel dimensions
        self.ship_length_m = 345.0
        self.ship_beam_m = 53.8

        # Drawing scale at 100% zoom
        self.pixels_per_meter = SHIP_LENGTH / self.ship_length_m

        # Geographic grid: each square represents 100 metres
        self.grid_size_m = 100.0

        self.grid_color = "#315467"
        self.grid_tag = "grid"

        # Initial grid spacing in screen pixels
        self.grid_spacing = (
            self.grid_size_m * self.pixels_per_meter * self.zoom_level
        )

        # ==================================================
        # 6. CANVAS CREATION
        # ==================================================

        self.canvas = tk.Canvas(
            self,
            bg="#12394a",
            highlightthickness=0
        )

        self.canvas.pack(fill="both", expand=True)
        
        # ==================================================
        # 7A. TUG CONFIGURATION
        # ==================================================

        # Tug bollard pull and efficiency
        self.tug_bollard_pull_tf = 70.0  # tonnes-force per tug
        self.tug_efficiency = 0.75       # 75% assumed efficiency

        # Tug positions are measured relative to the vessel CG.
        #
        # Local coordinate system:
        # +X = Bow (forward)
        # -X = Stern (aft)
        # +Y = Starboard
        # -Y = Port
        #
        # These are preliminary positions from our
        # earlier manual calculation.

        self.tug_config = [
            
            {
                "name": "Tug 1",
                "displacement_t": 500.0,

                # Ship attachment point
                "x_m": 138.0,
                "y_m": 9.4,

                # Tugboat centre position
                "tug_x_m": 138.0,
                "tug_y_m": 40.0,

                "pull_angle_deg": 25.0,
                "longitudinal_sign": -1,
                "transverse_sign": 1
            },

            {
                "name": "Tug 2",
                "displacement_t": 500.0,
                "x_m": 138.0,
                "y_m": -9.4,
                
                # Tugboat centre position
                "tug_x_m": 138.0,
                "tug_y_m": -40.0,
                
                "pull_angle_deg": 30.0,
                "longitudinal_sign": -1,
                "transverse_sign": 1
            },

            {
                "name": "Tug 3",
                "displacement_t": 500.0,
                "x_m": -138.0,
                "y_m": 24.5,
                
                # Tugboat centre position
                "tug_x_m": -138.0,
                "tug_y_m": 40.0,
                
                "pull_angle_deg": 25.0,
                "longitudinal_sign": 1,
                "transverse_sign": 1
            },

            {
                "name": "Tug 4",
                "displacement_t": 500.0,
                "x_m": -138.0,
                "y_m": -24.5,
                
                # Tugboat centre position
                "tug_x_m": -138.0,
                "tug_y_m": -40.0,
                
                "pull_angle_deg": 30.0,
                "longitudinal_sign": 1,
                "transverse_sign": 1
            }
        ]

        
        # Independent tug steering
        self.tug_turn_rate = 30.0  # degrees per second
        self.tug_rotation_keys = {
            "Tug 1": ("a", "d"), # Left, Right 
            "Tug 2": ("j", "l"), # Left, Right
            "Tug 3": ("f", "h"), # Left, Right
            "Tug 4": ("k", "semicolon")  # Left, Right
        }
        
        
        
        # Independent tug movement settings
        self.tug_move_speed = 2.0  # Maximum commanded speed (m/s)
        
        # Tug speed controller
        self.tug_speed_control_gain = 0.5  # Speed response gain

        # Individual tug physics initialization
        for tug in self.tug_config:

            # Tug velocity in world coordinates
            # +X = East, -X = West
            # +Y = North, -Y = South
            tug["velocity_x_mps"] = 0.0
            tug["velocity_y_mps"] = 0.0

            # Tug acceleration
            tug["acceleration_x_mps2"] = 0.0
            tug["acceleration_y_mps2"] = 0.0

            # Propulsion force
            tug["propulsion_force_x_n"] = 0.0
            tug["propulsion_force_y_n"] = 0.0

            # Towline reaction force acting on the tug
            tug["towline_reaction_x_n"] = 0.0
            tug["towline_reaction_y_n"] = 0.0

        # Forward and backward movement keys
        self.tug_movement_keys = {
            "Tug 1": ("w", "s"),
            "Tug 2": ("t", "g"),
            "Tug 3": ("i", "m"),
            "Tug 4": ("y", "n")
        }
        
        # ---------------------------------
        # Towline configuration
        # ---------------------------------
        
        # Maximum deployed towline length per tug
        self.towline_length_m = 60.0  # metres
        self.towline_max_length_m = 85.0 # metres (for emergency slack)
        
        # Simplified towline stiffness
        self.towline_stiffness = 50000.0  # Newtons per metre
        
        # Towline extension tracking
        self.towline_previous_extension = {}
        self.towline_damping = 10000.0  # Ns/m (initial simulation parameter)
        
        
        self.initialize_tug_positions()
        
        self.calculate_tug_forces()
        
        
        # ==================================================
        # STAGE 3: TUG GRAPHICS SETTINGS
        # ==================================================

        self.tug_length_px = 28
        self.tug_beam_px = 12

        # Store canvas IDs for each tug
        self.tug_canvas_items = []


        # ==================================================
        # 8. OCEAN CURRENT SETTINGS
        # ==================================================

        # Direction towards which the current flows
        self.current_direction = 45.0
        self.current_speed = 1.5  # knots

        # Visual animation speed (pixels per update)
        self.current_visual_speed = 0.8

        # ==================================================
        # 9. WIND SETTINGS
        # ==================================================

        # Direction towards which the wind blows
        self.wind_direction = 45.0
        self.wind_speed = 32.0  # knots

        # Visual wind animation speed (pixels per update)
        self.wind_visual_speed = 1.6

        # Approximate vessel windage properties
        self.windage_area = 12000.0       # m²
        self.air_density = 1.225          # kg/m³
        self.wind_drag_coefficient = 1.0

        # Approximate effective vessel mass
        self.vessel_mass = 150_000_000.0  # kg
        
        
        # ==================================================
        # SHIP YAW MOMENT OF INERTIA
        # ==================================================

        # Simplified estimate assuming uniform mass distribution
        # over a rectangular vessel footprint.

        self.ship_yaw_inertia_kgm2 = (
            self.vessel_mass
            * (
                self.ship_length_m ** 2
                + self.ship_beam_m ** 2
            )
            / 12.0
        )
        
        
        # ==================================================
        # TUG-INDUCED SHIP YAW RATE
        # ==================================================

        # Additional yaw rate produced by tug turning moments
        self.tug_yaw_rate_deg_s = 0.0

        # Preliminary yaw damping (1/second)
        self.tug_yaw_damping = 0.10
        
        
        # ==================================================
        # STAGE 2: TUG FORCE INTEGRATION SETTINGS
        # ==================================================

        # Tug-induced velocity components
        self.tug_velocity_x_mps = 0.0
        self.tug_velocity_y_mps = 0.0
        
        
        # Temporary switch for environmental-only testing
        self.tug_force_enabled = True

        # Tug-induced acceleration components
        self.tug_acceleration_x = 0.0
        self.tug_acceleration_y = 0.0

        # Diagnostic settings
        self.diagnostics_enabled = True
        self.diagnostics_interval_frames = 165
        self.diagnostic_frame_counter = 0

        # Wind-induced drift velocity (m/s)
        self.wind_velocity_x = 0.0
        self.wind_velocity_y = 0.0

        # Simplified wind model tuning factor
        self.wind_effect_scale = 8.0

        # ==================================================
        # 10. SHIP MOVEMENT AND PROPULSION SETTINGS
        # ==================================================

        # Initial ship speed (10 knots = 5.14444 m/s)
        self.ship_speed = 0.0

        # Maximum propulsion speed: 10 knots
        self.max_speed = self.knots_to_mps(10.0)

        # Acceleration and braking
        self.acceleration = 0.15  # m/s²
        self.braking = 0.20       # m/s²

        # Water resistance coefficient
        # Retained for the future propulsion/resistance model.
        # It is not currently applied in the simplified speed update.
        self.water_drag = 0.08

        # Initial speed over ground
        self.speed_over_ground = 0.0

        # ==================================================
        # 11. RUDDER AND TURNING SETTINGS
        # ==================================================

        self.max_rudder_angle = 35.0
        self.rudder_angle = 0.0
        self.rudder_command = 0.0

        # Rudder movement speed (degrees/second)
        self.rudder_rate = 10.0

        # Vessel turning characteristics
        self.max_turn_rate = 3.0
        self.rate_of_turn = 0.0
        self.turn_inertia = 3.5

        # ==================================================
        # 12. KEYBOARD INPUT SETTINGS
        # ==================================================

        self.keys_pressed = set()

        # ==================================================
        # 13. DRAW ENVIRONMENT AND SHIP
        # ==================================================

        # Draw and animate ocean current
        self.draw_ocean_current()

        # Draw and animate wind independently of the ocean current
        self.draw_wind()

        # Draw vessel over the environmental animations
        self.draw_ship()

        # ==================================================
        # 14. NAVIGATION SPEED DISPLAY
        # ==================================================

        self.speed_readout = self.canvas.create_text(
            25,
            80,
            text="STW: 0.00 kn | SOG: 0.00 kn",
            fill="white",
            anchor="nw",
            font=("Arial", 11, "bold")
        )

        # ==================================================
        # 15. KEYBOARD EVENT BINDINGS
        # ==================================================

        self.bind("<KeyPress>", self.key_down)
        self.bind("<KeyRelease>", self.key_up)

        # Set focus to the main window to capture keyboard input
        self.focus_set()
        
        
        # self.test_vessel_coordinates()
        self.draw_tugs()
        
        # Draw the target marker at the initial target position and heading
        self.draw_target_marker()

        # ==================================================
        # 16. START SHIP PHYSICS SIMULATION
        # ==================================================
        # The ship's position, heading, and speed are updated every 30 milliseconds.
        self.after(30, self.update_ship)

        # ==================================================
        # 17. TEMPORARY UNIT CONVERSION TEST
        # ==================================================
        # convert the current speed from knots to metres per second for internal calculations
        current_mps = self.knots_to_mps(self.current_speed)


# -------------------------------
# Unit conversion functions
# -------------------------------

    def knots_to_mps(self, knots):
        """Convert speed from knots to metres per second."""
        return knots * KNOT_TO_MPS


    def mps_to_knots(self, speed_mps):
        """Convert speed from metres per second to knots."""
        return speed_mps * MPS_TO_KNOT


    def meters_to_pixels(self, distance_m):
        """Convert real-world distance into canvas pixels."""
        return distance_m * self.pixels_per_meter * self.zoom_level


    def pixels_to_meters(self, distance_pixels):
        """Convert canvas pixels into real-world distance."""
        return distance_pixels / (
            self.pixels_per_meter * self.zoom_level
        )
        
        
    # ==================================================
    # APPLY TARGET POSITION
    # ==================================================

    def apply_target_position(self):
        """Read and validate the manually entered target."""

        try:
            target_x = float(self.target_x_var.get())
            target_y = float(self.target_y_var.get())
            target_heading = float(self.target_heading_var.get())

            if not all(
                math.isfinite(value)
                for value in (target_x, target_y, target_heading)
            ):
                raise ValueError

            # Keep heading within 0–360 degrees
            target_heading %= 360.0

            self.target_x_m = target_x
            self.target_y_m = target_y
            self.target_heading = target_heading

            self.draw_target_marker()

            

        except (ValueError, tk.TclError):
            messagebox.showerror(
                "Invalid Target",
                "Please enter valid numeric values for X, Y and heading."
            )
            
            
    # ==================================================
    # CENTRAL SIMULATION DIAGNOSTICS
    # ==================================================
    
    def print_diagnostics(self):
        """Print simulation diagnostics to the console at specified intervals."""

        if not self.diagnostics_enabled:
            return

        if (
            self.diagnostic_frame_counter
            % self.diagnostics_interval_frames != 0
        ):
            return

        print("\n========== SIMULATION DIAGNOSTICS ==========")

        print(
            f"Ship Position: "
            f"X={self.ship_x_m:.2f} m | "
            f"Y={self.ship_y_m:.2f} m"
        )

        print(f"Ship Heading: {self.heading:.2f} degrees")

        print("--------------------------------------------")

        print(
            f"Environmental Velocity: "
            f"X={self.environment_velocity_x_mps:+.4f} m/s | "
            f"Y={self.environment_velocity_y_mps:+.4f} m/s"
        )

        print(
            f"Ground Velocity: "
            f"X={self.ground_velocity_x_mps:+.4f} m/s | "
            f"Y={self.ground_velocity_y_mps:+.4f} m/s"
        )

        print("--------------------------------------------")

        print(
            f"Total Tug Force X: "
            f"{self.total_towline_force_x_n / 1000:+.2f} kN"
        )

        print(
            f"Total Tug Force Y: "
            f"{self.total_towline_force_y_n / 1000:+.2f} kN"
        )
        
        
        print(
            f"Total Tug Turning Moment: "
            f"{self.total_towline_moment_nm / 1000:+.2f} kN·m"
        )

        print(
            f"Tug Acceleration X: "
            f"{self.tug_acceleration_x:.5f} m/s²"
        )

        print(
            f"Tug Acceleration Y: "
            f"{self.tug_acceleration_y:.5f} m/s²"
        )

        print(
            f"Tug Velocity X: "
            f"{self.tug_velocity_x_mps:.4f} m/s"
        )

        print(
            f"Tug Velocity Y: "
            f"{self.tug_velocity_y_mps:.4f} m/s"
        )
        
        print(
            f"Tug Yaw Rate: "
            f"{self.tug_yaw_rate_deg_s:+.6f} deg/s"
        )

        print(
            f"Rudder Yaw Rate: "
            f"{self.rate_of_turn:+.6f} deg/s"
        )

        print(
            f"Combined Yaw Rate: "
            f"{self.rate_of_turn + self.tug_yaw_rate_deg_s:+.6f} deg/s"
        )

        print("--------------------------------------------")

        for tug in self.tug_config:

            print(
                f"{tug['name']} | "
                f"Turning Moment: "
                f"{tug.get('towline_moment_nm', 0.0) / 1000:+.2f} kN·m | "
                f"Status: {tug.get('towline_status', 'UNKNOWN')} | "
                f"Extension: {tug.get('towline_extension_m', 0.0):.2f} m | "
                f"Tension: {tug.get('towline_tension_n', 0.0) / 1000:.2f} kN |"
                f'Towline Distance: {tug["towline_distance_m"]:.2f} m | '
                f'Length Rate: {tug.get("towline_distance_rate_mps", 0.0):+.3f} m/s | '
                f'Remaining: {tug["towline_remaining_m"]:.2f} m | '
                f'Limit Reached: {tug["towline_limit_reached"]} | '
                f'Max Observed: {tug.get("towline_max_observed_m", 0.0):.2f} m | '
                f" | Boundary Corrections: {tug.get('boundary_correction_count', 0)}"
            )
            
        print("============================================\n")
        
        
        # ---------------------------------
        # INDIVIDUAL TUG HEADINGS
        # ---------------------------------

        print("\n--- INDIVIDUAL TUG STATUS ---")

        for tug in self.tug_config:

            print(
                f'{tug["name"]} | '
                f'Heading: {tug["heading"]:.2f}° | '
                f'Velocity X: {tug["velocity_x_mps"]:.3f} m/s | '
                f'Velocity Y: {tug["velocity_y_mps"]:.3f} m/s'
            )
        
     
    
    # ==================================================
    # DRAW TARGET MARKER
    # ==================================================

    def draw_target_marker(self):
        """Display the fixed world target relative to the moving ship."""

        self.canvas.delete("target_marker")

        display_scale = (
            self.pixels_per_meter * self.zoom_level
        )

        # Convert world-coordinate difference into screen position.
        # Positive world Y is North, so canvas Y is inverted.

        target_canvas_x = (
            self.ship_center_x
            + (self.target_x_m - self.ship_x_m) * display_scale
        )

        target_canvas_y = (
            self.ship_center_y
            - (self.target_y_m - self.ship_y_m) * display_scale
        )

        marker_size = 10 * self.zoom_level

        # Target centre
        self.canvas.create_oval(
            target_canvas_x - marker_size,
            target_canvas_y - marker_size,
            target_canvas_x + marker_size,
            target_canvas_y + marker_size,
            outline="#ff3333",
            width=2,
            tags="target_marker"
        )

        # Crosshair
        self.canvas.create_line(
            target_canvas_x - marker_size * 1.6,
            target_canvas_y,
            target_canvas_x + marker_size * 1.6,
            target_canvas_y,
            fill="#ff3333",
            width=2,
            tags="target_marker"
        )

        self.canvas.create_line(
            target_canvas_x,
            target_canvas_y - marker_size * 1.6,
            target_canvas_x,
            target_canvas_y + marker_size * 1.6,
            fill="#ff3333",
            width=2,
            tags="target_marker"
        )

        # Heading indicator: 0° North, 90° East
        heading_rad = math.radians(self.target_heading)

        arrow_length = 35 * self.zoom_level

        heading_dx = math.sin(heading_rad) * arrow_length
        heading_dy = -math.cos(heading_rad) * arrow_length

        self.canvas.create_line(
            target_canvas_x,
            target_canvas_y,
            target_canvas_x + heading_dx,
            target_canvas_y + heading_dy,
            fill="#ffff00",
            width=3,
            arrow=tk.LAST,
            tags="target_marker"
        )

        # Target label
        self.canvas.create_text(
            target_canvas_x + 15,
            target_canvas_y - 18,
            text=(
                f"TARGET\n"
                f"X: {self.target_x_m:.1f} m\n"
                f"Y: {self.target_y_m:.1f} m\n"
                f"HDG: {self.target_heading:.1f}°"
            ),
            fill="white",
            anchor="w",
            font=("Arial", 9, "bold"),
            tags="target_marker"
        )

        self.canvas.tag_raise("target_marker")
    
    
    
    def draw_scale_indicator(self):
        """Display a scale bar in metres at the bottom-left."""

        self.canvas.delete("scale_indicator")

        # Current display scale, including zoom
        pixels_per_meter = self.pixels_per_meter * self.zoom_level

        # Scale bar represents 100 metres
        scale_distance_m = 100
        bar_length = scale_distance_m * pixels_per_meter

        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        if width <= 1:
            width = WINDOW_WIDTH

        if height <= 1:
            height = WINDOW_HEIGHT

        x = 25
        y = height - 35

        self.canvas.create_line(
            x, y, x + bar_length, y,
            fill="white",
            width=4,
            tags="scale_indicator"
        )

        # End markers
        for px in (x, x + bar_length):
            self.canvas.create_line(
                px, y - 7, px, y + 7,
                fill="white",
                width=2,
                tags="scale_indicator"
            )

        self.canvas.create_text(
            x + bar_length / 2,
            y - 15,
            text=f"{scale_distance_m} m",
            fill="white",
            font=("Arial", 10, "bold"),
            tags="scale_indicator"
        )

        self.canvas.create_text(
            x,
            y + 15,
            text=f"Scale: {pixels_per_meter:.3f} px/m",
            fill="white",
            anchor="w",
            font=("Arial", 9),
            tags="scale_indicator"
        )

        self.canvas.tag_raise("scale_indicator")

        
        
    def draw_grid(self):
        """Draw a grid where each square represents 100 metres."""

        self.canvas.delete("grid")

        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        if width <= 1:
            width = WINDOW_WIDTH

        if height <= 1:
            height = WINDOW_HEIGHT

        spacing = (
            self.grid_size_m
            * self.pixels_per_meter
            * self.zoom_level
        )

        # Keep grid spacing within a usable screen range.
        if spacing < 5:
            return

        # Draw vertical grid lines.
        x = 0
        while x <= width:
            self.canvas.create_line(
                x, 0, x, height,
                fill=self.grid_color,
                width=1,
                tags="grid"
            )
            x += spacing

        # Draw horizontal grid lines.
        y = 0
        while y <= height:
            self.canvas.create_line(
                0, y, width, y,
                fill=self.grid_color,
                width=1,
                tags="grid"
            )
            y += spacing

        self.canvas.tag_lower("grid")
        self.draw_scale_indicator()

        
# -------------------------------
# Canvas zoom functions
# ------------------------------- 
    def zoom_ship(self, factor):
        """Zoom the ship around its current centre."""

        new_zoom = self.zoom_level * factor

        if not self.min_zoom <= new_zoom <= self.max_zoom:
            return

        cx = self.ship_center_x
        cy = self.ship_center_y
        
        # Update saved tug positions around the ship centre
        for tug in self.tug_config:

            tug["canvas_x"] = (
                cx + (tug["canvas_x"] - cx) * factor
            )

            tug["canvas_y"] = (
                cy + (tug["canvas_y"] - cy) * factor
            )

        # Scale the ship drawing around its centre
        self.canvas.scale("ship", cx, cy, factor, factor)
        # self.canvas.scale("tug", cx, cy, factor, factor)

        self.zoom_level = new_zoom
        
        # Redraw tugs and towlines using updated positions
        self.draw_tugs()
        self.draw_target_marker()
        self.draw_grid()
        self.draw_scale_indicator()

        self.zoom_label.config(
            text=f"Zoom: {self.zoom_level * 100:.0f}%"
        )
        

    def reset_zoom(self):
        """Return the ship to its original drawing scale."""

        if self.zoom_level == 1.0:
            return

        factor = 1.0 / self.zoom_level
        
        # Restore tug positions around the ship centre
        cx = self.ship_center_x
        cy = self.ship_center_y

        for tug in self.tug_config:

            tug["canvas_x"] = (
                cx + (tug["canvas_x"] - cx) * factor
            )

            tug["canvas_y"] = (
                cy + (tug["canvas_y"] - cy) * factor
            )

        self.canvas.scale(
            "ship",
            self.ship_center_x,
            self.ship_center_y,
            factor,
            factor
        )

        self.zoom_level = 1.0
        # Redraw tugs and towlines at original zoom
        self.draw_tugs()
        self.draw_target_marker()
        self.draw_grid()
        self.draw_scale_indicator()
        self.zoom_label.config(text="Zoom: 100%")
        
        
# -------------------------------
# 1. Ship drawing
# -------------------------------
    def draw_ship(self):
        """Draw the ship on the canvas using a polygon representation."""

        c = self.canvas

        cx = self.ship_center_x
        cy = self.ship_center_y

        half_length = SHIP_LENGTH / 2
        half_beam = SHIP_BEAM / 2

        # Convert heading into radians.
        # Original drawing points EAST (90 degrees).
        angle = math.radians(self.heading - 90)
        
        
        def rotate_point(x, y):
            """
            Correct the original ship drawing coordinates,
            then rotate around the vessel reference centre.
            """

            # 1. Shift the original drawing towards its geometric centre
            x = x - (half_length * 0.25)

            # 2. Expand the longitudinal dimension to the full LOA
            x = x * (4.0 / 3.0)

            # 3. Rotate the corrected coordinates
            rotated_x = x * math.cos(angle) - y * math.sin(angle)
            rotated_y = x * math.sin(angle) + y * math.cos(angle)

            # 4. Return final canvas coordinates
            return cx + rotated_x, cy + rotated_y
        
        

        def rotate_coordinates(points):
            """Rotate a list of (x, y) points around the ship centre."""
            
            result = []

            for x, y in points:
                rx, ry = rotate_point(x, y)
                result.extend([rx, ry])

            return result

        # ---------------------------------
        # 1. Outer hull
        # ---------------------------------
        
        # Local ship coordinates
        hull_points = [

            # Bow centre
            (half_length, 0),

            # Upper bow curve
            (half_length * 0.98, -half_beam * 0.20),
            (half_length * 0.94, -half_beam * 0.40),
            (half_length * 0.88, -half_beam * 0.54),
            (half_length * 0.80, -half_beam * 0.62),

            # Upper bow shoulder
            (half_length * 0.72, -half_beam * 0.65),

            # Upper stern
            (-half_length * 0.25, -half_beam),
            (-half_length * 0.42, -half_beam * 0.85),

            # Stern centre
            (-half_length * 0.50, 0),

            # Lower stern
            (-half_length * 0.42, half_beam * 0.85),
            (-half_length * 0.25, half_beam),

            # Lower bow shoulder
            (half_length * 0.72, half_beam * 0.65),

            # Lower bow curve
            (half_length * 0.80, half_beam * 0.62),
            (half_length * 0.88, half_beam * 0.54),
            (half_length * 0.94, half_beam * 0.40),
            (half_length * 0.98, half_beam * 0.20)
        ]
        
        # Create the ship polygon on the canvas 
        c.create_polygon(
            rotate_coordinates(hull_points),
            fill="gray",
            outline="black",
            width=2,
            smooth=True,
            splinesteps=3,
            tags="ship"
        )

        
        # ---------------------------------
        # 2. Inner deck
        # ---------------------------------

        deck_points = [

            # Bow centre
            (half_length * 0.91, 0),

            # Upper deck bow curve
            (half_length * 0.89, -half_beam * 0.16),
            (half_length * 0.86, -half_beam * 0.32),
            (half_length * 0.81, -half_beam * 0.44),
            (half_length * 0.75, -half_beam * 0.51),

            # Upper bow shoulder
            (half_length * 0.65, -half_beam * 0.52),

            # Upper stern
            (-half_length * 0.25, -half_beam * 0.78),
            (-half_length * 0.38, -half_beam * 0.65),

            # Stern centre
            (-half_length * 0.43, 0),

            # Lower stern
            (-half_length * 0.38, half_beam * 0.65),
            (-half_length * 0.25, half_beam * 0.78),

            # Lower bow shoulder
            (half_length * 0.65, half_beam * 0.52),

            # Lower deck bow curve
            (half_length * 0.75, half_beam * 0.51),
            (half_length * 0.81, half_beam * 0.44),
            (half_length * 0.86, half_beam * 0.32),
            (half_length * 0.89, half_beam * 0.16)
        ]

        c.create_polygon(
            rotate_coordinates(deck_points),
            fill="#254c60",
            outline="#8bb8ca",
            width=2,
            smooth=True,
            splinesteps=12,
            tags="ship"
        )


        # ---------------------------------
        # 3. Four LNG tanks
        # ---------------------------------

        tank_width = 48
        tank_height = 48

        for i in range(4):

            tank_x = -45 + i * 55
            tank_y = 0

            tank_points = [
                (tank_x - tank_width / 2, tank_y - tank_height / 2),
                (tank_x + tank_width / 2, tank_y - tank_height / 2),
                (tank_x + tank_width / 2, tank_y + tank_height / 2),
                (tank_x - tank_width / 2, tank_y + tank_height / 2)
            ]

            c.create_polygon(
                rotate_coordinates(tank_points),
                fill="#b8dce8",
                outline="#e8f7fc",
                width=2,
                tags="ship"
            )

            text_x, text_y = rotate_point(tank_x, tank_y)

            c.create_text(
                text_x,
                text_y,
                text=f"LNG {i + 1}",
                fill="#173748",
                font=("Arial", 9, "bold"),
                angle=math.degrees(angle),
                tags="ship"
            )

        # ---------------------------------
        # 4. Bridge near the stern
        # ---------------------------------

        bridge_x = -half_length * 0.42

        bridge_points = [
            (bridge_x - 22, -27),
            (bridge_x + 15, -27),
            (bridge_x + 15, 27),
            (bridge_x - 22, 27)
        ]

        c.create_polygon(
            rotate_coordinates(bridge_points),
            fill="#f0c477",
            outline="#fff0c8",
            width=2,
            tags="ship"
        )

        bridge_inner_points = [
            (bridge_x - 16, -19),
            (bridge_x - 5, -19),
            (bridge_x - 5, 19),
            (bridge_x - 16, 19)
        ]

        c.create_polygon(
            rotate_coordinates(bridge_inner_points),
            fill="#18313e",
            outline="#d6e8ef",
            tags="ship"
        )

        # ---------------------------------
        # 5. Ship information
        # ---------------------------------

        c.create_text(
            25, 25,
            text="Q-MAX LNG CARRIER | TOP VIEW",
            fill="white",
            anchor="nw",
            font=("Arial", 15, "bold")
        )

        c.create_text(
            25, 52,
            text="LOA: 345 m  |  Beam: 53.8 m",
            fill="#b8dce8",
            anchor="nw",
            font=("Arial", 11)
        )

        
# -------------------------------
# 2. Draw ocean current arrows
#------------------------------
    def draw_ocean_current(self):
        """Draw ocean-current arrows pointing in the selected direction."""

        self.current_items = []

        canvas_width = WINDOW_WIDTH
        canvas_height = WINDOW_HEIGHT

        spacing = 100
        arrow_length = 28

        # Convert current direction to radians
        angle = math.radians(self.current_direction)

        # Calculate arrow direction (0° = North, 90° = East)
        dx = math.sin(angle) * arrow_length
        dy = -math.cos(angle) * arrow_length

        for x in range(40, canvas_width, spacing):
            for y in range(40, canvas_height, spacing):

                item = self.canvas.create_line(
                    x,
                    y,
                    x + dx,
                    y + dy,
                    fill="#54c8e8",
                    width=2,
                    arrow=tk.LAST,
                    tags="current"
                )

                self.current_items.append(item)

        self.animate_ocean_current()
        self.draw_scale_indicator()


# -------------------------------
# 3. Ocean current animation update
#-------------------------------
    def animate_ocean_current(self):
        """Animate the water in the selected current direction."""

        angle = math.radians(self.current_direction)

        dx = math.sin(angle) * self.current_visual_speed
        dy = -math.cos(angle) * self.current_visual_speed

        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        if width <= 1:
            width = WINDOW_WIDTH
        if height <= 1:
            height = WINDOW_HEIGHT

        for item in self.current_items:
            self.canvas.move(item, dx, dy)

            coords = self.canvas.coords(item)

            if not coords:
                continue

            x1, y1, x2, y2 = coords

            # Wrap arrows around the canvas edges
            if x1 > width:
                self.canvas.move(item, -width - 40, 0)
            elif x2 < 0:
                self.canvas.move(item, width + 40, 0)

            if y1 > height:
                self.canvas.move(item, 0, -height - 40)
            elif y2 < 0:
                self.canvas.move(item, 0, height + 40)

        self.after(50, self.animate_ocean_current)
        self.draw_grid()


# -------------------------------
# 4. Draw wind arrows
#------------------------------
    def draw_wind(self):
        """Draw animated wind-flow arrows across the canvas."""

        self.wind_items = []

        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()

        if canvas_width <= 1:
            canvas_width = WINDOW_WIDTH
        if canvas_height <= 1:
            canvas_height = WINDOW_HEIGHT

        spacing_x = 140
        spacing_y = 120
        arrow_length = 32

        # Wind direction is the direction TOWARDS which the wind blows.
        angle = math.radians(self.wind_direction)
        dx = math.sin(angle) * arrow_length
        dy = -math.cos(angle) * arrow_length

        for x in range(60, canvas_width, spacing_x):
            for y in range(110, canvas_height, spacing_y):
                item = self.canvas.create_line(
                    x,
                    y,
                    x + dx,
                    y + dy,
                    fill="#f4e6b5",
                    width=2,
                    dash=(5, 4),
                    arrow=tk.LAST,
                    tags=("wind",)
                )
                self.wind_items.append(item)

        # The ship is drawn after the wind, so it naturally appears above it.
        self.animate_wind()


# -------------------------------
# 5. Wind animation update
#-------------------------------
    def animate_wind(self):
        """Move wind arrows continuously in the selected wind direction."""

        angle = math.radians(self.wind_direction)

        move_x = math.sin(angle) * self.wind_visual_speed
        move_y = -math.cos(angle) * self.wind_visual_speed

        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        if width <= 1:
            width = WINDOW_WIDTH
        if height <= 1:
            height = WINDOW_HEIGHT

        margin = 45

        for item in self.wind_items:
            self.canvas.move(item, move_x, move_y)

            coords = self.canvas.coords(item)
            if len(coords) < 4:
                continue

            x1, y1, x2, y2 = coords

            # Wrap horizontally when the arrow leaves the canvas.
            if x1 > width + margin:
                self.canvas.move(item, -width - 2 * margin, 0)
            elif x2 < -margin:
                self.canvas.move(item, width + 2 * margin, 0)

            # Wrap vertically when the arrow leaves the canvas.
            if y1 > height + margin:
                self.canvas.move(item, 0, -height - 2 * margin)
            elif y2 < -margin:
                self.canvas.move(item, 0, height + 2 * margin)

        self.after(50, self.animate_wind)


# -------------------------------
# 4. Keyboard input handling
#-------------------------------
    def key_down(self, event):
        """Add the pressed key to the set of currently pressed keys."""
        self.keys_pressed.add(event.keysym)
    
    
    def key_up(self, event):
        """Remove the released key from the set of currently pressed keys."""
        self.keys_pressed.discard(event.keysym)
        
        
#-------------------------------
# 4A. Tug heading update
# -------------------------------
    def update_tug_headings(self, dt):
        """Rotate each tug independently using keyboard controls."""

        for tug in self.tug_config:

            tug_name = tug["name"]

            # Get the left and right rotation keys for this tug
            left_key, right_key = self.tug_rotation_keys[tug_name]

            # Rotate left (port)
            if left_key in self.keys_pressed and right_key not in self.keys_pressed:

                tug["heading"] -= self.tug_turn_rate * dt

            # Rotate right (starboard)
            elif right_key in self.keys_pressed and left_key not in self.keys_pressed:

                tug["heading"] += self.tug_turn_rate * dt

            # Keep heading between 0 and 360 degrees
            tug["heading"] %= 360

    
##-------------------------------
# 4B. Tug movement update
##-------------------------------
    
    def update_tug_movement(self, dt, current_velocity_x, current_velocity_y):
        """Update individual tug movement using propulsion and towline forces."""

        for tug in self.tug_config:

            tug_name = tug["name"]
            # ---------------------------------
            # 1. Automatic reverse-towing command
            # ---------------------------------
            # All four tugs normally apply forward propulsion
            # along their own heading.

            movement = 1

            # Read current towline condition
            towline_distance = tug.get("towline_distance_m", 0.0)
            towline_rate = tug.get("towline_distance_rate_mps", 0.0)

            # Stop outward commanded propulsion near maximum length
            # only when the towline is still getting longer.

            safety_margin = 2.0

            if (
                towline_distance >= self.towline_max_length_m - safety_margin
                and towline_rate > 0.0
            ):
                movement = 0

            # ---------------------------------
            # 2. Tug mass
            # ---------------------------------

            tug_mass_kg = tug["displacement_t"] * 1000.0

            # ---------------------------------
            # 3. Resolve tug heading
            # ---------------------------------

            heading_rad = math.radians(tug["heading"])

            heading_x = math.sin(heading_rad)
            heading_y = math.cos(heading_rad)

            # Current velocity along tug heading
            forward_velocity = (
                tug["velocity_x_mps"] * heading_x
                + tug["velocity_y_mps"] * heading_y
            )

            # ---------------------------------
            # 4. Calculate propulsion force
            # ---------------------------------

            propulsion_force = 0.0

            if movement != 0:

                commanded_speed = movement * self.tug_move_speed

                speed_error = commanded_speed - forward_velocity

                propulsion_force = (
                    tug_mass_kg
                    * self.tug_speed_control_gain
                    * speed_error
                )

                # Maximum available propulsion force
                max_propulsion_force = (
                    self.tug_bollard_pull_tf
                    * self.tug_efficiency
                    * 9.80665
                    * 1000.0
                )

                propulsion_force = max(
                    -max_propulsion_force,
                    min(propulsion_force, max_propulsion_force)
                )

            # Resolve propulsion into world coordinates
            tug["propulsion_force_n"] = propulsion_force

            tug["propulsion_force_x_n"] = (
                propulsion_force * heading_x
            )

            tug["propulsion_force_y_n"] = (
                propulsion_force * heading_y
            )

            # ---------------------------------
            # 5. Read towline reaction force
            # ---------------------------------

            if self.tug_force_enabled:

                reaction_x = tug.get("towline_reaction_x_n", 0.0)
                reaction_y = tug.get("towline_reaction_y_n", 0.0)

            else:

                reaction_x = 0.0
                reaction_y = 0.0

            # ---------------------------------
            # 6. Calculate net force
            # ---------------------------------

            net_force_x = (
                tug["propulsion_force_x_n"] + reaction_x
            )

            net_force_y = (
                tug["propulsion_force_y_n"] + reaction_y
            )

            tug["net_force_x_n"] = net_force_x
            tug["net_force_y_n"] = net_force_y

            # ---------------------------------
            # 7. Calculate acceleration
            # ---------------------------------

            tug["acceleration_x_mps2"] = (
                net_force_x / tug_mass_kg
            )

            tug["acceleration_y_mps2"] = (
                net_force_y / tug_mass_kg
            )

            # ---------------------------------
            # 8. Update tug velocity
            # ---------------------------------

            tug["velocity_x_mps"] += (
                tug["acceleration_x_mps2"] * dt
            )

            tug["velocity_y_mps"] += (
                tug["acceleration_y_mps2"] * dt
            )


            # ---------------------------------
            # 9. Calculate tug SOG
            # ---------------------------------

            # Tug velocity is measured through water.
            # Current Y uses the screen-coordinate sign,
            # so reverse its sign for physical North-positive Y.

            tug_sog_x = (
                tug["velocity_x_mps"] + current_velocity_x
            )

            tug_sog_y = (
                tug["velocity_y_mps"] - current_velocity_y
            )

            tug["sog_x_mps"] = tug_sog_x
            tug["sog_y_mps"] = tug_sog_y

            tug["sog_mps"] = math.hypot(
                tug_sog_x,
                tug_sog_y
            )

            tug["sog_knots"] = (
                tug["sog_mps"] / 0.514444
            )

            # ---------------------------------
            # 10. Update tug canvas position
            # ---------------------------------

            display_scale = (
                self.pixels_per_meter * self.zoom_level
            )

            tug["canvas_x"] += (
                tug_sog_x * display_scale * dt
            )

            tug["canvas_y"] -= (
                tug_sog_y * display_scale * dt
            )
            
            
            # ---------------------------------
            # 11. Enforce maximum towline radius
            # ---------------------------------

            # Get the ship attachment point
            ship_attach_x, ship_attach_y = self.vessel_to_canvas(
                tug["x_m"],
                tug["y_m"]
            )

            # Estimate ship attachment point ground velocity.
            # This accounts for the ship moving while towing the tug.

            previous_attach = tug.get(
                "previous_ship_attachment",
                (ship_attach_x, ship_attach_y)
            )

            attachment_velocity_x = (
                (ship_attach_x - previous_attach[0])
                / (display_scale * dt)
            )

            attachment_velocity_y = (
                -(ship_attach_y - previous_attach[1])
                / (display_scale * dt)
            )

            tug["previous_ship_attachment"] = (
                ship_attach_x,
                ship_attach_y
            )

            # Calculate tug hull connection point
            heading_rad = math.radians(tug["heading"])

            dx = ship_attach_x - tug["canvas_x"]
            dy = ship_attach_y - tug["canvas_y"]

            toward_ship = (
                dx * math.cos(heading_rad)
                + dy * math.sin(heading_rad)
            )

            inward_direction = 1 if toward_ship >= 0 else -1

            half_beam = (
                self.tug_beam_px
                * self.zoom_level
                / 2
            )

            connection_x = (
                tug["canvas_x"]
                + inward_direction * half_beam * math.cos(heading_rad)
            )

            connection_y = (
                tug["canvas_y"]
                + inward_direction * half_beam * math.sin(heading_rad)
            )

            # Distance from ship attachment to tug hull connection
            dx = connection_x - ship_attach_x
            dy = connection_y - ship_attach_y

            distance_px = math.hypot(dx, dy)
            distance_m = distance_px / display_scale

            # If the 85 m limit is exceeded, move tug
            # back onto the permitted radius.

            if distance_m > self.towline_max_length_m:
                
                ## Count how many times the tug has been corrected
                tug["boundary_correction_count"] = (
                    tug.get("boundary_correction_count", 0) + 1
                )

                excess_px = (
                    distance_m - self.towline_max_length_m
                ) * display_scale

                tug["canvas_x"] -= (
                    dx / distance_px
                ) * excess_px

                tug["canvas_y"] -= (
                    dy / distance_px
                ) * excess_px

                distance_m = self.towline_max_length_m
                
                
                # Recalculate hull connection after boundary correction
                connection_x = (
                    tug["canvas_x"]
                    + inward_direction * half_beam * math.cos(heading_rad)
                )

                connection_y = (
                    tug["canvas_y"]
                    + inward_direction * half_beam * math.sin(heading_rad)
                )

                dx = connection_x - ship_attach_x
                dy = connection_y - ship_attach_y

                distance_px = math.hypot(dx, dy)

            # ---------------------------------
            # 12. Prevent outward velocity
            # ---------------------------------

            # Physical radial direction from ship towards tug
            radial_x = dx / distance_px if distance_px > 0 else 0.0
            radial_y = -dy / distance_px if distance_px > 0 else 0.0

            # Tug ground velocity relative to ship attachment
            relative_velocity_x = (
                tug_sog_x - attachment_velocity_x
            )

            relative_velocity_y = (
                tug_sog_y - attachment_velocity_y
            )

            # Positive value means the tug is moving outward
            outward_velocity = (
                relative_velocity_x * radial_x
                + relative_velocity_y * radial_y
            )

            # At the maximum radius, remove outward velocity
            if (
                distance_m >= self.towline_max_length_m - 0.001
                and outward_velocity > 0.0
            ):

                tug["velocity_x_mps"] -= (
                    outward_velocity * radial_x
                )

                tug["velocity_y_mps"] -= (
                    outward_velocity * radial_y
                )

            # Refresh SOG after any velocity correction
            tug["sog_x_mps"] = (
                tug["velocity_x_mps"] + current_velocity_x
            )

            tug["sog_y_mps"] = (
                tug["velocity_y_mps"] - current_velocity_y
            )

            tug["sog_mps"] = math.hypot(
                tug["sog_x_mps"],
                tug["sog_y_mps"]
            )

            tug["sog_knots"] = (
                tug["sog_mps"] / 0.514444
            )

#-------------------------------
# 5. Ship rotation 
#-------------------------------
    def rotate_ship(self, angle_degrees):
        """Rotate the ship's drawing around its centre."""

        angle = math.radians(angle_degrees)

        cx = self.ship_center_x
        cy = self.ship_center_y

        for item in list(self.canvas.find_withtag("ship")):
            item_type = self.canvas.type(item)
            coords = self.canvas.coords(item)

            # Rotate polygon points
            if item_type == "polygon":
                new_coords = []

                for i in range(0, len(coords), 2):
                    x, y = coords[i], coords[i + 1]

                    dx = x - cx
                    dy = y - cy

                    new_x = cx + dx * math.cos(angle) - dy * math.sin(angle)
                    new_y = cy + dx * math.sin(angle) + dy * math.cos(angle)

                    new_coords.extend([new_x, new_y])

                self.canvas.coords(item, *new_coords)

            # Convert rectangles into polygons so they can rotate
            elif item_type == "rectangle":
                x1, y1, x2, y2 = coords

                points = [
                    (x1, y1), (x2, y1),
                    (x2, y2), (x1, y2)
                ]

                rotated = []
                for x, y in points:
                    dx, dy = x - cx, y - cy
                    rotated.extend([
                        cx + dx * math.cos(angle) - dy * math.sin(angle),
                        cy + dx * math.sin(angle) + dy * math.cos(angle)
                    ])

                options = self.canvas.itemconfigure(item)
                fill = options["fill"][-1]
                outline = options["outline"][-1]
                width = options["width"][-1]

                self.canvas.delete(item)
                self.canvas.create_polygon(
                    *rotated,
                    fill=fill,
                    outline=outline,
                    width=width,
                    tags="ship"
                )

            # Rotate text position (text itself remains horizontal)
            elif item_type == "text":
                x, y = coords
                dx, dy = x - cx, y - cy

                self.canvas.coords(
                    item,
                    cx + dx * math.cos(angle) - dy * math.sin(angle),
                    cy + dx * math.sin(angle) + dy * math.cos(angle)
                )


# -------------------------------
# 6. Ship physics update
# -------------------------------
    def update_ship(self):
        # Simulation time step: 30 milliseconds
        dt = 0.03
        
        
        self.diagnostic_frame_counter += 1
        
        # 1. ENGINE AND SPEED

        if "Up" in self.keys_pressed:

            # Engine accelerates the ship
            self.ship_speed += self.acceleration * dt

        elif "Down" in self.keys_pressed:

            # Apply braking
            self.ship_speed -= self.braking * dt

        else:

            # No acceleration or braking command.
            # Maintain the existing speed for now.
            pass

        # Keep the ship moving forward only
        self.ship_speed = max(
            0.0,
            min(self.max_speed, self.ship_speed)
        )

        # 2. RUDDER COMMAND
        # Left = port rudder; Right = starboard rudder
        self.rudder_command = 0.0

        if "Left" in self.keys_pressed and "Right" not in self.keys_pressed:
            self.rudder_command = -self.max_rudder_angle

        elif "Right" in self.keys_pressed and "Left" not in self.keys_pressed:
            self.rudder_command = self.max_rudder_angle

        # 3. RUDDER LAG
        # Actual rudder follows the command gradually instead of instantly
        rudder_difference = self.rudder_command - self.rudder_angle
        max_rudder_change = self.rudder_rate * dt

        rudder_change = max(
            -max_rudder_change,
            min(max_rudder_change, rudder_difference)
        )

        self.rudder_angle += rudder_change

        # 4. HYDRODYNAMIC TURNING
        # Less forward speed means less rudder effectiveness
        speed_factor = self.ship_speed / self.max_speed

        target_turn_rate = (
            self.max_turn_rate
            * (self.rudder_angle / self.max_rudder_angle)
            * speed_factor
        )

        # Turning inertia: actual rate of turn approaches its target gradually
        turn_response = min(1.0, dt / self.turn_inertia)

        self.rate_of_turn += (
            target_turn_rate - self.rate_of_turn
        ) * turn_response
        
        
        # ==================================================
        # STAGE 3: INTEGRATE TUG TURNING MOMENT INTO SHIP YAW
        # ==================================================

        # Convert tug turning moment into angular acceleration.
        # Moment is in N.m; yaw inertia is in kg.m².
        tug_yaw_acceleration_rad_s2 = (
            self.total_towline_moment_nm
            / self.ship_yaw_inertia_kgm2
        )

        # Convert angular acceleration from radians to degrees.
        tug_yaw_acceleration_deg_s2 = math.degrees(
            tug_yaw_acceleration_rad_s2
        )

        # Integrate tug-induced yaw rate.
        self.tug_yaw_rate_deg_s += (
            tug_yaw_acceleration_deg_s2 * dt
        )

        # Apply preliminary damping to the tug-induced yaw rate.
        self.tug_yaw_rate_deg_s *= max(
            0.0,
            1.0 - self.tug_yaw_damping * dt
        )

        #------------------NEW CODE BELOW-------------------
        
        # Calculate the heading change based on the rate of turn
        
        # 5. CALCULATE THE CURVED MOVEMENT

        # Calculate heading during this frame
        # heading_change = self.rate_of_turn * dt
        # movement_heading = self.heading + heading_change / 2.0
        
        
        # Combine rudder-induced and tug-induced yaw rates.
        total_yaw_rate = (
            self.rate_of_turn
            + self.tug_yaw_rate_deg_s
        )

        # Calculate the heading change based on the combined yaw rate.
        heading_change = total_yaw_rate * dt

        # Calculate heading during this frame.
        movement_heading = self.heading + heading_change / 2.0

        angle = math.radians(movement_heading)

        # --------------------------------
        # A. Ship velocity through water
        # --------------------------------

        # ship_speed is currently measured in pixels/second.
        # Convert it into metres/second.
        # ship_speed_mps = self.ship_speed / self.pixels_per_meter
        ship_speed_mps = self.ship_speed

        ship_velocity_x = ship_speed_mps * math.sin(angle)
        ship_velocity_y = -ship_speed_mps * math.cos(angle)

        # --------------------------------
        # B. Ocean current velocity
        # --------------------------------

        current_angle = math.radians(self.current_direction)
        current_speed_mps = self.knots_to_mps(self.current_speed)

        current_velocity_x = (
            current_speed_mps * math.sin(current_angle)
        )

        current_velocity_y = (
            -current_speed_mps * math.cos(current_angle)
        )

        # --------------------------------
        # C. Wind velocity
        # --------------------------------

        wind_angle = math.radians(self.wind_direction)
        wind_speed_mps = self.knots_to_mps(self.wind_speed)

        wind_velocity_x = wind_speed_mps * math.sin(wind_angle)
        wind_velocity_y = -wind_speed_mps * math.cos(wind_angle)

        # Estimate vessel ground velocity before wind acceleration
        base_velocity_x = ship_velocity_x + current_velocity_x
        base_velocity_y = ship_velocity_y + current_velocity_y

        # Include existing wind-induced drift
        base_velocity_x += self.wind_velocity_x
        base_velocity_y += self.wind_velocity_y
        
        
        

        # --------------------------------
        # D. Relative wind velocity
        # --------------------------------

        relative_wind_x = wind_velocity_x - base_velocity_x
        relative_wind_y = wind_velocity_y - base_velocity_y

        relative_wind_speed = math.sqrt(
            relative_wind_x ** 2 + relative_wind_y ** 2
        )

        # --------------------------------
        # E. Wind force
        # --------------------------------

        wind_force = (
            0.5
            * self.air_density
            * self.wind_drag_coefficient
            * self.windage_area
            * relative_wind_speed ** 2
        )

        if relative_wind_speed > 0.001:

            wind_force_x = (
                wind_force
                * relative_wind_x
                / relative_wind_speed
            )

            wind_force_y = (
                wind_force
                * relative_wind_y
                / relative_wind_speed
            )

        else:
            wind_force_x = 0.0
            wind_force_y = 0.0

        # --------------------------------
        # F. Wind acceleration
        # --------------------------------

        wind_acceleration_x = (
            wind_force_x / self.vessel_mass
        ) * self.wind_effect_scale

        wind_acceleration_y = (
            wind_force_y / self.vessel_mass
        ) * self.wind_effect_scale

        self.wind_velocity_x += wind_acceleration_x * dt
        self.wind_velocity_y += wind_acceleration_y * dt

        # Hydrodynamic damping of wind-induced drift
        wind_damping = 0.10

        self.wind_velocity_x *= max(0.0, 1.0 - wind_damping * dt)
        self.wind_velocity_y *= max(0.0, 1.0 - wind_damping * dt)
        
        
        # Store environmental velocity (current + wind)
        self.environment_velocity_x_mps = (
            current_velocity_x + self.wind_velocity_x
        )

        self.environment_velocity_y_mps = (
            current_velocity_y + self.wind_velocity_y
        )

        
        
        # --------------------------------
        # G. Total ground velocity
        # --------------------------------

        ground_velocity_x = (
            ship_velocity_x
            + current_velocity_x
            + self.wind_velocity_x
            + self.tug_velocity_x_mps
        )

        ground_velocity_y = (
            ship_velocity_y
            + current_velocity_y
            + self.wind_velocity_y
            - self.tug_velocity_y_mps
        )
        
        # Store final ground velocity after tug contribution
        self.ground_velocity_x_mps = ground_velocity_x
        self.ground_velocity_y_mps = ground_velocity_y
        
         
        # Calculate Speed Over Ground in knots
        self.speed_over_ground = (
            math.sqrt(
                ground_velocity_x ** 2
                + ground_velocity_y ** 2
            ) / 0.514444
        )
        
        
        apparent_wind_direction = (
            math.degrees(
                math.atan2(relative_wind_x, -relative_wind_y)
            ) % 360
        )

        
        self.canvas.itemconfig(
            self.speed_readout,
            text=(
                f"STW: {self.mps_to_knots(self.ship_speed):.2f} kn"
                f" | SOG: {self.speed_over_ground:.2f} kn"
            )
        )
        
        # --------------------------------
        # Convert physical movement into screen pixels
        # --------------------------------

        # Effective display scale changes with zoom.
        display_pixels_per_meter = (
            self.pixels_per_meter * self.zoom_level
        )

        # Convert ground velocity (m/s) into screen movement (pixels).
        dx = (
            ground_velocity_x
            * display_pixels_per_meter
            * dt
        )

        dy = (
            ground_velocity_y
            * display_pixels_per_meter
            * dt
        )


        #--------------new code above End here-------------------
        
        
        # 6. ROTATE THE SHIP'S DRAWING
        if abs(heading_change) > 0.0001:
            self.rotate_ship(heading_change)

        # 7. MOVE THE WHOLE SHIP
        
        screen_dx = dx
        screen_dy = dy

        self.canvas.move("ship", screen_dx, screen_dy)

        # Update the ship's drawing centre
        self.ship_center_x += screen_dx
        self.ship_center_y += screen_dy
        
        
        # Update the ship's real-world position in metres.
        # World X increases towards East.
        # World Y increases towards North.

        self.ship_x_m += ground_velocity_x * dt
        self.ship_y_m -= ground_velocity_y * dt
        
        
        # Update the vessel's heading
        self.heading = (self.heading + heading_change) % 360
        
        # Update individual tug headings
        self.update_tug_headings(dt)
        
        # Update independent tug movement
        # self.update_tug_movement(dt)
        self.update_tug_movement(
            dt,
            current_velocity_x,
            current_velocity_y
        )
        
        # Update tugboat positions after ship movement and rotation
        self.draw_tugs()
        
        # ==================================================
        # STAGE 2: INTEGRATE TUG FORCES INTO SHIP VELOCITY
        # ==================================================

        # Calculate tug-induced acceleration
        self.tug_acceleration_x = (
            self.total_towline_force_x_n / self.vessel_mass
        )

        self.tug_acceleration_y = (
            self.total_towline_force_y_n / self.vessel_mass
        )

        # Update tug-induced velocity
        self.tug_velocity_x_mps += (
            self.tug_acceleration_x * dt
        )

        self.tug_velocity_y_mps += (
            self.tug_acceleration_y * dt
        )
        
        # Update the target marker position
        self.draw_target_marker()
        
        self.print_diagnostics()


        # 8. CONTINUE THE SIMULATION
        self.after(30, self.update_ship)
        
        
        
    
# ==================================================
# STAGE 3.1: DRAW ONE TUGBOAT
# ==================================================

    def draw_one_tug(self, center_x, center_y, heading, tug_name):
        
        # Apply the current zoom level to tugboat dimensions
        zoom = self.zoom_level

        half_length = (self.tug_length_px * zoom) / 2
        half_beam = (self.tug_beam_px * zoom) / 2

        # Scale the bow and stern shape details
        bow_offset = 7 * zoom
        stern_offset = 4 * zoom

        #Define the tugboat shape as a polygon
        points = [
            (0, -half_length),
            (half_beam, -half_length + bow_offset),
            (half_beam, half_length - stern_offset),
            (0, half_length),
            (-half_beam, half_length - stern_offset),
            (-half_beam, -half_length + bow_offset)
        ]

        # Rotate the tugboat according to its heading
        angle_rad = math.radians(heading)

        rotated_points = []

        for x, y in points:

            rotated_x = (
                x * math.cos(angle_rad)
                - y * math.sin(angle_rad)
            )

            rotated_y = (
                x * math.sin(angle_rad)
                + y * math.cos(angle_rad)
            )

            rotated_points.extend([
                center_x + rotated_x,
                center_y + rotated_y
            ])

        # Draw tugboat hull
        hull = self.canvas.create_polygon(
            rotated_points,
            fill="#008000",
            outline="white",
            width=1,
            tags=("tug",)
        )

        # Draw tug name
        label = self.canvas.create_text(
            center_x,
            center_y + 22 * zoom,
            text=tug_name,
            fill="white",
            font=("Arial", max(6, int(8 * zoom)), "bold"),
            tags=("tug",)
        )

        return [hull, label]
    
    
    
# ==================================================
# STAGE 3.2: CONVERT VESSEL POSITION TO CANVAS
# ==================================================

    def vessel_to_canvas(self, local_x, local_y):

        # Convert ship heading into radians
        heading_rad = math.radians(self.heading)

        # Convert vessel-local position into canvas position
        rotated_x = (
            local_x * math.sin(heading_rad)
            + local_y * math.cos(heading_rad)
        )

        rotated_y = (
            -local_x * math.cos(heading_rad)
            + local_y * math.sin(heading_rad)
        )

        # Convert metres into pixels
        
        pixel_x = rotated_x * self.pixels_per_meter * self.zoom_level
        pixel_y = rotated_y * self.pixels_per_meter * self.zoom_level

        # Add ship centre position
        canvas_x = self.ship_center_x + pixel_x
        canvas_y = self.ship_center_y + pixel_y

        return canvas_x, canvas_y
    
    
    
# ==================================================
# STAGE 3.3: TEST VESSEL COORDINATES
# ==================================================

    def test_vessel_coordinates(self):

        original_heading = self.heading

        # print("\n========== COORDINATE TEST ==========")

        # Test 1: Ship heading North
        self.heading = 0

        bow_x, bow_y = self.vessel_to_canvas(100, 0)
        starboard_x, starboard_y = self.vessel_to_canvas(0, 100)


        # Test 2: Ship heading East
        self.heading = 90

        bow_x, bow_y = self.vessel_to_canvas(100, 0)
        starboard_x, starboard_y = self.vessel_to_canvas(0, 100)


        # Restore the original heading
        self.heading = original_heading

        # print("\n====================================\n")
        
        
    
# ==================================================
# STAGE 3.4: DRAW ALL FOUR TUGBOATS
# ==================================================
        
    def draw_tugs(self):

        self.canvas.delete("tug")
        self.tug_canvas_items = []

        for tug in self.tug_config:

            # Use the saved independent canvas position
            tug_x = tug["canvas_x"]
            tug_y = tug["canvas_y"]

            tug_items = self.draw_one_tug(
                tug_x,
                tug_y,
                # self.heading,
                tug["heading"],
                tug["name"]
            )

            self.tug_canvas_items.append(tug_items)

        # Redraw towlines after positioning all tugs
        self.draw_towlines()


## ==================================================
# STAGE 3.5: DRAW TOWLINES
## ==================================================
    def draw_towlines(self):
        """Draw towlines from each tug to its ship attachment point."""

        # Remove previous towlines
        self.canvas.delete("towline")

        # ---------------------------------
        # STAGE 1: Reset total tug forces
        # ---------------------------------

        self.total_towline_force_x_n = 0.0
        self.total_towline_force_y_n = 0.0
        
        # Reset total turning moment
        self.total_towline_moment_nm = 0.0
        
        # Ship heading in radians
        ship_heading_rad = math.radians(self.heading)
        
        

        for tug in self.tug_config:
            
            # Vessel heading in radians
            # Individual tug heading in radians
            heading_rad = math.radians(tug["heading"])

            # 1. Ship attachment point
            ship_x, ship_y = self.vessel_to_canvas(
                tug["x_m"],
                tug["y_m"]
            )

            
            # 2. Tugboat centre position
            # Use saved independent canvas coordinates
            tug_x = tug["canvas_x"]
            tug_y = tug["canvas_y"]

            # 3. Distance from tug centre to its hull edge
            half_beam = (
                self.tug_beam_px
                * self.zoom_level
                / 2
            )

            
            # 4. Determine which side of the tug faces the Q-Max

            # Vector from tug centre towards ship attachment
            dx = ship_x - tug_x
            dy = ship_y - tug_y

            # Project this direction onto the tug's beam axis
            toward_ship = (
                dx * math.cos(heading_rad)
                + dy * math.sin(heading_rad)
            )

            # Select the inward-facing side
            if toward_ship >= 0:
                inward_direction = 1
            else:
                inward_direction = -1


            # 5. Calculate inward-facing hull connection point
            connection_x = (
                tug_x
                + inward_direction * half_beam * math.cos(heading_rad)
            )

            connection_y = (
                tug_y
                + inward_direction * half_beam * math.sin(heading_rad)
            )
            
            
            # 6. Calculate actual towline distance in pixels
            distance_px = math.hypot(
                connection_x - ship_x,
                connection_y - ship_y
            )

            # Convert canvas distance into metres
            display_scale = (
                self.pixels_per_meter * self.zoom_level
            )

            distance_m = distance_px / display_scale

            # Save the calculated distance for this tug
            tug["towline_distance_m"] = distance_m
            
            
            # ---------------------------------
            # Towline distance rate
            # ---------------------------------

            previous_distance = tug.get(
                "towline_previous_distance_m",
                distance_m
            )

            tug["towline_distance_rate_mps"] = (
                distance_m - previous_distance
            ) / 0.03

            tug["towline_previous_distance_m"] = distance_m
            
            
            # Record the maximum distance reached during simulation
            tug["towline_max_observed_m"] = max(
                tug.get("towline_max_observed_m", 0.0),
                distance_m
            )
            
            # ---------------------------------
            # Maximum deployed towline monitoring
            # ---------------------------------

            tug["towline_remaining_m"] = max(
                0.0,
                self.towline_max_length_m - distance_m
            )

            tug["towline_limit_reached"] = (
                distance_m >= self.towline_max_length_m
            )
            
            
            # Calculate towline extension beyond its configured length
            tug["towline_extension_m"] = max(
                0.0,
                distance_m - self.towline_length_m
            )
            
            
            # Calculate towline extension rate

            previous_extension = self.towline_previous_extension.get(
                tug["name"],
                tug["towline_extension_m"]
            )

            extension_rate = (
                tug["towline_extension_m"] - previous_extension
            ) / 0.03

            # Save extension rate for this tug
            tug["towline_extension_rate"] = extension_rate

            # Store current extension for the next update
            self.towline_previous_extension[tug["name"]] = (
                tug["towline_extension_m"]
            )
            
            
            # ---------------------------------
            # Calculate spring-damper tension
            # ---------------------------------

            # 1. Spring tension
            spring_tension = (
                self.towline_stiffness
                * tug["towline_extension_m"]
            )

            # 2. Damping contribution
            damping_tension = (
                self.towline_damping
                * tug["towline_extension_rate"]
            )            
            
            # 3. Calculate required towline tension
            required_tension = max(
                0.0,
                spring_tension + damping_tension
            )

            
            effective_bollard_pull_n = (
                self.tug_bollard_pull_tf
                * self.tug_efficiency
                * 9.80665
                * 1000
            )

            # 5. Limit actual towline tension
            tug["towline_tension_required_n"] = required_tension

            tug["towline_tension_n"] = min(
                required_tension,
                effective_bollard_pull_n
            )

            # Save individual components for inspection
            tug["spring_tension_n"] = spring_tension
            tug["damping_tension_n"] = damping_tension
            
            
            # ---------------------------------
            # STAGE 1: TOWLINE FORCE DIRECTION
            # ---------------------------------

            # Direction from ship attachment point towards tug
            force_dx_screen = connection_x - ship_x
            force_dy_screen = connection_y - ship_y

            # Actual distance in pixels
            force_distance_px = math.hypot(
                force_dx_screen,
                force_dy_screen
            )

            if force_distance_px > 0.001:

                # Resolve towline tension into physical X and Y forces.
                # Screen Y is inverted because positive physical Y is North.

                tug["towline_force_x_n"] = (
                    tug["towline_tension_n"]
                    * force_dx_screen
                    / force_distance_px
                )

                tug["towline_force_y_n"] = (
                    tug["towline_tension_n"]
                    * -force_dy_screen
                    / force_distance_px
                )

            else:

                tug["towline_force_x_n"] = 0.0
                tug["towline_force_y_n"] = 0.0
                
                
            
            # ---------------------------------
            # Calculate individual tug turning moment
            # ---------------------------------

            if self.tug_force_enabled:

                # Tug attachment position relative to ship centre
                moment_arm_forward = tug["x_m"]
                moment_arm_starboard = tug["y_m"]

                # Convert towline force into ship-local coordinates

                forward_force = (
                    tug["towline_force_x_n"] * math.sin(ship_heading_rad)
                    + tug["towline_force_y_n"] * math.cos(ship_heading_rad)
                )

                starboard_force = (
                    tug["towline_force_x_n"] * math.cos(ship_heading_rad)
                    - tug["towline_force_y_n"] * math.sin(ship_heading_rad)
                )

                # Calculate clockwise-positive turning moment
                tug_moment_nm = (
                    moment_arm_forward * starboard_force
                    - moment_arm_starboard * forward_force
                )

                # Store individual tug moment
                tug["towline_moment_nm"] = tug_moment_nm

                # Add to total ship turning moment
                self.total_towline_moment_nm += tug_moment_nm

            else:

                tug["towline_moment_nm"] = 0.0


            
            # ---------------------------------
            # Calculate towline reaction on tug
            # ---------------------------------

            tug["towline_reaction_x_n"] = (
                -tug["towline_force_x_n"]
            )

            tug["towline_reaction_y_n"] = (
                -tug["towline_force_y_n"]
            )
            
            
            # Add this tug's force only when tug-force transmission is enabled
            if self.tug_force_enabled:

                self.total_towline_force_x_n += tug["towline_force_x_n"]

                self.total_towline_force_y_n += tug["towline_force_y_n"]
            
            

            # Determine whether the towline has reached its limit
            tug["towline_status"] = (
                "TAUT"
                if distance_m >= self.towline_length_m
                else "SLACK"
            )

            
            # 7. Draw towline based on its status

            if tug["towline_status"] == "TAUT":

                # TAUT towline: straight red line
                self.canvas.create_line(
                    ship_x, ship_y,
                    connection_x, connection_y,
                    fill="#ff3333",
                    width=max(1, 2 * self.zoom_level),
                    tags=("towline",)
                )

            else:

                # SLACK towline: slightly curved orange line

                # Midpoint between ship and tug connection
                mid_x = (ship_x + connection_x) / 2
                mid_y = (ship_y + connection_y) / 2

                # Calculate perpendicular direction
                line_dx = connection_x - ship_x
                line_dy = connection_y - ship_y

                line_length = math.hypot(line_dx, line_dy)

                if line_length > 0:

                    # Small curve offset
                    curve_amount = 8 * self.zoom_level

                    curve_x = mid_x - (line_dy / line_length) * curve_amount
                    curve_y = mid_y + (line_dx / line_length) * curve_amount

                else:
                    curve_x = mid_x
                    curve_y = mid_y

                # Draw curved slack towline
                self.canvas.create_line(
                    ship_x, ship_y,
                    curve_x, curve_y,
                    connection_x, connection_y,
                    fill="#f5a623",
                    width=max(1, 2 * self.zoom_level),
                    smooth=True,
                    splinesteps=24,
                    tags=("towline",)
                )
                

        total_force = math.hypot(
            self.total_towline_force_x_n,
            self.total_towline_force_y_n
        )


# -------------------------------
# 7. LNG Cargo Calculator 
#------------------------------- 
    def open_cargo_calculator(self):
        """Open the LNG cargo calculator without changing the ship canvas."""

        # Reuse the existing calculator window if it is already open.
        if self.cargo_window is not None and self.cargo_window.winfo_exists():
            self.cargo_window.lift()
            return

        self.cargo_window = tk.Toplevel(self)
        self.cargo_window.title("Q-Max LNG Cargo Calculator")
        self.cargo_window.geometry("760x700")
        self.cargo_window.minsize(650, 550)

        window = self.cargo_window

        # Main layout
        main = ttk.Frame(window, padding=12)
        main.pack(fill="both", expand=True)

        ttk.Label(
            main,
            text="Q-MAX LNG CARGO CONFIGURATION",
            font=("Arial", 15, "bold")
        ).pack(anchor="w", pady=(0, 12))

        # Vessel/cargo input fields
        inputs = ttk.LabelFrame(
            main,
            text="Vessel and cargo properties",
            padding=10
        )
        inputs.pack(fill="x", pady=(0, 10))

        fields = [
            ("Total cargo capacity (m³)", self.cargo_capacity),
            ("Default loading (%)", self.cargo_loading),
            ("LNG density (kg/m³)", self.lng_density),
            ("LNG temperature (°C)", self.lng_temperature),
            ("Maximum fill limit (%)", self.max_fill_limit),
            ("Number of cargo tanks", self.cargo_tank_count),
        ]

        for row, (label_text, variable) in enumerate(fields):
            ttk.Label(inputs, text=label_text).grid(
                row=row, column=0, sticky="w", padx=5, pady=4
            )

            entry = ttk.Entry(
                inputs,
                textvariable=variable,
                width=16
            )
            entry.grid(row=row, column=1, sticky="e", padx=5, pady=4)

        inputs.columnconfigure(0, weight=1)

        # Tank configuration table
        tank_frame = ttk.LabelFrame(
            main,
            text="Individual tank configuration",
            padding=8
        )
        tank_frame.pack(fill="both", expand=True, pady=(0, 10))

        self.tank_rows_frame = ttk.Frame(tank_frame)
        self.tank_rows_frame.pack(fill="both", expand=True)

        # Summary results
        results = ttk.LabelFrame(
            main,
            text="Calculated cargo summary",
            padding=10
        )
        results.pack(fill="x")

        self.cargo_volume_label = ttk.Label(results, text="Cargo volume: —")
        self.cargo_volume_label.pack(anchor="w", pady=2)

        self.cargo_mass_label = ttk.Label(results, text="Cargo mass: —")
        self.cargo_mass_label.pack(anchor="w", pady=2)

        self.remaining_capacity_label = ttk.Label(
            results, text="Remaining capacity: —"
        )
        self.remaining_capacity_label.pack(anchor="w", pady=2)

        self.cargo_warning_label = ttk.Label(
            results, text="", foreground="red"
        )
        self.cargo_warning_label.pack(anchor="w", pady=(5, 0))

        # Changing tank count rebuilds the table.
        self.cargo_tank_count.trace_add(
            "write", self._rebuild_tank_rows
        )

        # Changes to these properties recalculate the results.
        for variable in (
            self.cargo_capacity,
            self.cargo_loading,
            self.lng_density,
            self.lng_temperature,
            self.max_fill_limit,
        ):
            variable.trace_add("write", self._refresh_cargo_calculation)

        self._rebuild_tank_rows()
        self._refresh_cargo_calculation()

        window.protocol("WM_DELETE_WINDOW", self._close_cargo_calculator)
        
    

    # ==================================================
    # TUG SETTINGS WINDOW
    # ==================================================

    def open_tug_settings(self):

        tug_window = tk.Toplevel(self)
        self.tug_settings_window = tug_window

        tug_window.title("Tug Settings")
        tug_window.geometry("420x350")
        tug_window.configure(bg="#0b1924")

        tk.Label(
            tug_window,
            text="Tug Displacement Settings",
            bg="#0b1924",
            fg="white",
            font=("Arial", 13, "bold")
        ).pack(pady=15)

        # Store input variables
        self.tug_displacement_vars = {}

        for tug in self.tug_config:

            row = tk.Frame(
                tug_window,
                bg="#0b1924"
            )
            row.pack(fill="x", padx=25, pady=7)

            tk.Label(
                row,
                text=tug["name"],
                width=12,
                anchor="w",
                bg="#0b1924",
                fg="white"
            ).pack(side="left")

            displacement_var = tk.StringVar(
                value=str(tug["displacement_t"])
            )

            self.tug_displacement_vars[tug["name"]] = displacement_var

            tk.Entry(
                row,
                textvariable=displacement_var,
                width=12
            ).pack(side="left", padx=8)

            tk.Label(
                row,
                text="tonnes",
                bg="#0b1924",
                fg="white"
            ).pack(side="left")

        # Save button
        tk.Button(
            tug_window,
            text="Save Settings",
            command=self.save_tug_settings,
            bg="#37664c",
            fg="white",
            relief="flat"
        ).pack(pady=20)



    # ==================================================
    # SAVE TUG SETTINGS
    # ==================================================

    def save_tug_settings(self):

        try:

            for tug in self.tug_config:

                tug_name = tug["name"]

                displacement = float(
                    self.tug_displacement_vars[tug_name].get()
                )

                # Validate displacement
                if displacement <= 0:
                    raise ValueError(
                        f"{tug_name} displacement must be greater than zero."
                    )

                # Save displacement
                tug["displacement_t"] = displacement

            
            messagebox.showinfo(
                "Tug Settings",
                "Tug displacement settings saved successfully."
            )

            # Close the Tug Settings window
            self.tug_settings_window.destroy()

        except ValueError as error:
            messagebox.showerror(
                "Invalid Input",
                str(error)
            )



# -------------------------------
# 8. Close cargo calculator
#------------------------------
    def _close_cargo_calculator(self):
        """Close the calculator and remove its window reference."""

        if self.cargo_window is not None:
            self.cargo_window.destroy()

        self.cargo_window = None
        self.tank_loading_vars = []
        self.tank_result_labels = []

# -------------------------------
# 9. Rebuild tank rows
#------------------------------
    def _rebuild_tank_rows(self, *_):
        """Create one editable loading row for each cargo tank."""

        if self.cargo_window is None or not self.cargo_window.winfo_exists():
            return

        try:
            count = self.cargo_tank_count.get()
            if not 1 <= count <= 20:
                return
        except (tk.TclError, ValueError):
            return

        # Remove the previous table.
        for widget in self.tank_rows_frame.winfo_children():
            widget.destroy()

        self.tank_loading_vars = []
        self.tank_result_labels = []

        headings = [
            "Tank",
            "Capacity (m³)",
            "Loading (%)",
            "Volume (m³)",
            "Mass (t)",
        ]

        for column, heading in enumerate(headings):
            ttk.Label(
                self.tank_rows_frame,
                text=heading,
                font=("Arial", 9, "bold")
            ).grid(row=0, column=column, padx=4, pady=5, sticky="w")

        for index in range(count):
            row = index + 1

            ttk.Label(
                self.tank_rows_frame,
                text=f"Tank {index + 1}"
            ).grid(row=row, column=0, padx=4, pady=3, sticky="w")

            capacity_label = ttk.Label(self.tank_rows_frame, text="—")
            capacity_label.grid(row=row, column=1, padx=4, pady=3)

            loading_var = tk.DoubleVar(value=self.cargo_loading.get())
            loading_entry = ttk.Entry(
                self.tank_rows_frame,
                textvariable=loading_var,
                width=9
            )
            loading_entry.grid(row=row, column=2, padx=4, pady=3)

            volume_label = ttk.Label(self.tank_rows_frame, text="—")
            volume_label.grid(row=row, column=3, padx=4, pady=3)

            mass_label = ttk.Label(self.tank_rows_frame, text="—")
            mass_label.grid(row=row, column=4, padx=4, pady=3)

            self.tank_loading_vars.append(loading_var)
            self.tank_result_labels.append(
                (capacity_label, volume_label, mass_label)
            )

            loading_var.trace_add(
                "write", self._refresh_cargo_calculation
            )

        self._refresh_cargo_calculation()

# -------------------------------
# 10. Refresh cargo calculation
#-------------------------------
    def _refresh_cargo_calculation(self, *_):
        """Calculate cargo volume and mass for all tanks."""

        if self.cargo_window is None or not self.cargo_window.winfo_exists():
            return

        try:
            capacity = self.cargo_capacity.get()
            density = self.lng_density.get()
            temperature = self.lng_temperature.get()
            fill_limit = self.max_fill_limit.get()
            count = self.cargo_tank_count.get()

            if capacity <= 0 or density <= 0:
                raise ValueError

            if not 1 <= count <= 20:
                raise ValueError

            if not 0 < fill_limit <= 100:
                raise ValueError

            if not -200 <= temperature <= 0:
                raise ValueError

            if len(self.tank_loading_vars) != count:
                self._rebuild_tank_rows()
                return

            tank_capacity = capacity / count
            total_volume = 0.0
            warnings = []

            for index, loading_var in enumerate(self.tank_loading_vars):
                loading = loading_var.get()

                if not 0 <= loading <= 100:
                    raise ValueError

                volume = tank_capacity * loading / 100.0
                mass_tonnes = volume * density / 1000.0

                total_volume += volume

                capacity_label, volume_label, mass_label = (
                    self.tank_result_labels[index]
                )

                capacity_label.config(text=f"{tank_capacity:,.1f}")
                volume_label.config(text=f"{volume:,.1f}")
                mass_label.config(text=f"{mass_tonnes:,.1f}")

                if loading > fill_limit:
                    warnings.append(
                        f"Tank {index + 1} exceeds the fill limit "
                        f"({loading:.1f}% > {fill_limit:.1f}%)."
                    )

            total_mass = total_volume * density / 1000.0
            remaining = capacity - total_volume
            overall_loading = total_volume / capacity * 100.0

            self.cargo_volume_label.config(
                text=f"Cargo volume: {total_volume:,.1f} m³ "
                    f"({overall_loading:.2f}% overall)"
            )

            self.cargo_mass_label.config(
                text=f"Cargo mass: {total_mass:,.1f} tonnes"
            )

            self.remaining_capacity_label.config(
                text=f"Remaining capacity: {remaining:,.1f} m³"
            )

            if warnings:
                warning_text = "\n".join(warnings)
                self.cargo_warning_label.config(
                    text=warning_text,
                    foreground="red"
                )
            else:
                self.cargo_warning_label.config(
                    text="All tank loading percentages are within the "
                        "configured fill limit.",
                    foreground="green"
                )

        except (tk.TclError, ValueError, ZeroDivisionError):
            self.cargo_volume_label.config(text="Cargo volume: check inputs")
            self.cargo_mass_label.config(text="Cargo mass: check inputs")
            self.remaining_capacity_label.config(
                text="Remaining capacity: check inputs"
            )
            self.cargo_warning_label.config(
                text="Enter valid numeric values. Tank loading must be 0–100%.",
                foreground="red"
            )
            
            
    
# ==================================================
# STAGE 2: TUG FORCE CALCULATION
# ==================================================

    def calculate_tug_forces(self):
        """Calculate the effective tug forces based on configuration and angles."""

        # print("\n========== TUG FORCE CALCULATION ==========")

        # 1. Calculate effective bollard pull
        effective_bp = (
            self.tug_bollard_pull_tf * self.tug_efficiency
        )

        # print(f"Effective BP per tug: {effective_bp:.2f} tf")

        # 2. Store calculated results
        self.tug_force_results = []

        # 3. Calculate force components for each tug
        for tug in self.tug_config:

            # Convert pulling angle from degrees to radians
            angle_rad = math.radians(tug["pull_angle_deg"])

            # Calculate force magnitudes
            longitudinal_force = effective_bp * math.sin(angle_rad)

            transverse_force = effective_bp * math.cos(angle_rad)

            # Apply direction signs
            longitudinal_force *= tug["longitudinal_sign"]

            transverse_force *= tug["transverse_sign"]

            # Store the results
            result = {
                "name": tug["name"],
                "Fx_tf": longitudinal_force,
                "Fy_tf": transverse_force
            }

            self.tug_force_results.append(result)


        # 4. Calculate total tug forces
        total_fx = sum(
            tug["Fx_tf"] for tug in self.tug_force_results
        )

        total_fy = sum(
            tug["Fy_tf"] for tug in self.tug_force_results
        )

        
        
        
        
    def initialize_tug_positions(self):
        """Calculate and save the initial canvas position of each tug."""

        for tug in self.tug_config:

            tug_x, tug_y = self.vessel_to_canvas(
                tug["tug_x_m"],
                tug["tug_y_m"]
            )

            # Save independent canvas coordinates
            tug["canvas_x"] = tug_x
            tug["canvas_y"] = tug_y
            
            # Give each tug its own initial heading
            # tug["heading"] = self.heading
            # Point tug opposite to ship heading
            # Tug heading is calculated as ship heading + 180 degrees, wrapped to 0-360 range
            tug["heading"] = (self.heading + 180.0) % 360.0
            
            # TEMPORARY TEST: Make Tug 4 heading different
            # if tug["name"] == "Tug 4":
            #     tug["heading"] = 200.0
            


# -------------------------------
# Main program entry point
#--------------------------------

if __name__ == "__main__":
    """
    Main entry point for the Q-Max Ship Navigation Simulation.
    This initializes the application and starts the main event loop.
    """
    app = QMaxShipCanvas()
    app.mainloop()
