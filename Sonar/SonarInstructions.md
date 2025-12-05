# Instrucciones Sonar

## Carpetas y archivos necesarios

    La carpeta sonar build contiene:
        - SonarFiles contiene:
            - Carpeta head0: Almacena los archivos .son de la cabeza 0.
            - Carpeta head1: Almacena los archivos .son de la cabeza 1.
            - Carpeta head2: Almacena los archivos .son de la cabeza 2.
            - Carpeta head3: Almacena los archivos .son de la cabeza 3.
            - Carpeta head4: Almacena los archivos .son de la cabeza 4.
            - Carpeta head5: Almacena los archivos .son de la cabeza 5. 

        - SonarCaptures contiene:
            - Carpeta head0: Almacena las imagenes generadas a partir del archivo .son de la cabeza 0.
            - Carpeta head1: Almacena las imagenes generadas a partir del archivo .son de la cabeza 1.
            - Carpeta head2: Almacena las imagenes generadas a partir del archivo .son de la cabeza 2.
            - Carpeta head3: Almacena las imagenes generadas a partir del archivo .son de la cabeza 3.
            - Carpeta head4: Almacena las imagenes generadas a partir del archivo .son de la cabeza 4.
            - Carpeta head5: Almacena las imagenes generadas a partir del archivo .son de la cabeza 5. 
            - Carpeta Overlays: Almacena diferentes overlays para el procesado de la imagen.

        - SonarImaging contiene: 
            - Carpeta colormaps: Almacena las mascaras disponibles para el procesado de la imagen sonar. 
            - Carpeta include: Almacena todos los headers necesarios para el compilado y ejecucion de los programas sonar.
            - Carpeta lib: Almacena todas las librerias necesarias para el compilado y ejecucion de los programas sonar. Actualmente está vacía, ver primeros pasos.
            - Archivo last_image: Código C++ responsable de generar una imagen a partir del último archivo .son disponible para la cabeza seleccionada.
            - Archivo sonar_main: Código C++ responsable de generar archivos .son mediante pings al sonar.
            - Archivo sonar_process: Código Python responsable de la gestion del generado de imagenes y archivos.son, tambien es responsable del envio de imagenes mediante WiFi.

        - Archivo GZ libbvtsdk_4.6.24919_ARMv7a_gcc-linaro-7.4-2019.02-arm-linux-gnueabihf.tar.gz:  Contiene las librerias necesarias para el SDK de Teledyne.

## Primeros pasos

    - Copiar las carpetas SonarFiles, SonarCaptures y SonarImaging.
    - Pegar las carpetas en el escritorio. 
    - Extraer los archivos contenido en 'libbvtsdk_4.6.24919_ARMv7a_gcc-linaro-7.4-2019.02-arm-linux-gnueabihf.tar.gz'. 
    - Copiar los archivos extraidos.
    - Pegar archivos en la carpeta SonarImaging y tambien en la carpeta lib de SonarImaging.
    - Copiar el mapa de color que queramos utilizar de la carpeta colormaps en la carpeta SonarImaging.

## Instalacion de arquitecturas y librerias

    El software de Teledyne ha sido desarrollado para una arquitectura ARMv7. Los ordenadores Jetson son ARMv8 por lo que tendremos que instalar una nueva arquitectura y un compilador acorde a esta.

### Arquitectura y compilador

    $ sudo dpkg --add-architecture armhf
    $ sudo apt-get update
    $ sudo apt-get install crossbuild-essential-armhf

### Librerias

    $ sudo apt-get install libstdc++6:armhf
    $ sudo apt-get install libgtk3-nocsd0:armhf
    $ sudo ln -s /usr/arm-linux-gnueabihf/lib/ld-linux-armhf.so.3 /lib/ld-linux-armhf.so.3

## Compilar y ejecutar

    Para compilar nuestro código en C++:
    
    $ arm-linux-gnueabihf-g++ <ARCHIVO A COMPILAR> -L /home/perseo/Desktop/SonarImaging/lib -lstdc++fs -I /home/perseo/Desktop/SonarImaging/include -lbvtsdk -o <NOMBRE DEL ARCHIVO EJECUTABLE>

    Si queremos compilar el archivo sonar_main.cpp para generar pings de la cabeza 1 deberemos abrir este archivo y editar la variable "head_num" para que sea igual a 1. Despues, en la consola de comandos:

    $ arm-linux-gnueabihf-g++ sonar_main.cpp -L /home/perseo/Desktop/SonarImaginglib -lstdc++fs -I /home/perseo/Desktop/SonarImaging/include -lbvtsdk -o main_head_1

    Si queremos compilar el archivo last_image.cpp para generar imagenes a partir de los archivos .son de la cabeza 1 deberemos abrir este archivo y editar la variable "head_num" para que sea igual a 1. Despues, en la consola de comandos:

    $ arm-linux-gnueabihf-g++ last_image.cpp -L /home/perseo/Desktop/SonarImaginglib -lstdc++fs -I /home/perseo/Desktop/SonarImaging/include -lbvtsdk -o get_image_head_1

    Para ejecutar nuestro código:

    $ export LD_LIBRARY_PATH=/home/perseo/Desktop/SonarImaging/
    $ python3 sonar_process.py

    O si queremos ejecutar cada proceso por separado:

    $ export LD_LIBRARY_PATH=/home/perseo/Desktop/SonarImaging/
    $ ./main_head_1
    $ ./get_image_head_1

## NOTA

ASEGURAR QUE LOS PATHS A LAS LIBRERIAS SON LOS CORRECTOS, ES POSIBLE QUE SU PATH NO SEA:\
    - '/home/perseo/Desktop/SonarImaging/lib'\
    - '/home/perseo/Desktop/SonarImaging/include'\
Y DEBA CORREGIRLO, POR EJEMPLO:\
    - '/home/swise2/Desktop/SonarImaging/lib'\
    - '/home/swise2/Desktop/SonarImaging/include'\







