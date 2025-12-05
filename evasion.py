import json, time, socket
import numpy as np
from logger import logger
from config import local_ip, GCS_ip, LTE_Office_ip, detection_info_port, WiFi_mapEntity_port, LTE_mapEntity_port
from constants import MAX_DETECCTION_DISTANCE, MAX_AGRUPATION_DISTANCE, MAX_LARS_DETECCTION_DISTANCE, MAX_BOAT_DETECCTION_DISTANCE, earth_radius, EVASION_LATERAL_DIST, EVASION_FORWARD_DIST, MAX_PERSISTENCE_TIME, WIFI, LTE
from mcu import mcu_write

class Obstacle:
        counter = 0
        def __init__(self, coordinates):
         Obstacle.counter += 1
         self.coordinates = coordinates
         self.distance = 0.0
         self.angle = 0.0
         self.time = time.time()
         self.id = Obstacle.counter
        def update_coords(self, coordinates):
         self.coordinates = [(self.coordinates[0] + coordinates[0])/2,(self.coordinates[1] + coordinates[1])/2]
         self.time = time.time()


class Lars:
        def __init__(self, coordinates):
         self.coordinates = coordinates
         self.distance = 0.0
         self.angle = 0.0
        def update_coords(self, coordinates):
         self.coordinates = [(self.coordinates[0] + coordinates[0])/2,(self.coordinates[1] + coordinates[1])/2] 

class Boat:
        def __init__(self, coordinates):
         self.coordinates = coordinates
         self.distance = 0.0
         self.angle = 0.0
        def update_coords(self, coordinates):
         self.coordinates = [(self.coordinates[0] + coordinates[0])/2,(self.coordinates[1] + coordinates[1])/2] 

def obstacle_list_update(swise):
        now = time.time()
        for obst in swise.camera_obstacles:
         if now-obst.time >= MAX_PERSISTENCE_TIME:
                 swise.camera_obstacles.remove(obst)
                 del obst
        swise.obstacles = swise.camera_obstacles + swise.ghost_obstacles
        if len(swise.obstacles) >= 5:
         swise.obstacles.sort(key=lambda x: x.distance, reverse=False)

def detection_mapping(coords, heading, distance, degree):
        vehicle_lat = float(coords[0])
        vehicle_lon = float(coords[1])
        ang_dist = float(distance)/earth_radius

        vehicle_lat = np.radians(vehicle_lat)
        vehicle_lon = np.radians(vehicle_lon)
        obstacle_bearing = float(heading) + np.radians(float(degree))

        obstacle_lat = np.arcsin(np.sin(vehicle_lat)*np.cos(ang_dist) + np.cos(vehicle_lat)*np.sin(ang_dist)*np.cos(obstacle_bearing))
        obstacle_lon = vehicle_lon + np.arctan2(np.sin(obstacle_bearing)*np.sin(ang_dist)*np.cos(vehicle_lat), np.cos(ang_dist) - np.sin(vehicle_lat)*np.sin(obstacle_lat))

        obstacle_lat = np.degrees(obstacle_lat)
        obstacle_lon = np.degrees(obstacle_lon)

        return [obstacle_lat, obstacle_lon]

def distance_coords(coord1,coord2):
        lat1 = np.radians(coord1[0])
        lon1 = np.radians(coord1[1])
        lat2 = np.radians(coord2[0])
        lon2 = np.radians(coord2[1])
        a = np.sin((lat2-lat1)/2)**2 + np.cos(lat1)*np.cos(lat2)*np.sin((lon2-lon1)/2)**2
        c = 2*np.arctan2(np.sqrt(a),np.sqrt(1-a))
        d = earth_radius*c
        return d

def ajustar_pi(angulo):
        while angulo > np.pi:
         angulo -= 2 * np.pi
        while angulo < -np.pi:
         angulo += 2 * np.pi
        return angulo

