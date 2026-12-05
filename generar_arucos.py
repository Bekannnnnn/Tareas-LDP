import cv2

diccionario = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_6X6_250)
tamano = 300
etiquetas = ["ID: 0 (Estatico 1)", "ID: 1 (Estatico 2)", "ID: 2 (Movil/Volumen)"]
bloques = []

for i in range(3):
    marcador = cv2.aruco.generateImageMarker(diccionario, i, tamano)
    bloque = cv2.copyMakeBorder(marcador, 60, 40, 25, 25, cv2.BORDER_CONSTANT, value=255)
    cv2.putText(bloque, etiquetas[i], (25, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, 0, 2)
    bloques.append(bloque)

imagen_final = cv2.hconcat(bloques)
cv2.imwrite("arucos_0_1_2.png", imagen_final)
print("Imagen generada: arucos_0_1_2.png")
