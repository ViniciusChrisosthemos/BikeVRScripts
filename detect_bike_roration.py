import cv2
import numpy as np

# --- CONFIGURAÇÃO ---
VIDEO_PATH = "demo.mkv"  # Caminho do vídeo
LARANJA_MIN = np.array([5, 100, 100])   # Limite inferior HSV (ajustar)
LARANJA_MAX = np.array([20, 255, 255])  # Limite superior HSV (ajustar)
ANGULO_REFERENCIA = None  # Para armazenar o ângulo inicial

# --- FUNÇÃO PARA CALCULAR O ÂNGULO ---
def calcular_angulo(mask):
    contornos, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if len(contornos) == 0:
        return None

    # Pega o maior contorno
    contorno = max(contornos, key=cv2.contourArea)

    if len(contorno) < 5:
        return Nonew

    # Ajusta uma elipse para o contorno
    elipse = cv2.fitEllipse(contorno)
    angulo = elipse[2]  # Terceiro valor é o ângulo
    return angulo

# --- LOOP PRINCIPAL ---
cap = cv2.VideoCapture(VIDEO_PATH)

delay = int(1000 / 30)

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Converte para HSV
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Cria máscara para o laranja
    mask = cv2.inRange(hsv, LARANJA_MIN, LARANJA_MAX)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5,5), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5,5), np.uint8))

    angulo = calcular_angulo(mask)

    if angulo is not None:
        if ANGULO_REFERENCIA is None:
            ANGULO_REFERENCIA = angulo

        rotacao = angulo - ANGULO_REFERENCIA

        # Corrige o intervalo para -90 a 90
        if rotacao > 90:
            rotacao -= 180
        elif rotacao < -90:
            rotacao += 180

        cv2.putText(frame, f"Rotacao: {rotacao:.2f} graus", (30, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

    # Mostrar resultados
    cv2.imshow("Frame", frame)
    cv2.imshow("Mascara Laranja", mask)

    if cv2.waitKey(delay) & 0xFF == 27:  # ESC para sair
        break

cap.release()
cv2.destroyAllWindows()