def referenced_coords(swise, obstacle):
        vehicle_coords = [float(swise.nav_info["lat"]),float(swise.nav_info["long"])]
        vehicle_heading = float(swise.nav_info["heading"])
        d = distance_coords(obstacle.coordinates,vehicle_coords)
        lonDelta = np.radians(obstacle.coordinates[1]-vehicle_coords[1])
        lat1 = np.radians(vehicle_coords[0])
        lat2 = np.radians(obstacle.coordinates[0])
        bearing = np.arctan2(np.sin(lonDelta)*np.cos(lat2),np.cos(lat1)*np.sin(lat2)-np.sin(lat1)*np.cos(lat2)*np.cos(lonDelta))
        angle = bearing - vehicle_heading
        angle = ajustar_pi(angle)
        return d,angle

def set_evasion_enable(swise,control):
        if control:
         set_lars_follow_enable(swise,False)
         set_boat_follow_enable(swise,False)
         swise.evasion_enabled = True
         mcu_write(f"HD:1;")
        else:
         swise.evasion_enabled = False
         swise.obstacle_detected = False
         swise.evasion_yaw_ref = 0
         mcu_write(f"HO:0;")
         mcu_write(f"HD:0;")

def update_evasion(swise):
        if swise.evasion_enabled:
         internal_obstacles = []
         time_now = time.time()
         for obst in swise.obstacles:
             d, a = referenced_coords(swise, obst)
             obst.distance = d
             obst.angle = a
             cartesian = [d*np.cos(a),d*np.sin(a)]
             if cartesian[0] <= EVASION_FORWARD_DIST and cartesian[0] > 0:
                 if cartesian[1] <= EVASION_LATERAL_DIST and cartesian[1] > -EVASION_LATERAL_DIST:
                     internal_obstacles += [obst]

         min_dist = 1000
         aux_obstacle = None
         for obst in internal_obstacles:
             if obst.distance < min_dist:
                 min_dist = obst.distance
                 aux_obstacle = obst
         swise.obstacle = aux_obstacle

         if not swise.obstacle:
             swise.evasion_yaw_ref = 0
             if swise.obstacle_detected == True:
                 mcu_write(f"HO:0;")
             swise.obstacle_detected = False
         else:
             dist = swise.obstacle.distance
             angle = swise.obstacle.angle
             x = dist*np.cos(angle)
             signo = 1
             if angle < 0:
                 signo = -1
                 angle = abs(angle)
             desire_pos = [x,EVASION_LATERAL_DIST]
             desire_angle = np.degrees(np.arctan2(desire_pos[1],desire_pos[0]))
             angle = np.degrees(angle)
             swise.evasion_yaw_ref = (abs(desire_angle) - abs(angle)) * signo * -1
             if swise.obstacle_detected == False:
                 swise.obstacle_detected = True
                 swise.time_start = time.time()
             if time_now-swise.time_start >= swise.evasion_time:
                 set_evasion_enable(swise,False)
             else: 
                 mcu_write(f"HO:{int(swise.evasion_yaw_ref*1000)};")
        else:
         swise.obstacle_detected = False
         swise.obstacle = None



def set_lars_follow_enable(swise,control):
        if control:
         swise.lars_follow_enabled = True
         swise.lars_follow_enabled_edge = True
         set_evasion_enable(swise,False)
         set_boat_follow_enable(swise,False)
        else:
         swise.lars_follow_enabled = False
         swise.lars_follow_enabled_edge = True
         mcu_write(f"RR:{2};") #Reset ruta 2
         mcu_write(f"RT:{0};") #Seleccionar ruta 0
         mcu_write(f"HD:{0};") #Desactivar heading

def LARS_follow(swise):
        if swise.LARS:
         time_now = time.time()
         if swise.lars_follow_enabled_edge:
             mcu_write(f"RR:{2};") #Reset ruta 2
             mcu_write(f"WS:{2},{0},{int(swise.LARS.coordinates[0]*1000000)},{int(swise.LARS.coordinates[1]*1000000)};") #Set waypoit0 de ruta 2 en las coordenadas del BOAT
             mcu_write(f"RT:{2};") #Seleccionar ruta 2
             swise.time_start = time.time()
             swise.lars_follow_enabled_edge = False
         if time_now-swise.time_start >= swise.lars_follow_time:
             set_lars_follow_enable(swise,False)
         else:
             mcu_write(f"RR:{2};") #Reset ruta 2
             mcu_write(f"WS:{2},{0},{int(swise.LARS.coordinates[0]*1000000)},{int(swise.LARS.coordinates[1]*1000000)};") #Set waypoit0 de ruta 2 en las coordenadas del BOAT
             mcu_write(f"RT:{2};") #Seleccionar ruta 2

