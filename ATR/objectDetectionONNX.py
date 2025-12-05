import time
import numpy as np
import torch
import threading
import socket
import json
import videoReceiver
import onnxruntime
import gi
gi.require_version('Gst', '1.0')
from gi.repository import Gst
from config import *
from modelUtils import *

WIFI = 5
LTE = 6

class Detector():
    def __init__(self):
        self.MODE = WIFI
        self.results = []
        self.selected_model = None
        self.model_num = 0
        self.new_detection = False
        self.MODE_change_trigg = False

def warmup_model(model):
    input_name = model.get_inputs()[0].name
    input_shape = [s if isinstance(s, int) else 1 for s in model.get_inputs()[0].shape]
    dummy = np.zeros(input_shape, dtype=np.float32)
    model.run(None, {input_name: dummy})        

def get_new_frame():
    return stream.frame()

def detectionInfoService(socket_service, ATR):
    socket_service.bind((local_ip, detection_info_port))
    socket_service.listen(1)
    
    while True:
        socket_service.settimeout(1)
        try:
            conn, addr = socket_service.accept()
        except socket.timeout:
            pass
        else:
            break
    thread = threading.Thread(target=handleClient_detectionInfo, args=(conn, addr, ATR))
    thread.start()

def handleClient_detectionInfo(conn, addr, ATR):
    print(f"[DETECTION] [{addr[0]}:{addr[1]}] connected to detectionInfo service")
    while True:
        try:
            if ATR.new_detection and ATR.results and ATR.selected_model is not None:
                data_json = json.dumps(ATR.results)
                conn.send(data_json.encode() + b'\n')
        except Exception as e:
            print(f'Error sending detection data: {str(e)}')
            break
        else:
            ATR.new_detection = False
    conn.close()
    print(f"[DETECTION] [{addr[0]}:{addr[1]}] disconnected")

def modelSelectionService(modelSelectionSocket, ATR):
    modelSelectionSocket.bind((SW1_ip, model_selection_port))
    modelSelectionSocket.listen(1)
    
    while True:
        modelSelectionSocket.settimeout(60)
        try:
            conn, addr = modelSelectionSocket.accept()
        except socket.timeout:
            pass
        else:
            break
    thread = threading.Thread(target=handleClient_modelSelection, args=(conn, addr, ATR))
    thread.start()

def handleClient_modelSelection(conn, addr, ATR):
    print(f"[MODEL] [{addr[0]}:{addr[1]}] connected to modelSelection service")
    while True:
        data = conn.recv(1024)
        if not data:
            break
        str_data = data.decode('utf-8')
        print(data)
        if int(data) == WIFI or int(data) == LTE:
            ATR.MODE = int(data)
            ATR.MODE_change_trigg = True
        else:
            ATR.model_num = int(str_data)
            print(f"WiFi ATR model selection: {ATR.model_num}")
            if ATR.model_num == 0 and ATR.model_num != ATR.selected_model:
                ATR.results = []
                ATR.selected_model = None
            elif ATR.model_num == 1 and ATR.model_num != ATR.selected_model:
                ATR.results = []
                ATR.selected_model = modelBuoy
            elif ATR.model_num == 2 and ATR.model_num != ATR.selected_model:
                ATR.results = []
                ATR.selected_model = modelLars
            elif ATR.model_num == 3 and ATR.model_num != ATR.selected_model:
                ATR.results = []
                ATR.selected_model = modelBoat
    conn.close()
    print(f"[MODEL] [{addr[0]}:{addr[1]}] disconnected")

def modelSelectionServiceLTE(modelSelectionSocketLTE, ATR):
    selectionLTE_connected = False
    while True:
        if selectionLTE_connected:
            try:
                data = modelSelectionSocketLTE.recv(1024).decode('utf-8')
                if not data:
                    print("Error receiving data from LTE model selection server")
                    selectionLTE_connected = False
                else:
                    if int(data) != 9:
                        if int(data) == WIFI or int(data) == LTE:
                            ATR.MODE = int(data)
                            ATR.MODE_change_trigg = True
                        else:
                            print(f"LTE ATR model selection: {ATR.model_num}")
                            if ATR.model_num == 0 and ATR.model_num != ATR.selected_model:
                                ATR.results = []
                                ATR.selected_model = None
                            elif ATR.model_num == 1 and ATR.model_num != ATR.selected_model:
                                ATR.results = []
                                ATR.selected_model = modelBuoy
                            elif ATR.model_num == 2 and ATR.model_num != ATR.selected_model:
                                ATR.results = []
                                ATR.selected_model = modelLars
                            elif ATR.model_num == 3 and ATR.model_num != ATR.selected_model:
                                ATR.results = []
                                ATR.selected_model = modelBoat                        
            except socket.error as e:
                print(f"Error in model selection LTE socket: {str(e)}")
                selectionLTE_connected = False

            if not selectionLTE_connected:
                modelSelectionSocketLTE.close()
                modelSelectionSocketLTE = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                modelSelectionSocketLTE.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                modelSelectionSocketLTE.settimeout(10)
        else:
            print(f"Connecting to LTE model selection server...")
            while not selectionLTE_connected:
                try:
                    modelSelectionSocketLTE.connect((LTE_Office_ip, 56400))
                except socket.error as e:
                    time.sleep(5)
                else:
                    selectionLTE_connected = True
                    print(f"Connected to LTE model selection server")

