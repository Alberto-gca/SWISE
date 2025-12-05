import sqlite3
import datetime, time, os, socket, serial
from logger import logger
from config import *
#from navInfo import parse_nav_info
from constants import WIFI, LTE, USBL
import subprocess

arduino = serial.Serial(
    port="/dev/ttyTHS1",
    baudrate=250000,
    bytesize=serial.EIGHTBITS,
    parity=serial.PARITY_NONE,
    stopbits=serial.STOPBITS_TWO,
    timeout=.2
)


def store_in_db(timestamp, msg_id, data):
    try:
        conn = sqlite3.connect('telem.db')
        c = conn.cursor()
        c.execute("INSERT INTO telemetry (timestamp, msg_id, data) VALUES (?, ?, ?)",
                  (timestamp, msg_id, data))
        conn.commit()
    except Exception as e:
        pass
        #logger.error(f"[DB] Error inserting data: {e}")
    finally:
        conn.close()


def mcu_write(x):
    print(x)
    arduino.write(bytes(x, 'utf-8'))

def mcu_reader(swise, serial_port, WiFi_telem_socket, LTE_telem_socket):

    logger.info(f"[MCU] Starting MCU reader...")

    telem_num = sum(len(files) for _,_, files in os.walk(telem_folder))
    telem_sss = sum(len(files) for _,_, files in os.walk(sss_folder))
    
    now = datetime.datetime.now()
    telem_file = telem_folder + str(telem_num)+ '_' + str(now.day) + '-' + str(now.month) + '-' + str(now.year) + '_' + str(now.hour) + ':' + str(now.minute) + ':' + str(now.second) + '_swise_telem.txt'
    sss_file = sss_folder + str(telem_sss)+ '_' + str(now.day) + '-' + str(now.month) + '-' + str(now.year) + '_' + str(now.hour) + ':' + str(now.minute) + ':' + str(now.second) + '_sss_telem.txt'

    file = open(telem_file, "w")
    file_sss = open(sss_file, "w")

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
                if data.startswith('$'):
                    partes = data.split('@', 1) 
                    msauv_raw = partes[0]
                    checksum = calcular_checksum(msauv_raw)
                    msauv_data = msauv_raw + checksum + str('\r\n')
                    #print(msauv_data)
                    telem_data = '@' + partes[1] if len(partes) > 1 else ''
                    file.write(telem_data)
                    file_sss.write(msauv_data)
                    command = [telnet, msauv_data]
                    try:
                        sss_process = subprocess.Popen(command)
                    except Exception as e:
                        print(f'Error starting sss_process: {e}')
                else:
                    file.write(data)

                if '@' in data:
                    try:
                        parts = data.strip().split(':')
                        if len(parts) >= 3:
                            timestamp = parts[1]
                            msg_id = parts[2]
                            payload = ':'.join(parts[3:]).strip(';')
                            store_in_db(timestamp, int(msg_id), payload)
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

def calcular_checksum(nmea_line):
    # Quita el $ y corta en el * (sin incluirlo)
    data = nmea_line.strip()[1:].split('*')[0]
    
    checksum = 0
    for char in data:
        checksum ^= ord(char)
    
    # Devuelve el checksum en formato hexadecimal de dos dígitos, en mayúsculas
    return f"{checksum:02X}"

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
        
