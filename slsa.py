"""
Qualquer foto desenhada com Python Turtle  -  SEM INSTALAR NADA  (auto-ajuste ao seu PC)
----------------------------------------------------------------------------------------
Usa so o que ja vem com o Python (turtle + tkinter). Nao precisa de pip.

O QUE ELE FAZ SOZINHO
  1) Descobre o seu PC: sistema, nucleos do processador, memoria RAM e versao do Python.
  2) Faz um mini-teste de velocidade REAL (desenha alguns milhares de pontos de teste
     na propria janela e cronometra). Isso mede melhor que qualquer ficha tecnica.
  3) Calcula o maior nivel de detalhe que o seu PC consegue desenhar dentro do tempo
     ALVO_SEGUNDOS e escolhe LARGURA e TRACOS automaticamente.
  4) Desenha em "fatias" curtas, sem travar a janela, e ajusta o tamanho da fatia
     conforme o PC responde. O titulo da janela mostra progresso e tempo restante.

Limitacao: so le fotos em PNG ou GIF (o tkinter nao abre JPG).
Se a sua foto for .jpg, converta antes (Paint -> Arquivo -> Salvar como -> PNG).

Como usar:
       python turtle_foto_sem_instalar.py minha_foto.png    <- passando o nome
       python turtle_foto_sem_instalar.py                   <- abre janela para escolher
       (ou escreva o nome na variavel FOTO logo abaixo)
"""
import math
import os
import platform
import random
import sys
import time
import tkinter
import turtle

# ---------------- configuracoes que voce pode mudar ----------------
FOTO = ""             # ex.: "gato.png"  (deixe vazio para escolher na janela)
ALVO_SEGUNDOS = 40    # tempo maximo que voce aceita esperar. Maior = mais detalhe. 0 = sem limite (detalhe maximo)
LARGURA = "auto"      # "auto" = o programa escolhe pelo seu PC | ou um numero fixo, ex.: 224
TRACOS = "auto"       # "auto" ou um numero fixo (0 = sem pelos, 0.28 = textura boa, 0.5 = bem texturizado)
FATIA_MS = 30         # tempo minimo de trabalho por fatia (o programa aumenta sozinho se o PC for lento)
JANELA = (960, 720)
# --------------------------------------------------------------------

# detalhes possiveis, do melhor para o mais simples: (pixels no lado maior, tracos por pixel)
CANDIDATOS = [(512, .28), (448, .28), (384, .28), (320, .28), (256, .28), (224, .28),
              (192, .22), (160, .16), (128, .10), (100, 0.0)]


def ram_gb():
    """Memoria RAM total em GB (None se nao conseguir descobrir)."""
    try:
        if sys.platform.startswith("win"):
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.ullTotalPhys / 2 ** 30
        if sys.platform == "darwin":
            import subprocess
            return int(subprocess.check_output(["sysctl", "-n", "hw.memsize"])) / 2 ** 30
        with open("/proc/meminfo") as f:
            return int(f.readline().split()[1]) / 2 ** 20
    except Exception:
        return None


def escolher_foto():
    if len(sys.argv) > 1:
        return sys.argv[1]
    if FOTO:
        return FOTO
    from tkinter import filedialog
    root = tkinter.Tk()
    root.withdraw()
    caminho = filedialog.askopenfilename(
        title="Escolha a foto (PNG ou GIF)",
        filetypes=[("Imagens PNG/GIF", "*.png *.gif"), ("Todos", "*.*")])
    root.destroy()
    return caminho


caminho = escolher_foto()
if not caminho or not os.path.exists(caminho):
    sys.exit("Foto nao encontrada: %r\nUse: python turtle_foto_sem_instalar.py minha_foto.png" % caminho)

WIN_W, WIN_H = JANELA
screen = turtle.Screen()
screen.setup(WIN_W, WIN_H)
screen.colormode(255)
screen.bgcolor(20, 20, 20)
screen.tracer(0)
screen.title("Abrindo a foto...")

