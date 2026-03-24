"""
2D Orthographic View with Single Particle + Gravity + Velocity Graph + Restitution Control
- Left click to place a new circle (zero initial velocity) – replaces any existing particle
- Gravity pulls particle downward (negative Y)
- Particle bounces off world bounds with adjustable restitution
- Viewport controls: W/A/S/D to pan, +/- to zoom, R to reset view
- Restitution controls: LEFT arrow to decrease, RIGHT arrow to increase (range 0.0–1.0)
- Reset particle: press T to reset particle to (0,0) with zero velocity
- HUD shows velocity of particle, restitution, view bounds, and flip status
- Press H to toggle horizontal flip, V to toggle vertical flip (fix text orientation)
- Velocity graph (vx in red, vy in blue) appears bottom‑left
- Circle drawn with 360 segments (very smooth)
- Improved rendering: multisampling, smooth lines
"""

import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
import math
import random
from collections import deque

# Window settings
WIDTH, HEIGHT = 800, 600

# World bounds (fixed, used for collisions in X and Y)
WORLD_LEFT, WORLD_RIGHT = -15, 15
WORLD_BOTTOM, WORLD_TOP = -15, 15

# Gravity constant (units per second²)
GRAVITY = -5.0   # negative = downward

# Graph settings
GRAPH_WIDTH = 200
GRAPH_HEIGHT = 80
GRAPH_SAMPLES = 100
GRAPH_X = 20
GRAPH_Y = 20

# Current view bounds (initially same as world)
view_left, view_right = WORLD_LEFT, WORLD_RIGHT
view_bottom, view_top = WORLD_BOTTOM, WORLD_TOP

# Flip flags for text orientation
flip_h = False   # horizontal mirror
flip_v = True    # vertical flip (adjust with V key)

# Restitution (bounciness) – global, adjustable with LEFT/RIGHT arrows
restitution = 0.8

# Number of segments for circle drawing (fixed at 360)
CIRCLE_SEGMENTS = 360

# Particle class (2D, on XY plane)
class Particle:
    def __init__(self, x, y, vx=0.0, vy=0.0, radius=1.0, color=None):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.radius = radius
        if color is None:
            self.color = (random.random(), random.random(), random.random())
        else:
            self.color = color

    def apply_gravity(self, dt):
        """Add gravity to vertical velocity."""
        self.vy += GRAVITY * dt

    def update(self, dt):
        """Euler integration."""
        self.x += self.vx * dt
        self.y += self.vy * dt

    def handle_collisions(self, restitution):
        """Bounce off walls with given restitution."""
        # X walls
        if self.x - self.radius < WORLD_LEFT:
            self.x = WORLD_LEFT + self.radius
            self.vx = -self.vx * restitution
        elif self.x + self.radius > WORLD_RIGHT:
            self.x = WORLD_RIGHT - self.radius
            self.vx = -self.vx * restitution

        # Y walls
        if self.y - self.radius < WORLD_BOTTOM:
            self.y = WORLD_BOTTOM + self.radius
            self.vy = -self.vy * restitution
        elif self.y + self.radius > WORLD_TOP:
            self.y = WORLD_TOP - self.radius
            self.vy = -self.vy * restitution

    def draw_wireframe(self):
        glPushMatrix()
        glTranslatef(self.x, self.y, 0.0)
        glColor3f(*self.color)
        glLineWidth(2.0)

        # Draw circle with fixed segments = 360
        glBegin(GL_LINES)
        x_prev = self.radius * math.cos(0)
        y_prev = self.radius * math.sin(0)

        for i in range(1, CIRCLE_SEGMENTS + 1):
            theta = 2.0 * math.pi * i / CIRCLE_SEGMENTS
            x = self.radius * math.cos(theta)
            y = self.radius * math.sin(theta)

            # Spoke (optional – comment out if you want only rim)
            glVertex2f(0, 0)
            glVertex2f(x, y)

            # Edge
            glVertex2f(x_prev, y_prev)
            glVertex2f(x, y)

            x_prev, y_prev = x, y

        # Close the loop (edge from last vertex back to first)
        glVertex2f(x_prev, y_prev)
        glVertex2f(self.radius, 0)
        glEnd()

        glPopMatrix()

# OpenGL initialisation with multisampling and anti-aliasing
def init_opengl():
    pygame.display.gl_set_attribute(GL_MULTISAMPLEBUFFERS, 1)
    pygame.display.gl_set_attribute(GL_MULTISAMPLESAMPLES, 4)
    pygame.display.gl_set_attribute(GL_DEPTH_SIZE, 24)
    pygame.display.set_mode((WIDTH, HEIGHT), DOUBLEBUF | OPENGL)

    glClearColor(0.05, 0.05, 0.1, 1.0)
    glEnable(GL_MULTISAMPLE)
    glEnable(GL_LINE_SMOOTH)
    glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDisable(GL_DEPTH_TEST)
    glLineWidth(2.0)

