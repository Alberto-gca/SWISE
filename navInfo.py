import threading, socket, json
from config import local_ip, nav_info_port
from logger import logger

print_enabled = False

def parse_nav_info(swise, telem_string):

    try:
        swise.vehicle_id = telem_string.split(":")[0][-3:]
        swise.vehicle_time = telem_string.split(":")[1]
        msg_id = int(telem_string.split(":")[2])
        
        if msg_id == 0: # moreTelem - last_telem0 
            telem_str = telem_string.split(":")[3].replace(";\r\n","")
            values_list = telem_str.split(",")
            swise.nav_info["roll"] = values_list[0]
            swise.nav_info["pitch"] = values_list[1]
            swise.nav_info["heading"] = values_list[2]
            swise.nav_info["depth"] = values_list[15]
        
        elif msg_id == 4: # moreTelem - last_telem4
            telem_str = telem_string.split(":")[3]
            values_list = telem_str.split(",")
            swise.nav_info["lat"] = values_list[0]
            swise.nav_info["long"] = values_list[1]

        elif msg_id == 5: # lessTelem - last_telem5
            telem_str = telem_string.split(":")[3]
            values_list = telem_str.split(",")
            swise.nav_info["roll"] = values_list[0]
            swise.nav_info["pitch"] = values_list[1]
            swise.nav_info["heading"] = values_list[2]
       
        elif msg_id == 7: # lessTelem - last_telem7
            telem_str = telem_string.split(":")[3]
            values_list = telem_str.split(",")
            swise.nav_info["lat"] = values_list[0]
            swise.nav_info["long"] = values_list[1]

    except Exception as e:
        logger.error(f"[NAVIGATION] Error parsing navigation info {str(e)}, with message: {telem_string}")

def nav_info_service(swise, socket_service):
    t = threading.currentThread()

    logger.info(f"[NAVIGATION] Starting Nav Info Service...")
    
    socket_service.bind((local_ip, nav_info_port))
    socket_service.listen(5)
    
    while getattr(t, "do_run", True):
        socket_service.settimeout(1)
        try:
            conn, addr = socket_service.accept()
        except socket.timeout:
            pass
        else:
            thread = threading.Thread(target=handle_navInfo_client, args=(swise, conn, addr))
            thread.start()

def handle_navInfo_client(swise, conn, addr):

    logger.info(f"[NAVIGATION] [{addr[0]}:{addr[1]}] connected to navInfo service")

    while True:
        data = conn.recv(1024)
        if not data:
            break
        str_data = data.decode('utf-8')
        if print_enabled:
            logger.debug(f"[NAVIGATION] Data received from [{addr[0]}:{addr[1]}] navInfo client: {str_data}")
        if str_data == "get_navInfo":
            data_json = json.dumps(swise.nav_info)
            conn.send(str.encode(data_json))

    conn.shutdown()
    conn.close()
    logger.info(f"[NAVIGATION] [{addr[0]}:{addr[1]}] disconnected")
