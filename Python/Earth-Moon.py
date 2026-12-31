import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# ==========================================
# PARÂMETROS (tamanhos e distância fora de escala)
# ==========================================
R_TERRA = 1.0
R_LUA = 0.35            # real: ~0,27
DIST_LUA = 3.0          # real: ~60 raios terrestres
PERIODO_LUA = 27.32     # dias (órbita e rotação)
QUADROS_POR_DIA = 12
INCL_TERRA = np.radians(23.4)   # inclinação do eixo
INCL_ORBITA = np.radians(5.1)   # inclinação da órbita lunar

# ==========================================
# FUNÇÕES AUXILIARES
# ==========================================
def esfera(raio, n_lon=60, n_lat=30):
    u = np.linspace(0, 2 * np.pi, n_lon)
    v = np.linspace(0, np.pi, n_lat)
    x = raio * np.outer(np.cos(u), np.sin(v))
    y = raio * np.outer(np.sin(u), np.sin(v))
    z = raio * np.outer(np.ones_like(u), np.cos(v))
    return np.array([x, y, z])

def rot_x(a):
    return np.array([[1, 0, 0],
                     [0, np.cos(a), -np.sin(a)],
                     [0, np.sin(a), np.cos(a)]])

def rot_z(a):
    return np.array([[np.cos(a), -np.sin(a), 0],
                     [np.sin(a), np.cos(a), 0],
                     [0, 0, 1]])

def pintar(pontos, cor_base, cor_mancha, manchas):
    """Pinta manchas circulares dadas por (latitude, longitude, raio) em graus."""
    unit = pontos / np.linalg.norm(pontos, axis=0)
    cores = np.empty(pontos.shape[1:] + (3,))
    cores[:] = cor_base
    for lat, lon, raio in manchas:
        lat, lon = np.radians([lat, lon])
        centro = np.array([np.cos(lat) * np.cos(lon),
                           np.cos(lat) * np.sin(lon),
                           np.sin(lat)])
        dentro = np.tensordot(centro, unit, axes=1) > np.cos(np.radians(raio))
        cores[dentro] = cor_mancha
    return cores

# ==========================================
# TERRA E LUA
# ==========================================
terra = esfera(R_TERRA)
lua = esfera(R_LUA, 40, 20)

cores_terra = pintar(terra, (0.25, 0.41, 0.88), (0.2, 0.6, 0.3),
                     [(45, -100, 28), (-15, -60, 24), (5, 20, 30),
                      (50, 60, 38), (-25, 135, 18), (-90, 0, 20)])

# A mancha em longitude 180° é a face voltada para a Terra
cores_lua = pintar(lua, (0.92, 0.92, 0.92), (0.55, 0.55, 0.58),
                   [(10, 180, 35), (-25, 150, 18), (35, 215, 15), (-10, 20, 12)])

# ==========================================
# FIGURA
# ==========================================
fig = plt.figure(figsize=(8, 8), facecolor='black')
ax = fig.add_subplot(111, projection='3d')
ax.set_facecolor('black')
ax.set_axis_off()

lim = DIST_LUA + R_LUA
ax.set_xlim(-lim, lim)
ax.set_ylim(-lim, lim)
ax.set_zlim(-lim, lim)
ax.set_box_aspect([1, 1, 1], zoom=1.4)
ax.view_init(elev=20, azim=-60)

# Trajetória da Lua
t = np.linspace(0, 2 * np.pi, 200)
orbita = rot_x(INCL_ORBITA) @ np.array([DIST_LUA * np.cos(t),
                                        DIST_LUA * np.sin(t),
                                        np.zeros_like(t)])
ax.plot(*orbita, color='gray', linewidth=0.7, linestyle='--')

superficies = []

def desenhar(pontos, cores):
    return ax.plot_surface(*pontos, facecolors=cores, rstride=1, cstride=1,
                           linewidth=0, antialiased=False)

# ==========================================
# ANIMAÇÃO
# ==========================================
def atualizar(quadro):
    while superficies:
        superficies.pop().remove()

    dias = quadro / QUADROS_POR_DIA
    ang_terra = 2 * np.pi * dias                # 1 volta por dia
    ang_lua = 2 * np.pi * dias / PERIODO_LUA    # 1 volta a cada 27,32 dias

    # Terra: gira no próprio eixo, que é inclinado
    terra_rot = np.tensordot(rot_x(INCL_TERRA) @ rot_z(ang_terra), terra, axes=1)

    # Lua: gira em si (rot_z), translada e inclina junto com a órbita
    lua_rot = np.tensordot(rot_z(ang_lua), lua, axes=1)
    posicao = DIST_LUA * np.array([np.cos(ang_lua), np.sin(ang_lua), 0])
    lua_rot = np.tensordot(rot_x(INCL_ORBITA),
                           lua_rot + posicao[:, None, None], axes=1)

    superficies.append(desenhar(terra_rot, cores_terra))
    superficies.append(desenhar(lua_rot, cores_lua))
    return superficies

animacao = FuncAnimation(
    fig,
    atualizar,
    frames=int(PERIODO_LUA * QUADROS_POR_DIA),
    interval=50,
    blit=False
)

plt.show()