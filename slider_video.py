import cv2
import pyautogui

pyautogui.FAILSAFE = False

camara = cv2.VideoCapture(0)
diccionario = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_6X6_250)
parametros = cv2.aruco.DetectorParameters()
detector = cv2.aruco.ArucoDetector(diccionario, parametros)

nivel_actual = None

print("Camara lista. Presiona 'q' para salir.")

while True:
    ok, frame = camara.read()
    if not ok:
        break

    esquinas, ids, _ = detector.detectMarkers(frame)
    centros = {}

    if ids is not None:
        for i in range(len(ids)):
            marcador_id = int(ids[i][0])
            puntos = esquinas[i][0]
            cx = int((puntos[0][0] + puntos[2][0]) / 2)
            cy = int((puntos[0][1] + puntos[2][1]) / 2)
            centros[marcador_id] = (cx, cy)

    if 0 in centros and 1 in centros and 2 in centros:
        p0 = centros[0]
        p1 = centros[1]
        p2 = centros[2]

        cv2.line(frame, p0, p1, (0, 255, 0), 3)
        cv2.line(frame, p0, p2, (0, 255, 255), 2)
        cv2.line(frame, p1, p2, (255, 0, 0), 2)

        cv2.circle(frame, p0, 6, (0, 255, 0), -1)
        cv2.circle(frame, p1, 6, (0, 255, 0), -1)
        cv2.circle(frame, p2, 6, (0, 0, 255), -1)

        d0 = ((p2[0] - p0[0]) ** 2 + (p2[1] - p0[1]) ** 2) ** 0.5
        d1 = ((p2[0] - p1[0]) ** 2 + (p2[1] - p1[1]) ** 2) ** 0.5
        suma = d0 + d1

        if suma > 0:
            proporcion = d0 / suma
        else:
            proporcion = 0

        nivel = int(round(proporcion * 10))
        if nivel < 0:
            nivel = 0
        if nivel > 10:
            nivel = 10

        if nivel_actual is None:
            nivel_actual = nivel

        while nivel_actual < nivel:
            for _ in range(5):
                pyautogui.press("volumeup")
            nivel_actual = nivel_actual + 1

        while nivel_actual > nivel:
            for _ in range(5):
                pyautogui.press("volumedown")
            nivel_actual = nivel_actual - 1

        porcentaje = nivel * 10
        cv2.rectangle(frame, (30, 70), (230, 95), (200, 200, 200), 2)
        cv2.rectangle(frame, (30, 70), (30 + nivel * 20, 95), (0, 255, 0), -1)
        cv2.putText(frame, "Volumen: " + str(porcentaje) + "%", (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

    cv2.imshow("Control de Volumen", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camara.release()
cv2.destroyAllWindows()
