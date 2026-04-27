from logging_formatter import logger
import cv2
from os import getenv
import json
from element.element import Element
from element.detection import Detection
import zona_mecanizada as zm
from datetime import datetime
from area import get_area_from_detections


def model_change(plc, model, publisher):
    """This reads the bit of change reference to know if the model has changed.

    Args:
        plc (class): the plc where you want to read
        models (dict): the dictionary with the models
    """

    # Leemos si hay orden de cambio de programa
    change_prog = plc.read("changePrg")
    model_name = model.model

    if change_prog:
        logger.info("¡Cambiando de referencia!")
        # Leemos el modelo nuevo
        model_name = select_model(plc)
        publisher.put_current_reference(model_name)
        # model = Element.from_file(getenv("PATH_JSON_MODEL"), model_name)
        # logger.info('Selecionado elemento: {}'.format(model.get_info()))
        # Escribimos nuestro programa actual activo.
        if model_name == 'pieza_6855':
            n_prog = 2
        elif model_name == 'pieza_6375':
            n_prog = 1
        elif model_name == 'alicates':
            n_prog = 3
        plc.write("nroPrg", n_prog)
    return model_name


def select_model(plc):
    """This function reads the reference of the element to know the model in
       the production line.
    Args:
        plc (class): The plc where you want to read
        models (dict): The dictionary with the models
    Returns:
        str: The selected model string.
    """
    selected_model = plc.read("prgAct")

    if selected_model == 2:
        selected_model = 'pieza_6855'
        logger.info(f'Modelo leido: {selected_model}')
    elif selected_model == 1:
        selected_model = 'pieza_6375'
        logger.info(f'Modelo leido: {selected_model}')
    elif selected_model == 3:
        selected_model = 'alicates'
        logger.info(f'Modelo leido: {selected_model}')
    else:
        logger.error(f'Error en la lectura de modelo del PLC. Se esta recibiendo: {selected_model}')
        selected_model = None

    return selected_model


def get_view_sequence(model):
    """This function returns the sequence of views for each picture of the program

    Args:
        model (class): the model selected

    Returns:
        list: a list of the views
    """
    if model.model == 'pieza_6855':
        view_sequence = [['cenital'],
                         ['frontal_1'],
                         ['frontal_2'],
                         ['frontal_3'],
                         ['frontal_4']]

    elif model.model == 'pieza_6375':
        view_sequence = [['frontal_1', 'cenital_1'],
                         ['frontal_1', 'cenital_1'],
                         ['frontal_2', 'cenital_2'],
                         ['frontal_3', 'cenital_3'],
                         ['frontal_4', 'cenital_4']]
    return view_sequence


def test_yolo(yolo, img_path, plc):
    """This function test if the yolo has been loaded correctly

    Args:
        yolo (class): the yolo object
        img_path (str): path to the image
        plc (class): the plc that you want to use
    """
    # Inferencia de prueba para ver si hay error en Yolo
    image = cv2.imread(img_path)
    detection = yolo.predict_img_detections(image)
    if detection is None:
        logger.error('Failed to load the YOLO model.')
        plc.write('errorcode', 1)


def check_reset(plc, n_foto):
    reset = plc.read("reset")

    if reset:
        logger.warning("¡Se ha RESETEADO el ciclo a pos_robot!")
        n_foto = 0
        plc.write("reset", False)
    return n_foto


def check_reset_2(plc, new_element, model, n_foto):
    reset_2 = plc.read("reset_2")

    if reset_2:
        logger.warning("¡Se ha RESETEADO el ciclo en pinza!")
        plc.write("reset_2", False)
        # Se quita la pos_robot de la lista
        views_sequence = model.views_sequence[1:]
        n_foto = 1
        logger.debug('Secuencia despues reset_2: {}'.format(views_sequence))
    else:
        views_sequence = new_element.views_sequence
    return views_sequence, n_foto


