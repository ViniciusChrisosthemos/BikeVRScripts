import cv2
import numpy as np
import json
import os

# --- CONFIGURAÇÃO ---
VIDEO_PATH = "guidao_v3.mkv"
DISTANCIA_REFERENCIA = None
PONTO_REFERENCIA = None
ANGULO_MAX = 90  # valor máximo de "ângulo" permitido
DISTANCIA_MINIMA_CENTRO = 5   # Distancia minima do centro em relacao a PONTO_REFERENCIA para o angulo ser calculado
DISTANCIA_MAXIMA_LADO_ESQUERDO = 0
DISTANCIA_MAXIMA_LADO_DIREITO = 0

CONFIG_FILE = "bike_rotation_color_range_config.json"

LADOS = ['Centro', 'Esquerda', 'Direita']

POSICAO_TEXTO = (30, 50)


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

# --- Carrega configuração inicial ---
cfg = carregar_config()

# --- ABRE O VÍDEO ---
cap = cv2.VideoCapture(VIDEO_PATH)
fps = cap.get(cv2.CAP_PROP_FPS)
delay = int(1000 / fps) if fps > 0 else 30

# --- JANELA ÚNICA ---
cv2.namedWindow("Mascara e Controles")

# Sliders para valores mínimos e máximos de BGR
cv2.createTrackbar("B Min", "Mascara e Controles", cfg["b_min"], 255, nothing)
cv2.createTrackbar("G Min", "Mascara e Controles", cfg["g_min"], 255, nothing)
cv2.createTrackbar("R Min", "Mascara e Controles", cfg["r_min"], 255, nothing)
cv2.createTrackbar("B Max", "Mascara e Controles", cfg["b_max"], 255, nothing)
cv2.createTrackbar("G Max", "Mascara e Controles", cfg["g_max"], 255, nothing)
cv2.createTrackbar("R Max", "Mascara e Controles", cfg["r_max"], 255, nothing)

def distance(p1, p2):
    return cv2.norm(np.array(p1) - np.array(p2))

def ordenar_retangulo(pontos):
    pontos = np.array(pontos, dtype="int32")

    # 1. Ordena pelo eixo X (esquerda para direita)
    x_ordenado = pontos[np.argsort(pontos[:, 0])]

    # 2. Divide entre os dois mais à esquerda e os dois mais à direita
    esquerda = x_ordenado[:2]
    direita = x_ordenado[2:]

    # 3. Ordena cada par pelo eixo Y (cima primeiro)
    esquerda = esquerda[np.argsort(esquerda[:, 1])]
    direita = direita[np.argsort(direita[:, 1])]

    # 4. Retorna na ordem solicitada
    pontos_ordenados = np.array([esquerda[0], direita[0], direita[1], esquerda[1]], dtype="int32")

    # 5. Calcula o centro como média dos quatro pontos
    centro = np.mean(pontos_ordenados, axis=0, dtype="int32")

    return pontos_ordenados, tuple(centro)

