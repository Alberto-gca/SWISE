import cv2, numpy as np
import torch
from torchvision import transforms
from constants import FOCAL_LENGTH, REAL_WIDTH, REAL_HEIGHT, SENSOR_WIDTH, SENSOR_HEIGHT, BUOY_SMALL, BUOY_LARGE, BOAT_HEIGHT, LARS_HEIGHT, THRESHOLD, MIN_AREA_DETECTION, MIN_LIKELIHOOD
#import tracemalloc
import threading
import time

# --- Inicializar tracemalloc ---
#tracemalloc.start()

# --- Función para monitorizar memoria ---
# def monitor_memory(interval=5):
#     start_time = time.time()
#     while True:
#         current, peak = tracemalloc.get_traced_memory()
#         elapsed = time.time() - start_time
#         print(f"[Memory Monitor] Memoria actual: {current/1024/1024:.2f} MB | Pico: {peak/1024/1024:.2f} MB | Tiempo: {elapsed:.1f}s")
#         time.sleep(interval)

# --- Iniciar hilo de monitoreo ---
# threading.Thread(target=monitor_memory, args=(5,), daemon=True).start()

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
FOV = np.degrees(2 * np.arctan2(SENSOR_WIDTH, (2*FOCAL_LENGTH)))

transform = transforms.Compose([
    transforms.ToPILImage(),
    transforms.Resize((360, 480)),
    transforms.ToTensor(),
])


def getMaskONNX(model, frame): 
    frameNumpy = frame.permute(0, 2, 3, 1).cpu().numpy()
    ortInput = {model.get_inputs()[0].name: frameNumpy}
    ortOut = model.run(None, ortInput)
    mask = (ortOut[0] * 255).squeeze().astype(np.uint8)
    return ortOut, mask

def getDistance(sensor_size, px_sensor_size, real_object_size, px_object_size):
    objectSizeOnSensor = (sensor_size * px_object_size) / px_sensor_size
    objectDistance = (real_object_size * FOCAL_LENGTH) / objectSizeOnSensor
    return objectDistance

def getAngle(x, dx, fov):
    imageCenterX = REAL_WIDTH/2
    detectionCenterX = int(x+dx/2)
    angle = ((detectionCenterX - imageCenterX) / REAL_WIDTH) * fov
    return angle

def ATR(model_num, mascara):
    results = []
    maxLikelihood = 0.0
    
    _, threshold = cv2.threshold(mascara, THRESHOLD, 255, cv2.THRESH_BINARY)
    contornos = cv2.findContours(threshold, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contornos = contornos[0] if len(contornos) == 2 else contornos[1]

    if not contornos:
        return results
    
    if model_num == 1:
        objectType = 'buoy'
        sortedContornos = sorted(contornos, key=cv2.contourArea, reverse=True)[:3]
    elif model_num in [2, 3]:
        objectType = 'lars' if model_num == 2 else 'boat'
        sortedContornos = contornos
    else:
        return results

    for contorno in sortedContornos:
        area = cv2.contourArea(contorno)
        if area > MIN_AREA_DETECTION:
            x, y, w, h = cv2.boundingRect(contorno)
            if 100 <= y <= 260:
                if model_num == 1:
                    d_min = getDistance(SENSOR_WIDTH, REAL_WIDTH, BUOY_SMALL, w)
                    d_max = getDistance(SENSOR_WIDTH, REAL_WIDTH, BUOY_LARGE, w)
                    xMax, yMax, wMax, hMax  =  x, y, w, h
                    angle = getAngle(xMax, wMax, FOV)
                    results.append({
                        "type": objectType,
                        "area_min": MIN_AREA_DETECTION,
                        "threshold": THRESHOLD,
                        "rectangle": [xMax, yMax, wMax, hMax], 
                        "dis_min": d_min,
                        "dis_max": d_max,
                        "angle": angle
                    })
                else:
                    ROI = threshold[y:y+h, x:x+w]
                    totalPixels = ROI.size
                    whitePixels = cv2.countNonZero(ROI)
                    percentWhitePixels = (whitePixels / totalPixels) * 100

                    if percentWhitePixels > maxLikelihood:
                        maxLikelihood = percentWhitePixels
                        xMax, yMax, wMax, hMax  =  x, y, w, h

    if maxLikelihood > MIN_LIKELIHOOD:
        if model_num == 2:
            d_min = getDistance(SENSOR_HEIGHT, REAL_HEIGHT, LARS_HEIGHT, hMax)
        elif model_num == 3:
            d_min = getDistance(SENSOR_HEIGHT, REAL_HEIGHT, BOAT_HEIGHT, hMax)
    
        d_max = d_min
        angle = getAngle(xMax, wMax, FOV)
        results.append({
            "type": objectType,
            "area_min": MIN_AREA_DETECTION,
            "threshold": THRESHOLD,
            "rectangle": [xMax, yMax, wMax, hMax], 
            "dis_min": d_min,
            "dis_max": d_max,
            "angle": angle
        })

    return results

def runModel(model_num, model, numpy_image):
    #frame = transform(numpy_image).unsqueeze(0).to(device)
    #_, mask = getMaskONNX(model, frame)
    #results = ATR(model_num, mask)

    # Preprocesamiento directo en NumPy
    resized = cv2.resize(numpy_image, (480, 360), interpolation=cv2.INTER_AREA)
    normalized = resized.astype(np.float32) / 255.0
    input_tensor = np.expand_dims(normalized, axis=0)  # (1, 360, 480, 3)

    ort_inputs = {model.get_inputs()[0].name: input_tensor}
    ort_outputs = model.run(None, ort_inputs)

    mask = (ort_outputs[0] * 255).squeeze().astype(np.uint8)
    results = ATR(model_num, mask)  
    return results
