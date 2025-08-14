import cv2
import numpy as np
import time
import math
import os
import json
from ListaCircular import ListaCircular
from VelocidadeEstimador import VelocidadeEstimador

# --- CONFIGURAÇÕES ---
VIDEO_PATH = "roda.mkv"  # caminho do vídeo
DIAMETRO_RODA_METROS = 0.7    # diâmetro da roda em metros (ex.: aro 29" ~ 0.73m)
CONFIG_FILE = "bike_velocity_color_range_config.json"
WINDOW_NAME = "Bike Velocity"

# --- FUNÇÃO PARA NADA ---
def nothing(x):
    pass

# --- Funções para salvar e carregar configuração ---
def salvar_config(b_min, g_min, r_min, b_max, g_max, r_max):
    config = {
        "b_min": b_min, "g_min": g_min, "r_min": r_min,
        "b_max": b_max, "g_max": g_max, "r_max": r_max
    }
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f)

def carregar_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    else:
        return {
            "b_min": 0, "g_min": 0, "r_min": 200,
            "b_max": 80, "g_max": 80, "r_max": 255
        }

# --- ABRE O VÍDEO ---
cap = cv2.VideoCapture(VIDEO_PATH)
fps = cap.get(cv2.CAP_PROP_FPS)
delay = int(1000 / fps) if fps > 0 else 30

# --- JANELA DE MÁSCARA ---
cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)

# --- Carrega configuração inicial ---
cfg = carregar_config()

# Criação dos trackbars para ajuste de cor
cv2.createTrackbar("B Min", WINDOW_NAME, cfg["b_min"], 255, nothing)
cv2.createTrackbar("G Min", WINDOW_NAME, cfg["g_min"], 255, nothing)
cv2.createTrackbar("R Min", WINDOW_NAME, cfg["r_min"], 255, nothing)
cv2.createTrackbar("B Max", WINDOW_NAME, cfg["b_max"], 255, nothing)
cv2.createTrackbar("G Max", WINDOW_NAME, cfg["g_max"], 255, nothing)
cv2.createTrackbar("R Max", WINDOW_NAME, cfg["r_max"], 255, nothing)

# --- VARIÁVEIS PARA VELOCIDADE ---
ultimo_tempo = None
velocidade_kmh = 0

is_paused = False
original_frame = None

values_amount = 100
lista_circular = ListaCircular(values_amount)
frames_counter = 0
ponto_central = (0,0)
velocidade_estimador = VelocidadeEstimador(10)

while True:
    if not is_paused:
        ret, frame = cap.read()

        if frame is not None:
            original_frame = frame.copy()
    else:
        frame = original_frame.copy()

    # Reinicia vídeo no loop
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        continue

    # Pega valores dos trackbars
    b_min = cv2.getTrackbarPos("B Min", WINDOW_NAME)
    g_min = cv2.getTrackbarPos("G Min", WINDOW_NAME)
    r_min = cv2.getTrackbarPos("R Min", WINDOW_NAME)
    b_max = cv2.getTrackbarPos("B Max", WINDOW_NAME)
    g_max = cv2.getTrackbarPos("G Max", WINDOW_NAME)
    r_max = cv2.getTrackbarPos("R Max", WINDOW_NAME)

    salvar_config(b_min, g_min, r_min, b_max, g_max, r_max)

    # Aplica máscara
    lower_bound = np.array([b_min, g_min, r_min], dtype=np.uint8)
    upper_bound = np.array([b_max, g_max, r_max], dtype=np.uint8)
    mask = cv2.inRange(frame, lower_bound, upper_bound)

    velocidade = 0
    ponto = (0,0)
    # Encontra contornos
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if contours:
        c = max(contours, key=cv2.contourArea)
        (x, y), radius = cv2.minEnclosingCircle(c)

        if radius > 5:  # evita ruído
            cv2.circle(frame, (int(x), int(y)), int(radius), (0, 255, 0), 2)

            ponto = (x, y)
            velocidade = velocidade_estimador.velocidade_escalar(ponto_central, ponto)
            
            frames_counter += 1

    if frames_counter > 10:
        frames_counter = 0
        values = np.array(lista_circular.valores())
        ponto_central = np.mean(values, axis=0, dtype="int32")

    cv2.circle(frame, ponto_central, 10, (255, 0, 0), -1)

    lista_circular.add(ponto)

    # Mostra velocidade
    cv2.putText(frame, f"Velocidade: {velocidade:.2f}", (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

    # Junta máscara e controles no lado direito
    mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
    combined = np.hstack((mask_bgr, frame))

    cv2.imshow(WINDOW_NAME, combined)

    key = cv2.waitKey(delay) & 0xFF
    if key == 27:  # ESC
        break

    if key == ord('p'):
        is_paused = not is_paused


cap.release()
cv2.destroyAllWindows()