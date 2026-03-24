"""
Minimal Pygame + PyOpenGL Viewport Example
- Creates a window
- Sets the viewport to the entire window (glViewport)
- Handles window resizing (adjusts viewport and projection)
- Draws a rotating cube with perspective projection
"""

import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *

# Cube vertices and edges (for wireframe)
vertices = (
    ( 1, -1, -1),
    ( 1,  1, -1),
    (-1,  1, -1),
    (-1, -1, -1),
    ( 1, -1,  1),
    ( 1,  1,  1),
    (-1, -1,  1),
    (-1,  1,  1)
)
edges = (
    (0,1),
    (1,2),
    (2,3),
    (3,0),
    (4,5),
    (5,7),
    (7,6),
    (6,4),
    (0,4),
    (1,5),
    (2,7),
    (3,6)
)

def init_window(width, height):
    pygame.init()
    pygame.display.set_mode((width, height), DOUBLEBUF | OPENGL | RESIZABLE)
    # Set the viewport to the entire window
    glViewport(0, 0, width, height)
    # Set up projection matrix
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(45, width/height, 0.1, 50.0)
    # Switch to modelview matrix
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    # Enable depth testing
    glEnable(GL_DEPTH_TEST)

def draw_cube():
    glBegin(GL_LINES)
    for edge in edges:
        for vertex in edge:
            glVertex3fv(vertices[vertex])
    glEnd()

def main():
    width, height = 800, 600
    init_window(width, height)

    clock = pygame.time.Clock()
    angle = 0
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == VIDEORESIZE:
                # Handle window resize: update viewport and projection
                width, height = event.size
                pygame.display.set_mode((width, height), DOUBLEBUF | OPENGL | RESIZABLE)
                glViewport(0, 0, width, height)
                glMatrixMode(GL_PROJECTION)
                glLoadIdentity()
                gluPerspective(45, width/height, 0.1, 50.0)
                glMatrixMode(GL_MODELVIEW)

        # Clear screen and depth buffer
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        # Reset modelview matrix
        glLoadIdentity()
        # Move camera back
        glTranslatef(0.0, 0.0, -5)
        # Rotate cube
        glRotatef(angle, 1, 1, 1)

        # Draw cube in white
        glColor3f(1, 1, 1)
        draw_cube()

        pygame.display.flip()
        angle += 1
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()