import sqlite3
import datetime, time, os, socket, serial
from datetime import datetime
from logger import logger
from config import telem_folder, GCS_ip, wifi_UDP_port, LTE_GCS_ip, LTE_UDP_port, USBL_ip, USBL_port
#from navInfo import parse_nav_info
from constants import WIFI, LTE, USBL

db_name='telem_with_datetime.db'


arduino = serial.Serial(
    port="/dev/ttyTHS1",
    baudrate=250000,
    bytesize=serial.EIGHTBITS,
    parity=serial.PARITY_NONE,
    stopbits=serial.STOPBITS_TWO,
    timeout=.2
)


def store_in_db(arduino_millis, msg_id, data):
    try:
        conn = sqlite3.connect(db_name)
        c = conn.cursor()
        local_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute("INSERT INTO telemetry (datetime, arduino_millis, msg_id, data) VALUES (?, ?, ?, ?)",
                  (local_time, arduino_millis, msg_id, data))
        conn.commit()
    except Exception as e:
        logger.error(f"[DB] Error inserting data: {e}")
    finally:
        conn.close()


def mcu_write(x):
    print(x)
    arduino.write(bytes(x, 'utf-8'))

def mcu_reader(swise, serial_port, WiFi_telem_socket, LTE_telem_socket):

    logger.info(f"[MCU] Starting MCU reader...")

    telem_num = sum(len(files) for _,_, files in os.walk(telem_folder))
    
    now = datetime.datetime.now()
    telem_file = telem_folder + str(telem_num)+ '_' + str(now.day) + '-' + str(now.month) + '-' + str(now.year) + '_' + str(now.hour) + ':' + str(now.minute) + ':' + str(now.second) + '_swise_telem.txt'

    file = open(telem_file, "w")
    file.write('€: New start')
    last_telem_time = last_time_flush = time.time()
    
    while True:
        time.sleep(0.01)
        while serial_port.in_waiting > 0:
            try:
                data = serial_port.readline().decode('utf-8')
            except Exception as e:
                logger.error(f"[MCU] Error reading line: {str(e)}")
                break
            else:
                file.write(data)
                if '@' in data:
                    try:
                        parts = data.strip().split(':')
                        if len(parts) >= 4:
                            arduino_millis = parts[1]
                            msg_id = parts[2]
                            payload = ':'.join(parts[3:]).strip(';')
                            store_in_db(arduino_millis, int(msg_id), payload)
                    except Exception as e:
                        logger.error(f"[DB] Error parsing or storing telemetry: {e}")

                #if '@' in data:
                #    parse_nav_info(swise, data)
                #if '<' in data: #Comando activavión USBL recibido de la mcu
                #    parse_data(swise, data) 
                #else: 
                if (time.time() - last_time_flush > 10.0):
                    last_time_flush = time.time()
                    file.flush()

                if swise.MODE == WIFI and '@' in data: 
                    try:
                        WiFi_telem_socket.sendto(str.encode(data), (GCS_ip, wifi_UDP_port))
                #        if time.time() - last_telem_time > 0.5:
                #            last_telem_time = time.time()
                #            evasionData = '@'+str(swise.vehicle_id)+':'+str(swise.vehicle_time)+':10:'+str(int(swise.evasion_enabled))+','+str(int(swise.evasion_time))+','+str(float(swise.evasion_yaw_ref))+','+str(int(swise.lars_follow_enabled))+','+str(int(swise.lars_follow_time))+','+str(float(swise.lars_follow_yaw_ref))+','+str(int(swise.boat_follow_enabled))+','+str(int(swise.boat_follow_time))+','+str(float(swise.boat_follow_yaw_ref))+','+str(int(swise.model))+';\r\n'
                #            WiFi_telem_socket.sendto(str.encode(evasionData), (GCS_ip, wifi_UDP_port))
                #            file.write(evasionData)
                    except socket.error as e:
                        logger.error(f"[MCU] Error sending WiFi telemetry in mcu_reader: {str(e)}")
                        break
        
                if swise.MODE == LTE and '@' in data: 
                    try:
                        LTE_telem_socket.sendto(str.encode(data), (LTE_GCS_ip, LTE_UDP_port))
                        #if time.time() - last_telem_time > 0.5:
                        #    last_telem_time = time.time()
                        #    evasionDataLTE = '@'+str(swise.vehicle_id)+':'+str(swise.vehicle_time)+':10:'+str(int(swise.evasion_enabled))+','+str(int(swise.evasion_time))+','+str(float(swise.evasion_yaw_ref))+','+str(int(swise.lars_follow_enabled))+','+str(int(swise.lars_follow_time))+','+str(float(swise.lars_follow_yaw_ref))+','+str(int(swise.boat_follow_enabled))+','+str(int(swise.boat_follow_time))+','+str(float(swise.boat_follow_yaw_ref))+','+str(int(swise.model))+';\r\n'
                        #    LTE_telem_socket.sendto(str.encode(evasionDataLTE), (LTE_Office_ip, LTE_UDP_port))
                        #    file.write(evasionDataLTE)
                    except socket.error as e:
                        logger.error(f"[MCU] Error sending LTE telemetry in mcu_reader: {str(e)}")
                        break

                #if swise.MODE == USBL and swise.USBL_connected:
                #    try:
                #        if time.time() - last_telem_time > 1:
                #            last_telem_time = time.time()
                #            swise.USBL_socket.send(str.encode(data[:-2]+"\n"))
                #        #swise.USBL_socket.sendall(data)
                #    except:
                #        logger.error(f"[MCU] Error sending USBL telemetry in mcu_reader: {str(e)}")
                #        break

def parse_data(swise, str2parse):
    print("Hola Yago")
    try:
        start = str2parse.find('<') + 1
        end = str2parse.find('>')
    
        if start < 0 or end < 0:
            return -1
    
        msg = str2parse[start:end]
        msg_split = msg.split(':')
        command = msg_split[0]
        data = int(msg_split[1])
    except Exception as e:
        logger.error(f'Error parsing data: {str(e)}, with string {str2parse}')
    else:
        if command == 'TP':
            if data:
                swise.PREVIOUS_MODE = swise.MODE
                swise.MODE = 3
                logger.info(f"[VEHICLE] Mode set to: {str(swise.MODE)}")
            else:
                swise.MODE = swise.PREVIOUS_MODE
                logger.info(f"[VEHICLE] Mode set to: {str(swise.MODE)}")
        
