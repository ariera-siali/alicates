import streamlit as st
import os
import json
import subprocess
import requests
import time
from logging_formatter import logger
from urllib.parse import urlparse, urlunparse



def cargar_info_modelos(ruta_modelos):    
    """
    Carga la configuración de modelos desde un archivo JSON.

    Args:
        ruta_modelos (str): Ruta al archivo JSON que contiene la configuración de los modelos.

    Returns:
        dict: Diccionario con la configuración de los modelos.
    """    
    with open(ruta_modelos, "r") as file:
        return json.load(file)



def guardar_info_modelos(info_modelos, ruta_modelos):    
    """
    Guarda la información actualizada de los modelos en un archivo JSON.

    Args:
        info_modelos (dict): Diccionario con la información actualizada de los modelos.
        ruta_modelos (str): Ruta al archivo JSON donde se guardará la información.
    """
    with open(ruta_modelos, "w") as file:
        json.dump(info_modelos, file, indent=4)

def cargar_modelo(ruta_destino, ruta_modelos):
    """
    Carga y muestra la interfaz para gestionar los pesos de modelos YOLO.

    Args:
    ruta_destino (str): Ruta del directorio donde se guardarán los pesos.
    ruta_modelos (str): Ruta del archivo JSON que contiene la configuración de modelos YOLO.
    """
    st.set_page_config(layout="wide")
    
    col1, col2 = st.columns([9, 9])
    
    if 'file_uploader_key' not in st.session_state:
        st.session_state['file_uploader_key'] = 0

    info_modelos = cargar_info_modelos(ruta_modelos)
 

    with col1:
        st.title("Cargar Pesos")
        with st.popover("Pesos Actualmente en Funcionamiento"):
            pesos_actuales(info_modelos)
        pesos_nuevos = st.file_uploader("Arrastrelos y suelte los nuevos pesos aquí para usarlos luego", type=["pt"], key=st.session_state['file_uploader_key'])
        comprobar_modelo(pesos_nuevos, ruta_destino)

    with col2:
        st.title("Subir Pesos")
        modelos_nombres = list(info_modelos.keys())
        modelo_seleccionado = st.selectbox("Selecciona el modelo de YOLO que quiere editar:", [""] + modelos_nombres)
        pesos_disponibles = os.listdir(ruta_destino)
        pesos_seleccionados = st.selectbox("Selecciona los pesos que desee poner en funcionamiento:", [""] + pesos_disponibles)
        
        if st.button("Cargar Pesos"):
            cargar_pesos(pesos_seleccionados, modelo_seleccionado, info_modelos, ruta_modelos)
    if pesos_nuevos:
        time.sleep(2)
        st.rerun()
        

def pesos_actuales(info_modelos):
    """
    Muestra los pesos actuales para cada modelo.
    """
    st.divider()
    for key, value in info_modelos.items():
        st.write(f"Modelo: {key} usando los pesos: {value['weights']}")
        st.divider()

def cargar_pesos(pesos_seleccionados, modelo_seleccionado, info_modelos, ruta_modelos):
    """
    Carga los pesos seleccionados para un modelo YOLO específico y actualiza la información del modelo.

    Args:
    pesos_seleccionados (str): Nombre del archivo de pesos seleccionado.
    modelo_seleccionado (str): Modelo YOLO seleccionado para la carga de pesos.
    info_modelos (dict): Diccionario con información de todos los modelos disponibles.
    ruta_modelos (str): Ruta del archivo JSON de modelos.
    """
    if pesos_seleccionados and modelo_seleccionado:
            # Actualizar la información de los modelos de YOLO con los pesos seleccionados
            info_modelos[modelo_seleccionado]["weights"] = pesos_seleccionados
            url = info_modelos[modelo_seleccionado]["url"]
            guardar_info_modelos(info_modelos, ruta_modelos)
            post_api_yolo(url, pesos_seleccionados)
    else:
        st.warning("Por favor selecciona un modelo y unos pesos antes de cargar.")

def comprobar_modelo(pesos_nuevos, ruta_destino):
    """
    Comprueba si los pesos nuevos ya existen en el destino y permite al usuario cambiar el nombre si es necesario.

    Args:
    pesos_nuevos (UploadedFile): Archivo cargado por el usuario.
    ruta_destino (str): Ruta del directorio donde se guardarán los pesos.

    Returns:
    None: Esta función no retorna valores sino que ejecuta acciones de IO y muestra información en la interfaz.
    """
    if pesos_nuevos is not None:
        archivo_destino = os.path.join(ruta_destino, pesos_nuevos.name)
        
        if os.path.exists(archivo_destino):
            st.warning(f"El archivo {pesos_nuevos.name} ya existe.")
            nuevo_nombre = st.text_input("Ingresa un nuevo nombre para el archivo:", pesos_nuevos.name)
            
            if st.button("Guardar archivo"):
                if nuevo_nombre:
                    archivo_destino = os.path.join(ruta_destino, nuevo_nombre)                    
                    if os.path.exists(archivo_destino):
                        st.error("Este nombre ya está en uso. Por favor, elige un nombre diferente.")
                    else:
                        guardar_archivo(pesos_nuevos, archivo_destino)
                        st.session_state['file_uploader_key'] += 1

        else:
            guardar_archivo(pesos_nuevos, archivo_destino)
            pesos_nuevos = None
            st.session_state['file_uploader_key'] += 1
           
