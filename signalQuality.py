import paramiko, subprocess, time, socket, os, datetime, logging
from logger import logger
from config import GCS_ip, Swise_ID, ROUTER_TELTONIKA_SW, signal_folder, ping_folder

Signal_Quality_Parameters = {
    'LTE_RSSI' : '', # (Available for all)
    'LTE_AccessTech' : '', # (Available for all)
    'LTE_RSRP' : '', # (4G only)
    'LTE_RSRQ' : '', # (4G only)
    'LTE_SINR' : '', # (4G only)
    'LTE_RSCP' : '', # (3G only)
    'LTE_ECIO' : '', # (3G only)
    'WiFi_Name' : '',
    'WiFi_Frequency' : '',
    'WiFi_BitRate' : '',
    'WiFi_Quality' : '',
    'WiFi_RxPower' : ''
}

now = datetime.datetime.now()
signal_num = sum(len(files) for _,_, files in os.walk(signal_folder))
signal_file = signal_folder + str(signal_num)+ '_' + str(now.day) + '-' + str(now.month) + '-' + str(now.year) + '_' + str(now.hour) + ':' + str(now.minute) + ':' + str(now.second) + '_signal.log'

signal_logger = logging.getLogger(__name__)
file_handler = logging.FileHandler(signal_file)
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
signal_logger.addHandler(file_handler)
signal_logger.propagate = False

def WiFi_Signal_Quality_Checker(swise):

    ping_num = sum(len(files) for _,_, files in os.walk(ping_folder))
    ping_file = ping_folder + str(ping_num)+ '_' + str(now.day) + '-' + str(now.month) + '-' + str(now.year) + '_' + str(now.hour) + ':' + str(now.minute) + ':' + str(now.second) + '_ping.txt'

    file = open(ping_file, "w")
    last_time_flush = time.time()

    logger.info(f"[WIFI SIGNAL] Starting WiFi Signal Quality Checker...")

    while True:
        try:
            process = subprocess.Popen(["iwconfig", "wlan0"], stdout=subprocess.PIPE, universal_newlines=True)
            out, err = process.communicate()
        except Exception as e:
            logger.error(f"[WIFI SIGNAL] Error communicating with iwconfig subprocess: {str(e)}")
        else:
            Parse_WiFi_Signal_Quality(out)

        ping_string = '<SQ:' + Swise_ID + ':' + str(swise.MODE) + ',' + Signal_Quality_Parameters["LTE_RSSI"] + ',' + Signal_Quality_Parameters["LTE_RSRP"] + ',' + Signal_Quality_Parameters["LTE_RSRQ"] + ',' + Signal_Quality_Parameters["LTE_SINR"] + ',' + Signal_Quality_Parameters["LTE_AccessTech"] + ',' + Signal_Quality_Parameters["WiFi_Name"] + ',' + Signal_Quality_Parameters["WiFi_Frequency"] + ',' + Signal_Quality_Parameters["WiFi_BitRate"] + ',' + Signal_Quality_Parameters["WiFi_Quality"] + ',' + Signal_Quality_Parameters["WiFi_RxPower"] + '>\r\n'
        
        signal_logger.info(ping_string)
        
        try:
            ping_process = subprocess.Popen(['ping', '-c', '1', GCS_ip], stdout=subprocess.PIPE, universal_newlines=True)
            stdout, _ = ping_process.communicate()
        except Exception as e:
            logger.error(f"[WIFI PING] Error communicating with ping subprocess: {str(e)}")
        else:
            file.write(str(stdout.strip().split('\n')[-2:])+'\n')
            if (time.time() - last_time_flush > 10.0):
                last_time_flush = time.time()
                file.flush()

        if swise.Wifi_connected:
            try:
                swise.WiFi_socket.send(str.encode(ping_string))
            except socket.error as e:
                logger.warning(f"[WIFI PING] Error sending ping: {str(e)}")

        time.sleep(0.5)