def image2bytes(image, format=".jpg"):
    import io
    is_success, im_buf_arr = cv2.imencode(format, image)
    io_buf = io.BytesIO(im_buf_arr)
    return io_buf.getvalue()


def classify_element(model, element):
    """Obtain the OK state of each roi:
    * If doesn't need classification, true if has been detected (has detection)
    * The same case but the roi is an anomaly, False
    * If classify, listen the model
    * If the confidence of the model is lower than threshold, fix bias
    Bias helps to tunning False positives and false negatives
    Args:
        model (object): an ML handler object (YOLO)
        element (object): Element type object
    Returns:
        element (object):
    """
    element.timer("classify rois")
    for name, roi in element.rois.items():
        if roi.detection is None:
            element.rois[name].ok = None
        elif roi.toclassify:
            clase, confidence = model.predict_class(roi.img)["data"][0]
            if '_ok' in clase.lower():
                element.rois[name].ok = True
            if '_ko' in clase.lower():
                element.rois[name].ok = False
            element.rois[name].confidence_classification = confidence

    for name, anomaly in element.anomalies.items():
        if anomaly.detection is None:
            element.anomalies[name].ok = None
        elif anomaly.toclassify:
            clase, confidence = model.predict_class(anomaly.img)["data"][0]
            if '_ok' in clase.lower():
                element.anomalies[name].ok = True
            if '_ko' in clase.lower():
                element.anomalies[name].ok = False
            element.anomalies[name].confidence_classification = confidence
        else:
            element.anomalies[name].ok = False

    pieces = list(element.rois.values()) + list(element.anomalies.values())
    if [piece.ok for piece in pieces if piece.ok is not None]:
        print("EL OK DE LAS PIEZAS: ",[piece.ok for piece in pieces if piece.ok is not None])
        print("EL MAX ES: ",max([piece.ok for piece in pieces if piece.ok is not None]))
        element.ok = max([piece.ok for piece in pieces if piece.ok is not None])
        print("ELEMENT OK: ", element.ok)
    else:
        element.ok = element.__bool__()
    element.timer.stop()
    return element





def load_json(path):
    """Load json file.
    Args:
        path (str): string with the path to the json files.
                    e.g. "/data/model.json"
    Returns:
        dict: json parsed as python dictionary.
    """
    with open(path) as json_file:
        return json.load(json_file)


def resize(img, scale_percent):

    # calculate the 50 percent of original dimensions
    width = int(img.shape[1] * scale_percent / 100)
    height = int(img.shape[0] * scale_percent / 100)

    # dsize
    dsize = (width, height)

    # resize image
    output = cv2.resize(img, dsize)

    return output


def classify_positivos_poros_def_sup(element):
    for anomaly in element.anomalies.values():
        if anomaly.name == 'positivo' or anomaly.name == 'poro':
            if (anomaly.view.name == 'frontal_1' or
                    anomaly.view.name == 'frontal_2' or
                    anomaly.view.name == 'frontal_3' or
                    anomaly.view.name == 'frontal_4'):
                # Se aplica la logica para determinar si el poro o positivo
                # estan en la zona no mecanizada
                res = zm.anomaly_in_zona_mec_v2(
                    anomaly.view.img, anomaly.detection.bbox)
                logger.info("{} en zona no mecanizada? {}".format(
                    anomaly.name, res))

                if not res:
                    anomaly.ok = anomaly.results.OK

                # Si el positivo es muy grande aunque este en la zona mecanizada se manda a rework
                if anomaly.name == 'positivo':
                    area = _getArea(anomaly.detection.bbox)
                    if area > 0.19:
                        logger.warning('POSITIVO con area:{} VA REWORK POR GRANDE')
                        anomaly.ok = anomaly.results.REWORK
                    elif area < 0.03:
                        logger.warning('POSITIVO con area:{} VA OK POR PEQUEÑO')
                        anomaly.ok = anomaly.results.OK
        elif anomaly.name == 'ojo_tapado':
            if anomaly.view.name == 'frontal_3':
                # Se aplica la logica para determinar si el poro o positivo
                # estan en la zona no mecanizada
                res = zm.anomaly_in_zona_mec_v2(
                    anomaly.view.img, anomaly.detection.bbox)
                logger.info("{} en zona no mecanizada? {}".format(
                    anomaly.name, res))

                if not res:
                    anomaly.ok = anomaly.results.REWORK