def guardar_archivo(archivo, ruta):
    """
    Guarda el contenido del archivo subido en una ubicación específica del sistema de archivos.

    Args:
        archivo: El archivo cargado por el usuario a guardar.
        ruta (str): La ruta completa donde se guardará el archivo.

    Returns:
        None
    """
    with open(ruta, "wb") as f:
        f.write(archivo.getvalue())
    st.success(f"El archivo ha sido guardado correctamente en {ruta}.")

def cargar_info_modelos(ruta_modelos):
    """
    Carga la configuración de modelos desde un archivo JSON.

    Args:
        ruta_modelos (str): La ruta al archivo JSON que contiene la configuración de los modelos.

    Returns:
        dict: Un diccionario con la configuración cargada desde el archivo JSON.
    """
    with open(ruta_modelos, "r") as file:
        return json.load(file)

def post_api_yolo(url, pesos_seleccionados):
    """
    Envía una solicitud POST para cargar pesos en un modelo a través de una API Yolo.

    Args:
        url (str): La URL de la API Yolo a la que se hace la solicitud.
        pesos_seleccionados (str): El nombre del archivo de pesos seleccionado para cargar.

    Returns:
        None
    """
    try:
        # Construir la URL objetivo a partir de la url del modelo configurado
        parsed = urlparse(url)
        host = parsed.hostname
        port = parsed.port

        # Si la URL apunta a localhost dentro de un contenedor, reemplazar
        # por el nombre del servicio docker correspondiente.
        mapping = {5001: 'api-yolo', 5002: 'api-yolo-alicates'}
        if host in ('localhost', '127.0.0.1'):
            if port in mapping:
                new_netloc = f"{mapping[port]}:{port}"
                parsed = parsed._replace(netloc=new_netloc)
                logger.info(f"Reemplazando host localhost por {mapping[port]} para puerto {port}")
            else:
                logger.info("Host localhost detectado pero el puerto no está en el mapeo; usando la URL tal cual.")

        base = urlunparse(parsed).rstrip('/')
        endpoint = f"{base}/models/load_model?model_name={pesos_seleccionados}&slices=false"
        logger.info(f"Enviando petición a {endpoint}")
        response = requests.post(endpoint)
        
        # Verificar si la solicitud fue exitosa
        if response.status_code == 200:
            # Procesar la respuesta si el código de estado indica éxito
            logger.info(f"Carga exitosa: {response.text}")
            st.success(f"¡Los pesos {pesos_seleccionados} han sido cargados de manera exitosa!")
            time.sleep(2)
            st.rerun()
        elif response.status_code == 404:
            # Manejar casos donde el recurso no fue encontrado
            logger.info("Error 404: No encontrado.")
            st.warning("Error 404: No encontrado.")
            time.sleep(2)
            st.rerun()
        elif response.status_code == 500:
            # Manejar errores del servidor
            logger.info("Error 500: Error interno del servidor.")
            st.warning("Error 500: Error interno del servidor.")
            time.sleep(2)
            st.rerun()
        elif response.status_code == 422:
            # Manejar errores del servidor
            logger.info("Error 422: Se ha intentado cargar pesos de YoloV5 en YoloV8.")
            st.warning("Error 422: Se ha intentado cargar pesos de YoloV5 en YoloV8.")
            time.sleep(2)
            st.rerun()
        elif response.status_code == 426:
            # Manejar errores del servidor
            logger.info("Error 426: Problemas al cargar el archivo. Revise que el archivo se encuentra en la ubicacion correcta y tiene el nombre y la extension indicada.")
            st.warning("Error 426: Problemas al cargar el archivo. Revise que el archivo se encuentra en la ubicacion correcta y tiene el nombre y la extension indicada.")
            time.sleep(2)
            st.rerun()
        elif response.status_code == 427:
            # Manejar errores del servidor
            logger.info("Error 427: Tipo de archivo incorrecto. Revise que el archivo es un .pt.")
            st.warning("Error 427: Tipo de archivo incorrecto. Revise que el archivo es un .pt.")
            time.sleep(2)
            st.rerun()
        else:
            # Manejar otros códigos de estado HTTP
            logger.info(f"Error {response.status_code}: {response.text}")
            st.warning(f"Error {response.status_code}: {response.text}")
            time.sleep(2)
            st.rerun()
    
    except requests.exceptions.RequestException as e:
        # Manejar errores generales de la solicitud, como problemas de red
        logger.info(f"Error al realizar la solicitud: {e}")
        st.error(f"Error al realizar la solicitud")
        time.sleep(2)
        st.rerun()

def main():
    # Carpeta donde se guardarán los pesos
    ruta_destino = "/weights"

    # Ruta del archivo con la información de los modelos de YOLO
    ruta_modelos = "/cfgs/cfg_ml.json"

    # Ruta del archivo de configuración de cámaras
    ruta_config_camaras = "/cfgs/cfg_cam.json"
    
    cargar_modelo(ruta_destino, ruta_modelos)


if __name__ == '__main__':
    main()