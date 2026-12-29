import json
import math
import random
from array import array
from pathlib import Path
import pygame
try:
    from pygame._sdl2 import controller
except ImportError:
    class controller:
        init = staticmethod(lambda: None)
        get_count = staticmethod(lambda: 0)
        is_controller = staticmethod(lambda i: False)
if not hasattr(pygame.transform, "scale_by"):
    def _scale_by(s, k):
        return pygame.transform.scale(s, (int(s.get_width() * k), int(s.get_height() * k)))
    pygame.transform.scale_by = _scale_by

ANCHO, ALTO, T, N = 480, 270, 14, 19
MX, MY, PX, HZ = 4, 2, 375, 22050
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
STOP, BORDE, CREMA = (0, 0), (18, 10, 28), (255, 240, 220)
VEL = 5.0
MAX_VIDAS = 5
DURACION_GEMA = 7.0
ENERGIA_MAX = 25                   # polen necesario para cargar el destello
CAZA, RETIRADA = 14.0, 5.0         # segundos persiguiendo / en las esquinas
BUSQUEDA = 7.0                     # segundos que te buscan al apagarte
VIDAS_REINA = 3
DESBLOQUEAR_TODO = False            # False: hay que ganar para desbloquear
import os
import sys
CARPETA = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
RECURSOS = Path(getattr(sys, "_MEIPASS", CARPETA))
FUENTE_AR = RECURSOS / "kufi.ttf"
GUARDADO = Path(os.environ.get("ANDROID_PRIVATE", CARPETA)) / "save.json"
os.environ.setdefault("SDL_VIDEO_X11_WMCLASS", "lumbre")
os.environ.setdefault("SDL_VIDEO_WAYLAND_WMCLASS", "lumbre")
os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")

def crear_lanzador():
    if not (getattr(sys, "frozen", False) and sys.platform.startswith("linux")):
        return
    try:
        apps = Path.home() / ".local/share/applications"
        apps.mkdir(parents=True, exist_ok=True)
        icono = CARPETA / "icon.png"
        icono.write_bytes((RECURSOS / "icon.png").read_bytes())
        com = chr(34)
        lineas = ["[Desktop Entry]", "Type=Application", "Name=Lumbre",
                  "Exec=" + com + str(Path(sys.executable).resolve()) + com,
                  "Icon=" + str(icono), "Categories=Game;",
                  "StartupWMClass=lumbre", "Terminal=false"]
        (apps / "lumbre.desktop").write_text(chr(10).join(lineas) + chr(10))
    except OSError:
        pass
SHIFT = (pygame.K_LSHIFT, pygame.K_RSHIFT)
ENTER = (pygame.K_RETURN, pygame.K_KP_ENTER)
FLECHAS = {(1, 0): pygame.K_RIGHT, (-1, 0): pygame.K_LEFT,
           (0, 1): pygame.K_DOWN, (0, -1): pygame.K_UP}
# nombre, muro, brillo, suelo, cielo, textura, atajos, tempo, tono, onda, aviso
NIVELES = [
    ("Bosque", (30, 80, 62), (112, 184, 92), (82, 52, 56), (60, 30, 90), "hojas", 14, .19, 57, .25, "Apaga tu luz para esconderte"),
    ("Desierto", (176, 118, 66), (245, 200, 120), (112, 70, 54), (190, 90, 80), "dunas", 20, .18, 52, .50, "Viento, y ojo con la rana"),
    ("Glaciar", (90, 140, 190), (220, 245, 255), (38, 56, 90), (30, 60, 110), "nieve", 10, .22, 60, .125, "Carámbanos y murciélago"),
    ("Cavernas", (70, 54, 100), (190, 120, 255), (32, 24, 46), (20, 10, 40), "cristal", 6, .21, 50, .25, "Oscuridad total"),
    ("Ciudad neón", (32, 34, 66), (255, 70, 190), (18, 18, 34), (70, 15, 80), "ventanas", 24, .14, 55, .50, "Usa los portales"),
    ("Templo", (130, 112, 84), (225, 196, 130), (64, 52, 46), (90, 60, 40), "ladrillos", 12, .20, 53, .125, "Cuidado con los pinchos"),
    ("Pantano", (58, 78, 36), (160, 180, 60), (36, 46, 40), (30, 55, 45), "burbujas", 18, .23, 48, .50, "Barro y lluvia"),
    ("Cementerio", (78, 80, 98), (175, 180, 200), (34, 36, 46), (35, 30, 60), "lapidas", 8, .24, 54, .25, "El fantasma ve en lo oscuro"),
    ("Nubes", (196, 180, 225), (255, 255, 255), (100, 110, 170), (90, 140, 220), "nubes", 28, .16, 62, .25, "Nubes que desaparecen"),
    ("Volcán", (70, 36, 42), (255, 110, 50), (38, 24, 30), (100, 20, 20), "grietas", 34, .12, 45, .50, "Derrota a la araña reina"),
]
TARJETAS = [
    ["Recoge todo el polen.", "Sin luz no te ven,", "pero tampoco recoges polen."],
    ["La rana salta y saca la lengua.", "Si descansa, ¡aplástala!", "El viento te empuja."],
    ["Caen carámbanos: mira la sombra.", "También aplastan arañas.", "Cuidado con el murciélago."],
    ["Tu luz alumbra mucho menos.", "Cada polen la agranda."],
    ["Los dos anillos son portales:", "entras por uno", "y sales por el otro."],
    ["Los pinchos suben y bajan.", "Pasa cuando estén abajo."],
    ["El barro te frena.", "La lluvia apaga tu luz."],
    ["El fantasma atraviesa muros", "y te ve aunque estés apagada."],
    ["Las nubes cierran el paso", "y vuelven a abrirse."],
    ["Carga el destello con polen.", "Acércate, atúrdela y tócala.", "Hazlo tres veces."],
]
LUZ = [[
    "....a...a....", ".....a.a.....", ".ww..ooo..ww.", "wwww.oeoewwww", "wwwwwooowwwww",
    ".wwwmmmmmwww.", "..wwyyyyyww..", "....mmmmm....", "....yyhyy....", ".....yyy.....",
], [
    "....a...a....", ".....a.a.....", ".....ooo.....", ".....eoe.....", ".....ooo.....",
    "..wwmmmmmww..", ".wwwyyyyywww.", "wwwwmmmmmwwww", "ww..yyhyy..ww", ".....yyy.....",
]]
ARANA = [[
    "k...........k", ".k..rrrrr..k.", "..krrhhrrrk..", "kkrrhrrrrrrkk", "..rrrrrrrrr..",
    "kkreerrreerkk", "..reprrrpr...", ".k.rrrrrrr.k.", "k...c...c...k",
], [
    ".............", "kk..rrrrr..kk", "..krrhhrrrk..", "..rrhrrrrrr..", "kkrrrrrrrrrkk",
    "..reerrreer..", "kkreprrrprrkk", "...rrrrrrr...", ".kk.c...c.kk.",
]]


def sprite(filas, colores):
    s = pygame.Surface((15, len(filas) + 2), pygame.SRCALPHA)
    for y, fila in enumerate(filas):
        for x, c in enumerate(fila):
            if c in colores:
                s.set_at((x + 1, y + 1), colores[c])
    sombra = pygame.mask.from_surface(s).to_surface(setcolor=BORDE, unsetcolor=(0, 0, 0, 0))
    final = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    for d in DIRS:
        final.blit(sombra, d)
    final.blit(s, (0, 0))
    return final


def degradado(radio, color):
    s = pygame.Surface((radio * 2, radio * 2))
    for r in range(radio, 0, -1):
        k = min(1.0, (1 - r / radio) * 1.5) ** 1.5
        pygame.draw.circle(s, [int(v * k) for v in color], (radio, radio), r)
    return s


def efecto(notas, volumen=.18):
    if not pygame.mixer.get_init():
        return None
    datos = array("h")
    for f, dur in notas:
        total = int(HZ * dur)
        for i in range(total):
            onda = 1 if (i * f / HZ) % 1 < .5 else -1
            datos.append(int(32767 * volumen * onda * (1 - i / total)))
    return pygame.mixer.Sound(buffer=datos.tobytes())


def componer(nivel):
    """nivel 0 = tema rápido de la gema."""
    tempo, tono, ancho = NIVELES[nivel - 1][7:10] if nivel else (.09, 64, .5)
    azar = random.Random(nivel * 97 + 5 if nivel == 0 else nivel * 97)
    escala = [0, 2, 3, 5, 7, 8, 10] if nivel % 3 else [0, 2, 4, 5, 7, 9, 11]
    paso, datos = int(HZ * tempo), array("h")

    def freq(grado, octava=0):
        o, g = divmod(grado, 7)
        return 440 * 2 ** ((tono + escala[g] + 12 * (o + octava) - 69) / 12)

    acordes = [0] + [azar.choice([2, 3, 4, 5]) for _ in range(3)]
    for _ in range(2):
        for acorde in acordes:
            frase = [azar.choice([0, 2, 4, 7, 1, None]) for _ in range(8)]
            if nivel == 0:
                frase = [0, 2, 4, 7, 4, 7, 9, 7]
            for i, nota in enumerate(frase):
                grave = freq(acorde + (4 if i % 4 == 2 else 0), -1)
                agudo = freq(acorde + nota, 1) if nota is not None else 0
                golpe = i % 4 == 0 or ((nivel == 0 or nivel > 4) and i % 2 == 0)
                for j in range(paso):
                    t, caida = j / HZ, 1 - j / paso
                    v = (abs((t * grave) % 1 - .5) * 4 - 1) * .11 * min(1, caida * 8)
                    if agudo:
                        v += (.05 if (t * agudo) % 1 < ancho else -.05) * caida
                    if golpe and j < 600:
                        v += random.uniform(-.05, .05) * (1 - j / 600)
                    datos.append(int(32767 * v * min(1, j / 80)))
    return pygame.mixer.Sound(buffer=datos.tobytes())


def crear_laberinto(atajos):
    muro = [[True] * N for _ in range(N)]
    muro[1][1] = False
    pila = [(1, 1)]
    while pila:
        x, y = pila[-1]
        vecinos = [(x + dx * 2, y + dy * 2, dx, dy) for dx, dy in DIRS
                   if 0 < x + dx * 2 < N - 1 and 0 < y + dy * 2 < N - 1
                   and muro[y + dy * 2][x + dx * 2]]
        if not vecinos:
            pila.pop()
            continue
        nx, ny, dx, dy = random.choice(vecinos)
        muro[y + dy][x + dx] = muro[ny][nx] = False
        pila.append((nx, ny))
    cerrados = [(x, y) for y in range(1, N - 1) for x in range(1, N - 1)
                if muro[y][x] and (x + y) % 2]
    for x, y in random.sample(cerrados, atajos):
        muro[y][x] = False
    return muro


def libres(muro, x, y):
    return [(dx, dy) for dx, dy in DIRS if not muro[y + dy][x + dx]]


def camino(muro, origen, destino):
    previo, cola = {origen: None}, [origen]
    for x, y in cola:
        for dx, dy in libres(muro, x, y):
            sig = (x + dx, y + dy)
            if sig not in previo:
                previo[sig] = (x, y)
                cola.append(sig)
    if destino not in previo:
        return []
    ruta = []
    while destino != origen:
        ruta.append(destino)
        destino = previo[destino]
    return ruta[::-1]