def set_projection():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(view_left, view_right, view_bottom, view_top, -1, 1)
    glMatrixMode(GL_MODELVIEW)

def set_camera():
    glLoadIdentity()

# Convert screen (pixel) coordinates to world coordinates (XY plane)
def screen_to_world(mouse_x, mouse_y):
    world_x = view_left + (mouse_x / WIDTH) * (view_right - view_left)
    world_y = view_bottom + ((HEIGHT - mouse_y) / HEIGHT) * (view_top - view_bottom)
    return world_x, world_y

# Draw a simple line graph for velocity data
def draw_velocity_graph(vx_history, vy_history):
    if len(vx_history) < 2:
        return

    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    glOrtho(0, WIDTH, 0, HEIGHT, -1, 1)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    glEnable(GL_LINE_SMOOTH)
    glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)
    glLineWidth(2.0)

    # Background
    glColor4f(0.2, 0.2, 0.2, 0.8)
    glBegin(GL_QUADS)
    glVertex2i(GRAPH_X, GRAPH_Y)
    glVertex2i(GRAPH_X + GRAPH_WIDTH, GRAPH_Y)
    glVertex2i(GRAPH_X + GRAPH_WIDTH, GRAPH_Y + GRAPH_HEIGHT)
    glVertex2i(GRAPH_X, GRAPH_Y + GRAPH_HEIGHT)
    glEnd()

    # Axes
    glColor3f(1, 1, 1)
    glBegin(GL_LINES)
    glVertex2i(GRAPH_X, GRAPH_Y)
    glVertex2i(GRAPH_X, GRAPH_Y + GRAPH_HEIGHT)
    glVertex2i(GRAPH_X, GRAPH_Y)
    glVertex2i(GRAPH_X + GRAPH_WIDTH, GRAPH_Y)
    glEnd()

    # Scale
    max_v = 0.0
    for vx, vy in zip(vx_history, vy_history):
        max_v = max(max_v, abs(vx), abs(vy))
    if max_v < 0.001:
        max_v = 1.0

    n = len(vx_history)
    if n < 2:
        return

    # vx line (red)
    glColor3f(1, 0, 0)
    glBegin(GL_LINE_STRIP)
    for i, v in enumerate(vx_history):
        x = GRAPH_X + (i / (GRAPH_SAMPLES - 1)) * GRAPH_WIDTH
        y = GRAPH_Y + (v / max_v) * (GRAPH_HEIGHT * 0.4) + GRAPH_HEIGHT * 0.5
        glVertex2f(x, y)
    glEnd()

    # vy line (blue)
    glColor3f(0, 0, 1)
    glBegin(GL_LINE_STRIP)
    for i, v in enumerate(vy_history):
        x = GRAPH_X + (i / (GRAPH_SAMPLES - 1)) * GRAPH_WIDTH
        y = GRAPH_Y + (v / max_v) * (GRAPH_HEIGHT * 0.4) + GRAPH_HEIGHT * 0.5
        glVertex2f(x, y)
    glEnd()

    # Label
    font = pygame.font.SysFont("arial", 12)
    label = font.render("vx (red)  vy (blue)", True, (255,255,255))
    label = pygame.transform.flip(label, False, True)
    data = pygame.image.tostring(label, "RGBA", True)
    glRasterPos2i(GRAPH_X + 5, GRAPH_Y + GRAPH_HEIGHT - 15)
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    glDrawPixels(label.get_width(), label.get_height(), GL_RGBA, GL_UNSIGNED_BYTE, data)

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