def set_boat_follow_enable(swise,control):
        if control:
         swise.boat_follow_enabled = True
         swise.boat_follow_enabled_edge = True
         set_evasion_enable(swise,False)
         set_lars_follow_enable(swise,False)
        else:
         swise.boat_follow_enabled = False
         swise.boat_follow_enabled_edge = True
         mcu_write(f"RR:{2};") #Reset ruta 2
         mcu_write(f"RT:{0};") #Seleccionar ruta 0
         mcu_write(f"HD:{0};") #Desactivar heading

def BOAT_follow(swise):
        if swise.BOAT:
         time_now = time.time()
         if swise.boat_follow_enabled_edge:
             mcu_write(f"RR:{2};") #Reset ruta 2
             mcu_write(f"WS:{2},{0},{int(swise.BOAT.coordinates[0]*1000000)},{int(swise.BOAT.coordinates[1]*1000000)};") #Set waypoit0 de ruta 2 en las coordenadas del BOAT
             mcu_write(f"RT:{2};") #Seleccionar ruta 2
             swise.time_start = time.time()
             swise.boat_follow_enabled_edge = False
         if time_now-swise.time_start >= swise.boat_follow_time:
             set_boat_follow_enable(swise,False)
         else:
             mcu_write(f"RR:{2};") #Reset ruta 2
             mcu_write(f"WS:{2},{0},{int(swise.BOAT.coordinates[0]*1000000)},{int(swise.BOAT.coordinates[1]*1000000)};") #Set waypoit0 de ruta 2 en las coordenadas del BOAT
             mcu_write(f"RT:{2};") #Seleccionar ruta 2

def detectionInfoClient(swise,detectionInfoSocket):
        connected = False
        data = ''

        while True:
         if connected:
             try:
                 chunk = detectionInfoSocket.recv(1024).decode()
                 if not chunk:
                     break
                 data += chunk
                 while '\n' in data:
                     json_object, _, data = data.partition('\n')
                     if json_object:
                         try:
                             json_data = json.loads(json_object)
                         except json.JSONDecodeError as e:
                             print(f"JSON decode error: {e}")
             except Exception as e:
                 print(f"[DETECTION] Error receiving detection info data: {str(e)}")
                 connected = False
             else:
                 try:
                     if swise.nav_info["lat"] and swise.nav_info["long"]:
                         vehicle_coords = [float(swise.nav_info["lat"]),float(swise.nav_info["long"])]
                         vehicle_heading = float(swise.nav_info["heading"])

                         for item in json_data:
                             model = item['type']
                             distance = item['dis_min']
                             angle = item['angle']
                            
                             if model == 'buoy':
                                 swise.model = 1
                                 if distance > MAX_DETECCTION_DISTANCE:
                                     continue
                                 obstacle_coords = detection_mapping(vehicle_coords, vehicle_heading, distance, angle)
                                
                                 find = False
                                 for detection in swise.camera_obstacles:
                                     if distance_coords(detection.coordinates,obstacle_coords) <= MAX_AGRUPATION_DISTANCE:
                                         detection.update_coords(obstacle_coords)
                                         find = True
                                         break
                                 if not find:
                                     aux_ = Obstacle(obstacle_coords)
                                     dist, ang = referenced_coords(swise,aux_)
                                     aux_.distance = dist
                                     aux_.angle = ang
                                     swise.camera_obstacles += [aux_]
                                 obstacle_list_update(swise)

                             elif model == 'lars':
                                 swise.model = 2
                                 LARS_dist = 10000
                                 LARS_deg = 0

                                 if distance < LARS_dist:
                                     LARS_dist = distance
                                     LARS_deg = angle
                                 if LARS_dist < MAX_LARS_DETECCTION_DISTANCE:
                                     coords = detection_mapping(vehicle_coords, vehicle_heading, LARS_dist, LARS_deg)
                                     if not swise.LARS:
                                         swise.LARS = Lars(coords)
                                     else:
                                         swise.LARS.update_coords(coords)

                             elif model == 'boat':
                                 swise.model = 3
                                 BOAT_dist = 10000
                                 BOAT_deg = 0

                                 if distance < BOAT_dist:
                                     BOAT_dist = distance
                                     BOAT_deg = angle
                                 if BOAT_dist < MAX_BOAT_DETECCTION_DISTANCE:
                                     coords = detection_mapping(vehicle_coords, vehicle_heading, BOAT_dist, BOAT_deg)
                                     if not swise.BOAT:
                                         swise.BOAT = Boat(coords)
                                     else:
                                         swise.BOAT.update_coords(coords)

                             elif model == 'None':
                                 swise.model = 0
                 except Exception as e:
                     print(f"[DETECTION] Error updating obstacles: {str(e)}")
            
             if not connected:
                     detectionInfoSocket.close()
                     detectionInfoSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                     detectionInfoSocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

         else:
             print(f"[DETECTION] Connecting to detection info service...")
             while not connected:
                 try:
                     detectionInfoSocket.connect((local_ip,detection_info_port))
                 except socket.error as e:
                     connected = False
                     time.sleep(5)
                 else:
                     connected = True       
                     print(f"[DETECTION] Connected to detection info service")
        
