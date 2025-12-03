import cv2
import subprocess
import serial
import time
import random

# ============================================================
#                    CONFIGURACIÓN INICIAL
# ============================================================

puerto_arduino = "COM8"
baudrate = 115200

# Conexión con Arduino/ESP32 (si falla, arduino = None)
try:
    arduino = serial.Serial(puerto_arduino, baudrate)
    time.sleep(2)
    print("[INFO] Arduino conectado en", puerto_arduino)
except Exception as e:
    arduino = None
    print("[WARN] No se pudo conectar Arduino:", e)

# Cámara + detector QR
cap = cv2.VideoCapture(0)
detector = cv2.QRCodeDetector()

# Estados del juego
cartas_ia = []
turno_jugador = True
turno_ia = False
jugador_paso = False
ia_paso = False


# ============================================================
#                    FUNCIONES AUXILIARES
# ============================================================

def enviar_emocion(emocion):
    """
    Envía la emoción (palabra) al Arduino/ESP32 por serial si está conectado.
    """
    if arduino:
        try:
            arduino.write((emocion + "\n").encode())
            print("[SERIAL] Enviado →", emocion)
        except Exception as e:
            print("[ERROR] No se pudo enviar emoción:", e)
    else:
        print("[WARN] Arduino no conectado. Emoción (simulada):", emocion)


def random_emocion():
    """
    Devuelve una emoción aleatoria entre las permitidas.
    Puedes cambiar las probabilidades si quieres (peso).
    """
    opciones = ["enojado", "neutral", "sorprendido"]
    # Ejemplo de pesos (opcional): [0.2, 0.6, 0.2]
    return random.choice(opciones)


# ------------------------------------------------------------
#   Wrapper para consultar Ollama (decisión pedir/pasar)
# ------------------------------------------------------------
def consultar_ollama(prompt):
    try:
        salida = subprocess.check_output(
            ["ollama", "run", "--temperature", "1.0", "qwen2.5:0.5b"],
            input=prompt,
            encoding="utf-8",
            stderr=subprocess.STDOUT,   # mejor para ver errores reales
            timeout=10
        )
        return salida.strip().lower()

    except subprocess.TimeoutExpired:
        print("[ERROR] Ollama: timeout al consultar modelo.")
        return ""

    except Exception as e:
        print("[ERROR] Ollama falló:", e)
        return ""



def obtener_decision_ia(cartas, decision_jugador=None):
    """
    Pregunta a Qwen si la IA debe 'pedir' o 'pasar'.
    Imprime la respuesta cruda para depuración, y normaliza.
    """
    cartas_str = ", ".join([f"{c['numero']} de {c['tipo']}" for c in cartas])

    prompt = f"""
Eres un jugador de blackjack. Cartas actuales: {cartas_str}.
El jugador humano hizo: {decision_jugador}.

RESPONDE SOLO UNA PALABRA EXACTA: pedir o pasar
Sin explicaciones ni caracteres extra.
"""

    salida = consultar_ollama(prompt)
    print("[OLLAMA] salida cruda:", repr(salida))

    # Normalización robusta
    if "pedir" in salida:
        return "pedir"
    if "pasar" in salida:
        return "pasar"

    # Fallback (si no entendemos la respuesta)
    print("[WARN] Respuesta de Ollama no reconocida, asumiendo 'pasar'.")
    return "pasar"


# ------------------------------------------------------------
#      Escaneo QR con protección contra duplicados
# ------------------------------------------------------------
def escanear_carta(cartas_existentes=None):
    """
    Lee la webcam hasta detectar un QR con formato "numero-tipo" y
    devuelve un dict {"numero": ..., "tipo": ...}.
    Evita devolver una carta que ya exista en cartas_existentes.
    """
    if cartas_existentes is None:
        cartas_existentes = []

    print("[INFO] Escanea una carta (acerca el QR a la cámara)...")

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        data, bbox, _ = detector.detectAndDecode(frame)
        if data:
            try:
                numero, tipo = data.split("-")
                carta = {"numero": numero.strip(), "tipo": tipo.strip()}
                if carta not in cartas_existentes:
                    print("[QR] Detectado:", carta)
                    return carta
                else:
                    print("[INFO] Carta ya escaneada, muestra otra.")
            except Exception:
                # QR no en formato esperado
                pass

        cv2.imshow("Escaner QR", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            # Salida de emergencia
            print("[INFO] Escaneo interrumpido por usuario (q).")
            break


# ============================================================
#                     INICIO DE PARTIDA
# ============================================================

print("\n=== ESCANEANDO CARTAS INICIALES DE IA ===\n")

while len(cartas_ia) < 2:
    carta = escanear_carta(cartas_ia)
    if carta:
        cartas_ia.append(carta)
        # Cada vez que la IA recibe una carta (movimiento), reacciona
        emocion = random_emocion()
        enviar_emocion(emocion)
        print(f"[REACTION] IA reacción inicial por carta {carta}: {emocion}")

print("\nCartas iniciales de IA registradas:", cartas_ia)
print("\nComienza el turno del jugador.\n")


# ============================================================
#                     LOOP PRINCIPAL
# ============================================================

while True:
    # -------------------------
    # Turno del jugador humano
    # -------------------------
    if turno_jugador:
        accion = ""
        while accion not in ["pedir", "pasar"]:
            accion = input("Tu turno. Escribe 'pedir' o 'pasar': ").strip().lower()

        jugador_paso = (accion == "pasar")

        # Cada vez que el jugador hace un movimiento, la IA "reacciona" (emocion aleatoria)
        emocion_reaccion = random_emocion()
        enviar_emocion(emocion_reaccion)
        print(f"[REACTION] IA reaccionó al movimiento del jugador ('{accion}') → {emocion_reaccion}")

        turno_jugador = False
        turno_ia = True

    # -------------------------
    # Turno de la IA
    # -------------------------
    if turno_ia:
        decision_ia = obtener_decision_ia(cartas_ia, accion)
        print("[INFO] IA decide:", decision_ia)

        if decision_ia == "pasar":
            ia_paso = True
            # IA reacciona al pasar
            emocion = random_emocion()
            enviar_emocion(emocion)
            print(f"[REACTION] IA reaccionó al pasar → {emocion}")

        else:  # pedir
            ia_paso = False
            print("[INFO] IA pidió carta. Escanea la nueva carta para IA...")
            nueva_carta = escanear_carta(cartas_ia)
            if nueva_carta:
                cartas_ia.append(nueva_carta)
                print("[INFO] Nueva carta añadida a IA:", nueva_carta)
                # IA reacciona al recibir carta
                emocion = random_emocion()
                enviar_emocion(emocion)
                print(f"[REACTION] IA reaccionó al recibir carta → {emocion}")
            else:
                print("[WARN] No se obtuvo nueva carta (escaneo interrumpido).")

        turno_ia = False
        turno_jugador = True

    # -------------------------
    # Verificar fin de partida
    # -------------------------
    if jugador_paso and ia_paso:
        print("\n=====================================")
        print("         FIN DE LA PARTIDA")
        print("=====================================")
        print("Cartas finales de la IA:")
        for c in cartas_ia:
            print(" -", c)
        break


# ============================================================
#                       LIMPIEZA
# ============================================================

cap.release()
cv2.destroyAllWindows()
print("\nJuego finalizado.")
