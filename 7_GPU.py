import pygame
from pygame.locals import *
from OpenGL.GL import *
import numpy as np
import random
import ctypes

# Window settings
WIDTH, HEIGHT = 800, 600
WORLD_LEFT, WORLD_RIGHT = -15, 15
WORLD_BOTTOM, WORLD_TOP = -15, 15
GRAVITY = -5.0
RESTITUTION = 0.8
NUM_PARTICLES = 100

# Particle data layout: [x, y, vx, vy, radius, r, g, b]
PARTICLE_STRIDE = 8  # floats

VERTEX_SHADER = """
#version 330 core
layout(location = 0) in vec2 aPos;
layout(location = 1) in vec2 aVel;
layout(location = 2) in float aRadius;
layout(location = 3) in vec3 aColor;

out vec2 vPos;
out vec2 vVel;
out float vRadius;
out vec3 vColor;

uniform float dt;
uniform float gravity;
uniform mat4 projection;

void main() {
    vec2 newVel = aVel + vec2(0.0, gravity * dt);
    vec2 newPos = aPos + newVel * dt;

    vPos = newPos;
    vVel = newVel;
    vRadius = aRadius;
    vColor = aColor;

    gl_Position = projection * vec4(newPos, 0.0, 1.0);
    gl_PointSize = max(2.0, aRadius * 8.0);
}
"""

FRAGMENT_SHADER = """
#version 330 core
in vec3 vColor;
out vec4 FragColor;

void main() {
    // optional: make points round
    vec2 p = gl_PointCoord * 2.0 - 1.0;
    if (dot(p, p) > 1.0) discard;

    FragColor = vec4(vColor, 1.0);
}
"""

def compile_shader(source, shader_type):
    shader = glCreateShader(shader_type)
    glShaderSource(shader, source)
    glCompileShader(shader)
    if not glGetShaderiv(shader, GL_COMPILE_STATUS):
        error = glGetShaderInfoLog(shader).decode("utf-8", errors="replace")
        glDeleteShader(shader)
        raise RuntimeError(f"Shader compilation failed:\n{error}")
    return shader

def create_program_with_feedback(vs_src, fs_src, varyings):
    vs = compile_shader(vs_src, GL_VERTEX_SHADER)
    fs = compile_shader(fs_src, GL_FRAGMENT_SHADER)

    prog = glCreateProgram()
    glAttachShader(prog, vs)
    glAttachShader(prog, fs)

    # FIX (strict PyOpenGL): build LP_LP_c_char (char**)
    buffers = [ctypes.create_string_buffer(v.encode("utf-8")) for v in varyings]
    ptr_array_type = ctypes.POINTER(ctypes.c_char) * len(buffers)
    ptrs = ptr_array_type(*[ctypes.cast(b, ctypes.POINTER(ctypes.c_char)) for b in buffers])

    glTransformFeedbackVaryings(
        prog,
        len(buffers),
        ctypes.cast(ptrs, ctypes.POINTER(ctypes.POINTER(ctypes.c_char))),
        GL_INTERLEAVED_ATTRIBS
    )

    glLinkProgram(prog)
    if not glGetProgramiv(prog, GL_LINK_STATUS):
        error = glGetProgramInfoLog(prog).decode("utf-8", errors="replace")
        glDeleteProgram(prog)
        raise RuntimeError(f"Program linking failed:\n{error}")

    glDeleteShader(vs)
    glDeleteShader(fs)
    return prog

def init_particles(n):
    particles = []
    for _ in range(n):
        x = random.uniform(WORLD_LEFT, WORLD_RIGHT)
        y = random.uniform(WORLD_BOTTOM, WORLD_TOP)
        vx = random.uniform(-3, 3)
        vy = random.uniform(-3, 3)
        radius = random.uniform(0.5, 1.5)
        color = [random.random(), random.random(), random.random()]
        particles.extend([x, y, vx, vy, radius, *color])
    return np.array(particles, dtype=np.float32)

def ortho_projection(left, right, bottom, top, near, far):
    return np.array([
        [2/(right-left), 0, 0, -(right+left)/(right-left)],
        [0, 2/(top-bottom), 0, -(top+bottom)/(top-bottom)],
        [0, 0, -2/(far-near), -(far+near)/(far-near)],
        [0, 0, 0, 1]
    ], dtype=np.float32)

def create_vao_for_vbo(vbo):
    vao = glGenVertexArrays(1)
    glBindVertexArray(vao)
    glBindBuffer(GL_ARRAY_BUFFER, vbo)

    stride_bytes = PARTICLE_STRIDE * 4
    glEnableVertexAttribArray(0)
    glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, stride_bytes, ctypes.c_void_p(0))
    glEnableVertexAttribArray(1)
    glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, stride_bytes, ctypes.c_void_p(8))
    glEnableVertexAttribArray(2)
    glVertexAttribPointer(2, 1, GL_FLOAT, GL_FALSE, stride_bytes, ctypes.c_void_p(16))
    glEnableVertexAttribArray(3)
    glVertexAttribPointer(3, 3, GL_FLOAT, GL_FALSE, stride_bytes, ctypes.c_void_p(20))

    glBindVertexArray(0)
    return vao