def updateAutonomy(swise):
        logger.info(f"[AUTO] Starting autonomy thread...")

        while True:
         if swise.lars_follow_enabled:
             try:
                 LARS_follow(swise)
             except Exception as e:
                 logger.error(f"[AUTO] Error updating LARS follow thread: {e}")
         elif swise.boat_follow_enabled:
             try:
                 BOAT_follow(swise)
             except Exception as e:
                 logger.error(f"[AUTO] Error updating BOAT follow thread: {e}")
         try:
             update_evasion(swise)
         except Exception as e:
             logger.error(f"[AUTO] Error updating EVASION thread: {e}")
         time.sleep(1)


def mapEntity_service(swise, WiFi_socket, LTE_socket):
    while True:
         time.sleep(0.2)
         count = 0
         data = {'boyas' : [], 
                 'LARS' : {'lat':0.0, 'lon':0.0},
                 'BOAT' : {'lat':0.0, 'lon':0.0}
                 }
         for obst in swise.obstacles:
             if obst.angle < np.pi/2 and obst.angle > -np.pi/2:
                 count+=1
                 if count >5:
                     break
                 data_boya = {
                     'id' : obst.id,
                     'lat' : round(obst.coordinates[0],6),
                     'lon' : round(obst.coordinates[1],6),
                     'evitando' : int(obst == swise.obstacle)
                 }
                 data['boyas'].append(data_boya)
         if swise.LARS:
             data_LARS = {
                 'lat' : round(swise.LARS.coordinates[0],6),
                 'lon' : round(swise.LARS.coordinates[1],6)
             }
             data['LARS'] = data_LARS
         if swise.BOAT:
             data_BOAT = {
                 'lat' : round(swise.BOAT.coordinates[0],6),
                 'lon' : round(swise.BOAT.coordinates[1],6)
             }
             data['BOAT'] = data_BOAT
         data_json = json.dumps(data)

         if swise.MODE == WIFI: 
             try:
                 WiFi_socket.sendto(str.encode(data_json), (GCS_ip, WiFi_mapEntity_port))
             except socket.error as e:
                 logger.error(f"[MCU] Error sending WiFi obstacle info in evasion: {str(e)}")
                 break

         if swise.MODE == LTE: 
             try:
                 LTE_socket.sendto(str.encode(data_json), (LTE_Office_ip, LTE_mapEntity_port))
             except socket.error as e:
                 logger.error(f"[MCU] Error sending LTE obstacle info in evasion: {str(e)}")
                 break

def deactivate_all(swise):
      set_evasion_enable(swise,False)
      set_lars_follow_enable(swise,False)
      set_lars_follow_enable(swise,False)
