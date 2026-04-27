
from enum import IntEnum
from os import getenv
import time
from logging_formatter import logger
import project_code as pc
import mlrequests as mlr
from detectron2 import Detectron2APIHandler
from pyplc import create_plc
import sys
from element.element import Element
from bot_telegram import bot
from publisher2 import Publisher2
from pycam import Camera


def system_setup(tiempo_espera=40):
    logger.info('Esperando {} segundos a que'
                ' levanten todos los contenedores...'.format(tiempo_espera))
    time.sleep(tiempo_espera)
    logger.info('Iniciando sistema...')
    # telegram_bot = _load_telegram_bot()
    publisher = _load_publisher()
    plc = _load_plc()
    models, cameras = _load_element_models()
    algoritmos = _load_ml()
    return publisher, plc, models, algoritmos, cameras


def _load_ml():
    models_cfg = pc.load_json("/cfgs/cfg_ml.json")
    models = {}

    for name, model in models_cfg.items():
        if model["ia"] == ml_models.YOLO.name:
            weights = model["weights"]
            models[name] = mlr.YoloAPIHandler(model["url"])
            response = models[name].load_model(model["weights"])
        # elif model["ia"] == ml_models.YOLO_SEG.name:
        #     weights = model["weights"]
        #     models[name] = YOLOv8_Segmentation_APIHandler(model["url"])
        #     response = models[name].load_model(model["weights"])
        elif model["ia"] == ml_models.DETECTRON2.name:
            weights = model["weights"]
            models[name] = Detectron2APIHandler(model["url"])
            response = models[name].load_model(
                model["model_cfg"], model["weights"], model["names"])
        else:
            logger.error('El modelo ML {}: no puede ser de tipo: {}.'
                         'Elige entre: {}'.format(
                            name, model["ia"], ["YOLO", "DETECTRON2"]))
            sys.exit(1)
        if not response['success']:
            logger.error('El modelo: {} no se ha cargado,'
                         ' por el motivo: {}'.format(name, response))
            sys.exit(1)
        logger.info('Se ha cargado el modelo: {} de tipo {}'
                    ' con los weights: {}'.format(
                        name, model["ia"], weights))
    return models


def _load_plc():
    plc = create_plc(getenv("PLC_CONNECTION_TYPE"), getenv("PATH_JSON_PLC"))
    return plc


def _load_element_models():
    path_json_model = getenv("PATH_JSON_MODEL")
    models_json = pc.load_json(path_json_model)
    models = {}
    logger.info('Cargando modelos de element: {}'.format(models_json.keys()))
    for model_name in models_json.keys():
        models[model_name] = Element.from_file(path_json_model, model_name)
        logger.info("Modelo cargado: {}".format(model_name))
    cameras = Camera.load_cameras_from_file(getenv('PATH_JSON_CAMERAS'))
    logger.info('Camaras cargadas')
    return models, cameras


def _load_telegram_bot():
    telegram_bot = bot.Bot.from_json(getenv("PATH_JSON_BOT_TELEGRAM"))
    telegram_bot.awaiking()
    return telegram_bot


def _load_publisher():
    publisher = Publisher2("localhost", "9999", 1)
    return publisher


class ml_models(IntEnum):
    YOLO = 1
    DETECTRON2 = 2