# def check_area_size(areas):
#     """Check if the area is big enough to be considered a defect
#     Args:
#         areas (list): list of areas to check
#     Returns:
#         bool: True if the area is big enough, False otherwise   
#     """
#     if len(areas) == 1:
#         logger.info("Area dedo: {}".format(areas[0]))
#         return areas[0] >= int(getenv('THRESHOLD_DEDO'))
#     return False


def classify_dedo(element, detectron2):
    if element.rois["dedo"].img is not None:
        detections = detectron2.predict_img_detections(element.rois["dedo"].img)
        areas = get_area_from_detections(element.rois["dedo"].img, detections)
        # dedo_ok = check_area_size(areas)
        if len(areas) == 1:
            logger.info("Area dedo: {}".format(areas[0]))
            if areas[0] >= 20600:
                element.rois['dedo'].ok = element.results.OK
            elif areas[0] >= 20100 and areas[0] < 20600:
                element.rois['dedo'].ok = element.results.REWORK        
            else:
                element.rois['dedo'].ok = element.results.KO
        ok = [anomaly.ok for anomaly in element.anomalies.values()] + [roi.ok for roi in element.rois.values()]
        if ok:
            # element.ok = element.results(min(ok))
            element.ok = min(ok)
        else:
            element.ok = element.results.OK
    else:
        logger.warning("NO SE HA DETECTADO DEDO")
        element.ok = element.results.KO


def classify_reworks(element):
    classify_positivos_poros_def_sup(element)
    ok = [anomaly.ok for anomaly in element.anomalies.values()] + [roi.ok for roi in element.rois.values()]
    if ok:
        element.ok = min(ok)
    else:
        element.ok = element.results.OK


def get_detections(model, element, thresh=0.25, inference_size=640):
    """Made inference over view images and return a list of detections
    Args:
        model (object): an ML handler object (YOLO)
        element (object): Element type object
        thresh (float, optional): below this value ignore the detection.
        Defaults to 0.25.
    Returns:
        detections [list]: 
    """
    element.timer("get detections")
    detections = []
    for view in element.views.values():
        if view.img is None:
            continue
        # cv2.imwrite('/files/imgs/17_mar/kos/' + view.name + datetime.now().strftime("%Y_%m_%d_%H_%M_%S") + '.jpg', view.img)
        response = model.predict_img_detections(view.img, thresh=thresh, inference_size=inference_size)
        print("RESPUESTA: ", response)
        for detection in response['data']:
            detection['view'] = view
            detection['confidence'] = float(detection['confidence']) 
            detections.append(detection)
    element.timer.stop()
    return [Detection(**detection) for detection in detections]