# Main function
def main():
    global view_left, view_right, view_bottom, view_top, flip_h, flip_v, restitution

    pygame.init()
    init_opengl()
    pygame.display.set_caption("Single Particle – Click to Place, T to Reset")

    set_projection()
    set_camera()

    # Only one particle – initially None
    particle = None
    vx_history = deque(maxlen=GRAPH_SAMPLES)
    vy_history = deque(maxlen=GRAPH_SAMPLES)

    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 24)
    running = True

    zoom_factor = 1.1

    while running:
        dt = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                running = False
            if event.type == KEYDOWN:
                # Pan controls
                if event.key == K_a:
                    dx = (view_right - view_left) * 0.1
                    view_left -= dx
                    view_right -= dx
                if event.key == K_d:
                    dx = (view_right - view_left) * 0.1
                    view_left += dx
                    view_right += dx
                if event.key == K_w:
                    dy = (view_top - view_bottom) * 0.1
                    view_bottom += dy
                    view_top += dy
                if event.key == K_s:
                    dy = (view_top - view_bottom) * 0.1
                    view_bottom -= dy
                    view_top -= dy
                # Zoom controls
                if event.key == K_PLUS or event.key == K_EQUALS:
                    cx = (view_left + view_right) * 0.5
                    cy = (view_bottom + view_top) * 0.5
                    width = (view_right - view_left) / zoom_factor
                    height = (view_top - view_bottom) / zoom_factor
                    view_left = cx - width * 0.5
                    view_right = cx + width * 0.5
                    view_bottom = cy - height * 0.5
                    view_top = cy + height * 0.5
                if event.key == K_MINUS:
                    cx = (view_left + view_right) * 0.5
                    cy = (view_bottom + view_top) * 0.5
                    width = (view_right - view_left) * zoom_factor
                    height = (view_top - view_bottom) * zoom_factor
                    view_left = cx - width * 0.5
                    view_right = cx + width * 0.5
                    view_bottom = cy - height * 0.5
                    view_top = cy + height * 0.5
                # Reset view
                if event.key == K_r:
                    view_left, view_right = WORLD_LEFT, WORLD_RIGHT
                    view_bottom, view_top = WORLD_BOTTOM, WORLD_TOP
                # Flip toggles
                if event.key == K_h:
                    flip_h = not flip_h
                if event.key == K_v:
                    flip_v = not flip_v
                # Restitution controls (LEFT/RIGHT arrows)
                if event.key == K_LEFT:
                    restitution = max(0.0, restitution - 0.05)
                if event.key == K_RIGHT:
                    restitution = min(1.0, restitution + 0.05)
                # Reset particle (T key)
                if event.key == K_t:
                    # Create new particle at origin with zero velocity
                    particle = Particle(x=0.0, y=0.0, vx=0.0, vy=0.0,
                                        radius=1.0, color=(random.random(), random.random(), random.random()))

            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                mouse_x, mouse_y = pygame.mouse.get_pos()
                world_x, world_y = screen_to_world(mouse_x, mouse_y)
                # Replace existing particle (if any) with new one at click position
                particle = Particle(x=world_x, y=world_y, vx=0.0, vy=0.0,
                                    radius=1.0, color=(random.random(), random.random(), random.random()))

        # Physics update if particle exists
        if particle is not None:
            particle.apply_gravity(dt)
            particle.update(dt)
            particle.handle_collisions(restitution)

            # Record velocity history
            vx_history.append(particle.vx)
            vy_history.append(particle.vy)
        else:
            vx_history.clear()
            vy_history.clear()

        set_projection()
        set_camera()
        glClear(GL_COLOR_BUFFER_BIT)

        # Draw particle if it exists
        if particle is not None:
            particle.draw_wireframe()

        # Draw velocity graph (only if particle exists)
        if particle is not None:
            draw_velocity_graph(vx_history, vy_history)

        # HUD text
        if particle is not None:
            vel_text = f"Velocity: ({particle.vx:.2f}, {particle.vy:.2f})"
        else:
            vel_text = "No particle (click to create)"
        line1 = vel_text
        line2 = f"Restitution: {restitution:.2f}  (LEFT = down, RIGHT = up)"
        line3 = f"View: L={view_left:.1f} R={view_right:.1f} B={view_bottom:.1f} T={view_top:.1f}"
        flip_status = f"Flip H:{'ON' if flip_h else 'OFF'} V:{'ON' if flip_v else 'OFF'}  (H / V to toggle)"
        line4 = "Left click: place particle   T: reset particle   W/A/S/D: pan   +/-: zoom   R: reset view"
        line5 = flip_status

        colors = [(200,255,200), (255,150,150), (255,200,100), (200,200,200), (255,150,150)]
        lines = [line1, line2, line3, line4, line5]
        texts = []
        for line, col in zip(lines, colors):
            text = font.render(line, True, col)
            if flip_h or flip_v:
                text = pygame.transform.flip(text, flip_h, flip_v)
            texts.append(text)

        # Switch to 2D orthographic for HUD (screen coordinates)
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, WIDTH, 0, HEIGHT, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        y_pos = HEIGHT - 40
        for text in texts:
            glRasterPos2i(20, y_pos)
            glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
            data = pygame.image.tostring(text, "RGBA", True)
            glDrawPixels(text.get_width(), text.get_height(), GL_RGBA, GL_UNSIGNED_BYTE, data)
            y_pos -= 30

        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()