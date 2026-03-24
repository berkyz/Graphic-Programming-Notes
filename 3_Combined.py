"""
2D Orthographic View with Particles on XY Plane
- Left click anywhere to spawn a new circle
- Particles move independently and bounce off world bounds in X and Y
- Viewport controls: W/A/S/D to pan, +/- to zoom, R to reset view
- UP/DOWN arrows adjust the number of segments for all circles (global)
- HUD shows segment count, particle count, velocity of first particle, and flip status
- Press H to toggle horizontal flip, V to toggle vertical flip (fix text orientation)
"""

import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
import math
import random

# Window settings
WIDTH, HEIGHT = 800, 600

# World bounds (fixed, used for collisions in X and Y)
WORLD_LEFT, WORLD_RIGHT = -15, 15
WORLD_BOTTOM, WORLD_TOP = -15, 15

# Current view bounds (initially same as world)
view_left, view_right = WORLD_LEFT, WORLD_RIGHT
view_bottom, view_top = WORLD_BOTTOM, WORLD_TOP

# Flip flags for text orientation
flip_h = False   # horizontal mirror
flip_v = True    # vertical flip (default True – adjust with V key)

# Particle class (2D, on XY plane)
class Particle:
    def __init__(self, x, y, vx=None, vy=None, radius=1.0, color=None):
        self.x = x
        self.y = y
        if vx is None or vy is None:
            self.vx = random.uniform(-2, 2)
            self.vy = random.uniform(-2, 2)
        else:
            self.vx = vx
            self.vy = vy
        self.radius = radius
        if color is None:
            self.color = (random.random(), random.random(), random.random())
        else:
            self.color = color

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt

    def handle_collisions(self):
        # Bounce off walls in X
        if self.x - self.radius < WORLD_LEFT:
            self.x = WORLD_LEFT + self.radius
            self.vx = -self.vx
        elif self.x + self.radius > WORLD_RIGHT:
            self.x = WORLD_RIGHT - self.radius
            self.vx = -self.vx

        # Bounce off walls in Y
        if self.y - self.radius < WORLD_BOTTOM:
            self.y = WORLD_BOTTOM + self.radius
            self.vy = -self.vy
        elif self.y + self.radius > WORLD_TOP:
            self.y = WORLD_TOP - self.radius
            self.vy = -self.vy

    def draw_wireframe(self, segments):
        glPushMatrix()
        glTranslatef(self.x, self.y, 0.0)
        glColor3f(*self.color)
        glLineWidth(3.0)

        # Draw circle in XY plane (z=0)
        glBegin(GL_LINES)
        # First point
        x_prev = self.radius * math.cos(0)
        y_prev = self.radius * math.sin(0)

        for i in range(1, segments + 1):
            theta = 2.0 * math.pi * i / segments
            x = self.radius * math.cos(theta)
            y = self.radius * math.sin(theta)

            # Spoke from centre to vertex
            glVertex2f(0, 0)
            glVertex2f(x, y)

            # Edge between previous and current vertex
            glVertex2f(x_prev, y_prev)
            glVertex2f(x, y)

            x_prev, y_prev = x, y

        # Close the loop (edge from last vertex back to first)
        glVertex2f(x_prev, y_prev)
        glVertex2f(self.radius, 0)   # first vertex at angle 0
        glEnd()

        glPopMatrix()

# OpenGL initialisation (orthographic)
def set_projection():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(view_left, view_right, view_bottom, view_top, -1, 1)
    glMatrixMode(GL_MODELVIEW)

def set_camera():
    glLoadIdentity()

# Convert screen (pixel) coordinates to world coordinates (XY plane)
def screen_to_world(mouse_x, mouse_y):
    # Orthographic linear mapping (y flipped because Pygame origin is top-left)
    world_x = view_left + (mouse_x / WIDTH) * (view_right - view_left)
    world_y = view_bottom + ((HEIGHT - mouse_y) / HEIGHT) * (view_top - view_bottom)
    return world_x, world_y

