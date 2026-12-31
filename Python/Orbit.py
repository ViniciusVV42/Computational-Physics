import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

# ==========================================
# PARÂMETROS (tamanhos e distâncias fora de escala)
# ==========================================
R_SOL, R_TERRA, R_LUA = 1.8, 0.8, 0.3
DIST_TERRA = 9.0
DIST_LUA = 1.9

ANO = 365.25            # dias
PERIODO_LUA = 27.32     # dias (órbita e rotação)
PERIODO_SOL = 25.4      # dias (rotação no equador)
DT = 0.12              # dias por quadro

INCL_TERRA = np.radians(23.4)
INCL_ORBITA = np.radians(5.1)

# ==========================================
# FUNÇÕES AUXILIARES
# ==========================================
def esfera(raio, n_lon=40, n_lat=20):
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

def girar(matriz, pontos):
    return np.tensordot(matriz, pontos, axes=1)

def circulo(raio, n=200):
    t = np.linspace(0, 2 * np.pi, n)
    return np.array([raio * np.cos(t), raio * np.sin(t), np.zeros(n)])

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
        cores[girar(centro, unit) > np.cos(np.radians(raio))] = cor_mancha
    return cores

def iluminar(pontos, centro, cores):
    """Clareia o lado voltado para o Sol (na origem) e escurece o oposto."""
    normal = pontos - centro[:, None, None]
    normal = normal / np.linalg.norm(normal, axis=0)
    direcao_sol = -centro / np.linalg.norm(centro)
    luz = np.clip(girar(direcao_sol, normal), 0, 1)
    return cores * (0.2 + 0.8 * luz)[..., None]

# ==========================================
# ASTROS
# ==========================================
sol = esfera(R_SOL)
terra = esfera(R_TERRA)
lua = esfera(R_LUA, 24, 14)

cores_sol = pintar(sol, (1.0, 0.85, 0.1), (1.0, 0.65, 0.0),
                   [(15, 0, 12), (-20, 110, 9), (10, 230, 14)])

cores_terra = pintar(terra, (0.25, 0.41, 0.88), (0.2, 0.6, 0.3),
                     [(45, -100, 28), (-15, -60, 24), (5, 20, 30),
                      (50, 60, 38), (-25, 135, 18), (-90, 0, 20)])

cores_lua = pintar(lua, (0.92, 0.92, 0.92), (0.55, 0.55, 0.58),
                   [(10, 180, 35), (-25, 150, 18), (35, 215, 15)])

# ==========================================
# FIGURA
# ==========================================
fig = plt.figure(figsize=(9, 9), facecolor='black')
ax = fig.add_subplot(111, projection='3d')
ax.set_facecolor('black')
ax.set_axis_off()

lim = DIST_TERRA + DIST_LUA + R_LUA
ax.set_xlim(-lim, lim)
ax.set_ylim(-lim, lim)
ax.set_zlim(-lim, lim)
ax.set_box_aspect([1, 1, 1], zoom=1.6)
ax.view_init(elev=28, azim=-60)

ax.plot(*circulo(DIST_TERRA), color='gray', linewidth=0.7, linestyle='--')
orbita_lua_base = girar(rot_x(INCL_ORBITA), circulo(DIST_LUA, 80))
linha_lua, = ax.plot(*orbita_lua_base, color='dimgray', linewidth=0.6)
contador = fig.text(0.5, 0.93, '', color='white', ha='center')

superficies = []

def desenhar(pontos, cores):
    return ax.plot_surface(*pontos, facecolors=cores, rstride=1, cstride=1,
                           linewidth=0, antialiased=False, shade=False)

# ==========================================
# ANIMAÇÃO
# ==========================================
def atualizar(quadro):
    while superficies:
        superficies.pop().remove()

    dias = quadro * DT
    volta = 2 * np.pi * dias

    # Posição da Terra em torno do Sol
    pos_terra = girar(rot_z(volta / ANO), np.array([DIST_TERRA, 0, 0]))

    # Posição da Lua em torno da Terra
    ang_lua = volta / PERIODO_LUA
    rel_lua = DIST_LUA * np.array([np.cos(ang_lua), np.sin(ang_lua), 0])
    pos_lua = pos_terra + rot_x(INCL_ORBITA) @ rel_lua

    # Rotações (o eixo da Terra mantém a mesma direção o ano todo)
    sol_rot = girar(rot_z(volta / PERIODO_SOL), sol)
    terra_rot = (girar(rot_x(INCL_TERRA) @ rot_z(volta), terra)
                 + pos_terra[:, None, None])
    lua_rot = (girar(rot_x(INCL_ORBITA) @ rot_z(ang_lua), lua)
               + pos_lua[:, None, None])

    superficies.append(desenhar(sol_rot, cores_sol))
    superficies.append(desenhar(terra_rot,
                                iluminar(terra_rot, pos_terra, cores_terra)))
    superficies.append(desenhar(lua_rot,
                                iluminar(lua_rot, pos_lua, cores_lua)))

    # A órbita da Lua acompanha a Terra
    linha_lua.set_data_3d(*(orbita_lua_base + pos_terra[:, None]))
    contador.set_text(f'Dia {int(dias)} de {int(ANO)}')

animacao = FuncAnimation(
    fig,
    atualizar,
    frames=int(ANO / DT),
    interval=30,
    blit=False
)

plt.show()