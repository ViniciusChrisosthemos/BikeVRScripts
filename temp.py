import cv2
import pytesseract

# Se necessário, configure o caminho do executável do Tesseract:
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def detectar_digitos(caminho_imagem):
    # Carregar imagem em escala de cinza
    img = cv2.imread(caminho_imagem, cv2.IMREAD_GRAYSCALE)

    # 1. Remover ruídos com blur
    blur = cv2.GaussianBlur(img, (3, 3), 0)

    # 2. Binarizar (inverter para deixar dígitos brancos em fundo preto)
    _, thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # 3. Dilatar para juntar falhas no display
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    dilatada = cv2.dilate(thresh, kernel, iterations=1)

    # 4. Configuração Tesseract para apenas números
    config = r'--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789'

    # 5. OCR
    texto = pytesseract.image_to_string(dilatada, config=config)

    return texto.strip()

if __name__ == "__main__":
    caminho = "img1.png"  # imagem enviada
    digitos = detectar_digitos(caminho)
    print("Dígitos detectados:", digitos)

    # Debug: mostrar pré-processamento
    cv2.imshow("Imagem binarizada", cv2.imread(caminho, cv2.IMREAD_GRAYSCALE))
    cv2.waitKey(0)
    cv2.destroyAllWindows()