def modeChange(ATR):
    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.connect((local_ip, 8080))
        print(f"Connected to server {local_ip}:8080")

        while True:
            if ATR.MODE_change_trigg == True:
                client_socket.send(str.encode(str(ATR.MODE)))
                ATR.MODE_change_trigg = False
            time.sleep(0.5)
    except ConnectionError as e:
        print(f"Connection error: {e}")
    finally:
        client_socket.close()
        print("Connection closed.")


if __name__ == '__main__':  
    ATR = Detector()
    if torch.cuda.is_available():
        torch.cuda.init()
        _ = torch.randn((1, 1), device='cuda')

    print(f"Loading BUOY model...")
    load_start = time.time()
    #modelBuoy = onnxruntime.InferenceSession("/home/perseo/Documents/Scripts/ATR/models/ONNX/buoy.onnx", providers=['TensorrtExecutionProvider', 'CUDAExecutionProvider', 'CPUExecutionProvider'])
    modelBuoy = onnxruntime.InferenceSession("/home/perseo/Documents/Scripts/ATR/models/ONNX/buoy.onnx", providers=['CUDAExecutionProvider'])
    load_time = time.time() - load_start
    print(f"Model loaded after {load_time}s.")

    print(f"Loading LARS model...")
    load_start = time.time()                                                                                                                                                           	
    modelLars = onnxruntime.InferenceSession("/home/perseo/Documents/Scripts/ATR/models/ONNX/lars.onnx", providers=[ 'CUDAExecutionProvider'])
    load_time = time.time() - load_start
    print(f"Model loaded after {load_time}s,.")

    print(f"Loading ONNX model...")
    load_start = time.time()
    modelBoat = onnxruntime.InferenceSession("/home/perseo/Documents/Scripts/ATR/models/ONNX/boat.onnx", providers=['CUDAExecutionProvider'])
    load_time = time.time() -	 load_start
    print(f"Model loaded after {load_time}s.")

    for m in [modelBuoy, modelLars, modelBoat]:
        warmup_model(m)

    print(f"Starting video receiver...")
    load_start = time.time()
    stream = videoReceiver.VideoReceiver()
    load_time = time.time() - load_start
    print(f"Video receiver ready after {load_time}s.")

    modelSelectionSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    modelSelectionSocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    modelSelectionThread = threading.Thread(target=modelSelectionService, args=(modelSelectionSocket, ATR), daemon=True)
    modelSelectionThread.start()
    #modelSelectionService(modelSelectionSocket, ATR)

    modelSelectionSocketLTE = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    modelSelectionSocketLTE.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    modelSelectionSocketLTE.settimeout(10)
    modelSelectionThreadLTE = threading.Thread(target=modelSelectionServiceLTE, args=(modelSelectionSocketLTE, ATR), daemon=True)
    modelSelectionThreadLTE.start()
    #modelSelectionServiceLTE(modelSelectionSocketLTE, ATR)

    # detectionInfo_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # detectionInfo_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    # detectionInfo_socket.settimeout(10)
    # detectionInfo_thread = threading.Thread(target=detectionInfoService, args=(detectionInfo_socket, ATR), daemon=True)
    # detectionInfo_thread.start()
    #detectionInfoService(detectionInfo_socket, ATR)

    boundingBoxSocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    boundingBoxLTESocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    
	
    modeThread = threading.Thread(target=modeChange, args=(ATR,), daemon=True)
    modeThread.start()
    
    #ATR.selected_model = modelBuoy #DEBUG
    #ATR.MODE = WIFI
    print("ATR begin")
    try:
        while True:
            #time.sleep(0.03) # sleep according to framerate
            if ATR.selected_model is not None:
                frame = get_new_frame()
                if frame is not None:
                    try:
                        ATR.result = None
                        ATR.results = runModel(ATR.model_num, ATR.selected_model, frame)
                        if ATR.results:
                            ATR.new_detection = True
                            try:
                                if ATR.MODE is WIFI:
                                    data_json = json.dumps(ATR.results)
                                    boundingBoxSocket.sendto(data_json.encode() + b'\n', (GCS_ip, 6767))
                                elif ATR.MODE is LTE:
                                    data_json = json.dumps(ATR.results)
                                    boundingBoxLTESocket.sendto(data_json.encode() + b'\n', (LTE_GCS_ip, 57575))
                            except socket.error as e:
                                print(f'Error sending BBOX through socket: {str(e)}')
                    except Exception as e:
                        print(f'Error running frame through ATR: {str(e)}')
    except KeyboardInterrupt:
        print('AI stopped')
        modelSelectionSocket.shutdown(socket.SHUT_RDWR)
        modelSelectionSocket.close()
        modelSelectionSocketLTE.shutdown(socket.SHUT_RDWR)
        modelSelectionSocketLTE.close()
        # detectionInfo_socket.shutdown(socket.SHUT_RDWR)
        # detectionInfo_socket.close()
        stream.video_pipe.set_state(Gst.State.NULL)
