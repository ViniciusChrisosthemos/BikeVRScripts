import cv2
import numpy as np
import time
import math

# --- CONFIGURAÇÕES ---
VIDEO_PATH = "roda.mkv"  # caminho do vídeo
DIAMETRO_RODA_METROS = 0.7    # diâmetro da roda em metros (ex.: aro 29" ~ 0.73m)

# --- FUNÇÃO PARA NADA ---
def nothing(x):
    pass

# --- ABRE O VÍDEO ---
cap = cv2.VideoCapture(VIDEO_PATH)
fps = cap.get(cv2.CAP_PROP_FPS)
delay = int(1000 / fps) if fps > 0 else 30

# --- JANELA DE MÁSCARA ---
cv2.namedWindow("Mascara", cv2.WINDOW_NORMAL)

# Criação dos trackbars para ajuste de cor
cv2.createTrackbar("H min", "Mascara", 0, 179, nothing)
cv2.createTrackbar("H max", "Mascara", 10, 179, nothing)
cv2.createTrackbar("S min", "Mascara", 100, 255, nothing)
cv2.createTrackbar("S max", "Mascara", 255, 255, nothing)
cv2.createTrackbar("V min", "Mascara", 100, 255, nothing)
cv2.createTrackbar("V max", "Mascara", 255, 255, nothing)

# --- VARIÁVEIS PARA VELOCIDADE ---
ultimo_tempo = None
velocidade_kmh = 0

is_paused = False
original_frame = None

while True:
    if not is_paused:
        ret, frame = cap.read()

        if frame not None:
            original_frame = frame.copy()
    else:
        frame = original_frame.copy()

    # Reinicia vídeo no loop
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        continue

    # Converte para HSV
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Pega valores dos trackbars
    h_min = cv2.getTrackbarPos("H min", "Mascara")
    h_max = cv2.getTrackbarPos("H max", "Mascara")
    s_min = cv2.getTrackbarPos("S min", "Mascara")
    s_max = cv2.getTrackbarPos("S max", "Mascara")
    v_min = cv2.getTrackbarPos("V min", "Mascara")
    v_max = cv2.getTrackbarPos("V max", "Mascara")

    # Cria máscara para a fita vermelha
    lower = np.array([h_min, s_min, v_min])
    upper = np.array([h_max, s_max, v_max])
    mask = cv2.inRange(hsv, lower, upper)

    # Encontra contornos
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if contours:
        c = max(contours, key=cv2.contourArea)
        (x, y), radius = cv2.minEnclosingCircle(c)

        if radius > 5:  # evita ruído
            cv2.circle(frame, (int(x), int(y)), int(radius), (0, 255, 0), 2)
            # Considera o ponto no topo da roda como referência
            if y < frame.shape[0] * 0.3:
                if ultimo_tempo is None:
                    ultimo_tempo = time.time()
                else:
                    tempo_atual = time.time()
                    delta_t = tempo_atual - ultimo_tempo
                    ultimo_tempo = tempo_atual

                    # Calcula velocidade
                    circunferencia = math.pi * DIAMETRO_RODA_METROS
                    vel_ms = circunferencia / delta_t
                    velocidade_kmh = vel_ms * 3.6

    # Mostra velocidade
    cv2.putText(frame, f"Velocidade: {velocidade_kmh:.2f} km/h", (30, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

    # Junta máscara e controles no lado direito
    mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
    combined = np.hstack((mask_bgr, frame))

    cv2.imshow("Mascara", combined)

    key = cv2.waitKey(delay) & 0xFF
    if key == 27:  # ESC
        break

    if key == ord('p'):
        is_paused = not is_paused

cap.release()
cv2.destroyAllWindows()