# ---- abre a foto com o proprio tkinter (sem Pillow) ----
try:
    foto = tkinter.PhotoImage(master=screen.getcanvas(), file=caminho)
except tkinter.TclError:
    screen.bye()
    sys.exit("O tkinter nao conseguiu abrir %r.\n"
             "Ele so le PNG e GIF. Converta sua foto para PNG (Paint -> Salvar como -> PNG)." % caminho)
w0, h0 = foto.width(), foto.height()


def ler(x, y):
    v = foto.get(x, y)
    if isinstance(v, str):
        v = tuple(int(i) for i in v.split())
    try:
        if foto.transparency_get(x, y):          # PNG transparente -> branco
            return 255, 255, 255
    except Exception:
        pass
    return v[0], v[1], v[2]


def nova_tartaruga():
    t = turtle.Turtle(visible=False)
    t.hideturtle()
    t.penup()
    t.setundobuffer(None)       # nao guarda historico: mais leve e mais rapido
    return t


# =====================================================================
# 1) DESCOBRE O PC E MEDE A VELOCIDADE REAL
# =====================================================================
nucleos = os.cpu_count() or 1
ram = ram_gb()
info_pc = "%s | %d nucleos | %s | Python %s" % (
    platform.system() + " " + platform.release(), nucleos,
    ("%.1f GB RAM" % ram) if ram else "RAM ?", platform.python_version())
print("PC detectado:", info_pc)
screen.title("Analisando o seu PC...")

teste = nova_tartaruga()
teste.color(200, 200, 200)
teste.goto(0, 0)
teste.write("Analisando o seu PC...", align="center", font=("Arial", 18, "normal"))
screen.update()
teste.clear()


def medir():
    """Devolve (t_ponto, t_traco, t_busca, t_leitura) em segundos por operacao."""
    N = 900
    cor = [(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)) for _ in range(64)]
    # pontos (inclui o custo de a tela redesenhar)
    t0 = time.perf_counter()
    for i in range(N):
        teste.goto(random.randint(-400, 400), random.randint(-300, 300))
        teste.dot(8, cor[i % 64])
    screen.update()
    t_ponto = (time.perf_counter() - t0) / N
    teste.clear()
    screen.update()
    # tracos
    M = 400
    t0 = time.perf_counter()
    for i in range(M):
        teste.goto(random.randint(-400, 400), random.randint(-300, 300))
        teste.pencolor(cor[i % 64])
        teste.pendown()
        teste.goto(random.randint(-400, 400), random.randint(-300, 300))
        teste.penup()
    screen.update()
    t_traco = (time.perf_counter() - t0) / M
    teste.clear()
    screen.update()
    # leitura de um pixel "cru" em Python (peso da conta de media de cor)
    buf = bytearray(random.getrandbits(8) for _ in range(3 * 64 * 64))
    K = 60000
    t0 = time.perf_counter()
    s = 0
    for i in range(K):
        j = (i % 4000) * 3
        s += buf[j] + buf[j + 1] + buf[j + 2]
    t_busca = (time.perf_counter() - t0) / K
    # leitura de um pixel da foto pelo tkinter
    P = 300
    t0 = time.perf_counter()
    for i in range(P):
        ler(random.randrange(w0), random.randrange(h0))
    t_leitura = (time.perf_counter() - t0) / P
    return t_ponto, t_traco, t_busca, t_leitura


t_ponto, t_traco, t_busca, t_leitura = medir()
print("Velocidade medida: %d pontos/s | %d tracos/s" % (1 / t_ponto, 1 / t_traco))

# =====================================================================
# 2) ESCOLHE O MAIOR DETALHE QUE CABE NO TEMPO
# =====================================================================
RAIOS = (2, 1, 0)       # raio da media de cor de cada camada
PASSOS = (3, 2, 1)      # passo de cada camada (em pixels da foto)