def handle_wall_collisions(particles_arr, restitution):
    n = len(particles_arr) // PARTICLE_STRIDE
    for i in range(n):
        idx = i * PARTICLE_STRIDE
        x, y, vx, vy, r = particles_arr[idx:idx+5]

        if x - r < WORLD_LEFT:
            particles_arr[idx] = WORLD_LEFT + r
            particles_arr[idx+2] = -vx * restitution
        elif x + r > WORLD_RIGHT:
            particles_arr[idx] = WORLD_RIGHT - r
            particles_arr[idx+2] = -vx * restitution

        if y - r < WORLD_BOTTOM:
            particles_arr[idx+1] = WORLD_BOTTOM + r
            particles_arr[idx+3] = -vy * restitution
        elif y + r > WORLD_TOP:
            particles_arr[idx+1] = WORLD_TOP - r
            particles_arr[idx+3] = -vy * restitution

def main():
    pygame.init()

    # Request OpenGL 3.3 Core Profile
    pygame.display.gl_set_attribute(17, 3)        # SDL_GL_CONTEXT_MAJOR_VERSION
    pygame.display.gl_set_attribute(18, 3)        # SDL_GL_CONTEXT_MINOR_VERSION
    pygame.display.gl_set_attribute(20, 0x0001)   # SDL_GL_CONTEXT_PROFILE_MASK = core

    pygame.display.set_mode((WIDTH, HEIGHT), DOUBLEBUF | OPENGL)
    pygame.display.set_caption("GPU Particles (Transform Feedback + CPU Walls)")

    glViewport(0, 0, WIDTH, HEIGHT)
    glClearColor(0.05, 0.05, 0.1, 1.0)

    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glDisable(GL_DEPTH_TEST)

    # Required for gl_PointSize in core profile
    glEnable(GL_PROGRAM_POINT_SIZE)

    proj_matrix = ortho_projection(WORLD_LEFT, WORLD_RIGHT, WORLD_BOTTOM, WORLD_TOP, -1, 1)

    program = create_program_with_feedback(
        VERTEX_SHADER,
        FRAGMENT_SHADER,
        ["vPos", "vVel", "vRadius", "vColor"]
    )

    glUseProgram(program)
    loc_dt = glGetUniformLocation(program, "dt")
    loc_g = glGetUniformLocation(program, "gravity")
    loc_proj = glGetUniformLocation(program, "projection")
    glUniformMatrix4fv(loc_proj, 1, GL_FALSE, proj_matrix)

    # Ping-pong buffers
    initial = init_particles(NUM_PARTICLES)
    byte_count = initial.nbytes

    vbo_a, vbo_b = glGenBuffers(2)

    glBindBuffer(GL_ARRAY_BUFFER, vbo_a)
    glBufferData(GL_ARRAY_BUFFER, byte_count, initial, GL_DYNAMIC_DRAW)

    glBindBuffer(GL_ARRAY_BUFFER, vbo_b)
    glBufferData(GL_ARRAY_BUFFER, byte_count, None, GL_DYNAMIC_DRAW)

    vao_a = create_vao_for_vbo(vbo_a)
    vao_b = create_vao_for_vbo(vbo_b)

    src_vbo, dst_vbo = vbo_a, vbo_b
    src_vao, dst_vao = vao_a, vao_b

    count = NUM_PARTICLES

    clock = pygame.time.Clock()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                running = False

        dt = clock.tick(60) / 1000.0

        # GPU update
        glUseProgram(program)
        glUniform1f(loc_dt, dt)
        glUniform1f(loc_g, GRAVITY)

        glBindVertexArray(src_vao)
        glBindBufferBase(GL_TRANSFORM_FEEDBACK_BUFFER, 0, dst_vbo)

        glEnable(GL_RASTERIZER_DISCARD)
        glBeginTransformFeedback(GL_POINTS)
        glDrawArrays(GL_POINTS, 0, count)
        glEndTransformFeedback()
        glDisable(GL_RASTERIZER_DISCARD)

        # CPU collisions
        glBindBuffer(GL_ARRAY_BUFFER, dst_vbo)
        raw = glGetBufferSubData(GL_ARRAY_BUFFER, 0, byte_count)
        arr = np.frombuffer(raw, dtype=np.float32).copy()
        handle_wall_collisions(arr, RESTITUTION)
        glBufferSubData(GL_ARRAY_BUFFER, 0, arr.nbytes, arr)

        # Render
        glClear(GL_COLOR_BUFFER_BIT)
        glBindVertexArray(dst_vao)
        glDrawArrays(GL_POINTS, 0, count)
        pygame.display.flip()

        # Swap
        src_vbo, dst_vbo = dst_vbo, src_vbo
        src_vao, dst_vao = dst_vao, src_vao

    pygame.quit()

if __name__ == "__main__":
    main()