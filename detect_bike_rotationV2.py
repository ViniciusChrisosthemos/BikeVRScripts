import cv2
import numpy as np
import json
import os

# --- CONFIGURAÇÃO ---
VIDEO_PATH = "guidao_v3.mkv"
DISTANCIA_REFERENCIA = None
PONTO_REFERENCIA = None
ANGULO_MAX = 45  # valor máximo de "ângulo" permitido

CONFIG_FILE = "color_range_config.json"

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

def calcular_distancia_maior_lado(mask, frame):
    contornos, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contornos:
        return None, None, None
    contorno = max(contornos, key=cv2.contourArea)
    if len(contorno) < 5:
        return None, None, None
    
    rect = cv2.minAreaRect(contorno)  # centro, (largura, altura), angulo
    box = cv2.boxPoints(rect)
    box = np.intp(box)

    print(f"{rect} {box}")

    # Determina o lado mais longo
    distancias = []
    for i in range(4):
        p1 = tuple(box[i])
        p2 = tuple(box[(i+1) % 4])
        distancias.append((cv2.norm(np.array(p1) - np.array(p2)), p1, p2))
    maior_lado = max(distancias, key=lambda x: x[0])

    # Desenha pontos e linha no frame
    cv2.circle(frame, maior_lado[1], 5, (0, 0, 255), -1)
    cv2.circle(frame, maior_lado[2], 5, (0, 255, 0), -1)
    cv2.line(frame, maior_lado[1], maior_lado[2], (255, 0, 0), 2)
    cv2.drawContours(frame, [box], 0, (255, 255, 0), 1)

    # Ponto central do contorno
    M = cv2.moments(contorno)
    if M["m00"] != 0:
        centro = (int(M["m10"]/M["m00"]), int(M["m01"]/M["m00"]))
        cv2.circle(frame, centro, 5, (0, 255, 255), -1)
    else:
        centro = None

    return maior_lado[0], centro, contorno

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
    distancia, centro, _ = calcular_distancia_maior_lado(mask, frame)
    if distancia is not None:
        if DISTANCIA_REFERENCIA is not None:
            variacao = distancia - DISTANCIA_REFERENCIA
            # Limita pelo ANGULO_MAX
            variacao = max(min(variacao, ANGULO_MAX), -ANGULO_MAX)

            if PONTO_REFERENCIA and centro:
                if centro[0] > PONTO_REFERENCIA[0]:
                    direcao = "Direita"
                elif centro[0] < PONTO_REFERENCIA[0]:
                    direcao = "Esquerda"
                else:
                    direcao = "Centro"
            else:
                direcao = "?"

            cv2.putText(frame, f"Delta: {variacao:.2f} ({direcao})", (30, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        else:
            cv2.putText(frame, f"Dist: {distancia:.2f}", (30, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

    cv2.imshow("Video Original", frame)

    key = cv2.waitKey(delay) & 0xFF
    if key == 27 or key == ord('q'):  # ESC 
        break
    elif key == ord('d'):  # Define distância e ponto de referência
        if distancia is not None and centro is not None:
            DISTANCIA_REFERENCIA = distancia
            PONTO_REFERENCIA = centro
            print(f"Distância ref: {DISTANCIA_REFERENCIA:.2f}, Centro ref: {PONTO_REFERENCIA}")

cap.release()
cv2.destroyAllWindows()
