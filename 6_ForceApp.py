"""
Multiple Particles with Gravity, Collisions, and Spring‑Action Grab (Slingshot)
- Left click on a particle to set anchor
- Drag away – a line shows the spring stretch
- Release – particle shoots with velocity proportional to stretch
- Click empty space to add a new particle
- Restitution adjustable with LEFT/RIGHT arrows
- Viewport controls: W/A/S/D to pan, +/- to zoom, R to reset view
- T: reset to a single particle at origin
- C: clear all particles
- H/V toggles for text orientation
- Velocity graph (vx red, vy blue) for the first particle
- World boundaries drawn as white lines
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

# World bounds (fixed, used for collisions)
WORLD_LEFT, WORLD_RIGHT = -15, 15
WORLD_BOTTOM, WORLD_TOP = -15, 15

# Gravity constant (units per second²)
GRAVITY = -5.0

# Graph settings
GRAPH_WIDTH = 200
GRAPH_HEIGHT = 80
GRAPH_SAMPLES = 100
GRAPH_X = 20
GRAPH_Y = 20

# Current view bounds
view_left, view_right = WORLD_LEFT, WORLD_RIGHT
view_bottom, view_top = WORLD_BOTTOM, WORLD_TOP

# Flip flags for text orientation
flip_h = False
flip_v = True

# Global restitution (bounciness)
restitution = 0.8

# Circle segments (fixed)
CIRCLE_SEGMENTS = 360

# Spring force scale (velocity = stretch_vector * SPRING_FORCE)
SPRING_FORCE = 3.0

# Particle class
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
        self.vy += GRAVITY * dt

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt

    def handle_wall_collisions(self, restitution):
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

    def draw(self, grabbed=False):
        glPushMatrix()
        glTranslatef(self.x, self.y, 0.0)
        if grabbed:
            glColor3f(1.0, 1.0, 0.0)   # yellow highlight
        else:
            glColor3f(*self.color)
        glLineWidth(2.0)

        # Draw circle (spokes + rim)
        glBegin(GL_LINES)
        x_prev = self.radius * math.cos(0)
        y_prev = self.radius * math.sin(0)
        for i in range(1, CIRCLE_SEGMENTS + 1):
            theta = 2.0 * math.pi * i / CIRCLE_SEGMENTS
            x = self.radius * math.cos(theta)
            y = self.radius * math.sin(theta)

            # Spoke from centre
            glVertex2f(0, 0)
            glVertex2f(x, y)

            # Edge
            glVertex2f(x_prev, y_prev)
            glVertex2f(x, y)

            x_prev, y_prev = x, y

        # Close the loop
        glVertex2f(x_prev, y_prev)
        glVertex2f(self.radius, 0)
        glEnd()
        glPopMatrix()


# OpenGL initialisation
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


def screen_to_world(mx, my):
    wx = view_left + (mx / WIDTH) * (view_right - view_left)
    wy = view_bottom + ((HEIGHT - my) / HEIGHT) * (view_top - view_bottom)
    return wx, wy


def draw_world_bounds():
    """Draw a white rectangle outlining the world boundaries."""
    glColor3f(1.0, 1.0, 1.0)
    glLineWidth(1.5)
    glBegin(GL_LINE_LOOP)
    glVertex2f(WORLD_LEFT, WORLD_BOTTOM)
    glVertex2f(WORLD_RIGHT, WORLD_BOTTOM)
    glVertex2f(WORLD_RIGHT, WORLD_TOP)
    glVertex2f(WORLD_LEFT, WORLD_TOP)
    glEnd()


def draw_spring_line(anchor_x, anchor_y, mouse_wx, mouse_wy):
    """Draw a white line from anchor to current mouse position."""
    glColor3f(1.0, 1.0, 1.0)
    glLineWidth(2.0)
    glBegin(GL_LINES)
    glVertex2f(anchor_x, anchor_y)
    glVertex2f(mouse_wx, mouse_wy)
    glEnd()


def resolve_particle_collisions(particles, restitution, grabbed_particle):
    """Impulse‑based collision resolution for circles (assumes equal mass).
    Skip collisions involving the grabbed particle."""
    n = len(particles)
    for i in range(n):
        for j in range(i + 1, n):
            a = particles[i]
            b = particles[j]
            # Skip if either particle is grabbed
            if a is grabbed_particle or b is grabbed_particle:
                continue
            dx = a.x - b.x
            dy = a.y - b.y
            dist = math.hypot(dx, dy)
            min_dist = a.radius + b.radius
            if dist < min_dist:
                # Normal vector
                if dist == 0:
                    nx, ny = 1, 0
                else:
                    nx = dx / dist
                    ny = dy / dist

                # Relative velocity
                vrelx = a.vx - b.vx
                vrely = a.vy - b.vy
                vel_along = vrelx * nx + vrely * ny

                if vel_along > 0:  # moving apart – skip
                    continue

                # Impulse scalar (mass = 1 for simplicity)
                impulse = -(1 + restitution) * vel_along * 0.5   # two bodies

                a.vx += impulse * nx
                a.vy += impulse * ny
                b.vx -= impulse * nx
                b.vy -= impulse * ny

                # Position correction to avoid sticking
                overlap = min_dist - dist
                correction = 0.5 * overlap
                a.x += correction * nx
                a.y += correction * ny
                b.x -= correction * nx
                b.y -= correction * ny


def draw_velocity_graph(vx_hist, vy_hist):
    if len(vx_hist) < 2:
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
    for vx, vy in zip(vx_hist, vy_hist):
        max_v = max(max_v, abs(vx), abs(vy))
    if max_v < 0.001:
        max_v = 1.0

    # vx line (red)
    glColor3f(1, 0, 0)
    glBegin(GL_LINE_STRIP)
    for i, v in enumerate(vx_hist):
        x = GRAPH_X + (i / (GRAPH_SAMPLES - 1)) * GRAPH_WIDTH
        y = GRAPH_Y + (v / max_v) * (GRAPH_HEIGHT * 0.4) + GRAPH_HEIGHT * 0.5
        glVertex2f(x, y)
    glEnd()

    # vy line (blue)
    glColor3f(0, 0, 1)
    glBegin(GL_LINE_STRIP)
    for i, v in enumerate(vy_hist):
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


def main():
    global view_left, view_right, view_bottom, view_top, flip_h, flip_v, restitution

    pygame.init()
    init_opengl()
    pygame.display.set_caption("Spring‑Action Grab (Slingshot)")

    set_projection()
    set_camera()

    particles = []
    vx_history = deque(maxlen=GRAPH_SAMPLES)
    vy_history = deque(maxlen=GRAPH_SAMPLES)
    last_first_particle = None   # track first particle for graph

    # Spring grab state
    grabbed_particle = None
    anchor_x = 0.0
    anchor_y = 0.0
    dragging = False
    current_mouse_wx = 0.0
    current_mouse_wy = 0.0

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
                # Pan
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

                # Zoom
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

                # Restitution
                if event.key == K_LEFT:
                    restitution = max(0.0, restitution - 0.05)
                if event.key == K_RIGHT:
                    restitution = min(1.0, restitution + 0.05)

                # Reset to single particle at origin (T)
                if event.key == K_t:
                    particles = [Particle(x=0.0, y=0.0, vx=0.0, vy=0.0, radius=1.0,
                                          color=(random.random(), random.random(), random.random()))]
                    vx_history.clear()
                    vy_history.clear()
                    last_first_particle = particles[0]
                    grabbed_particle = None
                    dragging = False

                # Clear all particles (C)
                if event.key == K_c:
                    particles = []
                    vx_history.clear()
                    vy_history.clear()
                    last_first_particle = None
                    grabbed_particle = None
                    dragging = False

            # Mouse down
            if event.type == MOUSEBUTTONDOWN and event.button == 1:
                mx, my = pygame.mouse.get_pos()
                wx, wy = screen_to_world(mx, my)
                # Check if we clicked on a particle (iterate reversed for topmost)
                hit = None
                for p in reversed(particles):
                    if math.hypot(p.x - wx, p.y - wy) <= p.radius:
                        hit = p
                        break
                if hit:
                    # Start spring grab: store anchor and enter dragging mode
                    grabbed_particle = hit
                    anchor_x, anchor_y = hit.x, hit.y
                    dragging = True
                    # Store current mouse world position for line drawing
                    current_mouse_wx, current_mouse_wy = wx, wy
                else:
                    # Create new particle at click position
                    new_particle = Particle(x=wx, y=wy, vx=0.0, vy=0.0,
                                            radius=random.uniform(0.5, 1.5))
                    particles.append(new_particle)

            # Mouse motion
            if event.type == MOUSEMOTION:
                if dragging:
                    mx, my = pygame.mouse.get_pos()
                    wx, wy = screen_to_world(mx, my)
                    current_mouse_wx, current_mouse_wy = wx, wy
                    # Do NOT move the particle – it stays at anchor

            # Mouse up
            if event.type == MOUSEBUTTONUP and event.button == 1:
                if dragging and grabbed_particle:
                    # Compute stretch vector
                    dx = current_mouse_wx - anchor_x
                    dy = current_mouse_wy - anchor_y
                    # Apply velocity in opposite direction (pull back, shoot forward)
                    grabbed_particle.vx = -dx * SPRING_FORCE
                    grabbed_particle.vy = -dy * SPRING_FORCE
                    # Release
                    grabbed_particle = None
                    dragging = False

        # Physics update (skip grabbed particle)
        for p in particles:
            if p is grabbed_particle:
                continue
            p.apply_gravity(dt)
            p.update(dt)
            p.handle_wall_collisions(restitution)

        # Particle‑particle collisions (skip any involving grabbed particle)
        resolve_particle_collisions(particles, restitution, grabbed_particle)

        # Update velocity graph for first particle
        if particles:
            first = particles[0]
            if first is not last_first_particle:
                vx_history.clear()
                vy_history.clear()
                last_first_particle = first
            vx_history.append(first.vx)
            vy_history.append(first.vy)
        else:
            vx_history.clear()
            vy_history.clear()
            last_first_particle = None

        # Render
        set_projection()
        set_camera()
        glClear(GL_COLOR_BUFFER_BIT)

        # Draw world boundaries
        draw_world_bounds()

        # Draw all particles (highlight grabbed one)
        for p in particles:
            p.draw(grabbed=(p is grabbed_particle))

        # Draw spring line if dragging
        if dragging and grabbed_particle:
            draw_spring_line(anchor_x, anchor_y, current_mouse_wx, current_mouse_wy)

        if particles:
            draw_velocity_graph(vx_history, vy_history)

        # HUD text
        line1 = f"Particles: {len(particles)}"
        line2 = f"Restitution: {restitution:.2f}  (LEFT/RIGHT)"
        flip_status = f"Flip H:{'ON' if flip_h else 'OFF'} V:{'ON' if flip_v else 'OFF'}  (H/V)"
        line3 = "Left click: grab/add   Drag & release to slingshot   T: reset one   C: clear"
        line4 = "W/A/S/D: pan   +/-: zoom   R: reset view"
        line5 = flip_status

        colors = [(255,255,100), (255,150,150), (200,200,200), (200,200,200), (255,150,150)]
        lines = [line1, line2, line3, line4, line5]
        texts = []
        for line, col in zip(lines, colors):
            text = font.render(line, True, col)
            if flip_h or flip_v:
                text = pygame.transform.flip(text, flip_h, flip_v)
            texts.append(text)

        # 2D overlay for HUD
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