def plano(L, tracos):
    """Geometria + custo estimado (s) para desenhar com LARGURA L."""
    f1 = max(1, max(w0, h0) // (L * 2))
    w1, h1 = -(-w0 // f1), -(-h0 // f1)
    f2 = max(1, round(max(w1, h1) / L))
    iw, ih = max(1, w1 // f2), max(1, h1 // f2)
    c_linha = iw * (f2 * f2) * t_leitura                         # custo de ler uma linha da foto
    c_camada = [(ih // p + 1) * (iw // p + 1) for p in PASSOS]  # n de pontos por camada
    c_item = [t_ponto + ((2 * r + 1) ** 2 + 2) * t_busca * 4 for r in RAIOS]
    n_tracos = int(iw * ih * tracos)
    c_tr = t_traco + 6 * t_busca * 4
    custo = ih * c_linha + sum(n * c for n, c in zip(c_camada, c_item)) + n_tracos * c_tr
    return dict(f1=f1, f2=f2, iw=iw, ih=ih, c_linha=c_linha, c_item=c_item, c_tr=c_tr,
                n_tracos=n_tracos, n_camada=c_camada, custo=custo * 1.35)   # 1.35 = folga (a tela fica mais lenta com o tempo)


dim = max(w0, h0)
lista = [c for c in CANDIDATOS if c[0] < dim]       # nao adianta pedir mais detalhe do que a foto tem
if dim <= CANDIDATOS[0][0]:
    lista.insert(0, (dim, .28))                     # resolucao original da foto
if ram is not None and ram < 3:
    lista = [c for c in lista if c[0] <= 256] or lista[-1:]   # PC com pouca memoria: nao exagera

if LARGURA != "auto":
    escolhido = (int(LARGURA), .28 if TRACOS == "auto" else float(TRACOS))
else:
    escolhido = lista[-1]
    for L, tr in lista:
        if TRACOS != "auto":
            tr = float(TRACOS)
        if ALVO_SEGUNDOS == 0 or plano(L, tr)["custo"] <= ALVO_SEGUNDOS:
            escolhido = (L, tr)
            break
if TRACOS != "auto":
    escolhido = (escolhido[0], float(TRACOS))

L_FINAL, TRACOS_FINAL = escolhido
P = plano(L_FINAL, TRACOS_FINAL)
print("Escolhido: LARGURA=%d, TRACOS=%.2f  ->  previsao ~%d s" % (L_FINAL, TRACOS_FINAL, P["custo"]))

# =====================================================================
# 3) PREPARA A FOTO E DESENHA EM FATIAS
# =====================================================================
if P["f1"] > 1:
    foto = foto.subsample(P["f1"], P["f1"])
w1, h1 = foto.width(), foto.height()
f2, IMG_W, IMG_H = P["f2"], P["iw"], P["ih"]
pixels = bytearray(IMG_W * IMG_H * 3)

SCALE = min((WIN_W - 20) / IMG_W, (WIN_H - 20) / IMG_H)
OX = -IMG_W * SCALE / 2
OY = IMG_H * SCALE / 2
CAMADAS = [(3, SCALE * 4.8 + 2, 2),     # manchas grandes
           (2, SCALE * 2.6 + 2, 1),     # pinceladas medias
           (1, SCALE * 1.45 + 2, 0)]    # um ponto por pixel (detalhes)


def px(x, y):
    x = min(IMG_W - 1, max(0, int(x)))
    y = min(IMG_H - 1, max(0, int(y)))
    i = (y * IMG_W + x) * 3
    return pixels[i], pixels[i + 1], pixels[i + 2]


def avg(x, y, r):
    tr = tg = tb = n = 0
    for yy in range(int(y - r), int(y + r) + 1):
        for xx in range(int(x - r), int(x + r) + 1):
            c = px(xx, yy)
            tr += c[0]; tg += c[1]; tb += c[2]; n += 1
    return tr // n, tg // n, tb // n


def lum(c):
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


CUSTO_TOTAL = max(1e-9, P["custo"] / 1.35)
feito = 0.0      # custo (em segundos estimados) ja concluido


def desenhar():
    """Gerador: cada 'yield' e um ponto onde o programa pode pausar e devolver a janela."""
    global feito
    random.seed(3)

    # 0) le a foto (linha por linha)
    for j in range(IMG_H):
        for i in range(IMG_W):
            tr = tg = tb = n = 0
            for yy in range(j * f2, min(h1, j * f2 + f2)):
                for xx in range(i * f2, min(w1, i * f2 + f2)):
                    r, g, b = ler(xx, yy)
                    tr += r; tg += g; tb += b; n += 1
            k = (j * IMG_W + i) * 3
            pixels[k:k + 3] = bytes((tr // n, tg // n, tb // n))
        feito += P["c_linha"]
        yield

    # 1-3) camadas, das manchas grandes aos detalhes
    anterior = None
    for (passo, tamanho, raio), c_item in zip(CAMADAS, P["c_item"]):
        t = nova_tartaruga()
        celulas = [(x, y) for y in range(0, IMG_H + 1, passo) for x in range(0, IMG_W + 1, passo)]
        random.shuffle(celulas)
        for x, y in celulas:
            t.goto(OX + (x + .5) * SCALE, OY - (y + .5) * SCALE)
            t.dot(tamanho, avg(x, y, raio) if raio else px(x, y))
            feito += c_item
            yield
        if anterior is not None:
            anterior.clear()        # a camada anterior ficou toda coberta: apaga para aliviar a tela
        anterior = t

    # 4) tracos finos na direcao das "fibras" (textura de pelo, grama, cabelo...)
    t = nova_tartaruga()
    for _ in range(P["n_tracos"]):
        x, y = random.uniform(1, IMG_W - 2), random.uniform(1, IMG_H - 2)
        gx = lum(px(x + 1, y)) - lum(px(x - 1, y))
        gy = lum(px(x, y + 1)) - lum(px(x, y - 1))
        if abs(gx) + abs(gy) < 6:
            ang = random.uniform(0, 360)
        else:
            ang = math.degrees(math.atan2(-gx, gy)) + random.uniform(-20, 20)
        j = random.randint(-8, 8)
        c = tuple(max(0, min(255, v + j)) for v in px(x, y))
        comp = random.uniform(.7, 1.9) * SCALE
        sx, sy = OX + x * SCALE, OY - y * SCALE
        t.goto(sx, sy)
        t.pencolor(c)
        t.pendown()
        t.goto(sx + comp * math.cos(math.radians(ang)), sy + comp * math.sin(math.radians(ang)))
        t.penup()
        feito += P["c_tr"]
        yield


gen = desenhar()
fatia_ms = FATIA_MS
inicio = time.perf_counter()


def fatia():
    """Trabalha por 'fatia_ms', atualiza a tela e devolve o controle para a janela."""
    global fatia_ms
    try:
        fim = time.perf_counter() + fatia_ms / 1000
        while time.perf_counter() < fim:
            next(gen)
        p = min(.99, feito / CUSTO_TOTAL)
        decorrido = time.perf_counter() - inicio
        resta = decorrido * (1 - p) / p if p > .02 else None
        screen.title("Desenhando... %d%%%s  |  LARGURA %d  |  %s" % (
            100 * p, ("  faltam ~%ds" % resta) if resta is not None else "", L_FINAL, info_pc))
        t0 = time.perf_counter()
        screen.update()
        u = time.perf_counter() - t0
        # se a tela demora a redesenhar, trabalha por mais tempo entre as atualizacoes
        fatia_ms = min(150, max(FATIA_MS, 3000 * u))
        screen.ontimer(fatia, 1)
    except StopIteration:
        screen.title("Pronto!  %d s  |  LARGURA %d  |  %s" % (time.perf_counter() - inicio, L_FINAL, info_pc))
        screen.update()
    except (turtle.Terminator, tkinter.TclError):
        pass                    # janela fechada no meio do desenho


screen.ontimer(fatia, 1)
screen.mainloop()