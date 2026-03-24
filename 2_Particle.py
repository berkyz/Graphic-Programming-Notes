import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
import math

WIDTH, HEIGHT = 800, 600

def init_opengl():
    glViewport(0, 0, WIDTH, HEIGHT)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluOrtho2D(-15, 15, -15, 15)           # ← wider to avoid clipping
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    
    glClearColor(0.05, 0.05, 0.1, 1.0)
    glDisable(GL_DEPTH_TEST)               # ← we are 2D, no need
    glEnable(GL_LINE_SMOOTH)               # nicer lines (optional)

def draw_wireframe_circle(radius=8.0, segments=12):
    glColor3f(0.0, 1.0, 0.7)               # vivid color
    glLineWidth(3.0)                       # thicker = easier to see

    glBegin(GL_LINES)
    
    # First point
    x_prev = radius * math.cos(0)
    y_prev = radius * math.sin(0)
    
    for i in range(1, segments + 1):
        theta = 2.0 * math.pi * i / segments
        x = radius * math.cos(theta)
        y = radius * math.sin(theta)
        
        # Spoke
        glVertex2f(0, 0)
        glVertex2f(x, y)
        
        # Edge
        glVertex2f(x_prev, y_prev)
        glVertex2f(x, y)
        
        x_prev, y_prev = x, y
    
    # Close loop
    glVertex2f(x_prev, y_prev)
    glVertex2f(radius, 0)                  # first point again
    
    glEnd()

def main():
    pygame.init()
    pygame.display.set_mode((WIDTH, HEIGHT), DOUBLEBUF | OPENGL)
    pygame.display.set_caption("2D Wireframe Circle - Press UP/DOWN")
    
    init_opengl()
    
    segments = 12
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("arial", 28)
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                running = False
            if event.type == KEYDOWN:
                if event.key == K_UP:
                    segments = min(segments + 1, 120)
                if event.key == K_DOWN:
                    segments = max(segments - 1, 3)

        glClear(GL_COLOR_BUFFER_BIT)
        glLoadIdentity()

        draw_wireframe_circle(radius=8.0, segments=segments)

        # Overlay text
        text = font.render(f"Segments: {segments}  (UP = more, DOWN = less)", True, (200, 255, 200))
        text = pygame.transform.flip(text, False, True)
        data = pygame.image.tostring(text, "RGBA", True)

        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, WIDTH, 0, HEIGHT, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        glRasterPos2i(20, HEIGHT - 50)
        glDrawPixels(text.get_width(), text.get_height(), GL_RGBA, GL_UNSIGNED_BYTE, data)

        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()