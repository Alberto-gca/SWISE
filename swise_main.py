import socket, threading, argparse
from constants import WIFI, LTE, USBL, LORA
from config import Swise_ID, HEARTBEAT_INTERVAL, imu
from navInfo import *
from mcu import mcu_write, mcu_reader, arduino, lora_connect
from serverReader import *
from evasion import detectionInfoClient, updateAutonomy, mapEntity_service
from signalQuality import LTE_Signal_Quality_Checker, WiFi_Signal_Quality_Checker
from logger import logger
import subprocess

parser = argparse.ArgumentParser(description='Swise main')
parser.add_argument('-e', action='store_true', dest='activate_evasion', help='Enables evasion, starts 2 new threads')
parser.add_argument('-l', action='store_true', dest='lenient', help='Ignorar errores al abrir UART (LoRa)')
args = parser.parse_args()


class Wise():

    def __init__(self):
        self.MODE = WIFI
        self.PREVIOUS_MODE = WIFI
        self.WiFi_socket = None
        self.Wifi_connected = False
        self.Wifi_ping = False
        self.LTESocket = None
        self.LTE_connected = False
        self.LTE_ping = False
        self.lora_state_swise = 0
        self.USBL_socket = None
        self.USBL_connected = False
        self.USBL_ping = False
        self.lora = None
        self.nav_info = {
            'roll' : '',
            'pitch' : '',
            'heading' : '',
            'depth' : '',
            'long' : '',
            'lat' : ''
        }
        self.vehicle_id = Swise_ID
        self.vehicle_time = None
        ##Obstacle detection
        self.actual_yaw = 0.0
        self.prev_yaw = 0.0
        self.obstacles = []
        self.camera_obstacles = []
        self.ghost_obstacles = []
        self.obstacle = None
        #
        self.time_start = None
        self.model = 0
        ##Evasion
        self.activate_evasion = args.activate_evasion
        self.evasion_enabled = False
        self.obstacle_detected = False
        self.evasion_yaw_ref = 0
        self.evasion_time = 30.0
        #LARS
        self.LARS = None
        self.lars_follow_enabled_edge = False
        self.lars_follow_enabled = False
        self.lars_follow_yaw_ref = 0
        self.lars_follow_time = 30.0
        #BOAT
        self.BOAT = None
        self.boat_follow_enabled_edge = False
        self.boat_follow_enabled = False
        self.boat_follow_yaw_ref = 0
        self.boat_follow_time = 30.0

def cleanup():
    
    try:
        swise.WiFi_socket.shutdown(socket.SHUT_RDWR)
        swise.WiFi_socket.close()

        swise.LTESocket.shutdown(socket.SHUT_RDWR)
        swise.LTESocket.close()

        WiFi_telem_socket.shutdown(socket.SHUT_RDWR)
        WiFi_telem_socket.close()

        LTE_telem_socket.shutdown(socket.SHUT_RDWR)
        LTE_telem_socket.close()

        navInfo_socket.shutdown(socket.SHUT_RDWR)
        navInfo_socket.close()


    except Exception as e:
        print(f"Error closing sockets {str(e)}")

def cleanup_mega():
    mcu_write("#M3:0;")
    mcu_write("#AA:2;")
    mcu_write("#ON:0;")
    mcu_write("#PR:0;")

if (__name__ == '__main__'):

    swise = Wise()

    swise.WiFi_socket = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    swise.WiFi_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    swise.WiFi_socket.settimeout(HEARTBEAT_INTERVAL)
    
    swise.USBL_socket = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    swise.USBL_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    swise.USBL_socket.settimeout(HEARTBEAT_INTERVAL)

    navInfo_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    navInfo_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    WiFi_telem_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    LTE_telem_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    WiFi_thread = threading.Thread(target=Wifi_server_read, args=(swise,), daemon=True)
    WiFi_thread.start()

    WiFi_signal_quality_thread = threading.Thread(target=WiFi_Signal_Quality_Checker, args=(swise,), daemon=True)
    WiFi_signal_quality_thread.start()

    LTE_thread = threading.Thread(target=LTE_server_read, args=(swise,), daemon=True)
    LTE_thread.start()

    LTE_signal_quality_thread = threading.Thread(target=LTE_Signal_Quality_Checker, args=(swise,), daemon=True)
    LTE_signal_quality_thread.start()

    navInfo_thread = threading.Thread(target=nav_info_service, args=(swise, navInfo_socket), daemon=True)
    navInfo_thread.start()

    mcu_thread = threading.Thread(target=mcu_reader, args=(swise, arduino, WiFi_telem_socket, LTE_telem_socket), daemon=True)
    mcu_thread.start()
   

    # lora_start = threading.Thread(target = lora_connect, args=(swise, lora), daemon=True)
    # lora_start.start()

# lora_start = threading.Thread(target = lora_connect, args=(swise, lora), daemon=True)
    if args.lenient:
        lora_start = threading.Thread(target=lora_connect, args=(swise,), daemon=True)
        lora_start.start()

        lora_process =  threading.Thread(target = lora_cmd, args=(swise,), daemon=True)
        lora_process.start()

    if args.activate_evasion:
        
        detectionInfoSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        detectionInfoSocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        WiFi_mapEntity_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        LTE_mapEntity_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        detectionInfoClientThread = threading.Thread(target=detectionInfoClient, args=(swise, detectionInfoSocket), daemon=True)
        detectionInfoClientThread.start()

        updateAutonomyThread = threading.Thread(target=updateAutonomy, args=(swise,), daemon=True)
        updateAutonomyThread.start()

        mapEntityService_thread = threading.Thread(target=mapEntity_service, args=(swise, WiFi_mapEntity_socket, LTE_mapEntity_socket), daemon=True)
        mapEntityService_thread.start()
        
    try:
        while True:
            user = input()
            if 'q' in user:
                cleanup()
                break
    except KeyboardInterrupt:
        cleanup_mega()
        
    finally:
        cleanup()
    