def crop_view(img, nombre_vista, pieza): # pieza_6375/pieza_6855 grande/pequeña
    """Crop images to get only the part of interest.
    Args:
        img (np.array): image to crop
        nombre_vista (str): name of the view
        pieza (str): name of the piece
    Returns:
        np.array: cropped image
    """

    views = {
        # y_arriba, y_abajo, x_izquierda, x_derecha
        'pieza_6855': {
            'pos_robot': (0.1, 0.47, 0.2, 0.53),
            'frontal_1': (0.05, 0.64, 0.32, 0.65),
            'frontal_2': (0.05, 0.64, 0.3, 0.59),
            'frontal_3': (0.05, 0.64, 0.23, 0.59),
            'frontal_4': (0.05, 0.64, 0.3, 0.59),
            'cenital': (0.28, 0.72, 0.36, 0.6)
        },

        'pieza_6375': {
            'cenital_1': (0.19, 0.83, 0.32, 0.66),
            'cenital_2': (0.18, 0.83, 0.4, 0.83),
            'cenital_3': (0.17, 0.72, 0.38, 0.87),
            'cenital_4': (0.1, 0.72, 0.39, 0.82),
            'cenital_5': (0.18, 0.75, 0.4, 0.81),
            'frontal_1': (0.01, 0.72, 0.24, 0.72),
            'frontal_2': (0.03, 0.78, 0.24, 0.7),
            'frontal_3': (0.03, 0.78, 0.24, 0.62),
            'frontal_4': (0.03, 0.78, 0.2, 0.65),
            'frontal_5': (0.01, 0.78, 0.26, 0.65),
            'robot_cenital': (0, 0.68, 0.37, 0.83),
            'robot_frontal': (0, 0.5, 0.15, 0.6)
        },

        "alicates": {
            "lateral_1": (0, 1, 0.3, 0.7),
            "frontal_1": (0.0227, 0.2961, 0.2852, 0.7017),
            "lateral_2": (0.0073, 1, 0.35, 0.65),
            "lateral_3": (0, 1, 0, 1),
            "lateral_4": (0.0, 1, 0, 1),
            "cenital_1": (0.3333, 0.5063, 0.4663, 0.644),
            "cenital_2": (0.2608, 0.4535, 0.4658, 0.6411),
            "lateral_5": (0, 1, 0, 1)
        }
    }

    h, w, _ = img.shape
    x = views[pieza][nombre_vista]
    return img[int(x[0]*h):int(x[1]*h), int(x[2]*w):int(x[3]*w), :]

# def get_detections_plus_image(model, element, thresh=0.25, inference_size=640):
#     """Made inference over view images and return a list of detections
#     Args:
#         model (object): an ML handler object (YOLO)
#         element (object): Element type object
#         thresh (float, optional): below this value ignore the detection.
#         Defaults to 0.25.
#     Returns:
#         detections [list]: 
#     """
#     element.timer("get detections")
#     detections = []
#     for view in element.views.values():
#         if view.img is None:
#             continue
#         response = model.predict_img_plus_detections(view.img, thresh=thresh, inference_size=inference_size)
#         # print("RESPUESTA: ", response)
#         img, detections2 = response['data']
#         view.img = img
#         for detection in detections2:
#             detection['view'] = view
#             detection['confidence'] = float(detection['confidence']) 
#             detections.append(detection)
    
#     element.timer.stop()
#     print('HOLA')
#     return [Detection(**detection) for detection in detections]


def _getArea(box):
    area_bbox = (box[2] * box[3]) *100
    logger.info('AREA DE POSITIVO: {}'.format(area_bbox))
    return area_bbox


def apply_thresholds(element):
    """aplicar los thresholds aquí porque en element no funcionan todavía (mirar anomaly.py
    en la funcion apply_thresholds, hay que corregir para que este algo similar a este codigo)

    Args:
        element (Element): Elemento que se quiere actualizar con thresholds
    """
    print("ANOMALIAS: ", element.anomalies)
    for anomaly in element.anomalies.values():
        print("ANOMALIA: ", anomaly)
        if anomaly.ignore or anomaly.confidence_detection < anomaly.threshold:
            anomaly.ok = max(element.results)
        elif anomaly.confidence_detection >= anomaly.threshold:
            anomaly.ok = anomaly.bias
    print("ROIS: ", element.rois)
    for roi in element.rois.values():
        print("ROI: ", roi)
        if roi.confidence_detection:
            if roi.ignore or roi.confidence_detection < roi.threshold:
                roi.ok = max(element.results)
            elif roi.confidence_detection >= roi.threshold:
                roi.ok = roi.bias
        else:
            roi.ok = min(element.results)
    ok = [anomaly.ok for anomaly in element.anomalies.values()] + [roi.ok for roi in element.rois.values()]
    if ok:
        element.ok = min(ok)
    else:
        element.ok = element.results.OK