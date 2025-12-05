import threading, socket, time, serial
from config import *
from mcu import mcu_write
from logger import logger
from evasion import *

#class Obstacle:
 #   counter = 0
  #  def __init__(self, coordinates):
   #     Obstacle.counter += 1
    #    self.coordinates = coordinates
     #   self.distance = 0.0
      #  self.angle = 0.0
       # self.id = Obstacle.counter
    #def actualice_coords(self, coordinates):
     #   self.coordinates = [(self.coordinates[0] + coordinates[0])/2,(self.coordinates[1] + coordinates[1])/2]

def Wifi_server_read(swise):

    def send_heartbeat():
        while swise.Wifi_connected:
            try:
                swise.WiFi_socket.send(b'heartbeat')
                time.sleep(HEARTBEAT_INTERVAL)
            except Exception as e:
                logger.error(f"[WIFI] Error sending heartbeat: {e}")
                swise.Wifi_connected = False
                break

    while True:
        if swise.Wifi_connected:
            try:
                data = swise.WiFi_socket.recv(1024).decode('utf-8')
                if 'heartbeat' in data:
                    WiFiLastBeat = time.time()
                else:
                    if '<' in data:
                        parse_data(swise, data)
                    else:
                        if swise.activate_evasion:
                            eval = control_parse(swise,data)
                            if eval:
                               mcu_write(data)
                        else:
                            mcu_write(data)
            except Exception as e:
                if isinstance(e, socket.timeout):
                    if time.time() - WiFiLastBeat > HEARTBEAT_TIMEOUT:
                        logger.error("[WIFI] Heartbeat timeout. Closing connection.")
                        swise.Wifi_connected = False
                else:
                    logger.error(f"[WIFI] Error in WiFi server read: {str(e)}")
                    swise.Wifi_connected = False
            
            if not swise.Wifi_connected:
                swise.WiFi_socket.close()
                swise.WiFi_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                swise.WiFi_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                swise.WiFi_socket.settimeout(HEARTBEAT_INTERVAL)

        else:
            logger.info("[WIFI] Connecting to WiFi server...")
            while not swise.Wifi_connected:
                try:
                    swise.WiFi_socket.connect((GCS_ip, wifi_TCP_port))
                except socket.error as e:
                    #logger.warning(f"[SERVER] WiFi server unreachable: {str(e)}")
                    time.sleep(1)
                else:
                    swise.Wifi_connected = True
                    #swise.USBL_socket.send(str.encode("+++ATZ4\n"))
                    logger.info("[WIFI] Connected to WiFi server")
                    str2send = "<ID:"+ Swise_ID + ">"
                    swise.WiFi_socket.send(str.encode(str2send))

                    WiFiLastBeat = time.time()

                    heartbeat_thread = threading.Thread(target=send_heartbeat, daemon=True)
                    heartbeat_thread.start()


def LTE_server_read(swise):

    while True:
        if swise.LTE_connected:
            try: 
                data =swise.LTESocket.recv(1024).decode('utf-8')
                if '<' in data:
                    parse_data(swise, data)
                elif 'heartbeat' in data:
                    logger.info(f"HEARTBEAT LTE")
                    try:
                        swise.LTESocket.send(str.encode('<VL>'))
                    except (BrokenPipeError, ConnectionResetError):
                        logger.error("[LTE] Conection to server lost")
                        swise.LTESocket.close()
                        swise.LTE_connected = False
                    except Exception as e:
                        logger.error(f"[LTE] Unexpected error sending to server: {e}")
                else:
                    thread = threading.Thread(target = Handle_Client_LTE, args=(swise,), daemon=True)
                    thread.start()
            except Exception as e:
                logger.error(f"[LTE] Error in LTE server read: {str(e)}")
                swise.LTESocket.close()
                swise.LTE_connected = False

        else:
            logger.info("[LTE] Connecting to LTE server...")
            swise.LTESocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            swise.LTESocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                swise.LTESocket.connect((LTE_Office_ip, LTE_TCP_port))

            except socket.error as e:
                time.sleep(1)

            else:
                swise.LTE_connected = True
                logger.info("[LTE] Connected to LTE server")
                str2send = "<ID:" + Swise_ID + ">"
                try:
                    swise.LTESocket.send(str.encode(str2send))
                except (BrokenPipeError, ConnectionResetError):
                    logger.error("[LTE] Conection to server lost")
                    swise.LTESocket.close()
                    swise.LTE_connected = False
                except Exception as e:
                    logger.error(f"[LTE] Unexpected error sending to server: {e}")
                        