def LTE_Signal_Quality_Checker(swise):

    logger.info(f"[LTE SIGNAL] Starting LTE Signal Quality Checker...")

    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    connected = False
    
    while True:

        while not connected:
            try:
                ssh.connect(ROUTER_TELTONIKA_SW, username='root', password='Fundacion_tech2023')
            except Exception as e:
                logger.warning(f"[LTE SIGNAL] Unable to ssh Teltonika Router {str(e)}")
                time.sleep(5)
            else:
                logger.warning(f"[LTE SIGNAL] Connected to ssh Teltonika Router")
                connected = True

        try:        
            ssh_stdin, ssh_stdout, ssh_stderr = ssh.exec_command('gsmctl -oqbwmz')
        except Exception as e:
            logger.error(f"[LTE SIGNAL] Error communicating with Teltonika router: {str(e)}")
            connected = False
        else:
            Parse_LTE_Signal_Quality(ssh_stdout)

        ping_string = '<SQ:' + Swise_ID + ':' + str(swise.MODE) + ',' + Signal_Quality_Parameters["LTE_RSSI"] + ',' + Signal_Quality_Parameters["LTE_RSRP"] + ',' + Signal_Quality_Parameters["LTE_RSRQ"] + ',' + Signal_Quality_Parameters["LTE_SINR"] + ',' + Signal_Quality_Parameters["LTE_AccessTech"] + ',' + Signal_Quality_Parameters["WiFi_Name"] + ',' + Signal_Quality_Parameters["WiFi_Frequency"] + ',' + Signal_Quality_Parameters["WiFi_BitRate"] + ',' + Signal_Quality_Parameters["WiFi_Quality"] + ',' + Signal_Quality_Parameters["WiFi_RxPower"] + '>\n'
        
        if swise.LTE_connected:
            try:
                swise.LTESocket.send(str.encode(ping_string))
            except (BrokenPipeError, ConnectionResetError):
                logger.error("[LTE] Conection to server lost")
                swise.LTESocket.close()
                swise.LTE_connected = False
            except socket.error as e:
                logger.warning(f"[LTE PING] Error sending ping: {str(e)}")

        time.sleep(0.5)

def Parse_LTE_Signal_Quality(response):

    for line in iter(response.readline, ''):
        list = line.replace('\n','').split('\r')
        for parameter in list:
            if 'RSSI' in parameter:
                Signal_Quality_Parameters['LTE_RSSI'] = parameter.split(':')[1].replace(' ','')
            if 'RSCP' in parameter:
                Signal_Quality_Parameters['LTE_RSCP'] = parameter.split(':')[1].replace(' ','')
            if 'ECIO' in parameter:
                Signal_Quality_Parameters['LTE_ECIO'] = parameter.split(':')[1].replace(' ','')
            if 'RSRP' in parameter:
                Signal_Quality_Parameters['LTE_RSRP'] = parameter.split(':')[1].replace(' ','')
            if 'RSRQ' in parameter:
                Signal_Quality_Parameters['LTE_RSRQ'] = parameter.split(':')[1].replace(' ','')
            if 'SINR' in parameter:
                Signal_Quality_Parameters['LTE_SINR'] = parameter.split(':')[1].replace(' ','')
            if 'LTE' in parameter:
                Signal_Quality_Parameters['LTE_AccessTech'] = parameter

    #print(f'Provider = {self.Signal_Quality_Parameters["LTE_ISP"]} | RSSI = {self.Signal_Quality_Parameters["LTE_RSSI"]} | RSCP ={self.Signal_Quality_Parameters["LTE_RSCP"]} | ECIO ={self.Signal_Quality_Parameters["LTE_ECIO"]} | Access = {self.Signal_Quality_Parameters["LTE_AccessTech"]}')

def Parse_WiFi_Signal_Quality(response):

    for line in response.split("\n"):
        list = line.split(" ")
        for parameter in list:
            if 'ESSID' in parameter:
                Signal_Quality_Parameters['WiFi_Name'] = parameter.split(':')[1]
            if 'Frequency' in parameter:
                Signal_Quality_Parameters['WiFi_Frequency'] = parameter.split(':')[1]
            if 'Rate' in parameter:
                Signal_Quality_Parameters['WiFi_BitRate'] = parameter.split('=')[1]
            if 'Quality' in parameter:
                Signal_Quality_Parameters['WiFi_Quality'] = parameter.split('=')[1]
            if 'level' in parameter:
                Signal_Quality_Parameters['WiFi_RxPower'] = parameter.split('=')[1]

    #print(f'Name = {self.Signal_Quality_Parameters["WiFi_Name"]} | Frequency = {self.Signal_Quality_Parameters["WiFi_Frequency"]} GHz | BitRate = {self.Signal_Quality_Parameters["WiFi_BitRate"]} Mb/s | Quality = {self.Signal_Quality_Parameters["WiFi_Quality"]} | RxPower = {self.Signal_Quality_Parameters["WiFi_RxPower"]} dBm\n')