# Main function
def main():
    global view_left, view_right, view_bottom, view_top, flip_h, flip_v

    pygame.init()
    pygame.display.set_mode((WIDTH, HEIGHT), DOUBLEBUF | OPENGL)
    pygame.display.set_caption("2D Orthographic - Click to Create Circles")
    set_projection()
    set_camera()

    glClearColor(0.05, 0.05, 0.1, 1.0)
    glDisable(GL_DEPTH_TEST)   # 2D, no depth needed
    glEnable(GL_LINE_SMOOTH)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    particles = []

    segments = 12
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 24)
    running = True

    # Viewport control parameters
    pan_speed = 1.0
    zoom_factor = 1.1

    while running:
        dt = clock.tick(60) / 1000.0

        # Event handling
        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                running = False
            if event.type == KEYDOWN:
                if event.key == K_UP:
                    segments = min(segments + 1, 120)
                if event.key == K_DOWN:
                    segments = max(segments - 1, 3)
                # Pan controls
                if event.key == K_a:  # pan left
                    dx = (view_right - view_left) * 0.1
                    view_left -= dx
                    view_right -= dx
                if event.key == K_d:  # pan right
                    dx = (view_right - view_left) * 0.1
                    view_left += dx
                    view_right += dx
                if event.key == K_w:  # pan up (increase Y)
                    dy = (view_top - view_bottom) * 0.1
                    view_bottom += dy
                    view_top += dy
                if event.key == K_s:  # pan down (decrease Y)
                    dy = (view_top - view_bottom) * 0.1
                    view_bottom -= dy
                    view_top -= dy
                # Zoom controls
                if event.key == K_PLUS or event.key == K_EQUALS:  # zoom in
                    cx = (view_left + view_right) * 0.5
                    cy = (view_bottom + view_top) * 0.5
                    width = (view_right - view_left) / zoom_factor
                    height = (view_top - view_bottom) / zoom_factor
                    view_left = cx - width * 0.5
                    view_right = cx + width * 0.5
                    view_bottom = cy - height * 0.5
                    view_top = cy + height * 0.5
                if event.key == K_MINUS:  # zoom out
                    cx = (view_left + view_right) * 0.5
                    cy = (view_bottom + view_top) * 0.5
                    width = (view_right - view_left) * zoom_factor
                    height = (view_top - view_bottom) * zoom_factor
                    view_left = cx - width * 0.5
                    view_right = cx + width * 0.5
                    view_bottom = cy - height * 0.5
                    view_top = cy + height * 0.5
                if event.key == K_r:  # reset view
                    view_left, view_right = WORLD_LEFT, WORLD_RIGHT
                    view_bottom, view_top = WORLD_BOTTOM, WORLD_TOP
                # Flip toggles
                if event.key == K_h:
                    flip_h = not flip_h
                if event.key == K_v:
                    flip_v = not flip_v

            if event.type == MOUSEBUTTONDOWN and event.button == 1:  # Left click
                mouse_x, mouse_y = pygame.mouse.get_pos()
                world_x, world_y = screen_to_world(mouse_x, mouse_y)
                new_particle = Particle(x=world_x, y=world_y, radius=random.uniform(0.5, 1.5))
                particles.append(new_particle)

        # Physics update
        for p in particles:
            p.update(dt)
            p.handle_collisions()

        # Update projection with current view bounds
        set_projection()
        set_camera()

        # Rendering
        glClear(GL_COLOR_BUFFER_BIT)

        # Draw all particles
        for p in particles:
            p.draw_wireframe(segments)

        # ----- Overlay text (2D HUD) -----
        if particles:
            first = particles[0]
            vel_text = f"Vel (first): ({first.vx:.2f}, {first.vy:.2f})"
        else:
            vel_text = "No particles"
        line1 = f"Segments: {segments}  (UP/DOWN)"
        line2 = vel_text
        line3 = f"Particles: {len(particles)}"
        line4 = f"View: L={view_left:.1f} R={view_right:.1f} B={view_bottom:.1f} T={view_top:.1f}"
        flip_status = f"Flip H:{'ON' if flip_h else 'OFF'} V:{'ON' if flip_v else 'OFF'}  (H / V to toggle)"
        line5 = "Left click: add particle   W/A/S/D: pan   +/-: zoom   R: reset"
        line6 = flip_status

        colors = [(200,255,200), (200,200,255), (255,255,100), (255,200,100), (200,200,200), (255,150,150)]
        lines = [line1, line2, line3, line4, line5, line6]
        texts = []
        for line, col in zip(lines, colors):
            text = font.render(line, True, col)
            # Apply flips based on current settings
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

        # Draw texts
        y_pos = HEIGHT - 40
        for text in texts:
            glRasterPos2i(20, y_pos)
            glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
            data = pygame.image.tostring(text, "RGBA", True)
            glDrawPixels(text.get_width(), text.get_height(), GL_RGBA, GL_UNSIGNED_BYTE, data)
            y_pos -= 30

        # Restore matrices
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()