class Ser:
    def __init__(self, x, y, vel, tipo="cazadora"):
        self.inicio, self.vel, self.tipo = (x, y), vel, tipo
        self.reiniciar()

    def reiniciar(self):
        self.x, self.y = self.inicio
        self.dir, self.avance = STOP, 0.0
        self.despierta = self.tipo != "dormilona"
        self.ojos, self.pista, self.busca = False, None, 0.0

    def real(self):
        return self.x + self.dir[0] * self.avance, self.y + self.dir[1] * self.avance

    def pos(self):
        x, y = self.real()
        return round(MX + x * T + T // 2), round(MY + y * T + T // 2)

    def ocupa(self):
        return {(self.x, self.y), (self.x + self.dir[0], self.y + self.dir[1])}

    def mover(self, dt, elegir, factor=1.0):
        """Devuelve True cuando llega a una casilla nueva."""
        if self.dir == STOP:
            self.dir = elegir(self)
        if self.dir == STOP:
            return False
        self.avance += self.vel * factor * dt
        if self.avance < 1:
            return False
        self.x += self.dir[0]
        self.y += self.dir[1]
        self.avance = 0.0
        self.dir = elegir(self)
        return True


class Rana:
    def __init__(self, celda):
        self.inicio, self.viva, self.muerte = celda, True, 0.0
        self.reiniciar()

    def reiniciar(self):
        self.celda = self.destino = self.inicio
        self.calmar()
        self.reloj = 1.5

    def calmar(self):
        self.celda = self.destino
        self.fase, self.reloj, self.linea = "espera", .8, []

    def avance(self):
        return 1 - max(0.0, self.reloj) / .3 if self.fase == "salto" else 0.0

    def pos(self):
        k = self.avance()
        x = self.celda[0] + (self.destino[0] - self.celda[0]) * k
        y = self.celda[1] + (self.destino[1] - self.celda[1]) * k
        return round(MX + x * T + T // 2), round(MY + y * T + T // 2)

    def matar(self):
        self.viva, self.muerte, self.linea = False, 1.0, []

    def saltar(self, muro, objetivo, visible):
        x, y = self.celda
        vecinas = [(x + dx, y + dy) for dx, dy in libres(muro, x, y)]
        if not vecinas:
            self.reloj = .5
            return
        if visible and random.random() < .75:
            self.destino = min(vecinas, key=lambda c: abs(c[0] - objetivo[0]) + abs(c[1] - objetivo[1]))
        else:
            self.destino = random.choice(vecinas)
        self.fase, self.reloj = "salto", .3

    def actualizar(self, dt, muro, objetivo, visible):
        self.reloj -= dt
        if self.fase == "espera":
            if visible:
                for dx, dy in DIRS:
                    linea = []
                    x, y = self.celda
                    for _ in range(3):
                        x, y = x + dx, y + dy
                        if muro[y][x]:
                            break
                        linea.append((x, y))
                    if objetivo in linea:
                        self.fase, self.reloj, self.linea = "aviso", .55, linea
                        break
            if self.fase == "espera" and self.reloj <= 0:
                self.saltar(muro, objetivo, visible)
        elif self.reloj <= 0:
            if self.fase == "salto":
                self.celda = self.destino
                self.fase, self.reloj = "espera", .55
            elif self.fase == "aviso":
                self.fase, self.reloj = "lengua", .3
            elif self.fase == "lengua":
                self.fase, self.reloj = "descanso", 1.5
            else:
                self.fase, self.reloj, self.linea = "espera", .5, []
        return self.fase == "lengua" and objetivo in self.linea


class Murcielago:
    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self.x, self.y = MX + 16.0 * T, MY + 9.0 * T
        self.meta, self.caza = (self.x, self.y), False

    def pos(self):
        return round(self.x), round(self.y)

    def actualizar(self, dt, jugador, visible, alcance):
        self.caza = visible and math.dist((self.x, self.y), jugador) < alcance
        if self.caza:
            meta, vel = jugador, 38
        else:
            if math.dist((self.x, self.y), self.meta) < 4:
                self.meta = (MX + random.randint(1, N - 2) * T, MY + random.randint(1, N - 2) * T)
            meta, vel = self.meta, 22
        dx, dy = meta[0] - self.x, meta[1] - self.y
        d = math.hypot(dx, dy)
        if d > 0:
            paso = min(d, vel * dt)
            self.x += dx / d * paso
            self.y += dy / d * paso


def textura(f, tipo, px, py, c):
    r = random.randint
    if tipo == "hojas":
        for _ in range(8):
            f.fill(c, (px + r(1, 10), py + r(2, 10), 3, 2))
    elif tipo == "dunas":
        for d in (4, 9):
            pygame.draw.line(f, c, (px, py + d), (px + 7, py + d - 2))
            pygame.draw.line(f, c, (px + 7, py + d - 2), (px + 13, py + d))
    elif tipo == "nieve":
        f.fill(c, (px, py, T, 4))
        f.fill(c, (px + r(2, 10), py + 4, 2, r(2, 6)))
    elif tipo == "cristal":
        x = px + r(4, 9)
        pygame.draw.polygon(f, c, [(x, py + 2), (x + 3, py + 11), (x - 3, py + 11)])
    elif tipo == "ventanas":
        for x in (2, 8):
            for y in (3, 8):
                if random.random() < .5:
                    f.fill(random.choice([c, (80, 230, 255)]), (px + x, py + y, 3, 3))
    elif tipo == "ladrillos":
        for d in (4, 9):
            f.fill(c, (px, py + d, T, 1))
        f.fill(c, (px + 4, py, 1, 4))
        f.fill(c, (px + 10, py + 5, 1, 4))
    elif tipo == "burbujas":
        for _ in range(3):
            pygame.draw.circle(f, c, (px + r(3, 10), py + r(3, 10)), r(1, 3), 1)
    elif tipo == "lapidas":
        f.fill(c, (px + 6, py + 3, 2, 9))
        f.fill(c, (px + 3, py + 5, 8, 2))
    elif tipo == "nubes":
        for x in (4, 9):
            pygame.draw.circle(f, c, (px + x, py + r(5, 8)), r(3, 4))
    else:
        pygame.draw.lines(f, c, False, [(px + r(2, 11), py + y) for y in (1, 5, 9, 12)])


def pintar_fondo(muro, nivel):
    _, pared, brillo, suelo, cielo, tipo = NIVELES[nivel - 1][:6]
    f = pygame.Surface((ANCHO, ALTO))
    for y in range(ALTO):
        k = 1 - y / ALTO * .7
        f.fill([int(v * k) for v in cielo], (0, y, ANCHO, 1))
    for _ in range(60):
        f.set_at((random.randrange(274, ANCHO), random.randrange(200)), brillo)
    for x in range(272, ANCHO, 16):
        alto = random.randint(10, 24)
        if nivel == 5:
            f.fill(pared, (x, ALTO - alto, 13, alto))
        else:
            pygame.draw.polygon(f, pared, [(x - 12, ALTO), (x, ALTO - alto), (x + 12, ALTO)])
    for y in range(N):
        for x in range(N):
            px, py = MX + x * T, MY + y * T
            if muro[y][x]:
                f.fill(pared, (px, py, T, T))
                textura(f, tipo, px, py, [(a + b) // 2 for a, b in zip(pared, brillo)])
                f.fill(brillo, (px + 1, py, T - 2, 1))
                f.fill([v // 2 for v in pared], (px, py + T - 2, T, 2))
            else:
                f.fill(suelo, (px, py, T, T))
                for _ in range(3):
                    f.fill([v * 3 // 4 for v in suelo],
                           (px + random.randrange(12), py + random.randrange(13), 2, 1))
    return f


class Juego:
    def __init__(self):
        try:
            pygame.mixer.init(HZ, -16, 1, 512, allowedchanges=0)
        except pygame.error:
            print("Sin audio")
        pygame.init()
        controller.init()
        self.mandos, self.stick, self.gatillo, self.corre = {}, STOP, False, False
        self.ventana = self.ventana_inicial()
        pygame.display.set_caption("Lumbre")
        self.lienzo = pygame.Surface((ANCHO, ALTO))
        self.mapa_luz = pygame.Surface((N * T, N * T))
        self.grande = pygame.font.Font(None, 34)
        self.fuente = pygame.font.Font(None, 20)
        base = {"a": (255, 190, 110), "o": (92, 58, 96), "e": (255, 255, 255),
                "w": (170, 225, 255), "m": (150, 90, 70), "y": (240, 255, 90),
                "h": (255, 255, 220)}
        self.luz = [sprite(f, base) for f in LUZ]

        def aranas_de(cuerpo, claro):
            colores = {"k": (150, 100, 140), "r": cuerpo, "h": claro,
                       "e": (255, 255, 255), "p": BORDE, "c": (255, 230, 200)}
            return [sprite(f, colores) for f in ARANA]

        self.pieles = {
            "cazadora": aranas_de((200, 50, 100), (255, 120, 150)),
            "emboscada": aranas_de((220, 130, 40), (255, 200, 100)),
            "dormilona": aranas_de((80, 140, 80), (140, 210, 130)),
            "fantasma": aranas_de((190, 200, 220), (255, 255, 255)),
            "azul": aranas_de((65, 90, 200), (130, 180, 255)),
        }
        self.reina = [pygame.transform.scale_by(s, 2)
                      for s in aranas_de((140, 40, 160), (220, 120, 240))]
        self.pieles["reina"] = self.reina
        self.foco = degradado(96, (240, 225, 150))
        self.resplandor = degradado(22, (60, 65, 15))
        self.foco_azul = degradado(26, (60, 140, 220))
        self.foco_rojo = degradado(20, (150, 60, 70))
        self.foco_presa = degradado(14, (150, 170, 60))
        colores = {"g": (90, 190, 80), "b": (205, 232, 140), "w": (255, 255, 255), "k": BORDE}
        ranas = [
            ["..ww.ww..", ".gwkgwkg.", "ggggggggg", ".gbbbbbg.", "ggbbbbbgg", "gg.....gg"],
            ["..ww.ww..", ".gwkgwkg.", ".ggggggg.", "..bbbbb..", ".g.bbb.g.", "gg.....gg", "g.......g"],
            [".........", "..gg.gg..", ".gkkgkkg.", "ggggggggg", "ggbbbbbgg", "gg.....gg"],
        ]
        self.ranas = [sprite([".." + f + ".." for f in r], colores) for r in ranas]
        self.sonidos = {
            "polen": efecto([(990, .035)], .06),
            "rocio": efecto([(440, .08), (660, .08), (880, .15)]),
            "arana": efecto([(600, .05), (900, .05), (1200, .1)]),
            "dano": efecto([(400, .12), (300, .12), (180, .3)]),
            "nivel": efecto([(523, .1), (659, .1), (784, .1), (1047, .25)]),
            "dash": efecto([(300, .03), (600, .03), (900, .04)], .1),
            "portal": efecto([(700, .05), (500, .05), (900, .08)], .1),
            "viento": efecto([(110, .15), (90, .2), (70, .25)], .1),
            "apagar": efecto([(500, .04), (250, .06)], .1),
            "encender": efecto([(250, .04), (500, .06)], .1),
            "destello": efecto([(1200, .05), (1600, .05), (2000, .2)], .14),
            "aplastar": efecto([(220, .05), (90, .08), (700, .1)], .16),
            "rana": efecto([(150, .08), (110, .12)], .15),
            "rescate": efecto([(784, .08), (988, .08), (1319, .2)]),
            "caida": efecto([(180, .04), (90, .08)], .1),
        }
        self.canal, self.canal_poder, self.tema_poder = None, None, None
        self.canciones, self.silencio = {}, False
        if pygame.mixer.get_init():
            pygame.mixer.set_reserved(2)
            self.canal = pygame.mixer.Channel(0)
            self.canal_poder = pygame.mixer.Channel(1)
            self.tema_poder = componer(0)
        self.datos = {"desbloqueado": 1, "records": []}
        try:
            self.datos.update(json.loads(GUARDADO.read_text()))
        except (OSError, ValueError):
            pass
        self.estado, self.sel, self.completa = "menu", 1, False
        self.tiempo, self.fundido, self.sacudida = 0.0, .5, 0.0
        self.nivel, self.vidas, self.puntos, self.ultimos = 1, 3, 0, 0
        self.susto, self.lectura, self.jefe = 0.0, 0.0, 0
        self.particulas, self.textos = [], []
        self.musica(1)

    # ---------- utilidades ----------
    def tocar(self, nombre):
        s = self.sonidos.get(nombre)
        if s:
            s.play()

    def volumen(self):
        for c in (self.canal, self.canal_poder):
            if c:
                c.set_volume(0 if self.silencio else 1)

    def musica(self, n):
        if not self.canal:
            return
        self.canal_poder.stop()
        if n not in self.canciones:
            self.lienzo.fill(BORDE)
            self.escribir("Cargando...", 125, f=self.grande, x=ANCHO // 2)
            self.mostrar()
            pygame.event.pump()
            self.canciones[n] = componer(n)
        self.canal.play(self.canciones[n], loops=-1)
        self.volumen()

    def activar_poder(self):
        self.susto, self.dash, self.combo = DURACION_GEMA, 0.0, 0
        if self.canal:
            self.canal.pause()
            self.canal_poder.play(self.tema_poder, loops=-1)
            self.volumen()

    def fin_poder(self):
        self.susto = 0.0
        if self.canal:
            self.canal_poder.stop()
            self.canal.unpause()

    def guardar(self):
        try:
            GUARDADO.parent.mkdir(parents=True, exist_ok=True)
            GUARDADO.write_text(json.dumps(self.datos))
        except OSError:
            print("No se pudo guardar")

    def anotar(self):
        if self.puntos:
            self.ultimos = self.puntos
            records = self.datos["records"] + [self.puntos]
            self.datos["records"] = sorted(records, reverse=True)[:5]
            self.puntos = 0
            self.guardar()

    def chispas(self, centro, color, cantidad):
        for _ in range(cantidad):
            self.particulas.append([*centro, random.uniform(-45, 45),
                                    random.uniform(-45, 45), random.uniform(.2, .7), color])

    def comer(self, centro):
        """200, 400, 800, 1600 con la misma gema."""
        valor = 200 * 2 ** min(self.combo, 3)
        self.combo += 1
        self.puntos += valor
        self.textos.append([centro[0], centro[1] - 8, str(valor), .9])
        self.chispas(centro, (130, 180, 255), 30)
        self.tocar("arana")
        self.pausita = .3


    # ---------- niveles ----------
    def empezar(self, nivel):
        self.anotar()
        self.vidas = 3
        self.cargar(nivel)

    def cargar(self, n):
        self.nivel, self.estado = n, "tarjeta"
        self.perdiste, self.lectura = False, .6
        self.musica(n)
        atajos = NIVELES[n - 1][6]
        random.seed(); self.muro = crear_laberinto(atajos)
        suelo = {(x, y) for y in range(N) for x in range(N) if not self.muro[y][x]}
        self.jugador = Ser(1, 1, VEL)
        if n in (10, 15):
            self.jefe, self.rocio = VIDAS_REINA, set()
            self.polen = suelo - {(1, 1)}
            self.aranas = [Ser(17, 17, 2.6, "reina")]
        else:
            self.jefe = 0
            self.rocio = {(17, 1), (1, 17), (17, 17), (9, 9)}
            self.polen = suelo - self.rocio - {(1, 1)}
            plan = [((17, 17), "cazadora"), ((17, 1), "emboscada"),
                    ((1, 17), "dormilona"), ((9, 17), "cazadora")]
            cuantas = 2 if n < 3 else 3 if n < 7 else 4
            self.aranas = [Ser(*p, 3.0 + n * .18, tipo) for p, tipo in plan[:cuantas]]
            if n == 8:
                self.aranas.append(Ser(9, 9, 1.6, "fantasma"))
        self.fondo = pintar_fondo(self.muro, n)
        self.total = set(self.polen)
        caminos = [(x, y) for y in range(1, 18) for x in range(1, 18)
                   if not self.muro[y][x] and x + y > 6 and (x, y) not in self.rocio]

        def algunas(c):
            return set(random.sample(caminos, min(c, len(caminos))))

        self.pinchos = algunas(16) if n == 6 else set()
        self.barro = algunas(40) if n == 7 else set()
        pasillos = [c for c in caminos if (c[0] + c[1]) % 2]
        self.nubes = set(random.sample(pasillos, 18)) if n == 9 else set()
        self.portales = []
        if n == 5:
            a = min(caminos, key=lambda p: p[1] - p[0])
            b = (1, 17)                  # una casilla mas abajo, en la esquina
            self.portales = [a, b]
            self.rocio.discard(b)        # la gema se pone al lado del portal
            vecinas = [(b[0] + dx, b[1] + dy) for dx, dy in libres(self.muro, *b)]
            if vecinas:
                self.rocio.add(vecinas[0])
                self.polen.discard(vecinas[0])
                self.total.discard(vecinas[0])
        if n == 5:                       # la dormilona duerme en otro sitio
            for bicho in self.aranas:
                if bicho.tipo == "dormilona":
                    bicho.inicio = (15, 9)
                    bicho.reiniciar()
        # rana y luciérnagas atrapadas, lejos del inicio
        lejos = [c for c in caminos if c[0] + c[1] > 14
                 and c not in self.nubes and c not in self.portales and c not in self.rocio]
        sitios = random.sample(lejos, 3)
        self.presas = set(sitios[:2]) if n not in (10, 15) else set()
        self.rana = Rana(sitios[2]) if 2 <= n <= 9 else None
        self.murci = Murcielago() if 3 <= n <= 9 else None
        self.rescatadas, self.energia = 0, 0
        self.reiniciar_posiciones()
        self.espera, self.reloj_nivel, self.fundido = 1.5, 0.0, .5

    def reiniciar_posiciones(self):
        self.jugador.reiniciar()
        for a in self.aranas:
            a.reiniciar()
        for x, y in self.nubes:
            self.muro[y][x] = False
        if self.rana:
            self.rana.reiniciar()
        if self.murci:
            self.murci.reiniciar()
        self.fin_poder()
        self.quiero, self.mira_izq = STOP, False
        self.dash = self.recarga = 0.0
        self.encendida, self.aturdidos, self.destello = True, 0.0, 0.0
        self.peligro, self.prox_peligro, self.telarana = [], 3.0, []
        self.combo, self.pausita = 0, 0.0
        self.particulas.clear()
        self.textos.clear()

    # ---------- luz y clima ----------
    def lloviendo(self):
        return self.nivel == 7 and self.reloj_nivel % 14 > 10

    def radio(self):
        if not self.encendida:
            return 14
        comido = 1 - len(self.polen) / max(1, len(self.total))
        r = 34 + 46 * comido + 8 * self.rescatadas
        if self.nivel == 4:
            r *= .75
        if self.nivel in (10, 15):
            r += 20
        if self.tormenta():
            r *= .7
        return int(r)

    def apagar(self):
        self.encendida = False
        for a in self.aranas:      # recuerdan dónde te vieron
            a.pista, a.busca = (self.jugador.x, self.jugador.y), BUSQUEDA
        self.tocar("apagar")

    def alternar_luz(self):
        if self.encendida:
            self.apagar()
        elif not self.lloviendo():
            self.encendida = True
            self.tocar("encender")

    def destellar(self):
        if self.energia < ENERGIA_MAX:
            return
        if self.nivel in (10, 15):       # no se gasta si la reina está lejos
            x, y = self.jugador.pos()
            if math.dist(self.aranas[0].pos(), (x, y)) > T * 6:
                self.textos.append([x, y - 10, "¡Acércate!", .9])
                return
        self.energia = 0
        self.aturdidos, self.destello = 3.0, .5
        if self.rana:
            self.rana.calmar()
        self.chispas(self.jugador.pos(), (255, 255, 220), 18)
        self.tocar("destello")

    # ---------- tormenta ----------
    def tormenta(self):
        return self.nivel == 2 and self.reloj_nivel % 10 > 6

    def viento(self):
        return DIRS[int(self.reloj_nivel // 10) % 4]

    # ---------- movimiento ----------
    def guiar(self, s):
        opciones = libres(self.muro, s.x, s.y)
        if self.quiero in opciones:
            return self.quiero
        return s.dir if s.dir in opciones else STOP

    def dispersando(self):
        return self.nivel not in (10, 15) and self.reloj_nivel % (CAZA + RETIRADA) > CAZA

    def hacia(self, s, meta, opciones):
        if s.tipo == "fantasma":
            return min(opciones, key=lambda d: abs(s.x + d[0] - meta[0]) + abs(s.y + d[1] - meta[1]))
        ruta = camino(self.muro, (s.x, s.y), meta)
        if ruta:
            return ruta[0][0] - s.x, ruta[0][1] - s.y
        return random.choice(opciones)

    def cazar(self, s):
        j = self.jugador
        if s.tipo == "fantasma":
            opciones = [d for d in DIRS if 0 < s.x + d[0] < N - 1 and 0 < s.y + d[1] < N - 1]
        else:
            opciones = libres(self.muro, s.x, s.y)
        if not opciones or not s.despierta:
            return STOP
        if s.ojos:                       # los ojos vuelven a su esquina
            if (s.x, s.y) != s.inicio:
                return self.hacia(s, s.inicio, opciones)
            s.ojos = False
        oculto = not self.encendida and self.susto <= 0 and s.tipo != "fantasma"
        if not self.tormenta():
            if oculto and s.pista:       # van donde te vieron y registran la zona
                if (s.x, s.y) == s.pista:
                    cerca = [(x, y) for y in range(1, N - 1) for x in range(1, N - 1)
                             if not self.muro[y][x] and 0 < abs(x - s.x) + abs(y - s.y) <= 3]
                    s.pista = random.choice(cerca) if cerca else None
                if s.pista:
                    return self.hacia(s, s.pista, opciones)
            elif not oculto and self.susto <= 0 and self.dispersando():
                if (s.x, s.y) != s.inicio:
                    return self.hacia(s, s.inicio, opciones)
                return random.choice(opciones)
        atras = (-s.dir[0], -s.dir[1])
        if len(opciones) > 1 and atras in opciones:
            opciones.remove(atras)
        if oculto or self.tormenta() or random.random() < .25:
            return random.choice(opciones)
        if s.tipo == "reina":            # la reina conoce el camino
            return self.hacia(s, (j.x, j.y), opciones)
        ox, oy = j.x, j.y
        if s.tipo == "emboscada":
            ox, oy = ox + j.dir[0] * 4, oy + j.dir[1] * 4

        def distancia(d):
            return abs(s.x + d[0] - ox) + abs(s.y + d[1] - oy)

        return (max if self.susto > 0 else min)(opciones, key=distancia)

    # ---------- jefe y peligros ----------
    def esquinas_lejanas(self):
        j = self.jugador
        return sorted([(1, 1), (17, 1), (1, 17), (17, 17)],
                      key=lambda c: -(abs(c[0] - j.x) + abs(c[1] - j.y)))

    def danar_reina(self, reina):
        x, y = reina.pos()
        self.jefe -= 1
        self.puntos += 1000
        self.textos.append([x, y - 8, "1000", .9])
        self.chispas((x, y), (255, 90, 220), 80)
        self.tocar("aplastar")
        lejos = self.esquinas_lejanas()
        reina.reiniciar()
        reina.x, reina.y = lejos[0]
        reina.vel = 2.6 + .5 * (VIDAS_REINA - self.jefe)
        self.aturdidos, self.pausita, self.sacudida = 0.0, .6, .4
        self.peligro.clear()
        if self.jefe == 1:           # última fase: llama a sus crías
            for celda, tipo in zip(lejos[1:3], ("cazadora", "emboscada")):
                self.aranas.append(Ser(*celda, 3.4, tipo))

    def peligros(self, dt):
        """Carámbanos en el glaciar; telarañas y géiseres en el volcán."""
        if self.nivel not in (3, 10, 15):
            return False
        j = self.jugador
        self.prox_peligro -= dt
        if self.prox_peligro <= 0 and not (self.nivel in (10, 15) and self.aturdidos > 0):
            fase = VIDAS_REINA + 1 - self.jefe if self.nivel in (10, 15) else 1
            self.prox_peligro = 2.4 - .3 * fase
            cerca = [(x, y) for y in range(1, N - 1) for x in range(1, N - 1)
                     if not self.muro[y][x] and abs(x - j.x) + abs(y - j.y) <= 4]
            sitios = random.sample(cerca, min(len(cerca), 1 + fase)) + [(j.x, j.y)]
            for i, celda in enumerate(sitios):
                if self.nivel == 3:
                    tipo = "hielo"
                else:
                    tipo = "lava" if fase > 1 and i % 2 else "tela"
                self.peligro.append([celda, 1.3, tipo])
        golpe = False
        rx, ry = j.real()
        for p in self.peligro[:]:
            p[1] -= dt
            if p[1] > 0:
                continue
            celda, _, tipo = p
            self.peligro.remove(p)
            if tipo == "tela":       # se queda en el suelo y frena
                self.telarana = (self.telarana + [celda])[-12:]
                continue
            centro = (MX + celda[0] * T + 7, MY + celda[1] * T + 7)
            color = (200, 240, 255) if tipo == "hielo" else (255, 130, 40)
            self.chispas(centro, color, 15)
            self.tocar("caida")
            if (round(rx), round(ry)) == celda and self.dash <= 0:
                golpe = True
            for a in self.aranas:
                if a.tipo != "reina" and not a.ojos and celda in a.ocupa():
                    a.ojos, a.despierta = True, True
                    self.puntos += 100
        return golpe

    # ---------- lógica ----------
    def herir(self):
        self.vidas -= 1
        self.chispas(self.jugador.pos(), (255, 140, 60), 50)
        self.tocar("dano")
        self.sacudida = .4
        self.reiniciar_posiciones()
        self.espera = 1.5
        self.perdiste = False
        if self.vidas <= 0:
            self.ultimos = self.puntos
            self.empezar(self.elegido if self.por_niveles else 1)
            self.perdiste = True

    def superar(self):
        self.tocar("nivel")
        if not DESBLOQUEAR_TODO:       # probando no se guarda el avance
            self.datos["desbloqueado"] = max(self.datos["desbloqueado"],
                                             min(15, self.nivel + 1))
            self.guardar()
        if self.nivel == 15:
            self.estado = "victoria"
            self.anotar()
        else:
            self.cargar(self.nivel + 1)

    def actualizar(self, dt):
        if self.espera > 0:
            self.espera -= dt
            return
        if self.pausita > 0:
            self.pausita -= dt
            return
        j = self.jugador
        habia_tormenta = self.tormenta()
        self.reloj_nivel += dt
        if self.tormenta() and not habia_tormenta:
            self.tocar("viento")
        if self.lloviendo() and self.encendida:
            self.apagar()
        if self.susto > 0:
            self.susto -= dt
            if self.susto <= 0:
                self.fin_poder()
        self.dash = max(0.0, self.dash - dt)
        self.recarga = max(0.0, self.recarga - dt)
        self.aturdidos = max(0.0, self.aturdidos - dt)
        if self.nubes:
            fuera = self.reloj_nivel % 6 > 4
            ocupadas = j.ocupa().union(*(a.ocupa() for a in self.aranas))
            for x, y in self.nubes - ocupadas:
                self.muro[y][x] = fuera
        reversa = (-j.dir[0], -j.dir[1])
        if j.dir != STOP and self.quiero == reversa:
            j.x += j.dir[0]
            j.y += j.dir[1]
            j.avance = 1 - j.avance
            j.dir = self.quiero
        teclas = pygame.key.get_pressed()
        corriendo = self.susto > 0 and (self.corre or any(teclas[k] for k in SHIFT))
        factor = 1.0
        if (j.x, j.y) in self.barro or (j.x, j.y) in self.telarana:
            factor = .6
        if corriendo:
            factor = 2.0
        if self.dash > 0:
            factor = 2.8
        if self.tormenta():
            v = self.viento()
            if j.dir == STOP and self.quiero not in libres(self.muro, j.x, j.y) \
                    and v in libres(self.muro, j.x, j.y):
                j.dir = v
            if j.dir == v:
                factor *= 1.4
            elif j.dir == (-v[0], -v[1]):
                factor *= .5
        llego = j.mover(dt, self.guiar, factor)
        if j.dir[0]:
            self.mira_izq = j.dir[0] < 0
        if self.dash > 0 or (corriendo and j.dir != STOP):
            color = (130, 220, 255) if corriendo else (240, 255, 130)
            self.chispas(j.pos(), color, 2)
        aqui = (j.x, j.y)
        # a oscuras no se recoge polen
        if self.encendida and aqui in self.polen and (llego or j.dir == STOP):
            self.polen.remove(aqui)
            self.puntos += 10
            carga = 2 if self.nivel in (10, 15) else 1
            self.energia = min(ENERGIA_MAX, self.energia + carga)
            self.chispas(j.pos(), (255, 200, 100), 5)
            self.tocar("polen")
        if llego:
            if aqui in self.presas:
                self.presas.remove(aqui)
                self.rescatadas += 1
                self.puntos += 300
                self.chispas(j.pos(), (240, 255, 130), 40)
                self.tocar("rescate")
            if aqui in self.rocio:
                self.rocio.remove(aqui)
                self.puntos += 50
                self.chispas(j.pos(), (130, 220, 255), 30)
                self.tocar("rocio")
                self.activar_poder()
            if aqui in self.portales:
                j.x, j.y = self.portales[1 - self.portales.index(aqui)]
                j.dir, j.avance = STOP, 0.0
                self.chispas(j.pos(), (255, 90, 220), 30)
                self.tocar("portal")
        golpe = False
        aturdidos = self.aturdidos > 0
        for a in self.aranas[:]:
            if a.busca > 0:
                a.busca -= dt
                if a.busca <= 0 or self.encendida:
                    a.busca, a.pista = 0.0, None
            if a.tipo == "reina":
                cerca = math.dist(a.pos(), j.pos()) < T * .9
                if aturdidos:
                    if cerca:
                        self.danar_reina(a)
                        break
                else:
                    a.mover(dt, self.cazar)
                    if cerca and self.dash <= 0:
                        golpe = True
                continue
            if not a.despierta and self.encendida and abs(a.x - j.x) + abs(a.y - j.y) < 7:
                a.despierta = True
            if a.ojos:
                a.mover(dt, self.cazar, 9 / a.vel)
                continue
            if not aturdidos:
                a.mover(dt, self.cazar)
            if math.dist(a.pos(), j.pos()) < T * .65:
                if self.susto > 0:
                    self.comer(a.pos())
                    a.ojos, a.despierta = True, True
                elif self.dash <= 0 and not aturdidos:
                    golpe = True
        rx, ry = j.real()
        visible = self.encendida and self.susto <= 0
        rana = self.rana
        if rana and not rana.viva:
            rana.muerte -= dt
        elif rana:
            atrapa = False
            if not aturdidos:
                antes = rana.fase
                atrapa = rana.actualizar(dt, self.muro, (round(rx), round(ry)), visible)
                if rana.fase == "lengua" and antes != "lengua":
                    self.tocar("rana")
            if math.dist(rana.pos(), j.pos()) < T * .65:
                if self.susto > 0 or aturdidos or self.dash > 0 or rana.fase == "descanso":
                    self.puntos += 400
                    self.textos.append([rana.pos()[0], rana.pos()[1] - 8, "400", .9])
                    self.chispas(rana.pos(), (120, 230, 90), 35)
                    self.tocar("aplastar")
                    rana.matar()
                else:
                    golpe = True
            elif atrapa and self.dash <= 0 and self.susto <= 0:
                golpe = True
        if self.murci and not aturdidos:
            self.murci.actualizar(dt, j.pos(), visible, 70 + 10 * self.rescatadas)
        if self.murci and math.dist(self.murci.pos(), j.pos()) < 8:
            if self.susto > 0:
                self.comer(self.murci.pos())
                self.murci.reiniciar()
            elif self.dash <= 0 and not aturdidos:
                golpe = True
        if (round(rx), round(ry)) in self.pinchos and self.reloj_nivel % 3 > 2 and self.dash <= 0:
            golpe = True
        if self.peligros(dt):
            golpe = True
        if self.nivel in (10, 15) and len(self.polen) < 30:     # el polen vuelve a salir
            self.polen = self.total - {(j.x, j.y)}
        ganado = self.jefe <= 0 if self.nivel in (10, 15) else not self.polen
        if ganado:
            self.superar()
        elif golpe and self.susto <= 0:
            self.herir()

    # ---------- dibujo ----------
    def alumbrar(self, imagen, x, y):
        self.mapa_luz.blit(imagen, imagen.get_rect(center=(x - MX, y - MY)),
                           special_flags=pygame.BLEND_RGB_ADD)

    def dibujar_murcielago(self, x, y, ala, caza):
        lz = self.lienzo
        for lado in (-1, 1):
            pygame.draw.polygon(lz, (135, 90, 170),
                                [(x, y), (x + lado * 10, y + ala), (x + lado * 5, y + 4)])
        pygame.draw.circle(lz, (95, 60, 125), (x, y), 4)
        ojo = (255, 70, 70) if caza else (255, 230, 150)
        for dx in (-2, 1):
            lz.fill(ojo, (x + dx, y - 1, 2, 2))

    def dibujar_portal(self, c):
        for i, color in enumerate([(255, 80, 210), (90, 230, 255)]):
            pygame.draw.circle(self.lienzo, color, c, 3 + int(self.tiempo * 8 + i * 3) % 5, 1)

    def dibujar_tela(self, x, y):
        for dx, dy in ((6, 0), (0, 6), (4, 4), (4, -4)):
            pygame.draw.line(self.lienzo, (225, 225, 240), (x - dx, y - dy), (x + dx, y + dy))

    def dibujar_peligros(self):
        lz = self.lienzo
        colores = {"hielo": (120, 210, 255), "lava": (255, 110, 30), "tela": (220, 220, 235)}
        for (x, y), resta, tipo in self.peligro:
            cx, cy = MX + x * T + 7, MY + y * T + 7
            k = max(0.0, min(1.0, 1 - resta / 1.3))
            pygame.draw.circle(lz, colores[tipo], (cx, cy), 2 + int(k * 5), 1)
            alto = cy - int((1 - k) * 45)
            if tipo == "hielo":
                pygame.draw.polygon(lz, (220, 245, 255),
                                    [(cx - 4, alto - 10), (cx + 4, alto - 10), (cx, alto + 3)])
            elif tipo == "tela":
                self.dibujar_tela(cx, alto)
            elif int(self.tiempo * 10) % 2:
                pygame.draw.circle(lz, (255, 200, 60), (cx, cy), 1 + int(k * 4))

    def dibujar_mapa(self):
        lz, t, j = self.lienzo, self.tiempo, self.jugador
        cuadro = int(t * 10) % 2
        lz.blit(self.fondo, (0, 0))
        for x, y in self.barro:
            px, py = MX + x * T, MY + y * T
            pygame.draw.ellipse(lz, (105, 75, 35), (px, py + 2, T, T - 4))
            pygame.draw.circle(lz, (150, 120, 60), (px + 5, py + 6), 2, 1)
        for x, y in self.nubes:
            px, py = MX + x * T, MY + y * T
            if self.muro[y][x]:
                lz.fill((55, 75, 140), (px, py, T, T))
            elif not (self.reloj_nivel % 6 > 3 and int(t * 8) % 2):
                for dx in (4, 9):
                    pygame.draw.circle(lz, (245, 240, 255), (px + dx, py + 7), 5)
        for x, y in self.pinchos:
            px, py = MX + x * T, MY + y * T
            fase = self.reloj_nivel % 3
            alto = 9 if fase > 2 else 3 if fase > 1.4 else 1
            for dx in (1, 5, 9):
                pygame.draw.polygon(lz, (235, 235, 245), [(px + dx, py + 12),
                                    (px + dx + 2, py + 12 - alto), (px + dx + 4, py + 12)])
        jx, jy = j.pos()
        ambiente = (34, 32, 58)
        if self.nivel == 4:
            ambiente = (10, 8, 20)
        if self.nivel in (10, 15):
            ambiente = (75, 56, 80)
        if self.tormenta():
            ambiente = (60, 38, 28)
        self.mapa_luz.fill([min(255, c + int(400 * self.destello)) for c in ambiente])
        r = self.radio()
        foco = pygame.transform.scale(self.foco, (r * 2, r * 2))
        self.alumbrar(foco, jx, jy + round(math.sin(t * 3) * 2))
        for x, y in list(self.rocio) + self.portales:
            self.alumbrar(self.foco_azul, MX + x * T + 7, MY + y * T + 7)
        for x, y in self.presas:
            self.alumbrar(self.foco_presa, MX + x * T + 7, MY + y * T + 7)
        for a in self.aranas:
            if not a.ojos:
                self.alumbrar(self.foco_rojo, *a.pos())
        if self.rana and self.rana.viva:
            self.alumbrar(self.foco_presa, *self.rana.pos())
        if self.murci:
            self.alumbrar(self.foco_rojo, *self.murci.pos())
        if self.susto > 0:
            self.alumbrar(self.foco_azul, jx, jy)
        lz.blit(self.mapa_luz, (MX, MY), special_flags=pygame.BLEND_RGB_MULT)
        if self.encendida:
            lz.blit(self.resplandor, self.resplandor.get_rect(center=(jx, jy)),
                    special_flags=pygame.BLEND_RGB_ADD)
        for x, y in self.portales:
            self.dibujar_portal((MX + x * T + 7, MY + y * T + 7))
        for x, y in self.telarana:
            self.dibujar_tela(MX + x * T + 7, MY + y * T + 7)
        ultimos = self.nivel not in (10, 15) and len(self.polen) <= 8
        fuera = (255, 180, 80) if self.encendida else (110, 100, 120)
        centro = (255, 240, 160) if self.encendida else (150, 140, 160)
        for x, y in self.polen:
            self.dibujar_polen(MX + x * T + 6, MY + y * T + 6, x, y, ultimos)
        for x, y in self.rocio:
            cx, cy = MX + x * T + 7, MY + y * T + 7 + round(math.sin(t * 4))
            pygame.draw.polygon(lz, (120, 205, 255),
                                [(cx, cy - 6), (cx + 4, cy + 1), (cx, cy + 4), (cx - 4, cy + 1)])
        # luciérnagas atrapadas en telaraña
        for x, y in self.presas:
            c = (MX + x * T + 7, MY + y * T + 7)
            lz.fill((240, 255, 110) if int(t * 3) % 2 else (150, 160, 70),
                    (c[0] - 2, c[1] - 2, 4, 4))
            self.dibujar_tela(*c)
        if self.rana:
            rana = self.rana
            x, y = rana.pos()
            if rana.viva:
                if rana.fase == "aviso" and int(t * 12) % 2:
                    for cx, cy in rana.linea:
                        lz.fill((255, 80, 80), (MX + cx * T + 6, MY + cy * T + 6, 2, 2))
                elif rana.fase == "lengua":
                    cx, cy = rana.linea[-1]
                    punta = (MX + cx * T + 7, MY + cy * T + 7)
                    pygame.draw.line(lz, (255, 100, 140), (x, y), punta, 2)
                    pygame.draw.circle(lz, (255, 140, 170), punta, 2)
                alto = int(math.sin(rana.avance() * math.pi) * 7)
                pygame.draw.ellipse(lz, BORDE, (x - 4, y + 3, 9, 3))
                cual = 0
                if rana.fase == "salto":
                    cual = 1
                elif rana.fase == "descanso" or self.aturdidos > 0:
                    cual = 2
                elif int(t * 2) % 4 == 0:
                    alto += 1
                img = self.ranas[cual]
                lz.blit(img, img.get_rect(center=(x, y - alto)))
                if cual == 2:
                    lz.fill((255, 255, 150), (x + int(math.cos(t * 9) * 5), y - 7, 2, 2))
            elif rana.muerte > 0:
                ancho = int(8 + (1 - rana.muerte) * 8)
                pygame.draw.ellipse(lz, (90, 190, 80), (x - ancho // 2, y + 1, ancho, 4))
        imagen = pygame.transform.flip(self.luz[cuadro], self.mira_izq, False)
        if not self.encendida:
            imagen.set_alpha(110)
        lz.blit(imagen, imagen.get_rect(center=(jx, jy - cuadro)))
        for i in range(self.rescatadas):      # las rescatadas te siguen
            angulo = t * 3 + i * math.pi
            lz.fill((240, 255, 110), (int(jx + math.cos(angulo) * 11),
                                      int(jy + math.sin(angulo) * 8), 2, 2))
        for i, a in enumerate(self.aranas):
            if a.ojos:
                x, y = a.pos()
                for dx in (-3, 3):
                    pygame.draw.circle(lz, (255, 255, 255), (x + dx, y - 1), 3)
                    lz.fill((40, 60, 180), (x + dx - 1 + a.dir[0], y - 2 + a.dir[1], 2, 2))
                continue
            piel = self.pieles[a.tipo]
            if self.susto > 0 and not (self.susto < 2 and int(self.susto * 8) % 2):
                piel = self.pieles["azul"]
            quieta = not a.despierta or self.aturdidos > 0
            imagen = piel[0 if quieta else (cuadro + i) % 2]
            lz.blit(imagen, imagen.get_rect(center=a.pos()))
            if not a.despierta:
                z = self.fuente.render("z", False, CREMA)
                lz.blit(z, (a.pos()[0] + 4, a.pos()[1] - 14 - int(t * 3) % 3))
            elif self.aturdidos > 0:
                lz.fill((255, 255, 150), (a.pos()[0] + int(math.cos(t * 9) * 5),
                                          a.pos()[1] - 13, 2, 2))
            elif a.pista and not self.encendida and a.tipo != "fantasma":
                self.escribir("?", a.pos()[1] - 17, (255, 230, 100), x=a.pos()[0])
        if self.murci:
            ala = -4 if int(t * 9) % 2 and self.aturdidos <= 0 else 3
            self.dibujar_murcielago(*self.murci.pos(), ala, self.murci.caza)
        self.dibujar_peligros()
        if self.tormenta():
            vx, vy = self.viento()
            ancho = N * T - 9
            for i in range(110):
                x = MX + (i * 67 + t * 190 * vx) % ancho
                y = MY + (i * 41 + t * 190 * vy) % ancho
                lz.fill((235, 190, 120), (int(x), int(y), 8 if vx else 1, 1 if vx else 8))
        if self.lloviendo():
            for i in range(90):
                x = MX + (i * 53) % (N * T - 3)
                y = MY + (i * 37 + t * 260) % (N * T - 7)
                pygame.draw.line(lz, (140, 180, 230), (x, int(y)), (x + 1, int(y) + 5))
        for p in self.particulas:
            lz.fill(p[5], (int(p[0]), int(p[1]), 2, 2))
        for x, y, texto, _ in self.textos:
            self.escribir(texto, int(y), (150, 230, 255), x=int(x))
        if self.destello > 0:
            self.blanquear(cuadro)
    _polen = {}
    def dibujar_polen(self, px, py, x, y, ultimos):
        clave = self.encendida
        if clave not in self._polen:
            fuera = (255, 180, 80) if clave else (110, 100, 120)
            centro = (255, 240, 160) if clave else (150, 140, 160)
            cuadros = []
            for i in range(32):
                g = pygame.Surface((48, 64), pygame.SRCALPHA)
                g.fill((*fuera, 0))
                dy = round(math.sin(i * math.tau / 32) * 8)
                g.fill(fuera, (8, 24 + dy, 32, 16))
                g.fill(centro, (16, 16 + dy, 16, 32))
                cuadros.append(pygame.transform.smoothscale(g, (6, 8)))
            self._polen[clave] = cuadros
        fase = (self.tiempo * .45 + x * .37 + y * .61) % 1
        self.lienzo.blit(self._polen[clave][int(fase * 32)], (px - 2, py - 3))
        if ultimos:
            pygame.draw.circle(self.lienzo, (255, 250, 150), (px + 1, py + 1),
                               5 + int(self.tiempo * 6) % 3, 1)

    def blanquear(self, cuadro):
        k = min(255, int(600 * self.destello))
        def blanco(img, centro):
            self.brillo(*centro, 16, (k // 3, k // 3, k // 4))
            s = img.copy()
            s.fill((k, k, k), special_flags=pygame.BLEND_RGB_ADD)
            self.lienzo.blit(s, s.get_rect(center=centro))
        jx, jy = self.jugador.pos()
        yo = pygame.transform.flip(self.luz[cuadro], self.mira_izq, False)
        blanco(yo, (jx, jy - cuadro))
        for a in self.aranas:
            if not a.ojos:
                blanco(self.pieles[a.tipo][0], a.pos())
        if self.rana and self.rana.viva:
            blanco(self.ranas[2], self.rana.pos())
        if self.murci:
            lienzo = self.lienzo
            self.lienzo = pygame.Surface((30, 30), pygame.SRCALPHA)
            self.dibujar_murcielago(15, 15, 3, False)
            img, self.lienzo = self.lienzo, lienzo
            blanco(img, self.murci.pos())

    # ---------- controles en pantalla ----------
    con_mando = False              # cambia según lo último que uses
    iconos = {}
    aj = {"exacto": False, "temblor": True}
    TAMANOS = [(960, 540), (1280, 720), (1366, 768), (1440, 810), (1600, 900), (1920, 1080), (1920, 1200), (2560, 1080), (2560, 1440), (2560, 1600), (3440, 1440), (3840, 1600), (3840, 2160)]
    TECLAS_BASE = {"arriba": pygame.K_w, "abajo": pygame.K_s, "izq": pygame.K_a,
                   "der": pygame.K_d, "luz": pygame.K_SPACE, "destello": pygame.K_e,
                   "dash": pygame.K_LSHIFT, "pausa": pygame.K_p}
    MANDO_BASE = {"luz": pygame.CONTROLLER_BUTTON_A, "destello": pygame.CONTROLLER_BUTTON_X,
                  "dash": pygame.CONTROLLER_BUTTON_RIGHTSHOULDER,
                  "pausa": pygame.CONTROLLER_BUTTON_START}
    ACCIONES = [("arriba", "Arriba"), ("abajo", "Abajo"), ("izq", "Izquierda"),
                ("der", "Derecha"), ("luz", "Luz"), ("destello", "Destello"),
                ("dash", "Impulso / correr"), ("pausa", "Pausa")]
    VECTORES = {"arriba": (0, -1), "abajo": (0, 1), "izq": (-1, 0), "der": (1, 0)}
    CRUCETA = {pygame.CONTROLLER_BUTTON_DPAD_UP: "arriba",
               pygame.CONTROLLER_BUTTON_DPAD_DOWN: "abajo",
               pygame.CONTROLLER_BUTTON_DPAD_LEFT: "izq",
               pygame.CONTROLLER_BUTTON_DPAD_RIGHT: "der"}

    # ---------- ajustes ----------
    def cargar_ajustes(self):
        base = {"completa": True, "tamano": 1, "exacto": False, "temblor": True,
                "musica": 8, "efectos": 8}
        guardado = self.datos.get("ajustes", {})
        self.aj = {**base, **guardado}
        self.aj["teclas"] = {**self.TECLAS_BASE, **guardado.get("teclas", {})}
        self.aj["mando"] = {**self.MANDO_BASE, **guardado.get("mando", {})}
        self.aj["exacto"], self.aj["temblor"] = False, True
        self.datos["ajustes"] = self.aj


    def aplicar_volumen(self):
        for s in [*self.canciones.values(), self.tema_poder]:
            if s:
                s.set_volume(self.aj["musica"] / 10)
        for s in self.sonidos.values():
            if s:
                s.set_volume(self.aj["efectos"] / 10)

    # ---------- iconos ----------
    def nombre_tecla(self, k):
        nombres = {"space": "Espacio", "left shift": "Shift", "right shift": "Shift D",
                   "left ctrl": "Ctrl", "right ctrl": "Ctrl D", "left alt": "Alt",
                   "return": "Enter", "tab": "Tab", "up": "Arriba", "down": "Abajo",
                   "left": "Izq", "right": "Der"}
        n = pygame.key.name(k)
        return nombres.get(n, n.upper()[:8])
    def etiqueta(self, accion, mando):
        if mando:
            if accion in ("mover", "arriba", "abajo", "izq", "der"):
                return "STICK"
            if accion == "ok":
                return "A"
            botones = {pygame.CONTROLLER_BUTTON_A: "A", pygame.CONTROLLER_BUTTON_B: "B",
                       pygame.CONTROLLER_BUTTON_X: "X", pygame.CONTROLLER_BUTTON_Y: "Y",
                       pygame.CONTROLLER_BUTTON_LEFTSHOULDER: "LB",
                       pygame.CONTROLLER_BUTTON_RIGHTSHOULDER: "RB",
                       pygame.CONTROLLER_BUTTON_START: "START",
                       pygame.CONTROLLER_BUTTON_BACK: "VER",
                       pygame.CONTROLLER_BUTTON_LEFTSTICK: "L3",
                       pygame.CONTROLLER_BUTTON_RIGHTSTICK: "R3"}
            return botones.get(self.aj["mando"][accion], "?")
        if accion == "ok":
            return "Enter"
        if accion == "mover":
            nombres = [self.nombre_tecla(self.aj["teclas"][a])
                       for a in ("arriba", "izq", "abajo", "der")]
            return "".join(nombres) if all(len(n) == 1 for n in nombres) else "Flechas"
        return self.nombre_tecla(self.aj["teclas"][accion])
    def icono(self, accion, mando=None):
        mando = self.con_mando if mando is None else mando
        nombre = self.etiqueta(accion, mando)
        clave = (mando, nombre)
        if clave in self.iconos:
            return self.iconos[clave]
        colores = {"A": (60, 165, 60), "B": (205, 55, 55),
                   "X": (45, 105, 215), "Y": (225, 170, 25)}
        blanco = (255, 255, 255)
        if mando and (nombre in colores or nombre == "STICK"):
            s = pygame.Surface((15, 15), pygame.SRCALPHA)
            pygame.draw.circle(s, BORDE, (7, 7), 7)
            pygame.draw.circle(s, colores.get(nombre, (85, 80, 100)), (7, 7), 6)
            if nombre == "STICK":
                pygame.draw.circle(s, (220, 215, 230), (7, 7), 3)
            else:
                s.blit(self.letras(nombre, blanco, 1, False), (5, 2))
        else:
            t = self.letras(nombre, blanco if mando else (60, 35, 20), 1, False)
            ancho = max(14, t.get_width() + 6)
            s = pygame.Surface((ancho, 15), pygame.SRCALPHA)
            base, cara = ((45, 40, 55), (85, 80, 100)) if mando else ((140, 100, 60), (240, 215, 165))
            pygame.draw.rect(s, base, (0, 0, ancho, 15), border_radius=3)
            pygame.draw.rect(s, cara, (0, 0, ancho, 13), border_radius=3)
            s.blit(t, ((ancho - t.get_width() + 1) // 2, 1))
        self.iconos[clave] = s
        return s
    # ---------- letras propias ----------
    FUENTE = dict(zip(
        " !\"%'()+,-./0123456789:;<=>?ABCDEFGHIJKLMNOPQRSTUVWXYZ¡¿",
        ("0000000000 00005F0000 0007000700 2313086462 0005030000 001C224100 0041221C00 "
         "08083E0808 0050300000 0808080808 0060600000 2010080402 3E5149453E 00427F4000 "
         "4261514946 2141454B31 1814127F10 2745454539 3C4A494930 0171090503 3649494936 "
         "064949291E 0036360000 0056360000 0814224100 1414141414 0041221408 0201510906 "
         "7E1111117E 7F49494936 3E41414122 7F4141221C 7F49494941 7F09090901 3E4149497A "
         "7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F020C027F 7F0408107F "
         "3E4141413E 7F09090906 3E4151215E 7F09192946 4649494931 01017F0101 3F4040403F "
         "1F2040201F 3F4038403F 6314081463 0708700807 6151494543 00007D0000 3048454020").split()))
    cache_px, cache_luz, fondos = {}, {}, {}
    mosca_menu = [30.0, 116.0]
    def glifos(self, texto, color=CREMA, escala=1, sombra=True):
        clave = (texto, tuple(color), escala, sombra)
        if clave in self.cache_px:
            return self.cache_px[clave]
        texto2 = str(texto).upper()
        s = pygame.Surface((max(1, len(texto2) * 6), 10), pygame.SRCALPHA)
        for i, c in enumerate(texto2):
            marca = ""
            if c in "ÁÉÍÓÚÑÜ":
                marca, c = c, "AEIOUNU"["ÁÉÍÓÚÑÜ".index(c)]
            datos = bytes.fromhex(self.FUENTE.get(c, self.FUENTE["?"]))
            puntos = [(i * 6 + x, 2 + y) for x in range(5) for y in range(7) if datos[x] >> y & 1]
            if marca == "Ñ":
                puntos += [(i * 6 + x, y) for x, y in ((1, 1), (2, 0), (3, 1), (4, 0))]
            elif marca == "Ü":
                puntos += [(i * 6 + 1, 0), (i * 6 + 3, 0)]
            elif marca:
                puntos += [(i * 6 + 3, 0), (i * 6 + 2, 1)]
            if sombra:
                for x, y in puntos:
                    s.fill(BORDE, (x + 1, y + 1, 1, 1))
            for p in puntos:
                s.fill(color, (*p, 1, 1))
        if escala > 1:
            s = pygame.transform.scale_by(s, escala)
        if len(self.cache_px) > 600:
            self.cache_px.clear()
        self.cache_px[clave] = s
        return s
    def lineas(self, texto, ancho):
        salida = [""]
        for palabra in str(texto).split(" "):
            prueba = (salida[-1] + " " + palabra).strip()
            if len(prueba) * 6 > ancho and salida[-1]:
                salida.append(palabra)
            else:
                salida[-1] = prueba
        return salida
    # ---------- piezas de interfaz ----------
    def brillo(self, x, y, radio, color=(70, 75, 20)):
        clave = (radio, color)
        if clave not in self.cache_luz:
            s = pygame.Surface((radio * 2, radio * 2))
            for r in range(radio, 0, -1):
                k = (1 - r / radio) ** 1.5
                pygame.draw.circle(s, [int(c * k) for c in color], (radio, radio), r)
            self.cache_luz[clave] = s
        self.lienzo.blit(self.cache_luz[clave], (int(x) - radio, int(y) - radio),
                         special_flags=pygame.BLEND_ADD)
    def bicho(self, x, y, viva=True, fase=0):
        lz, t = self.lienzo, pygame.time.get_ticks() / 1000
        x, y = int(x), int(y)
        aleteo = int(t * 12 + fase) % 2
        if viva:
            self.brillo(x, y + 2, 11)
        ala = (190, 220, 235) if viva else (80, 75, 90)
        pygame.draw.ellipse(lz, ala, (x - 7, y - 5 + aleteo, 6, 4))
        pygame.draw.ellipse(lz, ala, (x + 2, y - 5 + aleteo, 6, 4))
        pygame.draw.circle(lz, (55, 35, 30), (x, y - 1), 3)
        pygame.draw.circle(lz, (240, 255, 110) if viva else (65, 60, 70), (x, y + 3), 3)
    def madera(self, rect, tono=(92, 56, 36)):
        x, y, w, h = rect
        lz = self.lienzo
        pygame.draw.rect(lz, (35, 18, 14), (x - 2, y - 2, w + 4, h + 4), border_radius=4)
        for i, py in enumerate(range(y, y + h, 22)):
            alto = min(22, y + h - py)
            c = [v + (8 if i % 2 else 0) for v in tono]
            lz.fill(c, (x, py, w, alto))
            lz.fill([v + 22 for v in c], (x, py, w, 1))
            lz.fill([v - 26 for v in c], (x, py + alto - 1, w, 1))
            for k in range(w // 45):
                gx = x + (k * 53 + i * 31) % max(1, w - 24)
                if alto > 10:
                    lz.fill([v - 14 for v in c], (gx, py + 5 + (k * 7) % (alto - 8), 18, 1))
    def cartel(self, rect):
        """Cartel colgado. Devuelve cuánto se ha balanceado."""
        x, y, w, h = rect
        dx = round(math.sin(pygame.time.get_ticks() / 700) * 2)
        for cx in (x + 22, x + w - 22):
            pygame.draw.line(self.lienzo, (170, 135, 85), (cx, 0), (cx + dx, y + 3), 2)
        self.madera((x + dx, y, w, h))
        for cx in (x + 6, x + w - 8):
            for cy in (y + 5, y + h - 7):
                self.lienzo.fill((200, 180, 140), (cx + dx, cy, 2, 2))
        return dx
    def opcion_ui(self, rect, activo):
        x, y, w, h = rect
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        s.fill((255, 190, 70, 75) if activo else (20, 8, 5, 80))
        self.lienzo.blit(s, (x, y))
        if activo:
            self.bicho(x + 8, y + h // 2 - 1)
    def velo(self, alfa=150):
        s = pygame.Surface((ANCHO, ALTO))
        s.fill((4, 6, 18))
        s.set_alpha(alfa)
        self.lienzo.blit(s, (0, 0))
    # ---------- panel de juego ----------
    def dibujar_panel(self):
        nombre, aviso = NIVELES[self.nivel - 1][0], NIVELES[self.nivel - 1][10]
        lz, amarillo, suave = self.lienzo, (240, 255, 110), (215, 180, 135)
        t = pygame.time.get_ticks() / 1000
        puntos = self.ultimos if self.estado == "victoria" else self.puntos
        self.madera((274, 2, 204, 266), (68, 42, 32))
        for y in range(4, 266, 9):                      # enredadera
            vx = 274 + int(math.sin(y / 17) * 3)
            lz.fill((55, 105, 55), (vx, y, 2, 9))
            if y % 27 == 4:
                pygame.draw.ellipse(lz, (85, 150, 70), (vx - 3, y, 7, 4))
        self.escribir("LUMBRE", 6, amarillo, self.grande)
        self.escribir((f"Nivel {self.nivel}/15" if self.nivel <= 15 else "Bonus"), 29, suave)
        self.escribir(nombre, 40)
        self.escribir(aviso, 52, (255, 200, 130), ancho=188)
        self.texto_izq("Puntos", 284, 76, suave)
        self.texto_izq(f"{puntos:05}", 284, 86, CREMA, self.grande)
        for i in range(MAX_VIDAS):
            self.bicho(390 + i * 18, 90, i < self.vidas, i)
        if self.nivel not in (10, 15):
            comido = 1 - len(self.polen) / max(1, len(self.total))
            self.texto_izq("Polen", 284, 110, suave)
            for i in range(20):
                lleno = i < int(comido * 20)
                pygame.draw.circle(lz, (255, 200, 80) if lleno else (40, 24, 20),
                                   (325 + i * 7, 116), 3)
        else:
            self.texto_izq("El polen carga tu destello", 284, 110, suave)
        # frasco de destello
        parte = min(1.0, self.energia / ENERGIA_MAX)
        cargado = self.energia >= ENERGIA_MAX
        if cargado:
            self.brillo(303, 162, 34, (90, 85, 30))
        alto = int(46 * parte)
        if alto:
            pygame.draw.rect(lz, (205, 215, 75), (288, 186 - alto, 30, alto), border_radius=4)
            lz.fill((255, 255, 190), (288, 186 - alto, 30, 2))
            for i in range(5):
                by = 184 - (t * 9 + i * 11) % max(1, alto)
                lz.fill((255, 255, 230), (292 + i * 5, int(by), 2, 2))
        pygame.draw.rect(lz, (190, 225, 235), (286, 137, 34, 51), 1, border_radius=7)
        pygame.draw.rect(lz, (150, 105, 60), (291, 129, 24, 8), border_radius=2)
        lz.fill((235, 250, 255), (290, 145, 2, 26))
        color = (255, 255, 190) if cargado else suave
        self.texto_izq("¡Destello!" if cargado else "Destello", 330, 132, color)
        lz.blit(self.icono("destello"), (412, 129))
        corre = self.susto > 0
        if corre:
            carga, color = self.susto / DURACION_GEMA, (130, 220, 255)
        else:
            carga = 1 - self.recarga / 3
            color = amarillo if self.recarga == 0 else (150, 125, 110)
        self.texto_izq("Correr" if corre else "Impulso", 330, 154, color)
        lz.blit(self.icono("dash"), (412, 151))
        for i in range(12):
            lleno = i < int(carga * 12 + .01)
            lz.fill(color if lleno else (40, 24, 20), (330 + i * 11, 169, 8, 6))
        if self.nivel not in (10, 15):
            self.texto_izq(f"Rescatadas {self.rescatadas}/2", 330, 179, amarillo)
        else:
            self.texto_izq("Reina", 330, 179, (230, 140, 250))
            for i in range(VIDAS_REINA):
                lleno = (230, 60, 120) if i < self.jefe else (45, 28, 40)
                pygame.draw.circle(lz, lleno, (372 + i * 14, 185), 5)
        mensaje, color = "", CREMA
        if self.estado != "juego":
            pass
        elif self.espera > 0:
            mensaje, color = "¡Prepárate!", (255, 190, 110)
        elif self.tormenta():
            flecha = ["al este", "al oeste", "al sur", "al norte"][DIRS.index(self.viento())]
            mensaje, color = f"¡Tormenta! Viento {flecha}", (255, 190, 110)
        elif self.nivel == 2 and self.reloj_nivel % 10 > 4.5:
            mensaje, color = "Se acerca una tormenta...", (235, 200, 150)
        elif self.lloviendo():
            mensaje, color = "¡Llueve! Tu luz se apaga", (160, 200, 245)
        elif self.nivel in (10, 15) and self.aturdidos > 0:
            mensaje, color = "¡Ahora, tócala!", (255, 255, 150)
        elif not self.encendida:
            mensaje, color = "Escondido: no recoges polen", (190, 190, 225)
        elif self.nivel in (10, 15) and cargado:
            mensaje, color = "Acércate y usa el destello", (255, 255, 150)
        elif self.aranas and self.dispersando() and self.susto <= 0:
            mensaje, color = "Las arañas se retiran...", (170, 230, 170)
        if mensaje:
            self.escribir(mensaje, 199, color, ancho=192)
        lz.fill((40, 22, 16), (282, 222, 188, 1))
        self.fila(["*mover", "mover"], 229, x=284, izquierda=True)
        self.fila(["*luz", "luz"], 229, x=384, izquierda=True)
        self.fila(["*destello", "destello"], 249, x=284, izquierda=True)
        self.fila(["*pausa", "pausa"], 249, x=384, izquierda=True)
    def dibujar_tarjeta(self):
        lz, n, t = self.lienzo, self.nivel, self.tiempo
        cx = MX + N * T // 2 + self.cartel((14, 24, 246, 232))
        if self.perdiste:
            self.escribir(f"Sin vidas: vuelves al nivel {n}", 34, (255, 130, 160), x=cx)
            self.escribir(f"Hiciste {self.ultimos} puntos", 47, x=cx)
        self.escribir(f"- Nivel {n} -" if n <= 15 else "- Bonus -", 66, (255, 200, 130), x=cx)
        self.escribir(NIVELES[n - 1][0], 80, (240, 255, 110), self.grande, cx)
        y = 126
        self.brillo(cx, y, 32)
        imagen = None
        if n == 2:
            imagen = self.ranas[0]
        elif n == 3:
            pygame.draw.polygon(lz, (220, 245, 255),
                                [(cx - 24, y - 10), (cx - 14, y - 10), (cx - 19, y + 10)])
            self.dibujar_murcielago(cx + 12, y, -4 if int(t * 9) % 2 else 3, False)
        elif n == 4:
            imagen = self.luz[int(t * 8) % 2]
        elif n == 5:
            self.dibujar_portal((cx - 16, y))
            self.dibujar_portal((cx + 16, y))
        elif n == 6:
            for dx in (-10, -2, 6):
                pygame.draw.polygon(lz, (235, 235, 245), [(cx + dx, y + 8),
                                    (cx + dx + 3, y - 8), (cx + dx + 6, y + 8)])
        elif n == 7:
            pygame.draw.ellipse(lz, (50, 30, 15), (cx - 16, y - 7, 32, 16))
        elif n == 9:
            for dx in (-8, 0, 8):
                pygame.draw.circle(lz, (245, 240, 255), (cx + dx, y), 9)
        elif n in (10, 15):
            imagen = self.pieles["reina"][int(t * 6) % 2]
        else:
            tipo = "fantasma" if n == 8 else "cazadora"
            imagen = self.pieles[tipo][int(t * 6) % 2]
        if imagen:
            if n not in (10, 15):
                imagen = pygame.transform.scale_by(imagen, 2)
            lz.blit(imagen, imagen.get_rect(center=(cx, y)))
        y = 150
        for linea in TARJETAS[n - 1]:
            y += self.escribir(linea, y, x=cx, ancho=222) * 10 + 3
        if self.lectura <= 0:
            self.fila(["Pulsa", "*ok"], 236, (150, 230, 255), cx)
    # ---------- menús ----------
    def bosque(self, cielo):
        clave = tuple(cielo)
        if clave not in self.fondos:
            s = pygame.Surface((ANCHO, ALTO))
            for y in range(ALTO):
                s.fill([int(v * (1 - y / ALTO * .6)) for v in cielo], (0, y, ANCHO, 1))
            azar = random.Random(7)
            for _ in range(70):
                s.fill((200, 205, 235), (azar.randrange(ANCHO), azar.randrange(150), 1, 1))
            pygame.draw.circle(s, (235, 232, 200), (420, 46), 22)
            pygame.draw.circle(s, [int(v * .85) for v in cielo], (410, 40), 20)
            for base, color, alto in ((225, (16, 30, 40), 70), (250, (9, 18, 24), 90)):
                for x in range(-10, ANCHO + 20, 24):
                    h = azar.randrange(alto // 2, alto)
                    for k in range(3):
                        py = base - h + k * h // 4
                        medio = 9 + k * 6
                        pygame.draw.polygon(s, color, [(x, py), (x - medio, py + h // 2),
                                                       (x + medio, py + h // 2)])
                    s.fill(color, (x - 3, base - h // 3, 6, h))
                s.fill(color, (0, base, ANCHO, ALTO - base))
            for x in range(0, ANCHO, 3):
                pygame.draw.line(s, (20, 45, 35), (x, ALTO), (x + azar.randrange(-3, 4),
                                 ALTO - azar.randrange(5, 18)))
            self.fondos[clave] = s
        return self.fondos[clave]
    def fondo_menu(self):
        t = self.tiempo
        self.lienzo.blit(self.bosque(NIVELES[self.sel - 1][4]), (0, 0))
        for i in range(18):
            x = (i * 73 + t * (4 + i % 5)) % ANCHO
            y = 90 + (i * 47) % 170 + math.sin(t + i) * 7
            if math.sin(t * 2 + i * 1.7) > -.3:
                self.brillo(x, y, 6)
                self.lienzo.fill((230, 255, 130), (int(x), int(y), 2, 2))
    def logo(self, y):
        t, x = self.tiempo, 138
        for i, c in enumerate("LUMBRE"):
            dy = round(math.sin(t * 2 + i * .7) * 2)
            if c == "I":
                for color, d in (((60, 35, 20), 3), ((255, 190, 70), 0)):
                    self.lienzo.fill(color, (x + 10 + d, y + 20 + dy + d, 10, 25))
                self.bicho(x + 15, y + 9 + math.sin(t * 3) * 2)
            else:
                sombra = self.letras(c, (120, 60, 30), 5, False)
                self.lienzo.blit(sombra, (x + 3, y + dy + 3))
                self.lienzo.blit(self.letras(c, (255, 225, 110), 5, False), (x, y + dy))
            x += 30
    def dibujar_pausa(self):
        self.velo()
        dx = self.cartel((145, 52, 190, 170))
        self.escribir("Pausa", 62, (240, 255, 110), self.grande, 240 + dx)
        for i, texto in enumerate(["Continuar", "Ajustes", "Menú principal"]):
            self.opcion_ui((157 + dx, 94 + i * 30, 166, 24), i == self.opcion)
            self.escribir(texto, 101 + i * 30, x=246 + dx)
        self.fila(["*ok", "aceptar"], 196, x=240 + dx)
    def dibujar_victoria(self):
        self.velo()
        t = pygame.time.get_ticks() / 1000
        for i in range(14):
            a = t * .7 + i * math.tau / 14
            self.bicho(240 + math.cos(a) * 160, 135 + math.sin(a) * 100, True, i)
        dx = self.cartel((130, 70, 220, 135))
        self.escribir("¡Victoria!", 85, (255, 230, 100), self.grande, 240 + dx)
        self.escribir("El bosque vuelve a brillar", 115, x=240 + dx)
        self.escribir(f"Puntos  {self.ultimos:05}", 140, x=240 + dx)
        self.fila(["*ok", "menú principal"], 172, x=240 + dx)
    def dibujar_controles(self):
        dx = self.cartel((70, 8, 340, 254))
        self.escribir("Controles", 14, (240, 255, 110), self.grande, 240 + dx)
        self.escribir("Teclado", 35, (150, 230, 255), x=285 + dx)
        self.escribir("Mando", 35, (150, 230, 255), x=355 + dx)
        nombres = [n for _, n in self.ACCIONES] + ["Restaurar", "Volver"]
        for i, nombre in enumerate(nombres):
            y = 48 + i * 19
            self.opcion_ui((82 + dx, y, 316, 17), i == self.opcion)
            self.texto_izq(nombre, 100 + dx, y + 3)
            if i < len(self.ACCIONES):
                accion = self.ACCIONES[i][0]
                for x, mando in ((285, False), (355, True)):
                    img = self.icono(accion, mando)
                    self.lienzo.blit(img, img.get_rect(center=(x + dx, y + 8)))
        if self.captura:
            self.velo()
            self.madera((100, 105, 280, 60))
            self.escribir("Pulsa la nueva tecla o botón", 117, x=240)
            self.escribir("Esc: cancelar", 141, (215, 180, 135), x=240)
        else:
            self.escribir("Elige una acción para cambiarla", 245, (215, 180, 135), x=240 + dx)
    def mostrar(self):
        w, h = self.ventana.get_size()
        if __import__("os").environ.get("ULTRA"):
            h = w * 9 // 21
        aw = ANCHO if self.amplio is None else self.amplio.get_width()
        escala = min(w / aw, h / ALTO)
        if self.aj["exacto"] and escala >= 1:
            escala = int(escala)
        tam = (int(aw * escala), int(ALTO * escala))
        dx = dy = 0
        if self.sacudida > 0 and self.aj["temblor"]:
            dx, dy = random.randint(-7, 7), random.randint(-7, 7)
        fuente = self.lienzo if self.amplio is None else self.amplio
        if tam == (w, h) and not dx and not dy and fuente.get_bitsize() == self.ventana.get_bitsize():
            pygame.transform.scale(fuente, tam, self.ventana)
        else:
            self.ventana.fill((0, 0, 0))
            self.ventana.blit(pygame.transform.scale(fuente, tam), ((w - tam[0]) // 2 + dx, (h - tam[1]) // 2 + dy))
        self.pintar_hd(tam, (w - tam[0]) // 2 + dx, (h - tam[1]) // 2 + dy)
        pygame.display.flip()
        self.medir(w, h)

    # ---------- efectos y vida ----------
    fx = None
    _mapa_base = dibujar_mapa
    _panel_base = dibujar_panel
    _mostrar_base = mostrar
    _victoria_base = dibujar_victoria

    def fx_nuevo(self):
        azar = random.Random()
        pisos = [(x, y) for y in range(1, N - 1) for x in range(1, N - 1) if not self.muro[y][x]]
        caras = [(x, y) for y in range(N - 1) for x in range(1, N - 1)
                 if self.muro[y][x] and not self.muro[y + 1][x]]
        niebla = pygame.Surface((N * T * 2, 70), pygame.SRCALPHA)
        for _ in range(45):
            x, y = azar.randrange(N * T), azar.randrange(5, 40)
            for dx in (0, N * T):
                pygame.draw.ellipse(niebla, (200, 215, 220, 14), (x + dx - 35, y, 70, 26))
        bajos = self.fx["bajos"] if self.fx else self.aj.get("bajos", False)
        self.fx = {
            "fondo": self.fondo, "bajos": bajos, "p": [], "estela": [], "huellas": [],
            "ondas": [], "vuelos": [], "caidas": [], "alertas": {}, "ojos": {},
            "polen": set(self.polen), "vidas": self.vidas, "pos": self.jugador.pos(),
            "destello": 0.0, "muerte": 0.0, "lugar": (0, 0), "iris": .9, "reina": 0.0,
            "estado": self.estado, "reloj": 0.0, "f3": False, "niebla": niebla,
            "pisos": pisos, "deco": azar.sample(caras, min(9, len(caras))),
            "cuervos": [[c, 0.0] for c in azar.sample(caras, min(4, len(caras)))],
        }
        self.fundido = 0.0

    def fx_chispa(self, x, y, vx, vy, vida, color, tam=1):
        if len(self.fx["p"]) < (35 if self.fx["bajos"] else 110):
            self.fx["p"].append([x, y, vx, vy, vida, color, tam])

    def fx_actualizar(self):
        if self.fx is None or self.fx["fondo"] is not self.fondo:
            self.fx_nuevo()
        f, ahora = self.fx, pygame.time.get_ticks() / 1000
        dt = min(.05, ahora - f["reloj"])
        f["reloj"] = ahora
        if self.estado == "pausa":
            return 0.0
        f3 = pygame.key.get_pressed()[pygame.K_F3]
        if f3 and not f["f3"]:
            f["bajos"] = not f["bajos"]
            self.aj["bajos"] = f["bajos"]
            f["p"].clear()
            self.guardar()
        f["f3"] = f3
        j = self.jugador
        pos = j.pos()
        # polen que vuela al frasco
        comidos = f["polen"] - self.polen
        if 0 < len(comidos) <= 2:
            f["vuelos"].append([pos, 0.0])
        f["polen"] = set(self.polen)
        # onda del destello
        if self.destello > f["destello"] + .1:
            f["ondas"].append([pos, 0.0])
        f["destello"] = self.destello
        # vida perdida
        if self.vidas < f["vidas"]:
            f["muerte"], f["lugar"] = 1.4, f["pos"]
            f["estela"].clear()
        f["vidas"], f["pos"] = self.vidas, pos
        # arañas: sobresalto y derrota
        for a in self.aranas:
            ve = (self.estado == "juego" and self.encendida and a.despierta and not a.ojos
                  and self.susto <= 0 and math.dist(a.pos(), pos) < T * 4)
            antes = f["alertas"].get(a, [False, 0.0])
            f["alertas"][a] = [ve, .7 if ve and not antes[0] else max(0.0, antes[1] - dt)]
            if a.ojos and not f["ojos"].get(a, False):
                f["caidas"].append([a.pos(), self.pieles[a.tipo][0], 0.0])
            f["ojos"][a] = a.ojos
        # presentación de la Reina
        if self.nivel in (10, 15) and f["estado"] == "tarjeta" and self.estado == "juego":
            f["reina"], self.espera, self.sacudida = 2.5, 2.5, .7
            self.tocar("viento")
        f["estado"] = self.estado
        f["muerte"] = max(0.0, f["muerte"] - dt)
        f["iris"] = max(0.0, f["iris"] - dt)
        f["reina"] = max(0.0, f["reina"] - dt)
        for p in f["p"]:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
        f["p"] = [p for p in f["p"] if p[4] > 0]
        for lista, i, dur in ((f["vuelos"], 1, .6), (f["ondas"], 1, .7), (f["caidas"], 2, .9)):
            for e in lista:
                e[i] += dt
            lista[:] = [e for e in lista if e[i] < dur]
        return dt

    def fx_suelo(self, dt):
        """Ambiente propio de cada nivel."""
        f, lz, n, t = self.fx, self.lienzo, self.nivel, self.tiempo
        jx, jy = self.jugador.pos()
        ancho, azar = N * T, random.uniform
        centro = lambda c: (MX + c[0] * T + 7, MY + c[1] * T + 7)
        nace = dt > 0 and random.random() < dt * (5 if f["bajos"] else 14)
        x, y = azar(MX, MX + ancho), azar(MY, MY + ancho)
        if n in (1, 2):
            color = (230, 255, 120) if n == 1 else (255, 190, 90)
            for i in range(5 if f["bajos"] else 11):
                px = MX + (i * 83 + t * (5 + i % 4)) % ancho
                py = MY + (i * 57) % ancho + math.sin(t * 1.3 + i) * 9
                if math.sin(t * 2 + i * 1.9) > 0:
                    self.brillo(px, py, 5, (60, 65, 20))
                    lz.fill(color, (int(px), int(py), 1, 1))
        elif n == 3:
            if not f["bajos"]:
                aurora = pygame.Surface((ancho, 55), pygame.SRCALPHA)
                for i in range(0, ancho, 4):
                    alto = 24 + math.sin(i / 31 + t) * 14
                    color = (80, 255, 180) if math.sin(i / 57 - t * .6) > 0 else (130, 140, 255)
                    aurora.fill((*color, 30), (i, 8 + math.sin(i / 23 + t * 1.4) * 7, 4, alto))
                lz.blit(aurora, (MX, MY))
            if nace:
                self.fx_chispa(x, y - 30, azar(-6, 6), azar(12, 24), 2.5, (235, 248, 255))
            if dt and int(t * 1.3) != int((t - dt) * 1.3):
                for _ in range(4):
                    self.fx_chispa(jx, jy - 3, azar(-9, 9), azar(-14, -4), .6, (200, 225, 240), 2)
        elif n == 4:
            for c in f["deco"]:
                cx, cy = centro(c)
                if math.dist((cx, cy), (jx, jy)) < 60 and self.encendida:
                    self.brillo(cx, cy, 17, (80, 40, 110))
                pygame.draw.polygon(lz, (195, 135, 255), [(cx, cy - 4), (cx + 3, cy + 5), (cx - 3, cy + 5)])
            for i, c in enumerate(f["pisos"][::17]):
                cx, cy = centro(c)
                k = (t * .6 + i * .37) % 1
                if k < .6:
                    lz.fill((150, 190, 255), (cx, cy - 14 + int(k * 30), 1, 3))
                else:
                    pygame.draw.circle(lz, (100, 130, 200), (cx, cy + 4), int((k - .6) * 16) + 1, 1)
        elif n == 5:
            for i, c in enumerate(f["deco"]):
                cx, cy = centro(c)
                if math.sin(t * 3 + i * 2) + math.sin(t * 17 + i) > -.9:
                    color = [(255, 70, 190), (70, 230, 255), (255, 220, 80)][i % 3]
                    self.brillo(cx, cy, 15, tuple(v // 4 for v in color))
                    pygame.draw.rect(lz, color, (cx - 5, cy - 3, 10, 6), 1)
                    for k in range(3):
                        lz.fill([v // (2 + k) for v in color], (cx - 4 + k, cy + 9 + k * 3, 8 - k * 2, 1))
        elif n in (6, 8):
            for i, c in enumerate(f["deco"]):
                cx, cy = centro(c)
                llama = int(math.sin(t * 13 + i * 3) * 1.5)
                self.brillo(cx, cy, 19 + llama, (80, 45, 12) if n == 6 else (60, 50, 25))
                lz.fill((150, 100, 60) if n == 6 else (225, 220, 200), (cx - 1, cy + 1, 3, 5))
                pygame.draw.ellipse(lz, (255, 160, 50), (cx - 2, cy - 5 - llama, 5, 7 + llama))
                lz.fill((255, 245, 170), (cx, cy - 2, 1, 3))
            if n == 6 and nace:
                self.fx_chispa(x, y, azar(-4, 4), azar(-2, 6), 2, (205, 185, 140))
        elif n == 7:
            for i, c in enumerate(f["pisos"][::11]):
                cx, cy = centro(c)
                k = (t * .5 + i * .29) % 1
                pygame.draw.circle(lz, (140, 180, 90), (cx + i % 5 - 2, cy + 3), 1 + int(k * 3), 1)
            for i, c in enumerate(f["deco"]):
                cx, cy = centro(c)
                for dx in (-4, 0, 4):
                    punta = (cx + dx + math.sin(t * 2 + i + dx) * 2, cy - 6 + abs(dx) // 2)
                    pygame.draw.line(lz, (130, 165, 70), (cx + dx, cy + 6), punta)
                    lz.fill((120, 80, 45), (int(punta[0]) - 1, int(punta[1]), 2, 3))
        elif n == 9:
            if nace and random.random() < .4:
                self.fx_chispa(x, y - 20, azar(-18, 18), azar(8, 16), 3, (255, 255, 255), 2)
        elif n == 10:
            for i, c in enumerate(f["pisos"][::9]):
                cx, cy = centro(c)
                k = (t * .8 + i * .41) % 1
                pygame.draw.circle(lz, (255, 90 + int(k * 100), 30), (cx, cy + 2), int(k * 4) + 1, 1)
            if nace:
                self.fx_chispa(x, y + 20, azar(-8, 8), azar(-30, -12), 1.8,
                               random.choice([(255, 140, 40), (255, 210, 80)]))

    def dibujar_mapa(self):
        dt = self.fx_actualizar()
        f, lz, t = self.fx, self.lienzo, self.tiempo
        if self.nivel == 10:       # la Reina respira y se enfurece
            k = 1 + math.sin(t * (9 if self.jefe == 1 else 3)) * .08
            frames = [pygame.transform.scale_by(s, k) for s in self.reina]
            if self.jefe == 1:
                for s in frames:
                    s.fill((90, 0, 0), special_flags=pygame.BLEND_RGB_ADD)
            self.pieles["reina"] = frames
        self._mapa_base()
        lz.set_clip((MX, MY, N * T, N * T))
        self.fx_suelo(dt)
        jx, jy = self.jugador.pos()
        # estela
        if dt and self.estado == "juego":
            f["estela"] = (f["estela"] + [(jx, jy)])[-14:]
        if self.encendida:
            for i, (x, y) in enumerate(f["estela"]):
                if math.dist((x, y), (jx, jy)) > 5:
                    self.brillo(x, y + 2, 2 + i // 4, (130, 140, 40))
        for p in f["p"]:
            lz.fill(p[5], (int(p[0]), int(p[1]), p[6], p[6]))
        if self.nivel in (7, 8) or (self.nivel == 9 and not f["bajos"]):
            capas = 1 if f["bajos"] else 3
            for i in range(capas):
                x = -((t * (7 + i * 5) + i * 90) % (N * T))
                lz.blit(f["niebla"], (MX + x, MY + 35 + i * 80))
        if self.nivel == 8:        # cuervos que huyen
            for c in f["cuervos"]:
                x, y = MX + c[0][0] * T + 7, MY + c[0][1] * T + 4
                if c[1] == 0 and math.dist((x, y), (jx, jy)) < 40:
                    c[1] = .01
                elif c[1] > 0:
                    c[1] += dt
                if c[1] < 2:
                    y -= c[1] * 70
                    x += c[1] * 40
                    ala = int(math.sin(t * 25) * 4) if c[1] else 2
                    for lado in (-1, 1):
                        pygame.draw.line(lz, (10, 8, 16), (x, y), (x + lado * 6, y - ala), 2)
                    pygame.draw.circle(lz, (10, 8, 16), (int(x), int(y)), 3)
                    lz.fill((255, 200, 80), (int(x) + 2, int(y) - 1, 2, 1))
        for pos, _, edad in f["caidas"]:
            k = edad / .9
            self.brillo(pos[0], pos[1], int(18 * (1 - k)) + 2, (110, 120, 200))
            pygame.draw.circle(lz, (190, 215, 255), pos, int(4 + k * 16), 1)
            for i in range(6):
                a = i * math.tau / 6 + k * 3
                x = pos[0] + math.cos(a) * 14 * k
                y = pos[1] + math.sin(a) * 14 * k - k * 12
                lz.fill((235, 245, 255), (int(x), int(y), 2, 2))
        for a, (_, resta) in f["alertas"].items():
            if resta > 0 and a in self.aranas and not a.ojos:
                x, y = a.pos()
                self.escribir("!", y - 19 - int(resta * 5), (255, 90, 90), x=x)
        for pos, edad in f["ondas"]:
            for d in (0, 16):
                r = int(edad * 260) - d
                if r > 4:
                    pygame.draw.circle(lz, (255, 250, 180), pos, r, 3 if d == 0 else 1)
        if f["muerte"] > 0:        # la luz se apaga poco a poco
            k = f["muerte"] / 1.4
            velo = pygame.Surface((N * T, N * T))
            velo.set_alpha(int(190 * k))
            lz.blit(velo, (MX, MY))
            x, y = f["lugar"]
            self.brillo(x, y + (1 - k) * 18, int(4 + 24 * k), (150, 110, 30))
            for i in range(8):
                a, r = i * math.tau / 8, (1 - k) * 30
                lz.fill((255, int(220 * k), 60), (x + math.cos(a) * r, y + math.sin(a) * r, 2, 2))
        lz.set_clip(None)

    def dibujar_panel(self):
        self._panel_base()
        if self.fx:
            for (x, y), edad in self.fx["vuelos"]:
                k = (edad / .6) ** 2
                px = x + (303 - x) * k
                py = y + (135 - y) * k - math.sin(k * math.pi) * 30
                self.brillo(px, py, 7, (150, 120, 30))
                self.lienzo.fill((255, 240, 150), (int(px), int(py), 2, 2))

    def dibujar_victoria(self):
        self._victoria_base()
        t = self.tiempo
        for i in range(20 if self.fx and self.fx["bajos"] else 55):
            x = (i * 97) % ANCHO + math.sin(t * 2 + i) * 9
            y = ALTO - (t * (14 + i % 7 * 4) + i * 53) % ALTO
            self.brillo(x, y, 6, (90, 100, 30))
            self.lienzo.fill((240, 255, 130), (int(x), int(y), 2, 2))

    def mostrar(self):
        f = self.fx
        if f and self.estado in ("tarjeta", "juego"):
            if f["reina"] > 0:
                franja = pygame.Surface((ANCHO, 46), pygame.SRCALPHA)
                franja.fill((20, 0, 8, 215))
                self.lienzo.blit(franja, (0, 112))
                temblor = random.randint(-1, 1)
                self.escribir(("LA POLILLA LLEGA" if self.nivel == 15 else "LA REINA DESPIERTA"), 126, (255, 90, 130), self.grande,
                              ANCHO // 2 + temblor)
            if f["iris"] > 0:      # círculo de luz entre niveles
                s = pygame.Surface((ANCHO, ALTO))
                s.fill((0, 0, 0))
                r = int((1 - f["iris"] / .9) ** 2 * 420) + 2
                pygame.draw.circle(s, (255, 0, 255), (ANCHO // 2, ALTO // 2), r)
                pygame.draw.circle(s, (255, 225, 120), (ANCHO // 2, ALTO // 2), r, 3)
                s.set_colorkey((255, 0, 255))
                self.lienzo.blit(s, (0, 0))
        self._mostrar_base()

    # ---------- entrada ----------
    def ir(self, estado):
        self.estado, self.opcion = estado, 0

    def al_menu(self):
        pygame.mixer.get_init() and pygame.mixer.unpause()
        self.anotar()
        self.sel, self.susto = self.nivel, 0.0
        self.ir("menu")
        self.musica(1)

    def pausar(self, si):
        self.ir("pausa" if si else "juego")
        if self.canal:
            if si:
                pygame.mixer.pause()
            else:
                pygame.mixer.unpause()
                if self.susto > 0:
                    self.canal.pause()

    def accion(self, nombre):
        if nombre == "pausa":
            self.pausar(True)
        elif self.espera > 0:
            return
        elif nombre == "luz":
            self.alternar_luz()
        elif nombre == "destello":
            self.destellar()
        elif nombre == "dash" and self.susto <= 0 and self.recarga == 0:
            self.dash, self.recarga = .18, 3.0
            self.tocar("dash")

    def asignar(self, tipo, valor):
        tabla, nueva = self.aj[tipo], self.captura
        for otra in tabla:               # si ya se usaba, se intercambian
            if tabla[otra] == valor:
                tabla[otra] = tabla[nueva]
        tabla[nueva] = valor
        self.captura = None
        self.guardar()

    def orden(self, cmd):
        """Navegación de los menús. Devuelve False para salir del juego."""
        e = self.estado
        paso = {"izq": -1, "der": 1}.get(cmd, 0)
        cuantas = {"menu": 4, "pausa": 3, "ajustes": 8,
                   "controles": len(self.ACCIONES) + 2}.get(e)
        if cuantas and cmd in ("arriba", "abajo"):
            self.opcion = (self.opcion + (1 if cmd == "abajo" else -1)) % cuantas
        elif e == "menu":
            if paso and self.opcion < 2:
                tope = 20
                self.sel = (self.sel - 1 + paso) % tope + 1
            elif cmd == "ok":
                if self.opcion < 2:
                    self.empezar(self.sel)
                elif self.opcion == 2:
                    self.volver = "menu"
                    self.ir("ajustes")
                else:
                    return False
        elif e == "pausa":
            if cmd == "atras" or (cmd == "ok" and self.opcion == 0):
                self.pausar(False)
            elif cmd == "ok" and self.opcion == 1:
                self.volver = "pausa"
                self.ir("ajustes")
            elif cmd == "ok":
                self.al_menu()
        elif e == "ajustes":
            self.orden_ajustes(cmd, paso)
        elif e == "controles":
            if cmd == "atras" or (cmd == "ok" and self.opcion == len(self.ACCIONES) + 1):
                self.ir("ajustes")
                self.opcion = 6
            elif cmd == "ok" and self.opcion == len(self.ACCIONES):
                self.aj["teclas"] = dict(self.TECLAS_BASE)
                self.aj["mando"] = dict(self.MANDO_BASE)
                self.guardar()
            elif cmd == "ok":
                self.captura = self.ACCIONES[self.opcion][0]
        elif e == "tarjeta":
            if cmd == "atras":
                self.al_menu()
            elif cmd == "ok" and self.lectura <= 0:
                self.estado = "juego"
        elif e == "victoria" and cmd in ("ok", "atras"):
            self.al_menu()
        return True

    def orden_ajustes(self, cmd, paso):
        a, i = self.aj, self.opcion
        if cmd == "atras" or (cmd == "ok" and i == 7):
            self.ir(self.volver)
            return
        if cmd == "ok" and i == 6:
            self.ir("controles")
            return
        cambio = paso or (1 if cmd == "ok" else 0)
        if not cambio:
            return
        if i == 0:
            a["completa"] = not a["completa"]
            self.aplicar_video()
        elif i == 1:
            a["tamano"] = (a["tamano"] + cambio) % len(self.TAMANOS)
            if not a["completa"]:
                self.aplicar_video()
        elif i in (2, 3):
            clave = "exacto" if i == 2 else "temblor"
            a[clave] = not a[clave]
        elif i in (4, 5):
            clave = "musica" if i == 4 else "efectos"
            a[clave] = (a[clave] + cambio) % 11
        self.guardar()

    def tecla(self, k):
        if self.captura:
            if k == pygame.K_ESCAPE:
                self.captura = None
            elif k != pygame.K_F11:
                self.asignar("teclas", k)
            return True
        teclas = self.aj["teclas"]
        if k == pygame.K_F11:
            self.aj["completa"] = not self.aj["completa"]
            self.aplicar_video()
            self.guardar()
            return True
        if k == pygame.K_m and k not in teclas.values():
            self.silencio = not self.silencio
            self.volumen()
            return True
        direccion = {pygame.K_UP: "arriba", pygame.K_DOWN: "abajo",
                     pygame.K_LEFT: "izq", pygame.K_RIGHT: "der"}.get(k)
        for d in self.VECTORES:
            if k == teclas[d]:
                direccion = d
        if self.estado == "juego":
            if direccion:
                self.quiero = self.VECTORES[direccion]
            elif k == pygame.K_ESCAPE:
                self.accion("pausa")
            else:
                if k == pygame.K_RSHIFT and teclas["dash"] == pygame.K_LSHIFT:
                    k = pygame.K_LSHIFT
                for nombre in ("luz", "destello", "dash", "pausa"):
                    if k == teclas[nombre]:
                        self.accion(nombre)
            return True
        if direccion:
            return self.orden(direccion)
        if k in ENTER or k == pygame.K_SPACE:
            return self.orden("ok")
        if k in (pygame.K_ESCAPE, pygame.K_BACKSPACE) or (
                self.estado == "pausa" and k == teclas["pausa"]):
            return self.orden("atras")
        return True

    def boton(self, b):
        if self.captura:
            if self.captura in self.MANDO_BASE and b not in self.CRUCETA:
                self.asignar("mando", b)
            else:
                self.captura = None
            return True
        if self.estado == "juego":
            if b in self.CRUCETA:
                self.quiero = self.VECTORES[self.CRUCETA[b]]
            for nombre, asignado in list(self.aj["mando"].items()):
                if b == asignado and self.estado == "juego":
                    self.accion(nombre)
            return True
        if b in self.CRUCETA:
            return self.orden(self.CRUCETA[b])
        if b in (pygame.CONTROLLER_BUTTON_A, pygame.CONTROLLER_BUTTON_START):
            if self.estado == "pausa" and b == self.aj["mando"]["pausa"]:
                return self.orden("atras")
            return self.orden("ok")
        if b == pygame.CONTROLLER_BUTTON_B:
            return self.orden("atras")
        return True

    def leer_mando(self):
        stick, gatillo, mantiene = STOP, False, False
        for m in self.mandos.values():
            x = m.get_axis(pygame.CONTROLLER_AXIS_LEFTX)
            y = m.get_axis(pygame.CONTROLLER_AXIS_LEFTY)
            if max(abs(x), abs(y)) > 14000:
                if abs(x) > abs(y):
                    stick = (1 if x > 0 else -1, 0)
                else:
                    stick = (0, 1 if y > 0 else -1)
            gatillo = gatillo or m.get_axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT) > 12000
            mantiene = mantiene or bool(m.get_button(self.aj["mando"]["dash"]))
        if stick != STOP or gatillo:
            self.con_mando = True
        if stick != STOP and not self.captura:
            if self.estado == "juego":
                self.quiero = stick
            elif stick != self.stick:
                for nombre, v in self.VECTORES.items():
                    if v == stick:
                        self.orden(nombre)
        if gatillo and not self.gatillo and self.estado == "juego":
            self.accion("dash")
        tecla_dash = pygame.key.get_pressed()[self.aj["teclas"]["dash"]]
        self.stick, self.gatillo = stick, gatillo
        self.corre = gatillo or mantiene or tecla_dash

      # ---------- niveles 11-15 y bonus ----------
    NIVELES.extend([
        ("Arrecife", (20, 90, 110), (90, 230, 210), (14, 40, 66), (8, 50, 90), "burbujas", 18, .21, 55, .25, "Las corrientes te arrastran"),
        ("Relojería", (120, 90, 45), (240, 200, 90), (46, 34, 26), (60, 40, 20), "ladrillos", 8, .15, 57, .125, "Los muros cambian"),
        ("Biblioteca", (95, 45, 40), (210, 160, 110), (44, 28, 30), (40, 20, 35), "ladrillos", 6, .22, 50, .25, "Las palancas abren puertas"),
        ("Espejo", (110, 120, 160), (230, 240, 255), (30, 32, 52), (50, 50, 90), "cristal", 14, .18, 54, .50, "Huye de tu sombra"),
        ("Eclipse", (46, 30, 60), (200, 150, 255), (20, 14, 30), (30, 5, 40), "grietas", 34, .12, 43, .50, "La polilla devora la luz"),
        ("Bonus: Lluvia", (30, 80, 62), (255, 220, 100), (50, 40, 56), (40, 40, 100), "hojas", 34, .12, 62, .50, "Recoge todo lo que puedas"),
        ("Bonus: Cacería", (90, 40, 60), (255, 130, 130), (40, 24, 36), (80, 20, 40), "ladrillos", 24, .11, 60, .50, "Ahora cazas tú"),
        ("Bonus: A ciegas", (50, 50, 70), (140, 140, 190), (20, 20, 30), (5, 5, 15), "cristal", 6, .23, 48, .25, "E o X: un destello"),
        ("Bonus: Carrera", (40, 100, 90), (150, 255, 200), (26, 46, 50), (20, 70, 80), "dunas", 24, .10, 62, .50, "Llega antes que tu rival"),
        ("Bonus: Rescate", (60, 60, 110), (190, 190, 255), (30, 30, 56), (40, 30, 80), "nubes", 20, .14, 58, .25, "Libéralas a tiempo"),
    ])
    TARJETAS.extend([
        ["Las flechas del suelo te arrastran.", "Úsalas para escapar."],
        ["Cada pocos segundos", "se abren atajos distintos."],
        ["Pisa una palanca para abrir", "las puertas de su color."],
        ["Tu sombra repite tus pasos.", "No dejes que te alcance."],
        ["Carga el destello, atúrdela y tócala.", "Cuando se oscurezca, huye."],
        ["30 segundos.", "Recoge todo el polen que puedas."],
        ["El poder no se acaba.", "Caza arañas durante 40 segundos."],
        ["Busca la salida dorada.", "Solo tienes 5 destellos."],
        ["Llega a la meta dorada", "antes que la luciérnaga azul."],
        ["Libera 10 luciérnagas", "en 60 segundos."],
    ])
    _carga2, _act2, _mapa2 = cargar, actualizar, dibujar_mapa
    _herir2, _superar2, _radio2 = herir, superar, radio
    _destellar2, _reinicio2, _empezar2 = destellar, reiniciar_posiciones, empezar
    _victoria2 = dibujar_victoria
    TRAMOS = [(1, 2, 3), (4, 5, 6), (7, 8, 9), (11, 12), (13, 14)]
    META = (17, 17)

    def rotulo(self):
        nombre = NIVELES[self.sel - 1][0]
        if self.sel <= 15:
            return f"< Nivel {self.sel}: {nombre} >"
        return f"< {nombre} >" if self.abierto(self.sel) else "< Bonus bloqueado >"

    def abierto(self, n):
        if DESBLOQUEAR_TODO:
            return True
        if n <= 15:
            return n <= self.datos["desbloqueado"]
        return set(self.TRAMOS[n - 16]) <= set(self.datos.get("rescates", []))

    def empezar(self, n):
        if self.abierto(n):
            self._empezar2(n)

    def reiniciar_posiciones(self):
        self._reinicio2()
        self.rastro, self.sombra = [], None

    def polilla(self):
        cuadros = []
        for ala in (0, 5):
            s = pygame.Surface((34, 26), pygame.SRCALPHA)
            for lado in (-1, 1):
                pygame.draw.polygon(s, (130, 100, 160), [(17, 11), (17 + lado * 16, 1 + ala), (17 + lado * 11, 15)])
                pygame.draw.polygon(s, (90, 65, 120), [(17, 14), (17 + lado * 12, 24 - ala), (17 + lado * 3, 22)])
                pygame.draw.circle(s, (255, 190, 80), (17 + lado * 9, 9 + ala // 2), 3)
                pygame.draw.line(s, (220, 200, 240), (17, 8), (17 + lado * 5, 1))
                s.fill((255, 60, 90), (16 + lado * 2, 8, 2, 2))
            pygame.draw.ellipse(s, (55, 35, 70), (14, 7, 7, 17))
            cuadros.append(s)
        return cuadros

    def cargar(self, n):
        self._carga2(n)
        self.pieles["reina"] = self.polilla() if n == 15 else self.reina
        self.corrientes, self.giros, self.puertas, self.palancas = {}, [], [set(), set()], {}
        self.color_puerta, self.rival, self.destellos, self.resultado = 0, None, 5, ""
        if 11 <= n <= 14:
            for a in self.aranas:
                a.vel = min(a.vel, 4.3)
        interiores = [(x, y) for y in range(2, N - 2) for x in range(2, N - 2)
                      if self.muro[y][x] and (x + y) % 2]
        pisos = [(x, y) for y in range(1, N - 1) for x in range(1, N - 1)
                 if not self.muro[y][x] and x + y > 8]
        if n == 11:
            for fila, d in ((3, 1), (7, -1), (11, 1), (15, -1)):
                for x in range(1, N - 1):
                    if not self.muro[fila][x]:
                        self.corrientes[(x, fila)] = (d, 0)
        elif n == 12:
            grupo = random.sample(interiores, min(30, len(interiores)))
            self.giros = [set(grupo[::2]), set(grupo[1::2])]
        elif n == 13:
            grupo = random.sample(interiores, min(24, len(interiores)))
            self.puertas = [set(grupo[::2]), set(grupo[1::2])]
            for i, c in enumerate(random.sample(pisos, 6)):
                self.palancas[c] = i % 2
                self.polen.discard(c)
                self.total.discard(c)
        if n <= 15:
            return
        self.restante = {16: 30, 17: 40, 18: 60, 19: 60, 20: 60}[n]
        self.presas, self.portales = set(), []
        if n != 17:
            self.aranas = []
        if n != 16:
            self.rocio = set()
            self.polen, self.total = {(-3, -3)}, {(-3, -3)}
        else:
            self.rocio = set()
        if n == 19:
            self.rival = Ser(1, 1, 4.3)
        if n == 20:
            self.presas = set(random.sample(pisos, 10))
            self.aranas = [Ser(17, 1, 2.8), Ser(1, 17, 2.8)]

    def radio(self):
        if self.nivel == 18:
            return 420 if self.destello > 0 else 20
        r = self._radio2()
        if self.nivel == 15 and self.reloj_nivel % 11 > 8 and self.aturdidos <= 0:
            return 18
        return r

    def destellar(self):
        if self.nivel != 18:
            self._destellar2()
        elif self.destellos > 0 and self.destello <= 0:
            self.destellos -= 1
            self.destello = .7
            self.tocar("destello")

    def fin_bonus(self, texto):
        self.fin_poder()
        self.resultado, self.ultimos = texto, self.puntos
        self.anotar()
        self.estado = "victoria"

    def herir(self):
        if self.nivel <= 15:
            self._herir2()
            return
        self.tocar("dano")
        self.sacudida = .3
        self.jugador.reiniciar()
        for a in self.aranas:
            a.reiniciar()
        self.quiero, self.espera = STOP, 1.0

    def superar(self):
        if self.nivel > 15:
            self.puntos += 500
            self.fin_bonus("¡Completado!")
            return
        if self.rescatadas >= 2:
            self.datos["rescates"] = sorted(set(self.datos.get("rescates", [])) | {self.nivel})
            self.guardar()
        self._superar2()

    def actualizar(self, dt):
        if self.espera > 0 or self.pausita > 0:
            self._act2(dt)
            return
        n, muro, j = self.nivel, self.muro, self.jugador
        if n == 17 and self.susto <= 0:
            self.activar_poder()
        if n == 17:
            self.susto = 99.0
        self._act2(dt)
        if self.muro is not muro or self.estado != "juego" or self.espera > 0:
            return
        aqui = (j.x, j.y)
        if n == 11 and aqui in self.corrientes:
            d = self.corrientes[aqui]
            if j.dir == STOP and d in libres(muro, *aqui):
                j.dir = d
            elif j.dir == d:
                j.avance = min(.99, j.avance + 2.5 * dt)
            elif j.dir == (-d[0], -d[1]):
                j.avance = max(0.0, j.avance - 2.0 * dt)
        ocupadas = j.ocupa().union(*(a.ocupa() for a in self.aranas))
        if n == 12:
            activo = int(self.reloj_nivel // 6) % 2
            for i, grupo in enumerate(self.giros):
                for x, y in grupo - ocupadas:
                    muro[y][x] = i != activo
        if n == 13:
            if aqui in self.palancas and self.color_puerta != self.palancas[aqui]:
                self.color_puerta = self.palancas[aqui]
                self.tocar("portal")
            for i, grupo in enumerate(self.puertas):
                for x, y in grupo - ocupadas:
                    muro[y][x] = i != self.color_puerta
        if n == 14:
            self.rastro.append((self.reloj_nivel, j.pos()))
            while self.rastro and self.rastro[0][0] < self.reloj_nivel - 2.5:
                self.sombra = self.rastro.pop(0)[1]
            if self.sombra and self.susto <= 0 and self.dash <= 0 and math.dist(self.sombra, j.pos()) < 8:
                self.herir()
        if n <= 15:
            return
        self.restante -= dt
        if n == 16 and len(self.polen) < 15:
            self.polen = self.total - {aqui}
        if n == 19:
            r = self.rival
            def seguir(s):
                ruta = camino(self.muro, (s.x, s.y), self.META)
                return (ruta[0][0] - s.x, ruta[0][1] - s.y) if ruta else STOP
            r.mover(dt, seguir)
            if (r.x, r.y) == self.META:
                self.fin_bonus("Ganó tu rival")
                return
        if n in (18, 19) and aqui == self.META:
            self.puntos += int(self.restante) * 20
            self.superar()
        elif n == 20 and not self.presas:
            self.superar()
        elif self.restante <= 0:
            self.fin_bonus("¡Tiempo!")

    def dibujar_mapa(self):
        self._mapa2()
        lz, t, n = self.lienzo, self.tiempo, self.nivel
        caja = lambda c: (MX + c[0] * T, MY + c[1] * T)
        for c, d in self.corrientes.items():
            x, y = caja(c)
            px = x + 3 + int(t * 8 * d[0]) % 8
            pygame.draw.lines(lz, (90, 220, 220), False,
                              [(px - 2 * d[0], y + 4), (px + d[0], y + 7), (px - 2 * d[0], y + 10)])
        colores = [(240, 90, 90), (90, 170, 255)]
        for i, grupo in enumerate(self.puertas):
            for c in grupo:
                x, y = caja(c)
                if self.muro[c[1]][c[0]]:
                    for dx in (2, 6, 10):
                        lz.fill(colores[i], (x + dx, y + 1, 2, T - 2))
                else:
                    lz.fill((44, 28, 30), (x, y, T, T))
                    pygame.draw.rect(lz, colores[i], (x, y, T, T), 1)
        for c, i in self.palancas.items():
            x, y = caja(c)
            lado = 3 if self.color_puerta == i else -3
            lz.fill((170, 140, 100), (x + 3, y + 9, 8, 3))
            pygame.draw.line(lz, colores[i], (x + 7, y + 9), (x + 7 + lado, y + 3), 2)
        for i, grupo in enumerate(self.giros):
            for c in grupo:
                x, y = caja(c)
                if not self.muro[c[1]][c[0]]:
                    lz.fill((46, 34, 26), (x, y, T, T))
                    pygame.draw.circle(lz, (170, 130, 60), (x + 7, y + 7), 4, 1)
        if n == 14 and self.sombra:
            s = self.luz[int(t * 8) % 2].copy()
            s.fill((60, 20, 110, 255), special_flags=pygame.BLEND_RGBA_MULT)
            self.brillo(*self.sombra, 14, (60, 20, 90))
            lz.blit(s, s.get_rect(center=self.sombra))
        if n in (18, 19):
            x, y = caja(self.META)
            self.brillo(x + 7, y + 7, 16 + int(math.sin(t * 4) * 2), (130, 100, 20))
            pygame.draw.rect(lz, (255, 220, 90), (x + 2, y + 2, 10, 10), 2)
        if n == 19 and self.rival:
            self.bicho(*self.rival.pos())
            pygame.draw.circle(lz, (100, 180, 255), self.rival.pos(), 8, 1)
        if n > 15:
            texto = f"{max(0, int(self.restante + .99))} s"
            if n == 18:
                texto += f"   Destellos {self.destellos}"
            self.escribir(texto, 6, (255, 240, 150), x=MX + N * T // 2)

    def dibujar_victoria(self):
        if self.nivel <= 15:
            self._victoria2()
            return
        self.velo()
        dx = self.cartel((130, 70, 220, 135))
        self.escribir("Bonus", 85, (255, 230, 100), self.grande, 240 + dx)
        self.escribir(self.resultado, 115, x=240 + dx)
        self.escribir(f"Puntos  {self.ultimos:05}", 140, x=240 + dx)
        self.fila(["*ok", "repetir"], 172, x=240 + dx)
        self.escribir("B / Esc: menú", 190, x=240 + dx)

    # ---------- eclipse ----------
    NIVELES[14] = ("Eclipse", (46, 30, 60), (200, 150, 255), (20, 14, 30), (30, 5, 40), "grietas", 34, .12, 43, .50, "Enciende los 4 faroles")
    TARJETAS[14] = ["Enciende los 4 faroles a la vez.", "La polilla caerá: ¡tócala!", "Esquiva sus ataques con el impulso."]
    FAROLES = [(4, 4), (14, 4), (14, 14), (4, 14)]
    _carga3, _act3, _mapa3 = cargar, actualizar, dibujar_mapa
    _reinicio3, _panel3, _radio3 = reiniciar_posiciones, dibujar_panel, radio

    def centro(self, c):
        return MX + c[0] * T + 7, MY + c[1] * T + 7

    def radio(self):
        if self.nivel == 15:
            return 60 if self.encendida else 14
        return self._radio3()

    def polilla_reiniciar(self):
        self.mx, self.my = 137.0, 34.0
        self.modo, self.reloj_modo = "vuela", 4.0
        self.encendidos, self.comiendo = set(), 0.0
        self.onda, self.prox_onda, self.meta_picado = None, 6.0, (137, 135)

    def reiniciar_posiciones(self):
        self._reinicio3()
        if self.nivel == 10:
            for a, celda in zip(self.aranas[1:], ((17, 1), (1, 17))):
                a.inicio = celda
                a.reiniciar()
        if self.nivel == 15:
            self.polilla_reiniciar()

    def cargar(self, n):
        self._carga3(n)
        if n != 15:
            return
        pilares = [(2, 2), (16, 2), (2, 16), (16, 16), (7, 7), (11, 7), (7, 11), (11, 11), (9, 3), (9, 15), (3, 9), (15, 9)]
        self.muro = [[x in (0, N - 1) or y in (0, N - 1) or (x, y) in pilares for x in range(N)] for y in range(N)]
        self.polen, self.total, self.aranas, self.rocio = set(), set(), [], set()
        self.polilla_grande = [pygame.transform.scale_by(c, 2) for c in self.polilla()]
        self.fondo = self.pintar_eclipse(pilares)
        self.polilla_reiniciar()

    def pintar_eclipse(self, pilares):
        azar = random.Random(15)
        f = pygame.Surface((ANCHO, ALTO))
        f.fill((9, 5, 22))
        for color in ((45, 10, 70, 16), (10, 30, 80, 16), (80, 15, 60, 12)):
            for _ in range(22):
                nube = pygame.Surface((110, 60), pygame.SRCALPHA)
                pygame.draw.ellipse(nube, color, (0, 0, 110, 60))
                f.blit(nube, (azar.randrange(-50, 250), azar.randrange(-20, 250)))
        for _ in range(170):
            v = azar.randrange(90, 255)
            f.fill((v, v, 255), (azar.randrange(274), azar.randrange(ALTO), 1, 1))
        for r in (44, 74, 108):
            pygame.draw.circle(f, (70, 48, 110), (137, 135), r, 1)
        for i in range(12):
            a = i * math.tau / 12
            x, y = 137 + math.cos(a) * 108, 135 + math.sin(a) * 108
            pygame.draw.line(f, (45, 32, 78), (137, 135), (x, y))
            pygame.draw.circle(f, (210, 190, 255), (int(x), int(y)), 2)
        for y in range(N):
            for x in range(N):
                if not (x in (0, N - 1) or y in (0, N - 1) or (x, y) in pilares):
                    continue
                px, py = MX + x * T, MY + y * T
                if (x, y) in pilares:
                    pygame.draw.ellipse(f, (4, 2, 10), (px - 2, py + 8, 18, 8))
                    pygame.draw.polygon(f, (62, 45, 95), [(px + 2, py + 13), (px + 4, py - 4), (px + 7, py - 10), (px + 10, py - 4), (px + 12, py + 13)])
                    pygame.draw.polygon(f, (115, 90, 165), [(px + 2, py + 13), (px + 4, py - 4), (px + 7, py - 10), (px + 7, py + 13)])
                    pygame.draw.circle(f, (225, 190, 255), (px + 7, py - 2), 2)
                else:
                    alto = azar.randrange(8, 14)
                    pygame.draw.polygon(f, (52, 34, 82), [(px, py + 14), (px + 7, py + 14 - alto), (px + 13, py + 14)])
                    pygame.draw.line(f, (130, 95, 190), (px + 7, py + 14 - alto), (px + 2, py + 12))
        return f

    def actualizar(self, dt):
        if self.nivel != 15:
            self._act3(dt)
            return
        if self.espera > 0:
            self.espera -= dt
            return
        if self.pausita > 0:
            self.pausita -= dt
            return
        j = self.jugador
        self.reloj_nivel += dt
        self.dash = max(0.0, self.dash - dt)
        self.recarga = max(0.0, self.recarga - dt)
        self.aturdidos = max(0.0, self.aturdidos - dt)
        if j.dir != STOP and self.quiero == (-j.dir[0], -j.dir[1]):
            j.x, j.y = j.x + j.dir[0], j.y + j.dir[1]
            j.avance, j.dir = 1 - j.avance, self.quiero
        j.mover(dt, self.guiar, 2.8 if self.dash > 0 else 1.0)
        if j.dir[0]:
            self.mira_izq = j.dir[0] < 0
        jp = j.pos()
        fase = VIDAS_REINA + 1 - self.jefe
        if self.modo != "caida" and self.encendida:
            for i, c in enumerate(self.FAROLES):
                if i not in self.encendidos and math.dist(jp, self.centro(c)) < 10:
                    self.encendidos.add(i)
                    self.chispas(self.centro(c), (255, 220, 120), 20)
                    self.tocar("encender")
            if len(self.encendidos) == 4:
                self.modo, self.reloj_modo, self.aturdidos = "caida", 5.0, 5.0
                self.onda, self.sacudida = None, .5
                self.tocar("destello")
        self.reloj_modo -= dt
        meta, vel = None, 0
        if self.modo == "caida":
            meta, vel = (137, 135), 150
            if math.dist(jp, (self.mx, self.my)) < 20:
                self.jefe -= 1
                self.puntos += 1500
                self.chispas((int(self.mx), int(self.my)), (220, 150, 255), 60)
                self.tocar("aplastar")
                self.polilla_reiniciar()
                self.aturdidos, self.pausita, self.sacudida = 0.0, .8, .5
                if self.jefe <= 0:
                    self.superar()
                return
            if self.reloj_modo <= 0:
                self.polilla_reiniciar()
        elif self.modo == "vuela":
            if self.encendidos:
                meta = min((self.centro(self.FAROLES[i]) for i in self.encendidos), key=lambda c: math.dist(c, (self.mx, self.my)))
                vel = 42 + 10 * fase
                if math.dist(meta, (self.mx, self.my)) < 5:
                    self.comiendo += dt
                    if self.comiendo > 2.4 - .3 * fase:
                        for i in list(self.encendidos):
                            if self.centro(self.FAROLES[i]) == meta:
                                self.encendidos.discard(i)
                        self.comiendo = 0.0
                        self.tocar("apagar")
            else:
                t = self.reloj_nivel
                meta, vel = (137 + math.cos(t) * 85, 135 + math.sin(t * 2) * 70), 55
            if self.reloj_modo <= 0:
                self.modo, self.reloj_modo = "aviso", 1.0 - .12 * fase
                objetivo = jp if self.encendida else (random.randint(30, 240), random.randint(30, 240))
                dx, dy = objetivo[0] - self.mx, objetivo[1] - self.my
                d = max(1.0, math.hypot(dx, dy))
                self.meta_picado = (max(20, min(254, objetivo[0] + dx / d * 40)), max(20, min(250, objetivo[1] + dy / d * 40)))
        elif self.modo == "aviso":
            if self.reloj_modo <= 0:
                self.modo, self.reloj_modo = "picado", 1.2
                self.tocar("viento")
        else:
            meta, vel = self.meta_picado, 190 + 20 * fase
            if self.reloj_modo <= 0 or math.dist(meta, (self.mx, self.my)) < 4:
                self.modo, self.reloj_modo = "vuela", 4.5 - .7 * fase
        if meta:
            dx, dy = meta[0] - self.mx, meta[1] - self.my
            d = math.hypot(dx, dy)
            if d > 0:
                paso = min(d, vel * dt)
                self.mx += dx / d * paso
                self.my += dy / d * paso
        golpe = self.modo != "caida" and math.dist(jp, (self.mx, self.my)) < 13
        if fase >= 2 and self.modo != "caida":
            self.prox_onda -= dt
            if self.prox_onda <= 0:
                self.onda, self.prox_onda = [self.mx, self.my, 8.0], 7.5 - fase
                self.tocar("caida")
        if self.onda:
            self.onda[2] += 70 * dt
            if abs(math.dist(jp, self.onda[:2]) - self.onda[2]) < 4:
                golpe = True
            if self.onda[2] > 300:
                self.onda = None
        if golpe and self.dash <= 0:
            self.herir()

    def dibujar_mapa(self):
        if self.nivel != 15:
            self._mapa3()
            return
        dt = self.fx_actualizar()
        lz, t, j = self.lienzo, self.tiempo, self.jugador
        fase = VIDAS_REINA + 1 - self.jefe
        tono = [(120, 80, 220), (220, 70, 180), (255, 70, 60)][max(0, min(2, fase - 1))]
        lz.blit(self.fondo, (0, 0))
        lz.set_clip((MX, MY, N * T, N * T))
        self.brillo(137, 135, 62, tuple(v // 2 for v in tono))
        for i in range(16):
            a = i * math.tau / 16 + t * .15
            largo = 40 + math.sin(t * 2 + i * 3) * 9
            pygame.draw.line(lz, tono, (137 + math.cos(a) * 27, 135 + math.sin(a) * 27), (137 + math.cos(a) * largo, 135 + math.sin(a) * largo))
        pygame.draw.circle(lz, (255, 225, 240), (137, 135), 27)
        pygame.draw.circle(lz, (4, 0, 10), (137 + int(math.sin(t * .4) * 3), 135), 26)
        for i, c in enumerate(self.FAROLES):
            x, y = self.centro(c)
            lit = i in self.encendidos
            if lit:
                self.brillo(x, y - 4, 30, (120, 90, 30))
            lz.fill((95, 75, 110), (x - 2, y, 4, 8))
            pygame.draw.rect(lz, (255, 225, 120) if lit else (45, 35, 60), (x - 5, y - 10, 10, 11), border_radius=3)
            pygame.draw.rect(lz, (170, 140, 190), (x - 5, y - 10, 10, 11), 1, border_radius=3)
        jx, jy = j.pos()
        if fase >= 3 and self.modo != "caida":
            sombra = pygame.Surface((N * T, N * T))
            sombra.fill((35, 25, 55))
            luces = [(jx, jy, 48 if self.encendida else 16)]
            luces += [(*self.centro(self.FAROLES[i]), 34) for i in self.encendidos]
            for x, y, r in luces:
                foco = pygame.transform.scale(self.foco, (r * 2, r * 2))
                sombra.blit(foco, (x - MX - r, y - MY - r), special_flags=pygame.BLEND_RGB_ADD)
            lz.blit(sombra, (MX, MY), special_flags=pygame.BLEND_RGB_MULT)
        if self.encendida:
            self.brillo(jx, jy, 20, (80, 85, 25))
        yo = pygame.transform.flip(self.luz[int(t * 10) % 2], self.mira_izq, False)
        if not self.encendida:
            yo.set_alpha(110)
        lz.blit(yo, yo.get_rect(center=(jx, jy)))
        mx, my = int(self.mx), int(self.my)
        if self.modo == "aviso" and int(t * 14) % 2:
            pygame.draw.line(lz, (255, 80, 110), (mx, my), self.meta_picado, 3)
            pygame.draw.circle(lz, (255, 80, 110), (int(self.meta_picado[0]), int(self.meta_picado[1])), 9, 1)
        if self.onda:
            x, y, r = self.onda
            pygame.draw.circle(lz, (150, 70, 220), (int(x), int(y)), int(r), 4)
            pygame.draw.circle(lz, (240, 200, 255), (int(x), int(y)), int(r), 1)
        caida = self.modo == "caida"
        img = self.polilla_grande[0 if caida else int(t * 8) % 2]
        self.brillo(mx, my, 40, tuple(v // 3 for v in tono))
        lz.blit(img, img.get_rect(center=(mx, my if caida else my + int(math.sin(t * 5) * 3))))
        if caida:
            for i in range(4):
                a = t * 5 + i * math.tau / 4
                lz.fill((255, 255, 150), (mx + int(math.cos(a) * 16), my - 26 + int(math.sin(a) * 5), 3, 3))
        elif dt and random.random() < .5:
            self.fx_chispa(mx + random.randint(-28, 28), my, random.uniform(-6, 6), random.uniform(8, 25), 1.2, (200, 160, 255))
        for p in self.fx["p"]:
            lz.fill(p[5], (int(p[0]), int(p[1]), p[6], p[6]))
        for p in self.particulas:
            lz.fill(p[5], (int(p[0]), int(p[1]), 2, 2))
        lz.set_clip(None)

    def dibujar_panel(self):
        self._panel3()
        if self.nivel != 15:
            return
        lz = self.lienzo
        self.madera((280, 107, 192, 86), (68, 42, 32))
        self.escribir("Faroles", 111, (215, 180, 135))
        for i in range(4):
            pygame.draw.circle(lz, (255, 225, 120) if i in self.encendidos else (40, 24, 20), (345 + i * 20, 128), 6)
        self.escribir("Polilla", 140, (230, 140, 250))
        for i in range(VIDAS_REINA):
            pygame.draw.circle(lz, (230, 60, 120) if i < self.jefe else (45, 28, 40), (361 + i * 14, 156), 5)
        self.texto_izq("Impulso", 290, 172, (240, 255, 110))
        lz.blit(self.icono("dash"), (340, 169))
        for i in range(10):
            lleno = i < int((1 - self.recarga / 3) * 10 + .01)
            lz.fill((240, 255, 110) if lleno else (40, 24, 20), (385 + i * 8, 173, 6, 6))

    # ---------- bonus aparte ----------
    sigue, en_bonus = 0, False
    _orden4, _menu4, _fin4, _super4 = orden, al_menu, fin_bonus, superar
    _empezar4, _carga4, _mapa4, _abierto4 = empezar, cargar, dibujar_mapa, abierto

    class Libre(Ser):
        def __init__(self, juego):
            self.juego = juego
            super().__init__(1, 1, VEL)

        def mover(self, dt, elegir, factor=1.0):
            dx, dy = self.juego.direccion_libre()
            largo = max(1.0, math.hypot(dx, dy))
            paso = self.vel * factor * dt
            nx = self.x + dx / largo * paso
            if self.juego.cabe(nx, self.y):
                self.x = nx
            ny = self.y + dy / largo * paso
            if self.juego.cabe(self.x, ny):
                self.y = ny
            if dx:
                self.juego.mira_izq = dx < 0
            return False

    def cabe(self, x, y):
        for cx in (x - .3, x + .3):
            for cy in (y - .3, y + .3):
                if self.muro[int(cy + .5)][int(cx + .5)]:
                    return False
        return True

    def direccion_libre(self):
        k, t = pygame.key.get_pressed(), self.aj["teclas"]
        dx = int(k[t["der"]] or k[pygame.K_RIGHT]) - int(k[t["izq"]] or k[pygame.K_LEFT])
        dy = int(k[t["abajo"]] or k[pygame.K_DOWN]) - int(k[t["arriba"]] or k[pygame.K_UP])
        for m in self.mandos.values():
            x = m.get_axis(pygame.CONTROLLER_AXIS_LEFTX) / 32767
            y = m.get_axis(pygame.CONTROLLER_AXIS_LEFTY) / 32767
            if math.hypot(x, y) > .3:
                dx, dy = x, y
            cx = m.get_button(pygame.CONTROLLER_BUTTON_DPAD_RIGHT) - m.get_button(pygame.CONTROLLER_BUTTON_DPAD_LEFT)
            cy = m.get_button(pygame.CONTROLLER_BUTTON_DPAD_DOWN) - m.get_button(pygame.CONTROLLER_BUTTON_DPAD_UP)
            if cx or cy:
                dx, dy = cx, cy
        return dx, dy

    def cargar(self, n):
        self._carga4(n)
        if n == 15:
            self.jugador = self.Libre(self)
        if n > 15:
            vistos = set(self.datos.get("bonus_vistos", []))
            if n not in vistos:
                self.datos["bonus_vistos"] = sorted(vistos | {n})
                self.guardar()

    def abierto(self, n):
        if n <= 15:
            return self._abierto4(n)
        return DESBLOQUEAR_TODO or n in self.datos.get("bonus_vistos", [])

    def empezar(self, n):
        self.sigue = 0
        self._empezar4(n)

    def superar(self):
        n = self.nivel
        if n > 15 or n % 3:
            self._super4()
            return
        self.tocar("nivel")
        if not DESBLOQUEAR_TODO:
            self.datos["desbloqueado"] = max(self.datos["desbloqueado"], min(15, n + 1))
            self.guardar()
        self.sigue = n + 1
        self.cargar(15 + n // 3)

    def fin_bonus(self, texto):
        if not self.sigue:
            self._fin4(texto)
            return
        siguiente, self.sigue = self.sigue, 0
        self.fin_poder()
        if siguiente > 15:
            self.nivel, self.estado = 15, "victoria"
            self.anotar()
        else:
            self.cargar(siguiente)

    def al_menu(self):
        desde_bonus = self.nivel > 15 and not self.sigue
        cual, previo = self.nivel - 16, self.sel
        self._menu4()
        if self.sel > 15:
            self.sel = previo
        self.sigue, self.en_bonus = 0, desde_bonus
        if desde_bonus:
            self.opcion = cual

    def orden(self, cmd):
        if self.estado != "menu":
            return self._orden4(cmd)
        cuantas = 6 if self.en_bonus else 5
        if cmd in ("arriba", "abajo"):
            self.opcion = (self.opcion + (1 if cmd == "abajo" else -1)) % cuantas
        elif self.en_bonus:
            if cmd == "atras" or (cmd == "ok" and self.opcion == 5):
                self.en_bonus, self.opcion = False, 2
            elif cmd == "ok":
                self.empezar(16 + self.opcion)
        elif cmd in ("izq", "der") and self.opcion < 2:
            tope = 15 if DESBLOQUEAR_TODO else min(15, self.datos["desbloqueado"])
            self.sel = (self.sel - 1 + (1 if cmd == "der" else -1)) % tope + 1
        elif cmd == "ok":
            if self.opcion < 2:
                self.empezar(self.sel)
            elif self.opcion == 2:
                self.en_bonus, self.opcion = True, 0
            elif self.opcion == 3:
                self.volver = "menu"
                self.ir("ajustes")
            else:
                return False
        return True

    def dibujar_menu(self):
        pygame.display.set_caption("Lumbre")
        self.fondo_menu()
        if self.en_bonus:
            dx = self.cartel((90, 18, 300, 232))
            self.escribir("Bonus", 25, (240, 255, 110), self.grande, 240 + dx)
            for i in range(6):
                y = 52 + i * 26
                self.opcion_ui((104 + dx, y, 272, 22), i == self.opcion)
                if i == 5:
                    texto = "Volver"
                elif self.abierto(16 + i):
                    texto = NIVELES[15 + i][0].replace("Bonus: ", "")
                else:
                    texto = "Bloqueado"
                self.escribir(texto, y + 6, x=240 + dx)
            if self.opcion < 5:
                self.escribir(NIVELES[15 + self.opcion][10], 222, (255, 205, 140), x=240 + dx)
            return
        self.brillo(240, 45, 90, (35, 35, 12))
        self.logo(20)
        textos = ["Jugar", f"< Nivel {self.sel}: {NIVELES[self.sel - 1][0]} >", "Bonus", "Ajustes", "Salir"]
        for i, texto in enumerate(textos):
            activo = i == self.opcion
            self.texto_izq(texto, 52 if activo else 46, 103 + i * 21, (255, 240, 130) if activo else (185, 190, 215))
        m = self.mosca_menu
        m[1] += (108 + self.opcion * 21 - m[1]) * .18
        self.brillo(m[0] + 30, m[1], 34, (45, 45, 15))
        self.bicho(m[0] + math.sin(self.tiempo * 4) * 2, m[1])
        dx = self.cartel((318, 102, 134, 112))
        self.escribir("Récords", 111, (150, 230, 255), x=385 + dx)
        for i, r in enumerate(self.datos["records"][:5] or [0]):
            self.escribir(f"{i + 1}.  {r:05}", 128 + i * 15, x=385 + dx)
        self.escribir(NIVELES[self.sel - 1][10], 220, (255, 205, 140), x=240, ancho=420)
        self.fila(["*ok", "aceptar"], 248, x=240)

    def dibujar_mapa(self):
        self._mapa4()
        if self.nivel != 18:
            return
        lz = self.lienzo
        capa = pygame.Surface((N * T, N * T))
        capa.fill((1, 1, 3))
        jx, jy = self.jugador.pos()
        pygame.draw.circle(capa, (255, 0, 255), (jx - MX, jy - MY), 12)
        capa.set_colorkey((255, 0, 255))
        capa.set_alpha(255 - int(255 * min(1.0, self.destello / .45)))
        lz.blit(capa, (MX, MY))
        x, y = self.centro(self.META)
        self.brillo(x, y, 9, (110, 85, 20))
        lz.fill((255, 220, 90), (x - 1, y - 1, 3, 3))
        self.escribir(f"{max(0, int(self.restante + .99))} s   Destellos {self.destellos}", 6, (255, 240, 150), x=MX + N * T // 2)

    # ---------- menu de niveles ----------
    en_niveles, por_niveles = False, False
    _orden5, _menu5, _dibmenu5 = orden, al_menu, dibujar_menu

    def al_menu(self):
        nivel = self.nivel
        self._menu5()
        self.en_niveles = self.por_niveles and not self.en_bonus
        if self.en_niveles:
            self.sel = min(15, nivel)
            self.opcion = self.sel - 1

    def orden(self, cmd):
        if self.estado != "menu" or self.en_bonus:
            return self._orden5(cmd)
        i = self.opcion
        if self.en_niveles:
            if cmd == "atras" or (cmd == "ok" and i == 15):
                self.en_niveles, self.opcion = False, 1
                return True
            if cmd == "ok":
                if self.abierto(i + 1):
                    self.por_niveles, self.elegido = True, i + 1
                    self.empezar(i + 1)
                return True
            if i == 15:
                i = {"arriba": 12, "abajo": 0}.get(cmd, 15)
            elif cmd in ("izq", "der"):
                i = i // 3 * 3 + (i + (1 if cmd == "der" else -1)) % 3
            elif cmd == "arriba":
                i = i - 3 if i >= 3 else 15
            elif cmd == "abajo":
                i = i + 3 if i < 12 else 15
            self.opcion = i
            if i < 15:
                self.sel = i + 1
            return True
        if cmd in ("arriba", "abajo"):
            self.opcion = (i + (1 if cmd == "abajo" else -1)) % 5
        elif cmd == "ok":
            if i == 0:
                self.por_niveles = False
                self.empezar(1)
            elif i == 1:
                self.en_niveles, self.opcion, self.sel = True, 0, 1
            elif i == 2:
                self.por_niveles = False
                self.en_bonus, self.opcion = True, 0
            elif i == 3:
                self.volver = "menu"
                self.ir("ajustes")
            else:
                return False
        return True

    def dibujar_menu(self):
        if self.en_bonus:
            self._dibmenu5()
            return
        pygame.display.set_caption("Lumbre")
        self.fondo_menu()
        if self.en_niveles:
            dx = self.cartel((12, 8, 456, 254))
            self.escribir("Niveles", 16, (240, 255, 110), self.grande, 240 + dx)
            for i in range(15):
                x, y = 20 + i // 5 * 148 + dx, 42 + i % 5 * 34
                self.opcion_ui((x, y, 144, 30), i == self.opcion)
                texto = f"{i + 1} {NIVELES[i][0]}" if self.abierto(i + 1) else "Bloqueado"
                self.escribir(texto, y + 10, x=x + 78)
            self.opcion_ui((180 + dx, 214, 120, 22), self.opcion == 15)
            self.escribir("Volver", 220, x=246 + dx)
            if self.opcion < 15:
                self.escribir(NIVELES[self.opcion][10], 244, (255, 205, 140), x=240 + dx)
            return
        self.brillo(240, 45, 90, (35, 35, 12))
        self.logo(20)
        for i, texto in enumerate(["Jugar", "Niveles", "Bonus", "Ajustes", "Salir"]):
            activo = i == self.opcion
            self.texto_izq(texto, 52 if activo else 46, 103 + i * 21, (255, 240, 130) if activo else (185, 190, 215))
        m = self.mosca_menu
        m[1] += (108 + self.opcion * 21 - m[1]) * .18
        self.brillo(m[0] + 30, m[1], 34, (45, 45, 15))
        self.bicho(m[0] + math.sin(self.tiempo * 4) * 2, m[1])
        dx = self.cartel((318, 102, 134, 112))
        self.escribir("Récords", 111, (150, 230, 255), x=385 + dx)
        for i, r in enumerate(self.datos["records"][:5] or [0]):
            self.escribir(f"{i + 1}.  {r:05}", 128 + i * 15, x=385 + dx)
        self.fila(["*ok", "aceptar"], 248, x=240)

    # ---------- polilla dificil ----------
    TARJETAS[14] = ["Quédate junto a cada farol.", "Enciende los 4 antes de que se", "consuman y toca a la polilla."]
    _polilla6, _act6, _mapa6 = polilla_reiniciar, actualizar, dibujar_mapa

    def polilla_reiniciar(self):
        self._polilla6()
        self.aceite, self.carga = {}, [0.0] * 4
        self.orbes, self.polvo, self.aspas = [], [], None
        self.turno, self.prox_ataque, self.preparando = 0, 1.8, None
        self.repite, self.reloj_polvo = 0, 0.0

    def lanzar_orbe(self, angulo, vel):
        self.orbes.append([self.mx, self.my, math.cos(angulo) * vel, math.sin(angulo) * vel])

    def apuntar_picado(self, jp, aviso):
        objetivo = jp if self.encendida else (random.randint(30, 240), random.randint(30, 240))
        dx, dy = objetivo[0] - self.mx, objetivo[1] - self.my
        d = max(1.0, math.hypot(dx, dy))
        self.meta_picado = (max(20, min(254, objetivo[0] + dx / d * 45)), max(20, min(250, objetivo[1] + dy / d * 45)))
        self.modo, self.reloj_modo = "aviso", aviso
        self.tocar("apagar")

    def disparar(self, ataque, jp, fase):
        hacia = math.atan2(jp[1] - self.my, jp[0] - self.mx)
        if ataque == "abanico":
            mitad = 2 if fase == 1 else 3
            for i in range(-mitad, mitad + 1):
                self.lanzar_orbe(hacia + i * .27, 72 + 6 * fase)
        elif ataque == "anillo":
            hueco = hacia + random.choice((-.7, .7))
            for i in range(26):
                a = i * math.tau / 26
                if abs(math.atan2(math.sin(a - hueco), math.cos(a - hueco))) > .42:
                    self.lanzar_orbe(a, 52)
        else:
            a = math.atan2(jp[1] - 135, jp[0] - 137) + math.pi / 2
            self.aspas = [a, random.choice((-.55, .55)), 0.0]
        self.tocar("caida")

    def actualizar(self, dt):
        if self.nivel != 15:
            self._act6(dt)
            return
        if self.espera > 0:
            self.espera -= dt
            return
        if self.pausita > 0:
            self.pausita -= dt
            return
        j = self.jugador
        self.reloj_nivel += dt
        self.dash = max(0.0, self.dash - dt)
        self.recarga = max(0.0, self.recarga - dt)
        self.aturdidos = max(0.0, self.aturdidos - dt)
        j.mover(dt, self.guiar, 2.8 if self.dash > 0 else 1.0)
        jp = j.pos()
        fase = max(1, VIDAS_REINA + 1 - self.jefe)
        self.reloj_modo -= dt

        if self.modo == "caida":
            dx, dy = 137 - self.mx, 135 - self.my
            d = math.hypot(dx, dy)
            if d > 0:
                paso = min(d, 150 * dt)
                self.mx += dx / d * paso
                self.my += dy / d * paso
            if math.dist(jp, (self.mx, self.my)) < 20:
                self.jefe -= 1
                self.puntos += 1500
                self.chispas((int(self.mx), int(self.my)), (220, 150, 255), 60)
                self.tocar("aplastar")
                self.polilla_reiniciar()
                self.aturdidos, self.pausita, self.sacudida = 0.0, .8, .5
                if self.jefe <= 0:
                    self.superar()
            elif self.reloj_modo <= 0:
                self.polilla_reiniciar()
            return

        # faroles: hay que quedarse al lado, y se consumen
        for i, c in enumerate(self.FAROLES):
            if i in self.aceite:
                self.aceite[i] -= dt
                if self.aceite[i] <= 0:
                    del self.aceite[i]
                    self.tocar("apagar")
            elif self.encendida and math.dist(jp, self.centro(c)) < 16:
                self.carga[i] += dt
                if self.carga[i] >= .9:
                    self.carga[i], self.aceite[i] = 0.0, 20.0 - 2 * fase
                    self.chispas(self.centro(c), (255, 220, 120), 20)
                    self.tocar("encender")
            else:
                self.carga[i] = max(0.0, self.carga[i] - dt * 1.5)
        self.encendidos = set(self.aceite)
        if len(self.aceite) == 4:
            self.modo, self.reloj_modo, self.aturdidos = "caida", 3.8, 3.8
            self.onda, self.aspas, self.preparando = None, None, None
            self.orbes, self.polvo, self.sacudida = [], [], .5
            self.tocar("destello")
            return

        if self.modo == "vuela":
            t = self.reloj_nivel
            meta = (137 + math.cos(t * .9) * 80, 135 + math.sin(t * 1.8) * 65)
            dx, dy = meta[0] - self.mx, meta[1] - self.my
            d = math.hypot(dx, dy)
            if d > 0 and not self.preparando:
                paso = min(d, (48 + 6 * fase) * dt)
                self.mx += dx / d * paso
                self.my += dy / d * paso
            if self.preparando:
                self.preparando[1] -= dt
                if self.preparando[1] <= 0:
                    self.disparar(self.preparando[0], jp, fase)
                    self.preparando = None
            else:
                self.prox_ataque -= dt
                if self.prox_ataque <= 0 and not self.aspas:
                    plan = [["abanico", "picado", "abanico", "picado"],
                            ["anillo", "picado", "abanico", "picado"],
                            ["aspas", "picado", "anillo", "abanico", "picado"]][min(2, fase - 1)]
                    ataque = plan[self.turno % len(plan)]
                    self.turno += 1
                    self.prox_ataque = 2.3 - .25 * fase
                    if ataque == "picado":
                        self.repite = 1 if fase == 3 else 0
                        self.apuntar_picado(jp, .85)
                    else:
                        self.preparando = [ataque, .7]
                        self.tocar("apagar")
        elif self.modo == "aviso":
            if self.reloj_modo <= 0:
                self.modo, self.reloj_modo = "picado", 1.3
                self.tocar("viento")
        else:
            dx, dy = self.meta_picado[0] - self.mx, self.meta_picado[1] - self.my
            d = math.hypot(dx, dy)
            if d > 0:
                paso = min(d, (180 + 15 * fase) * dt)
                self.mx += dx / d * paso
                self.my += dy / d * paso
            for i in list(self.aceite):
                if math.dist(self.centro(self.FAROLES[i]), (self.mx, self.my)) < 17:
                    del self.aceite[i]
                    self.chispas(self.centro(self.FAROLES[i]), (150, 90, 220), 20)
            self.reloj_polvo -= dt
            if fase >= 2 and self.reloj_polvo <= 0:
                self.reloj_polvo = .09
                self.polvo.append([self.mx, self.my, 4.5])
            if self.reloj_modo <= 0 or d < 4:
                if self.repite:
                    self.repite -= 1
                    self.apuntar_picado(jp, .6)
                else:
                    self.modo = "vuela"

        golpe = math.dist(jp, (self.mx, self.my)) < 13
        for o in self.orbes:
            o[0] += o[2] * dt
            o[1] += o[3] * dt
            if math.dist(jp, o[:2]) < 6:
                golpe = True
        self.orbes = [o for o in self.orbes if 0 < o[0] < 274 and 0 < o[1] < ALTO]
        for m in self.polvo:
            m[2] -= dt
            if m[2] < 4.0 and math.dist(jp, m[:2]) < 8:
                golpe = True
        self.polvo = [m for m in self.polvo if m[2] > 0]
        if self.aspas:
            self.aspas[2] += dt
            if self.aspas[2] > 1.2:
                self.aspas[0] += self.aspas[1] * dt
                ux, uy = math.cos(self.aspas[0]), math.sin(self.aspas[0])
                if abs((jp[0] - 137) * uy - (jp[1] - 135) * ux) < 6:
                    golpe = True
            if self.aspas[2] > 7:
                self.aspas = None
        if golpe and self.dash <= 0:
            self.herir()

    def dibujar_mapa(self):
        self._mapa6()
        if self.nivel != 15:
            return
        lz, t = self.lienzo, self.tiempo
        lz.set_clip((MX, MY, N * T, N * T))
        for x, y, vida in self.polvo:
            r = 7 if vida > 1 else 2 + int(vida * 5)
            color = (110, 60, 160) if vida < 4.0 else (70, 50, 100)
            pygame.draw.circle(lz, color, (int(x), int(y)), r, 2)
            lz.fill((220, 170, 255), (int(x + math.sin(t * 5 + y) * 3), int(y), 2, 2))
        if self.aspas:
            a, _, edad = self.aspas
            dx, dy = math.cos(a) * 190, math.sin(a) * 190
            ini, fin = (137 - dx, 135 - dy), (137 + dx, 135 + dy)
            if edad > 1.2:
                pygame.draw.line(lz, (130, 50, 200), ini, fin, 11)
                pygame.draw.line(lz, (245, 210, 255), ini, fin, 3)
            elif int(t * 12) % 2:
                pygame.draw.line(lz, (255, 80, 140), ini, fin, 1)
        for x, y, _, _ in self.orbes:
            self.brillo(x, y, 8, (80, 30, 120))
            pygame.draw.circle(lz, (255, 140, 230), (int(x), int(y)), 4)
            pygame.draw.circle(lz, (255, 255, 255), (int(x), int(y)), 2)
        if self.preparando:
            r = 8 + int(self.preparando[1] * 40)
            pygame.draw.circle(lz, (255, 120, 210), (int(self.mx), int(self.my)), r, 2)
        for i, c in enumerate(self.FAROLES):
            x, y = self.centro(c)
            if i in self.aceite:
                k, color = self.aceite[i] / 18, (255, 225, 120)
                if self.aceite[i] < 4 and int(t * 8) % 2:
                    color = (255, 90, 70)
            else:
                k, color = self.carga[i] / .9, (130, 230, 255)
            if k > 0:
                pygame.draw.rect(lz, (30, 20, 45), (x - 8, y + 10, 16, 3))
                lz.fill(color, (x - 8, y + 10, max(1, int(16 * min(1.0, k))), 3))
        lz.set_clip(None)

    # ---------- musica nueva ----------
    _musica7 = musica

    def musica(self, n):
        clave = "menu" if self.estado == "menu" else "final" if n == 15 else n
        if not self.canal or clave == n:
            self._musica7(n)
            return
        self.canal_poder.stop()
        if clave not in self.canciones:
            self.lienzo.fill(BORDE)
            self.escribir("Cargando...", 125, f=self.grande, x=ANCHO // 2)
            self.mostrar()
            pygame.event.pump()
            self.canciones[clave] = self.tema_menu() if clave == "menu" else self.tema_final()
        self.canal.play(self.canciones[clave], loops=-1)
        self.volumen()

    def nota(self, pista, inicio, dur, midi, vol, tipo, ataque=.01):
        f = 440 * 2 ** ((midi - 69) / 12)
        total, base, largo = int(dur * HZ), int(inicio * HZ), len(pista)
        suelta = min(.12, dur / 2)
        for i in range(total):
            t = i / HZ
            fase = t * f
            env = min(1.0, t / ataque, (dur - t) / suelta)
            if tipo == "sierra":
                v = fase % 1 + (fase * 1.006) % 1 - 1
            elif tipo == "pulso":
                v = .7 if fase % 1 < .3 else -.3
            elif tipo == "campana":
                v = (math.sin(fase * math.tau) + .35 * math.sin(fase * 3 * math.tau) * math.exp(-t * 5)) * math.exp(-t * 2.5)
            else:
                x = fase * math.tau + math.sin(t * 31) * .6
                v = math.sin(x) + .35 * math.sin(2 * x)
            pista[(base + i) % largo] += v * vol * env

    def golpe_tambor(self, pista, inicio, muestra, vol):
        base, largo = int(inicio * HZ), len(pista)
        for i, v in enumerate(muestra):
            pista[(base + i) % largo] += v * vol

    def mezclar(self, pista, volumen):
        k = 32767 * volumen / max(.001, max(map(abs, pista)))
        return pygame.mixer.Sound(buffer=array("h", [int(v * k) for v in pista]).tobytes())

    def tema_menu(self):
        pulso = 60 / 84
        compas = pulso * 3
        acordes = [(53, 57, 60), (57, 60, 64), (58, 62, 65), (48, 52, 55), (50, 53, 57), (57, 60, 64), (58, 62, 65), (48, 52, 55)]
        melodia = [[(81, 2), (84, 1)], [(83, 1), (81, 1), (76, 1)], [(77, 2), (82, 1)], [(79, 3)],
                   [(81, 1), (77, 1), (74, 1)], [(76, 2), (72, 1)], [(74, 1), (77, 1), (82, 1)], [(79, 2), (76, 1)]]
        pista = [0.0] * int(compas * len(acordes) * HZ)
        for c, acorde in enumerate(acordes):
            inicio = c * compas
            self.nota(pista, inicio, compas, acorde[0] - 12, .22, "coro", .3)
            for k, m in enumerate((acorde[0], acorde[1], acorde[2], acorde[0] + 12, acorde[2], acorde[1])):
                self.nota(pista, inicio + k * pulso / 2, pulso, m + 12, .10, "campana")
            t = inicio
            for m, dur in melodia[c]:
                self.nota(pista, t, dur * pulso + .4, m, .28, "campana")
                t += dur * pulso
        return self.mezclar(pista, .28)

    def tema_final(self):
        pulso = 60 / 150
        compas = pulso * 4
        dm, bb, do, la, gm = (50, 53, 57), (46, 50, 53), (48, 52, 55), (45, 49, 52), (43, 46, 50)
        acordes = [dm, dm, bb, do, dm, dm, gm, la, bb, do, dm, dm, gm, bb, la, la]
        melodia = [[], [], [], [],
                   [(62, 1.5), (65, .5), (69, 2)], [(67, 1), (65, 1), (64, 1), (62, 1)], [(67, 1.5), (70, .5), (74, 2)], [(73, 2), (69, 2)],
                   [(70, 2), (74, 1), (72, 1)], [(72, 1.5), (70, .5), (67, 2)], [(69, 3), (65, 1)], [(62, 4)],
                   [(67, 1), (70, 1), (74, 2)], [(77, 1.5), (74, .5), (70, 2)], [(73, 1), (76, 1), (73, 1), (69, 1)], [(76, 4)]]
        pista = [0.0] * int(compas * len(acordes) * HZ)
        azar = random.Random(15)
        bombo = [math.sin(math.tau * (48 * i / HZ + 4.5 * (1 - math.exp(-25 * i / HZ)))) * math.exp(-11 * i / HZ) for i in range(int(.3 * HZ))]
        redoble = [azar.uniform(-1, 1) * math.exp(-24 * i / HZ) for i in range(int(.18 * HZ))]
        plato = [azar.uniform(-1, 1) * math.exp(-3.5 * i / HZ) for i in range(int(1.0 * HZ))]
        for c, acorde in enumerate(acordes):
            inicio = c * compas
            for m in acorde:
                self.nota(pista, inicio, compas, m + 12, .07, "coro", .25)
            for k in range(16):
                m = acorde[(0, 0, 2, 0, 1, 0, 2, 0)[k % 8]] + (24 if k % 8 == 6 else 12)
                self.nota(pista, inicio + k * pulso / 4, pulso / 4, m, .11 if k % 4 == 0 else .07, "sierra", .004)
            for k in range(8):
                self.nota(pista, inicio + k * pulso / 2, pulso / 2 * .9, acorde[0] - 12 + (12 if k % 4 == 3 else 0), .20, "pulso", .004)
            t = inicio
            for m, dur in melodia[c]:
                self.nota(pista, t, dur * pulso, m, .17, "sierra", .04)
                self.nota(pista, t, dur * pulso, m + 12, .07, "coro", .04)
                t += dur * pulso
            for k in ((0, 1, 2, 3) if c < 4 else (0, 2, 2.5)):
                self.golpe_tambor(pista, inicio + k * pulso, bombo, .55)
            if c >= 4:
                for k in (1, 3):
                    self.golpe_tambor(pista, inicio + k * pulso, redoble, .28)
            if c % 4 == 0:
                self.golpe_tambor(pista, inicio, plato, .22)
            if c in (3, 15):
                for k in range(8):
                    self.golpe_tambor(pista, inicio + (2 + k / 4) * pulso, redoble, .10 + k * .03)
        return self.mezclar(pista, .42)

    # ---------- vistas previas ----------
    miniaturas = {}
    _dibmenu8 = dibujar_menu

    def miniatura(self, n):
        if n in self.miniaturas:
            return self.miniaturas[n]
        estado = random.getstate()
        random.seed(n * 31 + 4)
        muro = crear_laberinto(NIVELES[n - 1][6])
        if n == 15:
            pilares = [(2, 2), (16, 2), (2, 16), (16, 16), (7, 7), (11, 7), (7, 11), (11, 11), (9, 3), (9, 15), (3, 9), (15, 9)]
            muro = [[x in (0, N - 1) or y in (0, N - 1) or (x, y) in pilares for x in range(N)] for y in range(N)]
            fondo = self.pintar_eclipse(pilares)
        else:
            fondo = pintar_fondo(muro, n)
        pisos = [(x, y) for y in range(1, N - 1) for x in range(1, N - 1) if not muro[y][x] and x + y > 8]
        lienzo, self.lienzo = self.lienzo, fondo
        lz = fondo

        def poner(img, c, escala=1.7):
            img = pygame.transform.scale_by(img, escala)
            lz.blit(img, img.get_rect(center=self.centro(c)))

        if n not in (15, 18):
            cuantos = len(pisos) if n == 16 else 45
            for c in random.sample(pisos, min(cuantos, len(pisos))):
                x, y = self.centro(c)
                lz.fill((255, 190, 90), (x - 3, y - 2, 6, 4))
                lz.fill((255, 245, 170), (x - 1, y - 3, 3, 6))
        sitios = random.sample(pisos, 14)
        if n in (5,):
            for c in sitios[:2]:
                self.brillo(*self.centro(c), 22, (90, 30, 90))
                for r in (6, 10):
                    pygame.draw.circle(lz, (255, 90, 220), self.centro(c), r, 2)
        if n == 6:
            for c in sitios:
                x, y = self.centro(c)
                for d in (-6, -1, 4):
                    pygame.draw.polygon(lz, (240, 240, 250), [(x + d, y + 6), (x + d + 2, y - 6), (x + d + 4, y + 6)])
        if n == 7:
            for c in sitios:
                pygame.draw.ellipse(lz, (115, 85, 40), (MX + c[0] * T - 1, MY + c[1] * T + 1, 17, 12))
        if n == 9:
            for c in sitios:
                x, y = self.centro(c)
                for d in (-4, 4):
                    pygame.draw.circle(lz, (250, 248, 255), (x + d, y), 7)
        if n == 11:
            for fila in (3, 7, 11, 15):
                for cx in range(1, N - 1):
                    if not muro[fila][cx]:
                        x, y = self.centro((cx, fila))
                        d = 1 if fila % 8 == 3 else -1
                        pygame.draw.lines(lz, (120, 255, 240), False, [(x - 3 * d, y - 4), (x + 2 * d, y), (x - 3 * d, y + 4)], 2)
        if n in (12, 13):
            for i, c in enumerate(sitios):
                x, y = self.centro(c)
                if n == 12:
                    pygame.draw.circle(lz, (240, 195, 90), (x, y), 7, 2)
                    pygame.draw.line(lz, (240, 195, 90), (x, y), (x + 4, y - 3), 2)
                else:
                    color = (240, 90, 90) if i % 2 else (90, 170, 255)
                    for d in (-5, -1, 3):
                        lz.fill(color, (x + d, y - 6, 2, 13))
        if n == 15:
            for c in self.FAROLES:
                x, y = self.centro(c)
                self.brillo(x, y, 28, (130, 95, 35))
                pygame.draw.rect(lz, (255, 225, 120), (x - 6, y - 8, 12, 15), border_radius=3)
        if n in (19, 18):
            x, y = self.centro((17, 17))
            self.brillo(x, y, 24, (130, 100, 20))
            pygame.draw.rect(lz, (255, 220, 90), (x - 7, y - 7, 14, 14), 3)
        if n == 20:
            for c in sitios[:10]:
                self.brillo(*self.centro(c), 14, (100, 110, 30))
                self.dibujar_tela(*self.centro(c))
                lz.fill((240, 255, 120), (self.centro(c)[0] - 2, self.centro(c)[1] - 2, 5, 5))

        arana = self.pieles["azul" if n == 17 else "fantasma" if n == 8 else "cazadora"][0]
        if n not in (15, 16, 18, 19):
            for c in sitios[10:13]:
                poner(arana, c)
        principal = arana
        if n == 2:
            principal = self.ranas[0]
            poner(principal, sitios[13])
        elif n == 3:
            principal = pygame.Surface((30, 22), pygame.SRCALPHA)
            previo, self.lienzo = self.lienzo, principal
            self.dibujar_murcielago(15, 11, -4, False)
            self.lienzo = previo
            poner(principal, sitios[13])
        elif n == 10:
            principal = self.reina[0]
            poner(principal, (9, 9), 2.0)
        elif n == 15:
            principal = self.polilla()[0]
            poner(principal, (9, 9), 3.0)
        elif n == 14:
            principal = self.luz[0].copy()
            principal.fill((60, 20, 110, 255), special_flags=pygame.BLEND_RGBA_MULT)
            poner(principal, sitios[13], 2.2)
        elif n in (16, 18, 19, 20, 5, 6, 7, 9, 11, 12, 13):
            principal = self.luz[0] if n in (16, 18, 19, 20) else arana

        self.lienzo = lienzo
        ruta = camino(muro, (1, 1), (17, 17)) if not muro[17][17] else []
        if n == 15 or not ruta:
            ruta = [(9 + round(math.cos(i / 8) * 7), 9 + round(math.sin(i / 8) * 7)) for i in range(50)]
        else:
            ruta = [(1, 1)] + ruta + ruta[::-1]
        random.setstate(estado)
        mapa = pygame.transform.smoothscale(fondo.subsurface((MX, MY, N * T, N * T)).copy(), (180, 180))
        self.miniaturas[n] = (mapa, ruta, principal)
        return self.miniaturas[n]

    def vista_previa(self, n, x, y, abierto):
        lz = self.lienzo
        borde = NIVELES[n - 1][2]
        pygame.draw.rect(lz, (25, 14, 10), (x - 4, y - 4, 188, 188), border_radius=4)
        pygame.draw.rect(lz, borde, (x - 2, y - 2, 184, 184), 2, border_radius=3)
        if not abierto:
            lz.fill((16, 12, 22), (x, y, 180, 180))
            self.escribir("?", y + 75, (150, 130, 170), self.grande, x + 90)
            return
        mapa, ruta, principal = self.miniatura(n)
        lz.blit(mapa, (x, y))
        paso = (self.tiempo * 4) % len(ruta)
        i = int(paso)
        a, b, k = ruta[i], ruta[(i + 1) % len(ruta)], paso - i
        px = x + ((a[0] + (b[0] - a[0]) * k) * T + 7) * 180 / (N * T)
        py = y + ((a[1] + (b[1] - a[1]) * k) * T + 7) * 180 / (N * T)
        if n == 18:
            capa = pygame.Surface((180, 180))
            capa.fill((2, 2, 5))
            pygame.draw.circle(capa, (255, 0, 255), (int(px - x), int(py - y)), 14)
            capa.set_colorkey((255, 0, 255))
            lz.blit(capa, (x, y))
        lz.set_clip((x, y, 180, 180))
        self.brillo(px, py, 24, (70, 70, 25))
        self.bicho(px, py)
        lz.set_clip(None)
        img = pygame.transform.scale_by(principal, 1 if principal.get_width() > 20 else 2)
        flota = math.sin(self.tiempo * 3) * 2
        self.brillo(420, 186, 30, (45, 35, 60))
        lz.blit(img, img.get_rect(center=(420, 186 + flota)))

    def ficha(self, n, abierto):
        nombre = NIVELES[n - 1][0].replace("Bonus: ", "") if abierto else "Bloqueado"
        self.escribir("Bonus" if n > 15 else f"Nivel {n}", 52, (215, 180, 135), x=420)
        filas = self.escribir(nombre, 66, (240, 255, 110), x=420, ancho=90)
        if abierto:
            self.escribir(NIVELES[n - 1][10], 74 + filas * 10, (255, 205, 140), x=420, ancho=90)
        elif n > 15:
            self.escribir("Juega la campaña para abrirlo", 90, x=420, ancho=90)

    def dibujar_menu(self):
        if not (self.en_niveles or self.en_bonus):
            self._dibmenu8()
            return
        self.fondo_menu()
        self.cartel((8, 6, 464, 258))
        lz, op = self.lienzo, self.opcion
        self.escribir("Bonus" if self.en_bonus else "Niveles", 15, (240, 255, 110), self.grande, 240)
        total = 5 if self.en_bonus else 15
        for i in range(total):
            if self.en_bonus:
                n = 16 + i
                x, y, w, h = 20, 48 + i * 36, 144, 32
            else:
                n = i + 1
                x, y, w, h = 22 + i % 3 * 49, 48 + i // 3 * 36, 45, 32
            abierto, activo = self.abierto(n), i == op
            color = [v // 2 for v in NIVELES[n - 1][1]] if abierto else (35, 28, 35)
            pygame.draw.rect(lz, color, (x, y, w, h), border_radius=5)
            pygame.draw.rect(lz, (240, 255, 110) if activo else (40, 24, 16), (x, y, w, h), 2, border_radius=5)
            if self.en_bonus:
                texto = NIVELES[n - 1][0].replace("Bonus: ", "") if abierto else "Bloqueado"
            else:
                texto = str(n) if abierto else "?"
            self.escribir(texto, y + 12, (255, 250, 170) if activo else CREMA, x=x + w // 2)
            if n in self.datos.get("rescates", []):
                lz.fill((240, 255, 110), (x + w - 7, y + 4, 3, 3))
        self.opcion_ui((34, 232, 116, 22), op == total)
        self.escribir("Volver", 238, x=98)
        if op < total:
            n = (16 if self.en_bonus else 1) + op
        else:
            n = 16 if self.en_bonus else self.sel
        abierto = self.abierto(n)
        self.vista_previa(n, 182, 48, abierto)
        self.ficha(n, abierto)
        self.fila(["*ok", "jugar"], 238, x=420)

    # ---------- dificultad ----------
    duro, pide_dificultad, eleccion = False, False, 0
    _orden9, _dibmenu9, _carga9 = orden, dibujar_menu, cargar
    def orden(self, cmd):
        if self.estado != "menu":
            return self._orden9(cmd)
        if self.pide_dificultad:
            if cmd in ("arriba", "abajo", "izq", "der"):
                self.eleccion = 1 - self.eleccion
            elif cmd == "atras":
                self.pide_dificultad = False
            elif cmd == "ok":
                self.pide_dificultad = False
                self.duro = self.eleccion == 1
                return self._orden9("ok")
            return True
        if cmd == "ok" and not self.en_bonus:
            if self.en_niveles:
                juega = self.opcion < 15 and self.abierto(self.opcion + 1)
            else:
                juega = self.opcion == 0
            if juega:
                self.pide_dificultad, self.eleccion = True, 0
                return True
        if cmd == "ok" and self.en_bonus:
            self.duro = False
        return self._orden9(cmd)
    def dibujar_menu(self):
        if not self.pide_dificultad:
            self._dibmenu9()
            return
        self.fondo_menu()
        dx = self.cartel((90, 45, 300, 180))
        self.escribir("Dificultad", 58, (240, 255, 110), self.grande, 240 + dx)
        for i, nombre in enumerate(["Normal", "Hardcore"]):
            y = 100 + i * 34
            self.opcion_ui((165 + dx, y, 150, 26), i == self.eleccion)
            self.escribir(nombre, y + 8, x=240 + dx)
        aviso = "Una sola vida y arañas veloces" if self.eleccion else "La aventura de siempre"
        self.escribir(aviso, 178, (255, 120, 100) if self.eleccion else (255, 205, 140), x=240 + dx)
        self.fila(["*ok", "aceptar"], 205, x=240)
    def cargar(self, n):
        self._carga9(n)
        if self.duro and n <= 15:
            self.vidas = 1
            for a in self.aranas:
                if a.tipo != "reina":
                    a.vel = max(a.vel, min(4.7, a.vel * 1.15))
    # ---------- reintentos ----------
    elegido = 1
    _orden10 = orden
    def orden(self, cmd):
        if self.estado == "victoria" and self.nivel > 15:
            if cmd == "ok":
                self.empezar(self.nivel)
            elif cmd == "atras":
                self.al_menu()
            return True
        return self._orden10(cmd)
    # ---------- idiomas ----------
    IDIOMAS = ["es", "en", "fr", "ar"]
    FRASES = [
    "Jugar|Play|Jouer|العب", "Niveles|Levels|Niveaux|المراحل", "Bonus|Bonus|Bonus|مكافأة", "Ajustes|Settings|Options|الإعدادات", "Salir|Quit|Quitter|خروج",
    "Récords|Records|Records|الأرقام القياسية", "aceptar|accept|valider|موافق", "jugar|play|jouer|العب", "repetir|retry|rejouer|أعد", "menú principal|main menu|menu principal|القائمة الرئيسية",
    "Menú principal|Main menu|Menu principal|القائمة الرئيسية", "B / Esc: menú|B / Esc: menu|B / Esc : menu|B / Esc: القائمة", "Continuar|Resume|Continuer|متابعة", "Volver|Back|Retour|رجوع", "Bloqueado|Locked|Bloqué|مغلق",
    "Dificultad|Difficulty|Difficulté|الصعوبة", "Normal|Normal|Normal|عادي", "Hardcore|Hardcore|Extrême|صعب جدا", "Una sola vida y arañas veloces|One life and fast spiders|Une vie, araignées rapides|حياة واحدة وعناكب سريعة", "La aventura de siempre|The classic adventure|La aventure classique|المغامرة المعتادة",
    "Pantalla completa|Fullscreen|Plein écran|ملء الشاشة", "Tamaño de ventana|Window size|Taille de fenêtre|حجم النافذة", "Píxel exacto|Exact pixels|Pixels exacts|بكسل دقيق", "Temblor de pantalla|Screen shake|Secousses écran|اهتزاز الشاشة", "Música|Music|Musique|الموسيقى",
    "Efectos|Effects|Effets|المؤثرات", "Controles|Controls|Commandes|التحكم", "Idioma|Language|Langue|اللغة", "Sí|Yes|Oui|نعم", "No|No|Non|لا",
    "Izquierda / derecha para cambiar|Left / right to change|Gauche / droite pour changer|يمين أو يسار للتغيير", "Restaurar|Reset|Réinitialiser|استعادة", "Pulsa la nueva tecla o botón|Press the new key or button|Appuie sur la nouvelle touche|اضغط الزر الجديد", "Esc: cancelar|Esc: cancel|Esc : annuler|Esc: إلغاء", "Elige una acción para cambiarla|Pick an action to change it|Choisis une action à changer|اختر أمرا لتغييره",
    "Teclado|Keyboard|Clavier|لوحة المفاتيح", "Mando|Gamepad|Manette|ذراع التحكم", "Arriba|Up|Haut|أعلى", "Abajo|Down|Bas|أسفل", "Izquierda|Left|Gauche|يسار", "Derecha|Right|Droite|يمين",
    "Luz|Light|Lumière|الضوء", "Destello|Flash|Éclair|الوميض", "Impulso / correr|Dash / run|Élan / courir|اندفاع / ركض", "Impulso|Dash|Élan|اندفاع", "Correr|Run|Courir|اركض", "Pausa|Pause|Pause|إيقاف مؤقت", "Espacio|Space|Espace|مسافة", "Izq|Left|Gauche|يسار", "Der|Right|Droite|يمين", "VER|VIEW|VUE|عرض",
    "Puntos|Score|Points|النقاط", "Polen|Pollen|Pollen|اللقاح", "Faroles|Lanterns|Lanternes|الفوانيس", "Polilla|Moth|Papillon|العثة", "Reina|Queen|Reine|الملكة", "Luciérnaga|Firefly|Luciole|اليراعة", "Sin audio|No audio|Pas de son|لا صوت", "No se pudo guardar|Could not save|Sauvegarde impossible|تعذر الحفظ",
    "Bosque|Forest|Forêt|الغابة", "Desierto|Desert|Désert|الصحراء", "Glaciar|Glacier|Glacier|الجليد", "Cavernas|Caverns|Cavernes|الكهوف", "Ciudad neón|Neon city|Ville néon|مدينة النيون", "Templo|Temple|Temple|المعبد", "Pantano|Swamp|Marais|المستنقع", "Cementerio|Graveyard|Cimetière|المقبرة", "Nubes|Clouds|Nuages|الغيوم", "Volcán|Volcano|Volcan|البركان",
    "Arrecife|Reef|Récif|الشعاب", "Relojería|Clockwork|Horlogerie|الساعات", "Biblioteca|Library|Bibliothèque|المكتبة", "Espejo|Mirror|Miroir|المرآة", "Eclipse|Eclipse|Éclipse|الكسوف", "Lluvia|Rain|Pluie|المطر", "Cacería|Hunt|Chasse|الصيد", "A ciegas|Blind|À l aveugle|في الظلام", "Carrera|Race|Course|السباق", "Rescate|Rescue|Sauvetage|الإنقاذ",
    "Apaga tu luz para esconderte|Turn off your light to hide|Éteins ta lumière pour te cacher|أطفئ ضوءك لتختبئ", "Viento, y ojo con la rana|Wind, and watch the frog|Du vent, gare à la grenouille|رياح، واحذر الضفدع", "Carámbanos y murciélago|Icicles and a bat|Stalactites et chauve-souris|جليد وخفاش", "Oscuridad total|Total darkness|Obscurité totale|ظلام تام", "Usa los portales|Use the portals|Utilise les portails|استخدم البوابات",
    "Cuidado con los pinchos|Beware of spikes|Attention aux piques|احذر الأشواك", "Barro y lluvia|Mud and rain|Boue et pluie|طين ومطر", "El fantasma ve en lo oscuro|The ghost sees in the dark|Le fantôme voit dans le noir|الشبح يرى في الظلام", "Nubes que desaparecen|Vanishing clouds|Nuages qui disparaissent|غيوم تختفي", "Derrota a la araña reina|Defeat the spider queen|Bats la reine araignée|اهزم ملكة العناكب",
    "Las corrientes te arrastran|Currents drag you|Les courants emportent|التيارات تسحبك", "Los muros cambian|The walls change|Les murs changent|الجدران تتغير", "Las palancas abren puertas|Levers open doors|Les leviers ouvrent les portes|الأذرع تفتح الأبواب", "Huye de tu sombra|Flee your shadow|Fuis ton ombre|اهرب من ظلك", "La polilla devora la luz|The moth devours light|Le papillon dévore la lumière|العثة تلتهم الضوء", "Enciende los 4 faroles|Light the 4 lanterns|Allume les 4 lanternes|أشعل الفوانيس 4",
    "Recoge todo lo que puedas|Grab all you can|Ramasse tout ce que tu peux|اجمع ما تستطيع", "Ahora cazas tú|Now you hunt|À toi de chasser|أنت الصياد الآن", "E o X: un destello|E or X: a flash|E ou X : un éclair|E أو X: وميض", "Llega antes que tu rival|Beat your rival|Arrive avant ton rival|اسبق منافسك", "Libéralas a tiempo|Free them in time|Libère-les à temps|حررها في الوقت",
    "Recoge todo el polen.|Collect all the pollen.|Ramasse tout le pollen.|اجمع كل اللقاح.", "Sin luz no te ven,|Unlit, they cannot see you,|Sans lumière, invisible,|بلا ضوء لا يرونك،", "pero tampoco recoges polen.|but you collect no pollen.|mais pas de pollen.|لكنك لا تجمع اللقاح.", "La rana salta y saca la lengua.|The frog jumps and lashes out.|La grenouille saute et attaque.|الضفدع يقفز ويمد لسانه.", "Si descansa, ¡aplástala!|If it rests, squash it!|Si elle dort, écrase-la !|إذا استراح فاسحقه!",
    "El viento te empuja.|The wind pushes you.|Le vent te pousse.|الرياح تدفعك.", "Caen carámbanos: mira la sombra.|Icicles fall: watch the shadow.|Des glaçons tombent !|الجليد يسقط: راقب الظل.", "También aplastan arañas.|They crush spiders too.|Ils écrasent les araignées.|ويسحق العناكب أيضا.", "Cuidado con el murciélago.|Beware of the bat.|Gare à la chauve-souris.|احذر الخفاش.", "Tu luz alumbra mucho menos.|Your light is much weaker.|Ta lumière est plus faible.|ضوءك أضعف بكثير.", "Cada polen la agranda.|Each pollen grows it.|Chaque pollen la renforce.|كل لقاح يقويه.",
    "Los dos anillos son portales:|The two rings are portals:|Les anneaux sont des portails :|الحلقتان بوابتان:", "entras por uno|enter one|entre par un|ادخل من واحدة", "y sales por el otro.|and exit the other.|et sors par le second.|واخرج من الأخرى.", "Los pinchos suben y bajan.|Spikes rise and fall.|Les piques montent et descendent.|الأشواك تصعد وتنزل.", "Pasa cuando estén abajo.|Cross when they are down.|Passe quand elles sont basses.|اعبر وهي منخفضة.",
    "El barro te frena.|Mud slows you.|La boue te ralentit.|الطين يبطئك.", "La lluvia apaga tu luz.|Rain puts out your light.|La pluie éteint ta lumière.|المطر يطفئ ضوءك.", "El fantasma atraviesa muros|The ghost crosses walls|Le fantôme traverse les murs|الشبح يخترق الجدران", "y te ve aunque estés apagada.|and sees you even unlit.|et te voit sans lumière.|ويراك حتى بلا ضوء.", "Las nubes cierran el paso|Clouds block the way|Les nuages bloquent la voie|الغيوم تسد الطريق", "y vuelven a abrirse.|and open again.|puis la libèrent.|ثم تفتحه من جديد.",
    "Carga el destello con polen.|Charge your flash with pollen.|Charge ton éclair de pollen.|اشحن الوميض باللقاح.", "Acércate, atúrdela y tócala.|Get close, stun and touch it.|Approche, étourdis, touche.|اقترب وأذهلها والمسها.", "Hazlo tres veces.|Do it three times.|Fais-le trois fois.|افعلها ثلاث مرات.", "Las flechas del suelo te arrastran.|Floor arrows drag you.|Les flèches te poussent.|أسهم الأرض تسحبك.", "Úsalas para escapar.|Use them to escape.|Sers-toi de elles pour fuir.|استخدمها للهرب.",
    "Cada pocos segundos|Every few seconds|Toutes les secondes ou presque|كل بضع ثوان", "se abren atajos distintos.|new shortcuts open.|de autres passages ouvrent.|تنفتح طرق جديدة.", "Pisa una palanca para abrir|Step on a lever to open|Marche sur un levier pour ouvrir|دس على ذراع لتفتح", "las puertas de su color.|doors of its color.|les portes de sa couleur.|أبواب لونه.", "Tu sombra repite tus pasos.|Your shadow copies your steps.|Ton ombre suit tes pas.|ظلك يكرر خطواتك.", "No dejes que te alcance.|Do not let it catch you.|Ne te laisse pas rattraper.|لا تدعه يلحق بك.",
    "Carga el destello, atúrdela y tócala.|Charge, stun and touch it.|Charge, étourdis, touche.|اشحن وأذهلها والمسها.", "Cuando se oscurezca, huye.|When it gets dark, flee.|Dans le noir, fuis.|إذا أظلمت فاهرب.", "30 segundos.|30 seconds.|30 secondes.|30 ثانية.", "Recoge todo el polen que puedas.|Collect as much as you can.|Ramasse un maximum.|اجمع أكبر قدر من اللقاح.", "El poder no se acaba.|The power never ends.|Le pouvoir ne finit pas.|القوة لا تنتهي.", "Caza arañas durante 40 segundos.|Hunt spiders for 40 seconds.|Chasse pendant 40 secondes.|اصطد العناكب 40 ثانية.",
    "Busca la salida dorada.|Find the golden exit.|Trouve la sortie dorée.|ابحث عن المخرج الذهبي.", "Solo tienes 5 destellos.|You only have 5 flashes.|Seulement 5 éclairs.|لديك 5 ومضات فقط.", "Llega a la meta dorada|Reach the golden goal|Atteins le but doré|صل إلى الهدف الذهبي", "antes que la luciérnaga azul.|before the blue firefly.|avant la luciole bleue.|قبل اليراعة الزرقاء.", "Libera 10 luciérnagas|Free 10 fireflies|Libère 10 lucioles|حرر 10 يراعات", "en 60 segundos.|in 60 seconds.|en 60 secondes.|في 60 ثانية.",
    "Enciende los 4 faroles a la vez.|Light all 4 lanterns at once.|Allume les 4 lanternes.|أشعل الفوانيس 4 معا.", "La polilla caerá: ¡tócala!|The moth will fall: touch it!|Le papillon tombe : touche-le !|ستسقط العثة: المسها!", "Esquiva sus ataques con el impulso.|Dodge attacks with your dash.|Esquive avec ton élan.|تفاد هجماتها بالاندفاع.", "Quédate junto a cada farol.|Stay next to each lantern.|Reste près de chaque lanterne.|ابق قرب كل فانوس.", "Enciende los 4 antes de que se|Light all 4 before they|Allume les 4 avant que|أشعل 4 قبل أن", "consuman y toca a la polilla.|burn out, then touch the moth.|tout brûle, puis touche.|تنطفئ ثم المس العثة.",
    "- Bonus -|- Bonus -|- Bonus -|- مكافأة -", "Juega la campaña para abrirlo|Play the campaign to unlock|Joue la campagne pour ouvrir|العب القصة لفتحها", "El bosque vuelve a brillar|The forest shines again|La forêt brille à nouveau|الغابة تضيء من جديد", "El polen carga tu destello|Pollen charges your flash|Le pollen charge ton éclair|اللقاح يشحن وميضك", "Ganó tu rival|Your rival won|Ton rival a gagné|فاز منافسك",
    "LA POLILLA LLEGA|THE MOTH ARRIVES|LE PAPILLON ARRIVE|العثة قادمة", "LA REINA DESPIERTA|THE QUEEN AWAKENS|LA REINE SE RÉVEILLE|الملكة تستيقظ", "al este|east|vers l est|شرقا", "al oeste|west|vers l ouest|غربا", "al sur|south|vers le sud|جنوبا", "al norte|north|vers le nord|شمالا", "Se acerca una tormenta...|A storm is coming...|Un orage approche...|عاصفة تقترب...", "¡Llueve! Tu luz se apaga|Rain! Your light goes out|Il pleut ! Lumière éteinte|مطر! ضوءك ينطفئ",
    "¡Ahora, tócala!|Now, touch it!|Vite, touche-le !|الآن المسها!", "Escondido: no recoges polen|Hidden: no pollen|Caché : pas de pollen|مختبئ: لا تجمع اللقاح", "Acércate y usa el destello|Get close and flash|Approche et utilise le éclair|اقترب واستخدم الوميض", "Las arañas se retiran...|The spiders retreat...|Les araignées reculent...|العناكب تنسحب..."]
    TRAD = {f.split("|")[0]: f.split("|")[1:] for f in FRASES}
    PATRONES = [
    (r"Nivel (\d+)/15", "Level {0}/15", "Niveau {0}/15", "المرحلة {0}/15"),
    (r"- Nivel (\d+) -", "- Level {0} -", "- Niveau {0} -", "- المرحلة {0} -"),
    (r"Nivel (\d+)", "Level {0}", "Niveau {0}", "المرحلة {0}"),
    (r"Sin vidas: vuelves al nivel (\d+)", "No lives: back to level {0}", "Perdu : retour au niveau {0}", "انتهت المحاولات: المرحلة {0}"),
    (r"Hiciste (\d+) puntos", "You scored {0}", "Tu as fait {0} points", "حصلت على {0} نقطة"),
    (r"Puntos\s+(\d+)", "Score  {0}", "Points  {0}", "النقاط {0}"),
    (r"Rescatadas (\d+)/2", "Rescued {0}/2", "Sauvées {0}/2", "تم إنقاذ {0}/2"),
    (r"(\d+) s\s+Destellos (\d+)", "{0} s   Flashes {1}", "{0} s   Éclairs {1}", "{0} ث   ومضات {1}"),
    (r"Bonus: (.+)", "Bonus: {0}", "Bonus : {0}", "مكافأة: {0}"),
    (r"¡Tormenta! Viento (.+)", "Storm! Wind {0}", "Orage ! Vent {0}", "عاصفة! الرياح {0}"),
    (r"<(\s+)(.+?)(\s+)>", "<{0}{1}{2}>", "<{0}{1}{2}>", "<{0}{1}{2}>")]
    FORMAS = dict(zip("ءآأؤإئابةتثجحخدذرزسشصضطظعغفقكلمنهوىي", zip(
        [0xFE80, 0xFE81, 0xFE83, 0xFE85, 0xFE87, 0xFE89, 0xFE8D, 0xFE8F, 0xFE93, 0xFE95, 0xFE99, 0xFE9D, 0xFEA1, 0xFEA5, 0xFEA9, 0xFEAB, 0xFEAD, 0xFEAF, 0xFEB1, 0xFEB5, 0xFEB9, 0xFEBD, 0xFEC1, 0xFEC5, 0xFEC9, 0xFECD, 0xFED1, 0xFED5, 0xFED9, 0xFEDD, 0xFEE1, 0xFEE5, 0xFEE9, 0xFEED, 0xFEEF, 0xFEF1],
        [1, 2, 2, 2, 2, 4, 2, 4, 2, 4, 4, 4, 4, 4, 2, 2, 2, 2, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 2, 2, 4])))
    fuente_ar, invertir_ar, cache_ar = None, True, {}
    _orden11 = orden
    def idioma(self):
        i = self.datos.get("idioma", "en")
        return i if i in self.IDIOMAS else "en"
    def tr(self, texto):
        import re
        i = self.IDIOMAS.index(self.idioma()) - 1
        if i < 0:
            return texto
        sale = texto
        if texto in self.TRAD:
            sale = self.TRAD[texto][i]
        else:
            for patron, *salidas in self.PATRONES:
                m = re.fullmatch(patron, texto)
                if m:
                    sale = salidas[i].format(*[self.tr(g) for g in m.groups()])
                    break
        if sale == texto:
            v = self.MINUS.get(texto.strip().lower())
            if v:
                sale = v[i]
        return sale
    def es_arabe(self, texto):
        return any("\u0600" <= c <= "\u06ff" for c in texto)
    def cargar_fuente_ar(self):
        import subprocess
        try:
            salida = subprocess.run(["fc-list", ":charset=fe8e feb5 fee0 fefb", "file"], capture_output=True, text=True).stdout
        except OSError:
            salida = ""
        rutas = sorted(r.strip().rstrip(":") for r in salida.splitlines())
        def nota(r):
            return (not any(k in r for k in ("Arabic", "Kufi", "Naskh")), "Regular" not in r, r)
        rutas.sort(key=nota)
        self.ruta_ar = str(FUENTE_AR) if FUENTE_AR.exists() else rutas[0] if rutas else pygame.font.match_font("dejavusans")
        self.fuente_ar = pygame.font.Font(self.ruta_ar, 11)
        a, b = chr(0xFE8D), chr(0xFEB5)
        sa = self.fuente_ar.render(a, True, (255, 255, 255))
        junto = self.fuente_ar.render(a + b, True, (255, 255, 255))
        ma = pygame.mask.from_surface(sa)
        def distancia(x):
            trozo = junto.subsurface((x, 0, sa.get_width(), junto.get_height()))
            m = pygame.mask.from_surface(trozo)
            return m.count() + ma.count() - 2 * m.overlap_area(ma, (0, 0))
        self.invertir_ar = distancia(0) <= distancia(junto.get_width() - sa.get_width())
        kufi = sorted((r for r in rutas if "Kufi" in r), key=lambda r: ("Regular" not in r, r))
        if kufi and not FUENTE_AR.exists():
            self.ruta_ar = kufi[0]
    def unir(self, palabra):
        f, sale, i, previo = self.FORMAS, [], 0, False
        ligas = {"آ": 0xFEF5, "أ": 0xFEF7, "إ": 0xFEF9, "ا": 0xFEFB}
        while i < len(palabra):
            c = palabra[i]
            sig = palabra[i + 1] if i + 1 < len(palabra) else ""
            if c == "ل" and sig in ligas:
                sale.append(chr(ligas[sig] + previo))
                previo, i = False, i + 2
                continue
            if c not in f:
                sale.append(c)
                previo, i = False, i + 1
                continue
            base, n = f[c]
            antes = previo and n > 1
            despues = n == 4 and sig in f and f[sig][1] > 1
            paso = 3 if antes and despues else 2 if despues else 1 if antes else 0
            sale.append(chr(base + paso))
            previo, i = despues, i + 1
        return "".join(sale[::-1] if self.invertir_ar else sale)
    def arabe(self, texto, color, escala, sombra):
        import re
        clave = (texto, tuple(color), escala, sombra)
        if clave in self.cache_ar:
            return self.cache_ar[clave]
        if self.fuente_ar is None:
            self.cargar_fuente_ar()
        f, trozos = self.fuente_ar, []
        partes = re.findall(r"[\u0600-\u06ff]+|[^\u0600-\u06ff ]+| +", texto)
        for t in partes[::-1]:
            if self.es_arabe(t):
                forma = self.unir(t)
                img = f.render(forma, True, color)
                s = pygame.Surface((img.get_width() + 1, 16), pygame.SRCALPHA)
                y = 12 - f.get_ascent()
                if sombra:
                    s.blit(f.render(forma, True, BORDE), (1, y + 1))
                s.blit(img, (0, y))
            else:
                t = t.translate(str.maketrans("<>", "><"))
                img = self.glifos(t, color, 1, sombra)
                s = pygame.Surface((img.get_width(), 16), pygame.SRCALPHA)
                s.blit(img, (0, 3))
            trozos.append(s)
        total = pygame.Surface((max(1, sum(t.get_width() for t in trozos)), 16), pygame.SRCALPHA)
        x = 0
        for t in trozos:
            total.blit(t, (x, 0))
            x += t.get_width()
        if escala > 1:
            total = pygame.transform.scale_by(total, escala)
        if len(self.cache_ar) > 400:
            self.cache_ar.clear()
        self.cache_ar[clave] = total
        return total
    def letras(self, texto, color=CREMA, escala=1, sombra=True):
        texto = self.tr(str(texto))
        if self.es_arabe(texto):
            return self.arabe(texto, color, escala, sombra)
        mayus = texto.upper()
        base = mayus.translate(str.maketrans("ÀÈÙÂÊÎÔÛÇ", "AEUAEIOUC"))
        if base == mayus:
            return self.glifos(texto, color, escala, sombra)
        s = self.glifos(base, color, 1, sombra).copy()
        for i, c in enumerate(mayus):
            if c in "ÀÈÙ":
                puntos = [(2, 0), (3, 1)]
            elif c in "ÂÊÎÔÛ":
                puntos = [(1, 1), (2, 0), (3, 1)]
            elif c == "Ç":
                puntos = [(2, 9), (3, 9)]
            else:
                continue
            for x, y in puntos:
                s.fill(color, (i * 6 + x, y, 1, 1))
        return pygame.transform.scale_by(s, escala) if escala > 1 else s
    def orden(self, cmd):
        if self.estado == "ajustes":
            vista = [0, 1, 2, 3, 4, 5, 8, 6, 7]
            if cmd in ("arriba", "abajo"):
                i = vista.index(self.opcion) + (1 if cmd == "abajo" else -1)
                self.opcion = vista[i % 9]
                return True
            if self.opcion == 8 and cmd in ("izq", "der", "ok"):
                i = self.IDIOMAS.index(self.idioma()) + (-1 if cmd == "izq" else 1)
                self.datos["idioma"] = self.IDIOMAS[i % 4]
                self.guardar()
                return True
        return self._orden11(cmd)
    def dibujar_ajustes(self):
        a = self.aj
        si = lambda v: "Sí" if v else "No"
        ancho, alto = self.TAMANOS[a["tamano"]]
        nombres = ["Español", "English", "Français", "العربية"]
        filas = [(0, "Pantalla completa", si(a["completa"])),
                 (1, "Tamaño de ventana", f"{ancho} x {alto}"),
                 (2, "Píxel exacto", si(a["exacto"])),
                 (3, "Temblor de pantalla", si(a["temblor"])),
                 (4, "Música", f"{a['musica'] * 10}%"),
                 (5, "Efectos", f"{a['efectos'] * 10}%"),
                 (8, "Idioma", nombres[self.IDIOMAS.index(self.idioma())]),
                 (6, "Controles", self.modo_tactil() if self.tactil else ">"), (7, "Volver", "")]
        filas = [f for f in filas if f[0] not in ((0, 1, 2, 3) if self.tactil else (2, 3))]
        if self.opcion not in [f[0] for f in filas]:
            self.opcion = filas[0][0]
        dx = self.cartel((70, 10, 340, 254))
        self.escribir("Ajustes", 17, (240, 255, 110), self.grande, 240 + dx)
        for i, (cual, nombre, valor) in enumerate(filas):
            y = (84 if self.tactil else 62) + i * 22
            self.opcion_ui((82 + dx, y, 316, 20), cual == self.opcion)
            self.texto_izq(nombre, 100 + dx, y + 5)
            if valor:
                texto = f"<  {valor}  >" if cual not in (6, 7) else valor
                self.escribir(texto, y + 5, (150, 230, 255), x=335 + dx)
        self.escribir("Izquierda / derecha para cambiar", 244, (215, 180, 135), x=240 + dx)
    # ---------- idiomas 2 ----------
    MAS = ["mover|move|bouger|تحرك", "luz|light|lumière|الضوء", "destello|flash|éclair|وميض", "¡destello!|flash!|éclair !|وميض!", "pausa|pause|pause|إيقاف", "correr|run|courir|اركض", "impulso|dash|élan|اندفاع", "atrás|back|retour|رجوع", "cambiar|change|changer|تغيير", "elegir|choose|choisir|اختيار", "cancelar|cancel|annuler|إلغاء", "seleccionar|select|choisir|اختيار", "empezar|start|commencer|ابدأ", "continuar|continue|continuer|متابعة", "saltar|skip|passer|تخط", "menú|menu|menu|القائمة", "listo|ready|prêt|جاهز", "¡listo!|ready!|prêt !|جاهز!"]
    MINUS = {f.split("|")[0].lower(): f.split("|")[1:] for f in FRASES + MAS}
    _orden12 = orden
    def orden(self, cmd):
        antes = self.idioma()
        sigue = self._orden12(cmd)
        if self.idioma() != antes:
            for k in dir(self):
                if "cache" in k or "icon" in k:
                    v = getattr(self, k)
                    if isinstance(v, dict):
                        v.clear()
        return sigue
    # ---------- arabe nitido ----------
    textos_hd, k_hd, cache_hd, fuentes_hd = [], 4.0, {}, {}
    INGLES = {"espacio": "Space", "izq": "Left", "der": "Right", "izquierda": "Left", "derecha": "Right", "arriba": "Up", "abajo": "Down", "flechas": "Arrows", "ver": "View", "shift d": "R Shift", "ctrl d": "R Ctrl"}
    _etiqueta13, _cartel13, _velo13 = etiqueta, cartel, velo
    def etiqueta(self, *args):
        nombre = self._etiqueta13(*args)
        return self.INGLES.get(str(nombre).lower(), nombre)
    def usa_hd(self, texto):
        return self.es_arabe(texto) and self.lienzo.get_size() == (ANCHO, ALTO)
    def anotar_hd(self, img, x, y):
        self.textos_hd.append([img, x, y, 1.0])
    def escala_de(self, f):
        return 2 if f is not None and f in (self.grande, getattr(self, "titulo", None)) else 1
    def escribir(self, texto, y, color=CREMA, f=None, x=PX, ancho=0):
        texto = self.tr(str(texto))
        arabe, en_hd = self.es_arabe(texto), self.usa_hd(texto)
        escala = self.escala_de(f)
        partes = self.lineas(texto, ancho) if ancho else [texto]
        for i, parte in enumerate(partes):
            fila_y = i * 12 - 3 if arabe else i * 10
            if en_hd:
                img = self.hd(parte, color, escala)
                self.anotar_hd(img, x - img.get_width() / self.k_hd / 2, y + fila_y * escala)
            else:
                img = self.letras(parte, color, escala)
                self.lienzo.blit(img, (int(x - img.get_width() / 2), int(y + fila_y * escala)))
        return len(partes)
    def texto_izq(self, texto, x, y, color=CREMA, f=None):
        texto = self.tr(str(texto))
        if self.usa_hd(texto):
            escala = self.escala_de(f)
            self.anotar_hd(self.hd(texto, color, escala), x, y - 3 * escala)
            return
        escala = 2 if f is not None and f is self.grande else 1
        if self.es_arabe(texto):
            y -= 3 * escala
        self.lienzo.blit(self.letras(texto, color, escala), (x, y))
    def fila(self, partes, y, color=CREMA, x=PX, izquierda=False):
        piezas = []
        for p in partes:
            if p.startswith("*"):
                img = self.icono(p[1:])
                piezas.append((img, img.get_width(), False))
            elif self.usa_hd(self.tr(p)):
                img = self.hd(self.tr(p), color, 1)
                piezas.append((img, img.get_width() / self.k_hd, True))
            else:
                img = self.letras(p, color)
                piezas.append((img, img.get_width(), False))
        total = sum(a for _, a, _ in piezas) + 3 * (len(piezas) - 1)
        hay_hd = any(h for _, _, h in piezas)
        px = x if izquierda else x - (total / 2 if hay_hd else total // 2)
        for img, ancho, es_hd in piezas:
            if es_hd:
                self.anotar_hd(img, px, y - 2)
            else:
                self.lienzo.blit(img, (px, y + 6 - img.get_height() // 2))
            px += ancho + 3
    def velo(self, *args, **kw):
        self._velo13(*args, **kw)
        for t in self.textos_hd:
            t[3] *= .3
    def pintar_hd(self, tam, ox, oy):
        for img, x, y, alfa in self.textos_hd:
            if alfa < 1:
                img = img.copy()
                img.set_alpha(int(255 * alfa))
            self.ventana.blit(img, (ox + round(x * self.k_hd), oy + round(y * self.k_hd)))
        self.textos_hd = []
        self.k_hd = tam[0] / ANCHO
    # ---------- arabe pixel ----------
    fuentes_px = {}
    def hd(self, texto, color, escala):
        import re
        p = max(1, round(self.k_hd * .75))
        clave = (texto, tuple(color), escala, p)
        if clave in self.cache_hd:
            return self.cache_hd[clave]
        if self.fuente_ar is None:
            self.cargar_fuente_ar()
        tam = max(14, round(12 * self.k_hd / p))
        if tam not in self.fuentes_px:
            self.fuentes_px[tam] = pygame.font.Font(self.ruta_ar, tam)
        f, trozos = self.fuentes_px[tam], []
        base = round(12 * self.k_hd / p)
        alto, clave_color = base + 9, (255, 0, 255)
        def nuevo(ancho):
            s = pygame.Surface((max(1, ancho), alto))
            s.fill(clave_color)
            s.set_colorkey(clave_color)
            return s
        for t in re.findall(r"[\u0600-\u06ff]+|[^\u0600-\u06ff ]+| +", texto)[::-1]:
            if t.isspace():
                trozo = nuevo(5 * len(t))
            elif self.es_arabe(t):
                forma = self.unir(t)
                img = f.render(forma, False, color)
                trozo = nuevo(img.get_width() + 1)
                y = base - f.get_ascent()
                trozo.blit(f.render(forma, False, BORDE), (1, y + 1))
                trozo.blit(img, (0, y))
            else:
                img = self.glifos(t.translate(str.maketrans("<>", "><")), color)
                trozo = nuevo(img.get_width())
                trozo.blit(img, (0, base - 9))
            trozos.append(trozo)
        total = nuevo(sum(t.get_width() for t in trozos))
        x = 0
        for t in trozos:
            total.blit(t, (x, 0))
            x += t.get_width()
        total = pygame.transform.scale_by(total, p * escala)
        total.set_colorkey(clave_color)
        if len(self.cache_hd) > 300:
            self.cache_hd.clear()
        self.cache_hd[clave] = total
        return total
    # ---------- resoluciones ----------
    _mostrar15, _ajustes15 = mostrar, orden_ajustes
    res_lista = False
    def mostrar(self):
        if not self.res_lista and "completa" in self.aj and "tamano" in self.aj:
            self.res_lista = True
            escritorio = pygame.display.get_desktop_sizes()[0]
            primera = "res" not in self.datos
            res = tuple(self.datos.get("res", escritorio))
            res = (min(res[0], 3840), min(res[1], 2160))
            if res not in self.TAMANOS:
                self.TAMANOS = sorted(self.TAMANOS + [res])
            self.aj["tamano"] = self.TAMANOS.index(res)
            self.datos["res"] = list(res)
            if primera:
                self.guardar()
            self.aplicar_video()
        self._mostrar15()
    modo_actual = None
    def modo_video(self, completa, tam):
        if "ANDROID_ARGUMENT" in os.environ:
            w, h = pygame.display.get_desktop_sizes()[0]
            ancho = int(ALTO * max(w, h) / min(w, h)) // 2 * 2
            return (ancho, ALTO), pygame.FULLSCREEN | pygame.SCALED
        if not completa:
            return (tam or (ANCHO * 3, ALTO * 3)), pygame.RESIZABLE
        mw, mh = pygame.display.get_desktop_sizes()[0]
        cabe = tam is not None and tam[0] <= mw and tam[1] <= mh and tuple(tam) != (mw, mh)
        return (tuple(tam) if cabe else (0, 0)), pygame.FULLSCREEN
    def aplicar_video(self):
        self.completa = self.aj["completa"]
        modo = self.modo_video(self.completa, self.TAMANOS[self.aj["tamano"]])
        if modo != self.modo_actual:
            self.modo_actual = modo
            self.ventana = pygame.display.set_mode(*modo)
        pygame.mouse.set_visible(not self.completa)
    def orden_ajustes(self, cmd, paso):
        fila = self.opcion
        self._ajustes15(cmd, paso)
        if fila == 1 and (paso or cmd == "ok"):
            self.datos["res"] = list(self.TAMANOS[self.aj["tamano"]])
            if self.aj["completa"]:
                self.aplicar_video()
            self.guardar()
    # ---------- ultrawide ----------
    lados = {}
    def pintar_lados(self, w, h, tam):
        margen = (w - tam[0]) // 2
        if margen < 8:
            return
        n = 1 if self.estado == "menu" else self.nivel
        k = max(1, round(h / 270))
        clave = (w, h, n)
        if clave not in self.lados:
            azar = random.Random(n)
            cw, ch = w // k + 1, h // k + 1
            muro, cielo = NIVELES[n - 1][1], NIVELES[n - 1][4]
            f = pygame.Surface((cw, ch))
            for y in range(ch):
                t = y / ch
                f.fill([int(c * (1 - t) + m * t * .6) for c, m in zip(cielo, muro)], (0, y, cw, 1))
            for i in range(cw * ch // 900):
                f.fill((200, 200, 230), (azar.randrange(cw), azar.randrange(ch * 2 // 3), 1, 1))
            for capa, alto, sombra in ((0, 90, .45), (1, 60, .22)):
                color = [int(m * sombra) for m in muro]
                x = -10
                while x < cw + 10:
                    a = alto + azar.randrange(-18, 30)
                    for j in range(0, a, 4):
                        medio = 2 + j * 16 // a
                        f.fill(color, (x - medio, ch - a + j, medio * 2, 4))
                    x += azar.randrange(14, 28)
            if len(self.lados) > 20:
                self.lados.clear()
            self.lados[clave] = pygame.transform.scale(f, (cw * k, ch * k))
        self.ventana.blit(self.lados[clave], (0, 0), (0, 0, w, h))
        azar = random.Random(99)
        for i in range(24):
            x = azar.randrange(max(1, margen - 8 * k))
            if i % 2:
                x = w - margen + 4 * k + x
            y = azar.randrange(h)
            x += int(math.sin(self.tiempo * .7 + i) * 3) * k
            y += int(math.cos(self.tiempo + i * 2) * 4) * k
            if math.sin(self.tiempo * 2 + i * 3) > -.4:
                self.ventana.fill((240, 255, 110), (x, y, k * 2, k * 2))
    # ---------- pantalla ancha ----------
    amplio, margen, desp, fondos_anchos = None, 0, 0, {}
    _mapa20, _panel20, _menu20, _fondo20 = dibujar_mapa, dibujar_panel, dibujar_menu, fondo_menu
    _velo20, _mostrar20, _musica20, _pintar20, _anotar20 = velo, mostrar, musica, pintar_hd, anotar_hd
    def vista(self, x):
        self.desp = x
        self.lienzo = self.amplio.subsurface((x, 0, ANCHO, ALTO))
    def medir(self, w, h):
        aw = ANCHO
        if w / h > 1.9:
            k = min(w / ANCHO, h / ALTO)
            if self.aj["exacto"] and k >= 1:
                k = int(k)
            aw = max(ANCHO, min(960, int(w / k) // 2 * 2))
        if self.amplio is None or self.amplio.get_width() != aw:
            self.amplio = pygame.Surface((aw, ALTO))
            self.margen = (aw - ANCHO) // 2
            self.vista(self.margen)
    def paisaje(self, cielo, color, luna):
        ancho = self.amplio.get_width()
        clave = (ancho, tuple(cielo), tuple(color), luna)
        if clave not in self.fondos_anchos:
            f = pygame.Surface((ancho, ALTO))
            for y in range(ALTO):
                f.fill([int(v * (1 - y / ALTO * .6)) for v in cielo], (0, y, ancho, 1))
            azar = random.Random(7)
            for i in range(ancho // 6):
                f.fill((200, 205, 235), (azar.randrange(ancho), azar.randrange(150), 1, 1))
            if luna:
                pygame.draw.circle(f, (235, 232, 200), (ancho - 60, 46), 22)
                pygame.draw.circle(f, [int(v * .85) for v in cielo], (ancho - 70, 40), 20)
            for base, sombra, alto in ((225, .35, 70), (250, .18, 90)):
                tono = [int(v * sombra) for v in color]
                for x in range(-10, ancho + 20, 24):
                    a = azar.randrange(alto // 2, alto)
                    for k in range(3):
                        py = base - a + k * a // 4
                        medio = 9 + k * 6
                        pygame.draw.polygon(f, tono, [(x, py), (x - medio, py + a // 2), (x + medio, py + a // 2)])
                    f.fill(tono, (x - 3, base - a // 3, 6, a))
                f.fill(tono, (0, base, ancho, ALTO - base))
            if len(self.fondos_anchos) > 40:
                self.fondos_anchos.clear()
            self.fondos_anchos[clave] = f
        return self.fondos_anchos[clave]
    def fondo_menu(self):
        if not self.margen:
            return self._fondo20()
        ancho, t, previo = self.amplio.get_width(), self.tiempo, self.lienzo
        self.amplio.blit(self.paisaje(NIVELES[self.sel - 1][4], (46, 84, 110), True), (0, 0))
        self.lienzo = self.amplio
        for i in range(ancho // 26):
            x = (i * 73 + t * (4 + i % 5)) % ancho
            y = 90 + (i * 47) % 170 + math.sin(t + i) * 7
            if math.sin(t * 2 + i * 1.7) > -.3:
                self.brillo(x, y, 6)
                self.amplio.fill((230, 255, 130), (int(x), int(y), 2, 2))
        self.lienzo = previo
    def dibujar_mapa(self):
        if not self.margen:
            return self._mapa20()
        dato = NIVELES[self.nivel - 1]
        self.amplio.blit(self.paisaje(dato[4], dato[1], False), (0, 0))
        self.vista(self.margen)
        if self.capa_mapa is None:
            self.capa_mapa = pygame.Surface((ANCHO, ALTO))
        previo, capa = self.lienzo, self.capa_mapa
        self.lienzo = capa
        self._mapa20()
        self.lienzo = previo
        lado = N * T
        previo.fill(BORDE, (MX - 2, MY - 2, lado + 4, lado + 4))
        previo.blit(capa, (MX, MY), (MX, MY, lado, lado))
    def dibujar_panel(self):
        if not self.margen:
            return self._panel20()
        capa = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        self.lienzo, self.desp = capa, self.margen * 2
        self._panel20()
        self.amplio.blit(capa, (self.margen * 2 + 270, 0), (270, 0, ANCHO - 270, ALTO))
        self.vista(self.margen)
    def dibujar_menu(self):
        if not self.margen or self.en_niveles or self.en_bonus or self.pide_dificultad:
            return self._menu20()
        self.fondo_menu()
        self.vista(self.margen)
        self.brillo(240, 45, 90, (35, 35, 12))
        self.logo(20)
        self.fila(["*ok", "aceptar"], 248, x=240)
        self.vista(0)
        for i, texto in enumerate(["Jugar", "Niveles", "Bonus", "Ajustes", "Salir"]):
            activo = i == self.opcion
            self.texto_izq(texto, 52 if activo else 46, 103 + i * 21, (255, 240, 130) if activo else (185, 190, 215))
        m = self.mosca_menu
        m[1] += (108 + self.opcion * 21 - m[1]) * .18
        self.brillo(m[0] + 30, m[1], 34, (45, 45, 15))
        self.bicho(m[0] + math.sin(self.tiempo * 4) * 2, m[1])
        self.vista(self.margen * 2)
        dx = self.cartel((318, 102, 134, 112))
        self.escribir("Récords", 111, (150, 230, 255), x=385 + dx)
        for i, r in enumerate(self.datos["records"][:5] or [0]):
            self.escribir(f"{i + 1}.  {r:05}", 128 + i * 15, x=385 + dx)
        self.vista(self.margen)
    def lados_oscuros(self, color, alfa, y, alto):
        capa = pygame.Surface((self.margen, alto))
        capa.fill(color)
        capa.set_alpha(alfa)
        for x in (0, self.margen + ANCHO):
            self.amplio.blit(capa, (x, y))
    def velo(self, alfa=150):
        self._velo20(alfa)
        if self.margen:
            self.lados_oscuros((4, 6, 18), alfa, 0, ALTO)
    def anotar_hd(self, img, x, y):
        self._anotar20(img, x + self.desp, y)
    def cartel(self, rect):
        dx = self._cartel13(rect)
        if self.lienzo.get_size() == (ANCHO, ALTO):
            r = pygame.Rect(rect).move(dx + self.desp, 0)
            self.textos_hd = [t for t in self.textos_hd if not r.collidepoint(t[1] + 2, t[2] + 8)]
        return dx
    def pintar_hd(self, tam, ox, oy):
        self._pintar20(tam, ox, oy)
        if self.amplio is not None:
            self.k_hd = tam[0] / self.amplio.get_width()
    def mostrar(self):
        f, iris = self.fx, 0
        if self.margen and f and self.estado in ("tarjeta", "juego"):
            if f["reina"] > 0:
                self.lados_oscuros((20, 0, 8), 215, 112, 46)
            if f["iris"] > 0:
                iris, f["iris"] = f["iris"], 0
                s = pygame.Surface(self.amplio.get_size())
                centro = (self.amplio.get_width() // 2, ALTO // 2)
                r = int((1 - iris / .9) ** 2 * centro[0] * 1.8) + 2
                pygame.draw.circle(s, (255, 0, 255), centro, r)
                pygame.draw.circle(s, (255, 225, 120), centro, r, 3)
                s.set_colorkey((255, 0, 255))
                self.amplio.blit(s, (0, 0))
        self._mostrar20()
        if iris:
            f["iris"] = iris
    def musica(self, n):
        if self.margen:
            self.amplio.fill(BORDE)
        self._musica20(n)
    # ---------- salir al ganar ----------
    salir_al_ganar = False
    _super_salir, _act_salir = superar, actualizar
    def superar(self):
        n = self.nivel
        if self.sigue or not (n > 15 or self.por_niveles):
            self._super_salir()
            return
        self.tocar("nivel")
        if n > 15:
            self.puntos += 500
        elif not DESBLOQUEAR_TODO:
            self.datos["desbloqueado"] = max(self.datos["desbloqueado"], min(15, n + 1))
            if n % 3 == 0:
                vistos = set(self.datos.get("bonus_vistos", []))
                self.datos["bonus_vistos"] = sorted(vistos | {15 + n // 3})
            self.guardar()
        self.salir_al_ganar = True
    def actualizar(self, *args):
        self._act_salir(*args)
        if self.salir_al_ganar:
            self.salir_al_ganar = False
            self.fin_poder()
            self.al_menu()

    # ---------- cinco vidas ----------
    _emp_vidas = empezar
    def empezar(self, n):
        self._emp_vidas(n)
        if not (self.duro and n <= 15):
            self.vidas = 5

    # ---------- intro ----------
    def intro(self):
        self.cargar_ajustes()
        self.mostrar()
        self.aplicar_video()
        mandos = [controller.Controller(i) for i in range(controller.get_count()) if controller.is_controller(i)]
        lz = pygame.Surface((ANCHO, ALTO))
        azar = random.Random(3)
        estrellas = [(azar.randrange(ANCHO), azar.randrange(ALTO), azar.random() * 6) for _ in range(70)]
        texto = self.letras("Exiro" + chr(39) + "s Team", (240, 255, 110), 3)
        ancho, alto = texto.get_size()
        x0, y0 = (ANCHO - ancho) // 2, (ALTO - alto) // 2
        reloj, t, sono = pygame.time.Clock(), 0.0, False
        saltar = [pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN, pygame.CONTROLLERBUTTONDOWN, pygame.QUIT]
        while t < 4.0:
            t += min(.05, reloj.tick(60) / 1000)
            pygame.event.pump()
            for e in pygame.event.get(saltar):
                if e.type == pygame.QUIT:
                    pygame.quit()
                    raise SystemExit
            lz.fill((7, 9, 24))
            for x, y, f in estrellas:
                v = int(110 + 70 * math.sin(t * 2 + f))
                lz.fill((v, v, v + 40), (x, y, 1, 1))
            paso = min(1.0, max(0.0, (t - .4) / 1.8))
            paso = paso * paso * (3 - 2 * paso)
            bx = -20 + (x0 + ancho + 34) * paso
            by = ALTO // 2 + math.sin(paso * math.pi * 3) * 26 * (1 - paso) + math.sin(t * 5) * 2
            visto = int(max(0, min(ancho, bx - x0)))
            previo, self.lienzo = self.lienzo, lz
            if visto:
                lz.blit(texto, (x0, y0), (0, 0, visto, alto))
            self.bicho(bx, by)
            self.lienzo = previo
            if paso >= 1:
                if not sono:
                    sono = True
                    self.tocar("rescate")
                largo = int(ancho * min(1.0, (t - 2.2) / .5))
                lz.fill((255, 190, 90), (ANCHO // 2 - largo // 2, y0 + alto + 5, largo, 2))
            luz = min(1.0, t / .4, max(0.0, (4.0 - t) / .5))
            lz.set_alpha(int(255 * luz))
            pantalla = pygame.display.get_surface()
            w, h = pantalla.get_size()
            k = min(w / ANCHO, h / ALTO)
            img = pygame.transform.scale(lz, (int(ANCHO * k), int(ALTO * k)))
            pantalla.fill((0, 0, 0))
            pantalla.blit(img, img.get_rect(center=(w // 2, h // 2)))
            pygame.display.flip()
        self.fundido = .5

    # ---------- arranque en pantalla completa ----------
    def ventana_inicial(self):
        try:
            aj = json.loads(GUARDADO.read_text()).get("ajustes", {})
        except (OSError, ValueError):
            aj = {}
        completa, n = aj.get("completa", True), aj.get("tamano")
        valido = n is not None and 0 <= n < len(self.TAMANOS)
        tam = self.TAMANOS[n] if valido else None
        self.modo_actual = self.modo_video(completa, tam)
        pygame.mouse.set_visible(not completa)
        return pygame.display.set_mode(*self.modo_actual)

    # ---------- texto de carga ----------
    TRAD["Cargando..."] = ["Loading...", "Chargement...", "جار التحميل..."]

    # ---------- controles tactiles ----------
    TRAD["Deslizar"] = ["Swipe", "Glisser", "السحب"]
    TRAD["Cruceta"] = ["D-pad", "Croix", "الأسهم"]
    tactil = "ANDROID_ARGUMENT" in os.environ or "TOUCH" in os.environ
    dedos, rects, rects_nuevos, botones_px = {}, [], [], {}
    tdir, zona = (0, 0), (0, 0, 1.0)
    DIBUJOS = {
        "arriba": "............ ............ .....##..... ....####.... ...######... ..########.. .##########. ............",
        "abajo": "............ ............ .##########. ..########.. ...######... ....####.... .....##..... ............",
        "izq": ".......#.... ......##.... .....###.... ....####.... ....####.... .....###.... ......##.... .......#....",
        "der": "....#....... ....##...... ....###..... ....####.... ....####.... ....###..... ....##...... ....#.......",
        "dash": ".##...##.... ..##...##... ...##...##.. ....##...##. ....##...##. ...##...##.. ..##...##... .##...##....",
        "destello": ".....##..... .#...##...#. ..#......#.. ....####.... ##.######.## ....####.... ..#..##..#.. .#...##...#.",
        "luz": "....####.... ...######... ..########.. ..########.. ...######... ....####.... ....#..#.... ....####....",
        "pausa": "..###..###.. ..###..###.. ..###..###.. ..###..###.. ..###..###.. ..###..###.. ..###..###.. ..###..###..",
        "atras": "....#....... ...##....... ..########.. .#########.. ..########.. ...##....... ....#....... ............",
    }
    _pintar_t, _leer_t, _libre_t, _opcion_t, _orden_t = pintar_hd, leer_mando, direccion_libre, opcion_ui, orden
    def modo_tactil(self):
        return "Cruceta" if self.aj.get("tactil") == "cruceta" else "Deslizar"
    def orden(self, cmd):
        if self.tactil and self.estado == "ajustes" and self.opcion == 6 and cmd in ("izq", "der", "ok"):
            self.aj["tactil"] = "deslizar" if self.aj.get("tactil") == "cruceta" else "cruceta"
            self.guardar()
            return True
        r = self._orden_t(cmd)
        if self.tactil and self.estado == "ajustes" and self.opcion in (0, 1):
            self.opcion = 7 if cmd == "arriba" else 2
        return r
    def opcion_ui(self, rect, activo):
        self.rects_nuevos.append(pygame.Rect(rect).move(self.desp, 0))
        self._opcion_t(rect, activo)
    def leer_mando(self):
        self._leer_t()
        if "dash" in self.dedos.values() or (self.tactil and self.susto > 0):
            self.corre = True
    def direccion_libre(self):
        return self.tdir if self.tdir != (0, 0) else self._libre_t()
    _fila_t, _icono_t = fila, icono
    def fila(self, *a, **k):
        if not self.tactil:
            return self._fila_t(*a, **k)
    def icono(self, *a, **k):
        if not self.tactil:
            return self._icono_t(*a, **k)
        return pygame.Surface((1, 1), pygame.SRCALPHA)
    def zonas(self):
        w, h = self.ventana.get_size()
        b, m = int(h * .13), int(h * .03)
        ox, oy, e = self.zona
        d = getattr(self, "margen", 0) * 2
        def panel(x, y, l):
            return pygame.Rect(int(ox + (x + d) * e), int(oy + y * e), int(l * e), int(l * e))
        z = {}
        if self.estado == "juego":
            z["pausa"] = panel(451, 6, 23)
            z["luz"] = panel(316, 224, 42)
            z["destello"] = panel(370, 224, 42)
            z["dash"] = panel(424, 224, 42)
            if self.aj.get("tactil") == "cruceta":
                for nom, x, y in (("arriba", 1, 3), ("izq", 0, 2), ("der", 2, 2), ("abajo", 1, 1)):
                    z[nom] = pygame.Rect(m + x * b, h - m - y * b, b, b)
        elif self.estado != "menu" or self.en_niveles or self.en_bonus or self.pide_dificultad:
            z["atras"] = pygame.Rect(w - m - b * 3 // 4, m, b * 3 // 4, b * 3 // 4)
        return z
    def boton_px(self, nom, lado, activo):
        clave = (nom, lado, activo)
        if clave not in self.botones_px:
            s = pygame.Surface((16, 16), pygame.SRCALPHA)
            borde = (255, 225, 120, 190) if activo else (200, 205, 235, 120)
            s.fill(borde, (2, 0, 12, 16))
            s.fill(borde, (0, 2, 16, 12))
            s.fill(borde, (1, 1, 14, 14))
            dentro = (90, 70, 30, 150) if activo else (15, 18, 45, 85)
            s.fill(dentro, (2, 1, 12, 14))
            s.fill(dentro, (1, 2, 14, 12))
            for y, linea in enumerate(self.DIBUJOS[nom].split()):
                for x, c in enumerate(linea):
                    if c == "#":
                        s.fill((240, 255, 130, 200), (x + 2, y + 4, 1, 1))
            self.botones_px[clave] = pygame.transform.scale(s, (lado, lado))
        return self.botones_px[clave]
    def pintar_hd(self, tam, ox, oy):
        aw = ANCHO if self.amplio is None else self.amplio.get_width()
        self._pintar_t(tam, ox, oy)
        self.zona = (ox, oy, tam[0] / aw)
        self.rects, self.rects_nuevos = self.rects_nuevos, []
        if not self.tactil or not hasattr(self, "opcion"):
            return
        if "ANDROID_ARGUMENT" not in os.environ:
            pygame.mouse.set_visible(True)
        if self.estado != "juego":
            self.tdir = (0, 0)
        for nom, r in self.zonas().items():
            activo = nom in self.dedos.values()
            if nom in ("arriba", "abajo", "izq", "der"):
                activo = self.tdir == self.VECTORES[nom]
            trozo = pygame.Surface(r.size, 0, 24)
            trozo.blit(self.ventana, (0, 0), r)
            trozo.blit(self.boton_px(nom, r.w, activo), (0, 0))
            self.ventana.blit(trozo, r)
    def toque(self, e):
        if e.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
            w, h = self.ventana.get_size()
            dedo, pos = e.finger_id, (e.x * w, e.y * h)
        elif "ANDROID_ARGUMENT" in os.environ or getattr(e, "touch", False):
            return True
        else:
            dedo, pos = "raton", e.pos
            if e.type != pygame.MOUSEMOTION and e.button != 1:
                return True
        if e.type in (pygame.FINGERUP, pygame.MOUSEBUTTONUP):
            if self.dedos.pop(dedo, None) in ("cruz", "desliza"):
                self.tdir = (0, 0)
            return True
        if e.type in (pygame.FINGERMOTION, pygame.MOUSEMOTION):
            papel = self.dedos.get(dedo)
            if papel == "cruz":
                self.cruz(pos)
            elif papel == "desliza":
                dx, dy = pos[0] - self.ancla[0], pos[1] - self.ancla[1]
                if max(abs(dx), abs(dy)) > self.ventana.get_height() * .025 and max(abs(dx), abs(dy)) > min(abs(dx), abs(dy)) * 1.25:
                    self.ancla = pos
                    self.girar((1 if dx > 0 else -1, 0) if abs(dx) > abs(dy) else (0, 1 if dy > 0 else -1))
            return True
        self.con_mando = False
        z = self.zonas()
        if "izq" in z and pygame.Rect(z["izq"].x, z["arriba"].y, z["izq"].w * 3, z["izq"].w * 3).collidepoint(pos):
            self.dedos[dedo] = "cruz"
            self.cruz(pos)
            return True
        for nom, r in z.items():
            extra = r.w // 2 if nom in ("pausa", "atras") else r.w // 6
            if r.inflate(extra, extra).collidepoint(pos):
                if nom in ("arriba", "abajo", "izq", "der"):
                    self.dedos[dedo] = "cruz"
                    self.cruz(pos)
                    return True
                self.dedos[dedo] = nom
                if nom == "atras":
                    return self.orden("atras")
                self.accion(nom)
                return True
        if self.estado == "juego":
            if self.aj.get("tactil") != "cruceta":
                self.dedos[dedo], self.ancla = "desliza", pos
            return True
        self.dedos[dedo] = "otro"
        return self.tocar_menu((pos[0] - self.zona[0]) / self.zona[2], (pos[1] - self.zona[1]) / self.zona[2])
    def girar(self, v):
        self.quiero, self.tdir = v, v
    def cruz(self, pos):
        z = self.zonas()
        if "izq" not in z:
            return
        cx, cy = z["arriba"].centerx, z["izq"].centery
        dx, dy = pos[0] - cx, pos[1] - cy
        if max(abs(dx), abs(dy)) > z["izq"].w * .25:
            self.girar((1 if dx > 0 else -1, 0) if abs(dx) > abs(dy) else (0, 1 if dy > 0 else -1))
    def tocar_menu(self, x, y):
        if self.estado == "menu" and (self.en_niveles or self.en_bonus) and not self.pide_dificultad:
            if not self.rects:
                return True
            volver = self.rects[-1]
            total = 5 if self.en_bonus else 15
            if volver.collidepoint(x, y):
                self.opcion = total
                return self.orden("ok")
            bx = x - (volver.x - 34)
            for i in range(total):
                if self.en_bonus:
                    r = pygame.Rect(20, 48 + i * 36, 144, 32)
                else:
                    r = pygame.Rect(22 + i % 3 * 49, 48 + i // 3 * 36, 45, 32)
                if r.collidepoint(bx, y):
                    if self.opcion == i:
                        return self.orden("ok")
                    self.opcion = i
                    if not self.en_bonus:
                        self.sel = i + 1
            return True
        if self.estado == "menu" and not (self.en_niveles or self.en_bonus or self.pide_dificultad):
            i = int((y - 100) // 21)
            if 30 <= x <= 230 and 0 <= i < 5:
                self.opcion = i
                return self.orden("ok")
            return True
        for j, r in enumerate(self.rects):
            if not r.collidepoint(x, y):
                continue
            if self.estado == "ajustes":
                orden_filas = [4, 5, 8, 6, 7]
                self.opcion = orden_filas[j % 5]
                if self.opcion in (6, 7):
                    return self.orden("ok")
                return self.orden("izq" if x < r.centerx else "der")
            if self.pide_dificultad:
                self.eleccion = j
            else:
                self.opcion = j
            return self.orden("ok")
        if self.estado in ("tarjeta", "victoria") or (self.estado == "pausa" and not self.rects):
            return self.orden("ok")
        return True

    # ---------- ajustes reducidos ----------
    _orden_z = orden
    def orden(self, cmd):
        if self.estado == "ajustes" and cmd in ("arriba", "abajo"):
            filas = [4, 5, 8, 6, 7] if self.tactil else [0, 1, 4, 5, 8, 6, 7]
            i = filas.index(self.opcion) if self.opcion in filas else 0
            self.opcion = filas[(i + (1 if cmd == "abajo" else -1)) % len(filas)]
            return True
        return self._orden_z(cmd)

    # ---------- contador fps ----------
    _pintar_f, marcas, trabajo = pintar_hd, [], 0
    def pintar_hd(self, tam, ox, oy):
        self._pintar_f(tam, ox, oy)
        if "ANDROID_ARGUMENT" in os.environ:
            ahora = pygame.time.get_ticks()
            self.marcas = [t for t in self.marcas if ahora - t < 1000] + [ahora]
            w, h = self.ventana.get_size()
            texto = f"{len(self.marcas)} FPS  {self.trabajo} ms  {w}x{h}"
            self.ventana.blit(self.fuente.render(texto, False, (255, 255, 255), (0, 0, 0)), (w // 3, 0))

    # ---------- medidor ----------
    partes = {}
    def _crono(nombre, f):
        def envuelta(*a, **k):
            reloj = __import__("time").perf_counter
            t = reloj()
            r = f(*a, **k)
            Juego.partes[nombre] = Juego.partes.get(nombre, 0) * .9 + (reloj() - t) * 100
            return r
        return envuelta
    actualizar = _crono("logica", actualizar)
    dibujar_mapa = _crono("mapa", dibujar_mapa)
    dibujar_panel = _crono("panel", dibujar_panel)
    dibujar_menu = _crono("menu", dibujar_menu)
    mostrar = _crono("mostrar", mostrar)
    pintar_hd = _crono("hd", pintar_hd)
    pygame.display.flip = _crono("flip", pygame.display.flip)
    _pintar_m = pintar_hd
    def pintar_hd(self, tam, ox, oy):
        self._pintar_m(tam, ox, oy)
        if self.tactil:
            texto = "  ".join(f"{n} {v:.1f}" for n, v in self.partes.items())
            self.ventana.blit(self.fuente.render(texto, False, (255, 255, 0), (0, 0, 0)), (10, 20))

    # ---------- panel en cache ----------
    capa_mapa, clave_panel, hora_panel = None, None, 0
    _panel_c = dibujar_panel
    def dibujar_panel(self):
        if not self.margen or "ANDROID_ARGUMENT" not in os.environ:
            return self._panel_c()
        ahora = pygame.time.get_ticks()
        clave = (self.nivel, self.estado, self.vidas, self.rescatadas, self.margen)
        x = self.margen * 2 + 270
        if clave != self.clave_panel or ahora - self.hora_panel >= 125:
            n = len(self.textos_hd)
            self._panel_c()
            self.clave_panel, self.hora_panel = clave, ahora
            self.foto_panel = self.amplio.subsurface((x, 0, ANCHO - 270, ALTO)).copy()
            self.textos_panel = [list(t) for t in self.textos_hd[n:]]
        else:
            self.amplio.blit(self.foto_panel, (x, 0))
            self.textos_hd.extend([list(t) for t in self.textos_panel])
            self.vista(self.margen)

    # ---------- bucle ----------
    def correr(self):
        self.chica = pygame.font.Font(None, 17)
        self.titulo = pygame.font.Font(None, 52)
        self.opcion, self.volver, self.captura = 0, "menu", None
        self.cargar_ajustes()
        self.aplicar_video()
        reloj = pygame.time.Clock()
        activo = True
        while activo:
            dt = min(reloj.tick(60) / 1000, .05)
            self.trabajo = reloj.get_rawtime()
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    activo = False
                elif self.tactil and e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP, pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
                    activo = self.toque(e) and activo
                elif e.type == pygame.KEYDOWN:
                    self.con_mando = False
                    activo = self.tecla(e.key) and activo
                elif e.type == pygame.CONTROLLERBUTTONDOWN:
                    self.con_mando = True
                    activo = self.boton(e.button) and activo
                elif e.type == pygame.CONTROLLERDEVICEADDED:
                    m = controller.Controller(e.device_index)
                    self.mandos[m.as_joystick().get_instance_id()] = m
                elif e.type == pygame.CONTROLLERDEVICEREMOVED:
                    self.mandos.pop(e.instance_id, None)
                    self.con_mando = False
            self.leer_mando()
            self.aplicar_volumen()
            en_ajustes = self.estado in ("ajustes", "controles")
            congelado = self.estado == "pausa" or (en_ajustes and self.volver == "pausa")
            if not congelado:
                self.tiempo += dt
                self.sacudida = max(0.0, self.sacudida - dt)
                self.fundido = max(0.0, self.fundido - dt)
                self.lectura = max(0.0, self.lectura - dt)
                if self.estado not in ("menu", "ajustes", "controles"):
                    self.destello = max(0.0, self.destello - dt)
                for p in self.particulas:
                    p[0] += p[2] * dt
                    p[1] += p[3] * dt
                    p[4] -= dt
                self.particulas[:] = [p for p in self.particulas if p[4] > 0]
                for texto in self.textos:
                    texto[1] -= 14 * dt
                    texto[3] -= dt
                self.textos[:] = [x for x in self.textos if x[3] > 0]
            if self.estado == "juego":
                self.actualizar(dt)
            if self.estado == "menu":
                self.dibujar_menu()
            elif self.estado in ("ajustes", "controles"):
                self.fondo_menu()
                if self.estado == "ajustes":
                    self.dibujar_ajustes()
                else:
                    self.dibujar_controles()
            else:
                self.dibujar_mapa()
                self.dibujar_panel()
                if self.estado == "tarjeta":
                    self.dibujar_tarjeta()
                elif self.estado == "pausa":
                    self.dibujar_pausa()
                elif self.estado == "victoria":
                    self.dibujar_victoria()
            if self.fundido > 0:
                self.velo(int(min(255, 510 * self.fundido)))
            self.mostrar()
        self.anotar()
        self.guardar()
        pygame.quit()


if __name__ == "__main__":
    crear_lanzador(); j = Juego(); j.intro(); j.correr()