def Handle_Client_LTE(swise,):

    command_LTE_socket = None
    if not command_LTE_socket:
        command_LTE_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            command_LTE_socket.bind((LTE_SW1_ip, LTE_CMD_port))
        except Exception as e:
            logger.error(f"[LTE CMD] Error binding socket: {e}")
        
    logger.info("[LTE CMD] Socket ready, Ground Control Station handling commands...")

    while True:
        try:
            data_, _ = command_LTE_socket.recvfrom(1024)
            if not data_:
                pass
            else:
                data = data_.decode('utf-8')
                if swise.activate_evasion:
                    eval = control_parse(swise,data)
                    if eval:
                        mcu_write(data)
                else:
                    mcu_write(data)
        except Exception as e:
            logger.error(f"[LTE CMD] Error reading command data: {e}")
            command_LTE_socket.close()
            break  
    
def parse_data(swise, str2parse):
    try:
        start = str2parse.find('<') + 1
        end = str2parse.find('>')
    
        if start < 0 or end < 0:
            return -1
    
        msg = str2parse[start:end]
        msg_split = msg.split(':')
        command = msg_split[0]
        data = msg_split[1]
    except Exception as e:
        logger.error(f'Error parsing data: {str(e)}, with string {str2parse}')
    else:
        if command == 'SM':
            swise.MODE = int(data)
            logger.info(f"[VEHICLE] Mode set to: {str(swise.MODE)}")

def lora_cmd(swise,):
    while True:
        try:
            lora_data = swise.lora.readline().decode('utf-8')
            mcu_write(lora_data)
            #logger.info(f"[LORA] {str(lora_data)}")
        except Exception as e:
            continue
            #logger.error(f"[LORA] Error reading line: {str(e)}")

def control_parse(swise,data):
    
    doble_dot = data.split(':')
    tag = doble_dot[0]
    msg_data = doble_dot[1].split(';')[0].split(',')
    if tag == '#EV':
        if msg_data[0] == '1':
            set_evasion_enable(swise,True)
            swise.evasion_time = float(msg_data[1])
        else:
            set_evasion_enable(swise,False)
        return False
    if tag == '#FL':
        if msg_data[0] == '1':
            set_lars_follow_enable(swise,True)
            swise.lars_follow_time = float(msg_data[1])
        else:
            set_lars_follow_enable(swise,False)
        return False
    if tag == '#FB':
        if msg_data[0] == '1':
            set_boat_follow_enable(swise,True)
            swise.boat_follow_time = float(msg_data[1])
        else:
            set_boat_follow_enable(swise,False)
        return False
    if tag == '#BA':
        swise.ghost_obstacles.append(Obstacle([float(msg_data[0]),float(msg_data[1])]))
        obstacle_list_update()
        return False
    if tag == '#BD':
        swise.ghost_obstacles.pop()
        obstacle_list_update()
        return False
    if tag == '#DV' or tag == '#RR' or tag == '#WS' or tag == '#RT':
        deactivate_all(swise)
        return True
    if tag == '#TA':
        swise.prev_yaw = swise.actual_yaw
        swise.actual_yaw = float(msg_data[0])
        if (swise.obstacle_detected and swise.evasion_enabled) or swise.lars_follow_enabled or swise.boat_follow_enabled:
            if abs(swise.prev_yaw-swise.actual_yaw)>=0.1:
                deactivate_all(swise)
                return True
            else:
                return False
    return True