def calcular_distancia_maior_lado(mask, frame):
    contornos, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contornos:
        return None, None, None, None

    contorno = max(contornos, key=cv2.contourArea)

    if len(contorno) < 5:
        return None, None, None, None
    
    rect = cv2.minAreaRect(contorno)  # centro, (largura, altura), angulo
    box = cv2.boxPoints(rect)
    box = np.intp(box)

    # [Esquerda Superior, Direita Superior, Direita Inferior, Esquerda Inferior], centro
    box, centro = ordenar_retangulo(box)
    
    ponto_esquerdo = np.mean([box[0], box[3]], axis=0, dtype="int32")
    ponto_direito = np.mean([box[1], box[2]], axis=0, dtype="int32")

    # Desenha pontos
    cv2.circle(frame, ponto_esquerdo, 5, (0, 0, 255), -1)
    cv2.circle(frame, ponto_direito, 5, (0, 0, 255), -1)
    cv2.circle(frame, centro, 5, (0, 0, 255), -1)

    if PONTO_REFERENCIA:
        cv2.circle(frame, PONTO_REFERENCIA, 5, (0, 255, 0), -1)

    angulo = 0
    angulo_perc = 0
    lado_retangulo = 0   # 0 = centro, 1 = esquerdo, 2 = direito

    if PONTO_REFERENCIA is not None:
        distancia_esquerdo_centro = distance(ponto_esquerdo, centro)
        distancia_direito_centro = distance(ponto_direito, centro)

        diferenca_distancia_esquerda = abs(distancia_esquerdo_centro - DISTANCIA_MAXIMA_LADO_ESQUERDO)
        diferenca_distancia_direita = abs(distancia_direito_centro - DISTANCIA_MAXIMA_LADO_DIREITO)

        distancia_esquerdo_referencia = distance(ponto_esquerdo, PONTO_REFERENCIA) * (-1 if ponto_esquerdo[0] > PONTO_REFERENCIA[0] else 1)
        distancia_direito_referencia = distance(ponto_direito, PONTO_REFERENCIA) * (1 if ponto_direito[0] > PONTO_REFERENCIA[0] else -1)

        #distancia_ponto_centro = distance(centro, PONTO_REFERENCIA)

        if diferenca_distancia_direita > DISTANCIA_MINIMA_CENTRO or diferenca_distancia_esquerda > DISTANCIA_MINIMA_CENTRO:
            lado_retangulo = 1 if distancia_esquerdo_referencia > distancia_direito_referencia else 2
            
            if lado_retangulo == 1: # Esquerdo
                angulo_perc = 1 - (distance(ponto_esquerdo, centro) / DISTANCIA_MAXIMA_LADO_ESQUERDO)
            
            elif lado_retangulo == 2: # Direito
                angulo_perc = 1 - (distance(ponto_direito, centro) / DISTANCIA_MAXIMA_LADO_DIREITO)

            angulo = angulo_perc * ANGULO_MAX

    label_lado = LADOS[lado_retangulo]

    cor = (0, 255, 255) if PONTO_REFERENCIA is None else (0, 255, 0)
    cv2.putText(frame, f"Lado: {label_lado} ({angulo_perc:.2f}  --  {angulo:.2f})", POSICAO_TEXTO, cv2.FONT_HERSHEY_SIMPLEX, 1, cor, 2)

    return ponto_esquerdo, ponto_direito, centro, angulo

while True:
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        continue

    # Lê valores dos sliders
    b_min = cv2.getTrackbarPos("B Min", "Mascara e Controles")
    g_min = cv2.getTrackbarPos("G Min", "Mascara e Controles")
    r_min = cv2.getTrackbarPos("R Min", "Mascara e Controles")
    b_max = cv2.getTrackbarPos("B Max", "Mascara e Controles")
    g_max = cv2.getTrackbarPos("G Max", "Mascara e Controles")
    r_max = cv2.getTrackbarPos("R Max", "Mascara e Controles")

    salvar_config(b_min, g_min, r_min, b_max, g_max, r_max)

    # Aplica máscara
    lower_bound = np.array([b_min, g_min, r_min], dtype=np.uint8)
    upper_bound = np.array([b_max, g_max, r_max], dtype=np.uint8)
    mask = cv2.inRange(frame, lower_bound, upper_bound)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5,5), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((10,10), np.uint8))

    # Mostra máscara e painel lateral
    mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
    painel = np.ones((mask_bgr.shape[0], 200, 3), dtype=np.uint8) * 50
    cv2.putText(painel, "BGR Min/Max", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 1)
    cv2.putText(painel, f"B: {b_min}-{b_max}", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,0,0), 1)
    cv2.putText(painel, f"G: {g_min}-{g_max}", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 1)
    cv2.putText(painel, f"R: {r_min}-{r_max}", (10, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,255), 1)
    mask_painel = np.hstack((mask_bgr, painel))
    cv2.imshow("Mascara e Controles", mask_painel)

    # Calcula distância e desenha no frame
    ponto_esquerdo, ponto_direito, centro, angulo = calcular_distancia_maior_lado(mask, frame)
    
    cv2.imshow("Video Original", frame)

    key = cv2.waitKey(delay) & 0xFF
    if key == 27 or key == ord('q'):  # ESC 
        break

    elif key == ord('d'):  # Define distância e ponto de referência
        if centro is not None or ponto_esquerdo is not None or ponto_direito is not None:
            PONTO_REFERENCIA = centro
            DISTANCIA_MAXIMA_LADO_ESQUERDO = distance(ponto_esquerdo, PONTO_REFERENCIA)
            DISTANCIA_MAXIMA_LADO_DIREITO = distance(ponto_direito, PONTO_REFERENCIA)

            print(f"Centro ref: {PONTO_REFERENCIA}  Esquerda ref: {DISTANCIA_MAXIMA_LADO_ESQUERDO}  Direita ref: {DISTANCIA_MAXIMA_LADO_DIREITO}")

cap.release()
cv2.destroyAllWindows()
