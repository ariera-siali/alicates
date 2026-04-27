from logging_formatter import logger
from os import getenv
import time
import copy
from rich.pretty import pprint
import project_code as pc
from system_setup import system_setup
import cv2


def main():
    publisher, plc, models, algoritmos, cameras = system_setup(0)
    publisher.post_references(models, getenv("PATH_JSON_MODEL"))
    model_name = pc.select_model(plc)
    publisher.put_current_reference(model_name)
    model = models[model_name]
    logger.info(f'Selecionado modelo: {model.get_info()}')
    logger.info('Elementos cargados')
    publisher.log('Elementos cargados')

    # Escribimos la señal ready al PLC
    plc.write("ready", True)

    pasa_ko = True
    pasa_ok = False

    # Escribimos nuestro programa actual activo.
    if model.model == 'pieza_6855':
        n_prog = 2
    elif model.model == 'pieza_6375':
        n_prog = 1
    elif model.model == 'alicates':
        n_prog = 3
    plc.write("nroPrg", n_prog)
    # Reset de variables
    n_foto = 0
    plc.set_busy(False)
    plc.write("res", 0)

    while True:
        # telegram_bot.heartbeat()
        publisher.login()
        plc.heartbeat()
        # Revisamos si nos han mandado señal de cambio de referencia
        model_name = pc.model_change(plc, model, publisher)
        if n_foto == 0:
            model = publisher.update_new_element(models)
            new_element = copy.deepcopy(models[model_name])

        # Revisamos reinicio de secuencia
        # En este reinicio se vuelve a la posicion cero.
        # Se realiza cuando no hay pieza en la pinza.
        n_foto = pc.check_reset(plc, n_foto)
        # En este reinicio se comienza a hacer fotos
        # una vez ya esta colocada la pieza en el soporte
        # habiendo guardado ya la foto de pos_robot
        new_element.views_sequence, n_foto = pc.check_reset_2(
            plc, new_element, model, n_foto)

        if plc.read('trigger'):
            if model.model == 'pieza_6855' or model.model == 'pieza_6375':
                plc.write("trigger", False)
                plc.set_busy(True)
                n_foto += 1
                if n_foto == 1:
                    time.sleep(.2) # este sleep evita que coja el trigger de la foto 2 muy rapido
                    pasa_ok = plc.read("ok_control_pasa")
                    pasa_ko = plc.read("ko_control_pasa")
                    print('pasa_ok', pasa_ok)
                    print('pasa_ko', pasa_ko)
                logger.info(f'Tomando foto número: {n_foto}/{len(model.views_sequence)}')
                publisher.log(f'Tomando foto número: {n_foto}/{len(model.views_sequence)}')
                views_current = new_element.views_sequence[0]
                # TODO PROBAR EN FABRICA
                # Sleep para evitar vibracion al abatir la pieza grande
                if new_element.model == 'pieza_6375' and n_foto == 3:
                    time.sleep(.3)
                # elif new_element.model == 'pieza_6375' and n_foto == 1:
                #     time.sleep(.3)
                new_element.update_views(cameras)
                time.sleep(1)
                for view in views_current:
                    new_element.views[view].img = pc.crop_view(
                        new_element.views[view].img, view, new_element.model)
                    new_element.views[view].img = cv2.cvtColor(new_element.views[view].img, cv2.COLOR_BGR2RGB)
                if new_element.model == 'pieza_6375':
                    time.sleep(.1)
                    plc.set_busy(False)
                if new_element.views_sequence:
                    if new_element.model == 'pieza_6855':
                        plc.set_busy(False)
                else:
                    if new_element.model == 'pieza_6855':
                        plc.set_busy(False)
                    logger.info("SECUENCIA COMPLETA")
                    publisher.log("Secuencia completa")
                    n_foto = 0
                    prev_time = time.time()
                    detections = pc.get_detections(
                        algoritmos['yolo'], new_element,
                        thresh=0.1, inference_size=1280)

                    logger.info(f'Tiempo de inferencia: {time.time() - prev_time}')
                    logger.info('Detecciones: {}'.format(detections))
                    new_element.update_rois(detections)
                    pc.apply_thresholds(new_element)
                    if new_element.model == 'pieza_6855':
                        print('clasificando')
                        pc.classify_reworks(new_element)
                        pc.classify_dedo(new_element, algoritmos['detectron2'])
                    logger.info("este es el elemento: ")
                    pprint(new_element.get_info())
                    logger.info("El elemento esta: {}".format(new_element.ok.name))
                    publisher.log("El elemento esta: {}".format(new_element.ok.name))

                    if pasa_ok and not pasa_ko:
                        logger.info('Control pasante OK')
                        publisher.log('Control pasante OK')
                        control_pasante = True
                    elif pasa_ko and not pasa_ok:
                        logger.error('Control pasante KO')
                        publisher.log('Control pasante KO')
                        control_pasante = False
                    else:
                        logger.error('Resultado control pasante incorrecto')
                        publisher.log('Resultado control pasante incorrecto')

                    if control_pasante:
                        if new_element.ok == new_element.results.OK:
                            result = 1  # OK
                        elif new_element.ok == new_element.results.KO:
                            result = 2  # KO
                        elif new_element.ok == new_element.results.REWORK:
                            result = 3  # Rework
                    else:
                        if new_element.ok == new_element.results.OK:
                            result = 3  # REWORK
                        elif new_element.ok == new_element.results.KO:
                            result = 2  # KO
                        elif new_element.ok == new_element.results.REWORK:
                            result = 3  # Rework

                    logger.info(f'Resultado enviado al PLC: {result}')
                    plc.write("res", result)
                    publisher.post_element(new_element)
            elif model.model == 'alicates':
                if n_foto == 0:
                    plc.write("res", 0)
                plc.write("trigger", False)
                plc.set_busy(True)
                views_current = new_element.views_sequence[0]
                new_element.update_views(cameras)
                n_foto += 1
                time.sleep(.2)
 
                logger.info(f'Tomando foto número: {n_foto}/{len(model.views_sequence)}')
                publisher.log(f'Tomando foto número: {n_foto}/{len(model.views_sequence)}')
 
                for view in views_current:
                    new_element.views[view].img = pc.crop_view(
                        new_element.views[view].img, view, new_element.model)
                    new_element.views[view].img = cv2.cvtColor(new_element.views[view].img, cv2.COLOR_BGR2RGB)
 
                if not new_element.views_sequence:
                    logger.info("SECUENCIA COMPLETA")
                    publisher.log("Secuencia completa")
                    n_foto = 0
                    prev_time = time.time()
                    detections = pc.get_detections(
                        algoritmos['yolo_alicates'], new_element, inference_size=640)
 
                    logger.info(f'Tiempo de inferencia: {time.time() - prev_time}')
                    logger.info(f'Detecciones: {detections}')
                    new_element.update_rois(detections)
                    pc.apply_thresholds(new_element)
 
                    # CONDICIONES DE INSPECCIÓN ALICATES (según catálogo cliente)
                    # apply_thresholds evalúa cada anomalía por confianza de forma individual.

                    # CALIBRACIÓN: píxeles por milímetro en vista lateral
                    # El catálogo indica que la zona total de dientes mide:
                    #   · 8.0 mm en piezas grandes (refs. 6907, 6908)
                    #   · 7.6 mm en piezas pequeñas (refs. 5763, 5764)
                    #
                    # Procedimiento de calibración (hacer una sola vez en fábrica):
                    #   1. Abre una imagen lateral_1 en un visor (p.ej. cv2.imshow o
                    #      el propio publisher).
                    #   2. Mide con el ratón cuántos píxeles ocupa el ancho de los
                    #      dientes de extremo a extremo → ese es ANCHO_DIENTES_PX.
                    #   3. Sustituye el valor None de abajo por ese número.
                    #
                    # Ejemplo: si los dientes miden 304 px en lateral_1 de pieza grande
                    #   → ANCHO_DIENTES_PX = 304
                    #   → PX_POR_MM_LATERAL = 304 / 8.0 = 38.0 px/mm
                    ANCHO_DIENTES_PX      = None   # ← RELLENAR con medición real
                    ANCHO_DIENTES_MM_GRANDE  = 8.0   # mm (catálogo)
                    ANCHO_DIENTES_MM_PEQUENA = 7.6   # mm (catálogo)

                    # Seleccionar mm según sub-referencia leída del PLC
                    _sub_ref = None
                    try:
                        _sub_ref = str(plc.read('sub_ref')).strip()
                    except Exception:
                        pass
                    _ancho_mm = (ANCHO_DIENTES_MM_PEQUENA
                                 if _sub_ref in ('5763', '5764')
                                 else ANCHO_DIENTES_MM_GRANDE)

                    if ANCHO_DIENTES_PX is not None:
                        PX_POR_MM_LATERAL = ANCHO_DIENTES_PX / _ancho_mm
                        logger.info(
                            f'Calibración lateral: {ANCHO_DIENTES_PX} px / {_ancho_mm} mm'
                            f' = {PX_POR_MM_LATERAL:.2f} px/mm')
                    else:
                        PX_POR_MM_LATERAL = None
                        logger.warning(
                            'PX_POR_MM_LATERAL no calibrado — mide ANCHO_DIENTES_PX en'
                            ' una imagen lateral y rellena la constante')

                    # PASO DE DIENTE: distancia X entre centros de dientes adyacentes
                    # TODO: rellenar N_DIENTES_TOTAL con el conteo real de la pieza.
                    N_DIENTES_TOTAL = None   # ← RELLENAR (ej. 20 dientes)
                    if ANCHO_DIENTES_PX is not None and N_DIENTES_TOTAL:
                        PASO_DIENTE_PX = ANCHO_DIENTES_PX / N_DIENTES_TOTAL
                    else:
                        PASO_DIENTE_PX = None   # No disponible hasta calibración

                    # Agrupa detecciones activas por nombre de anomalía
                    detecciones_por_anomalia = {}
                    for anom_key, anom in new_element.anomalies.items():
                        if anom.detection is not None:
                            detecciones_por_anomalia.setdefault(anom.name, []).append(anom)

                    # DIAPOSITIVA 1 — PICADO PEQUEÑO DIENTES
                    # Reglas:
                    #   a) Más de 4 detecciones en foto → KO
                    #   b) 2 o más defectos en dientes CONSECUTIVOS → KO
                    #      (distancia entre centros X ≤ PASO_DIENTE_PX)
                    detecs_picado_pequeno = detecciones_por_anomalia.get('picado_pequeno_dientes', [])
                    n_picado_pequeno = len(detecs_picado_pequeno)
                    logger.info(f'picado_pequeno_dientes — detecciones: {n_picado_pequeno}')

                    # Regla a: conteo total
                    if n_picado_pequeno > 4:
                        logger.warning(
                            f'picado_pequeno_dientes: {n_picado_pequeno} > 4 → KO')
                        publisher.log(
                            f'picado_pequeno_dientes: {n_picado_pequeno} detecciones > 4 → KO')
                        new_element.ok = new_element.results.KO

                    # Regla b: dientes consecutivos
                    # Extraemos el centro X de cada bbox y ordenamos.
                    # Dos defectos son "consecutivos" si la diferencia de sus centros X es menor o igual al paso de un diente.
                    if (new_element.ok != new_element.results.KO
                            and n_picado_pequeno >= 2
                            and PASO_DIENTE_PX is not None):
                        centros_x = []
                        for anom in detecs_picado_pequeno:
                            if hasattr(anom.detection, 'bbox'):
                                bx = anom.detection.bbox
                                # Soporta tanto (x, y, w, h) como (x1, y1, x2, y2)
                                cx = bx[0] + bx[2] / 2
                                centros_x.append(cx)
                        centros_x.sort()
                        for i in range(len(centros_x) - 1):
                            dist = centros_x[i + 1] - centros_x[i]
                            if dist <= PASO_DIENTE_PX:
                                logger.warning(
                                    f'picado_pequeno_dientes: dientes consecutivos '
                                    f'(distancia X = {dist:.1f} px ≤ {PASO_DIENTE_PX:.1f}) → KO')
                                publisher.log(
                                    'picado_pequeno_dientes: dientes consecutivos → KO')
                                new_element.ok = new_element.results.KO
                                break
                    elif n_picado_pequeno >= 2 and PASO_DIENTE_PX is None:
                        logger.warning(
                            'picado_pequeno_dientes: criterio de dientes consecutivos '
                            'PENDIENTE — definir N_DIENTES_TOTAL y ANCHO_DIENTES_PX')

                    # DIAPOSITIVA 2 — PICADO GRANDE DIENTES
                    # Reglas:
                    #   a) 3 o más detecciones (sin importar tamaño) → KO
                    #   b) 1 defecto con longitud > 1 mm → KO
                    detecs_picado_grande = detecciones_por_anomalia.get('picado_grande_dientes', [])
                    n_picado_grande = len(detecs_picado_grande)
                    logger.info(f'picado_grande_dientes — detecciones: {n_picado_grande}')

                    # Regla a: conteo
                    if n_picado_grande >= 3:
                        logger.warning(
                            f'picado_grande_dientes: {n_picado_grande} >= 3 → KO')
                        publisher.log(
                            f'picado_grande_dientes: {n_picado_grande} detecciones >= 3 → KO')
                        new_element.ok = new_element.results.KO

                    # Regla b: longitud > 1 mm
                    if PX_POR_MM_LATERAL is not None:
                        for anom in detecs_picado_grande:
                            if hasattr(anom.detection, 'bbox'):
                                longitud_px = max(anom.detection.bbox[2], anom.detection.bbox[3])
                                longitud_mm = longitud_px / PX_POR_MM_LATERAL
                                if longitud_mm > 1.0:
                                    logger.warning(
                                        f'picado_grande_dientes: defecto {longitud_mm:.2f} mm > 1 mm → KO')
                                    publisher.log(
                                        f'picado_grande_dientes: defecto {longitud_mm:.2f} mm → KO')
                                    new_element.ok = new_element.results.KO
                                    break
                    else:
                        logger.warning(
                            'picado_grande_dientes: regla longitud > 1 mm PENDIENTE de calibración')

                    # DIAPOSITIVA 3 — FALTA DE LLENADO DIENTES
                    # Reglas:
                    #   a) Más de 4 detecciones → KO
                    #   b) 1 defecto con longitud > 1 mm → KO
                    #   c) 50% o más de los dientes afectados → KO
                    detecs_falta_llenado = detecciones_por_anomalia.get('falta_llenado_dientes', [])
                    n_falta_llenado = len(detecs_falta_llenado)
                    logger.info(f'falta_llenado_dientes — detecciones: {n_falta_llenado}')

                    # Regla a: conteo
                    if n_falta_llenado > 4:
                        logger.warning(
                            f'falta_llenado_dientes: {n_falta_llenado} > 4 → KO')
                        publisher.log(
                            f'falta_llenado_dientes: {n_falta_llenado} detecciones > 4 → KO')
                        new_element.ok = new_element.results.KO

                    # Regla b: longitud > 1 mm
                    if PX_POR_MM_LATERAL is not None:
                        for anom in detecs_falta_llenado:
                            if hasattr(anom.detection, 'bbox'):
                                longitud_px = max(anom.detection.bbox[2], anom.detection.bbox[3])
                                longitud_mm = longitud_px / PX_POR_MM_LATERAL
                                if longitud_mm > 1.0:
                                    logger.warning(
                                        f'falta_llenado_dientes: defecto {longitud_mm:.2f} mm > 1 mm → KO')
                                    publisher.log(
                                        f'falta_llenado_dientes: defecto {longitud_mm:.2f} mm → KO')
                                    new_element.ok = new_element.results.KO
                                    break
                    else:
                        logger.warning(
                            'falta_llenado_dientes: regla longitud > 1 mm PENDIENTE de calibración')

                    # Regla c: 50% de dientes afectados
                    if (new_element.ok != new_element.results.KO
                            and n_falta_llenado >= 2
                            and PASO_DIENTE_PX is not None
                            and N_DIENTES_TOTAL is not None):
                        franjas_afectadas = set()
                        for anom in detecs_falta_llenado:
                            if hasattr(anom.detection, 'bbox'):
                                bx = anom.detection.bbox
                                cx = bx[0] + bx[2] / 2
                                franjas_afectadas.add(int(cx // PASO_DIENTE_PX))
                        pct = len(franjas_afectadas) / N_DIENTES_TOTAL
                        logger.info(
                            f'falta_llenado_dientes: {len(franjas_afectadas)}/{N_DIENTES_TOTAL}'
                            f' dientes afectados ({pct:.0%})')
                        if pct >= 0.5:
                            logger.warning(
                                f'falta_llenado_dientes: {pct:.0%} ≥ 50% dientes afectados → KO')
                            publisher.log(
                                f'falta_llenado_dientes: {pct:.0%} dientes afectados → KO')
                            new_element.ok = new_element.results.KO
                    elif n_falta_llenado >= 2 and (PASO_DIENTE_PX is None or N_DIENTES_TOTAL is None):
                        logger.warning(
                            'falta_llenado_dientes: regla 50% dientes PENDIENTE — '
                            'definir ANCHO_DIENTES_PX y N_DIENTES_TOTAL')

                    # DIAPOSITIVA 4 — BOLAS (cenital_1, cenital_2)
                    # Reglas:
                    #   · Dentro de BOLAS_ZONA_OK → aceptables (se ignoran)
                    #   · Fuera de BOLAS_ZONA_OK  → Recuperable (REWORK), nunca KO
                    # BOLAS_ZONA_OK: rectángulo (x_min, y_min, x_max, y_max) en píxeles de la imagen cenital donde las proyecciones son admisibles.
                    # TODO: medir las coordenadas con el cliente sobre cenital_1/cenital_2 y rellenar la tupla.  Ejemplo: (80, 60, 380, 290)
                    BOLAS_ZONA_OK = None   # ← RELLENAR con coords acordadas con el cliente

                    detecs_bolas = detecciones_por_anomalia.get('bolas', [])
                    n_bolas = len(detecs_bolas)
                    logger.info(f'bolas — detecciones: {n_bolas}')

                    if n_bolas > 0:
                        if BOLAS_ZONA_OK is None:
                            # Zona no definida aún: toda bola es Rework (recuperable)
                            logger.warning(
                                'bolas: BOLAS_ZONA_OK no definida — '
                                'todas las bolas se tratan como Rework (recuperable)')
                            publisher.log('bolas: zona OK pendiente → Rework')
                            if new_element.ok != new_element.results.KO:
                                new_element.ok = new_element.results.REWORK
                        else:
                            x_min_z, y_min_z, x_max_z, y_max_z = BOLAS_ZONA_OK
                            bolas_fuera = 0
                            for anom in detecs_bolas:
                                if hasattr(anom.detection, 'bbox'):
                                    bx = anom.detection.bbox
                                    cx = bx[0] + bx[2] / 2
                                    cy = bx[1] + bx[3] / 2
                                    if x_min_z <= cx <= x_max_z and y_min_z <= cy <= y_max_z:
                                        logger.info(
                                            f'bolas: bola en ({cx:.0f},{cy:.0f}) dentro de'
                                            f' zona OK → aceptada')
                                    else:
                                        bolas_fuera += 1
                                        logger.warning(
                                            f'bolas: bola en ({cx:.0f},{cy:.0f}) FUERA de'
                                            f' zona OK → Rework')
                            if bolas_fuera > 0:
                                publisher.log(f'bolas: {bolas_fuera} bola(s) fuera de zona → Rework')
                                # Las bolas siempre son Rework (recuperable), nunca KO
                                if new_element.ok != new_element.results.KO:
                                    new_element.ok = new_element.results.REWORK
                            else:
                                logger.info('bolas: todas dentro de zona OK → sin penalización')

                    # DIAPOSITIVA 5 — VALIDACIÓN DE SUB-REFERENCIA / CATÁLOGO
                    # El PLC envía la sub-referencia activa (5763 / 5764 / 6907 / 6908).
                    # Si la pieza física no coincide con ese catálogo → Rework.
                    # Características discriminantes:
                    #   5763 / 5764 → piezas pequeñas (dientes 7.6 mm)
                    #   6907 / 6908 → piezas grandes  (dientes 8.0 mm)
                    #   _3 / _7     → taladro CON muescas
                    #   _4 / _8     → taladro CIEGO (sin muescas)
                    #
                    # TODO: añadir detección de 'muescas_taladro' y 'talon_separado'
                    #       al modelo YOLO o a pc.classify_reworks() cuando estén
                    #       disponibles las clases en el entrenamiento.
                    _REFS_VALIDAS = ('5763', '5764', '6907', '6908')

                    if _sub_ref is None:
                        logger.warning(
                            'sub_ref: no disponible en PLC — '
                            'verificación de catálogo desactivada')
                    elif _sub_ref not in _REFS_VALIDAS:
                        logger.warning(
                            f'sub_ref: valor desconocido {_sub_ref!r} '
                            f'(válidos: {_REFS_VALIDAS}) — verificación omitida')
                    else:
                        logger.info(f'Validando pieza contra sub-referencia: {_sub_ref}')

                        # --- Verificación de TAMAÑO (pequeña vs grande) ---
                        # Compara los mm medidos en imagen con los esperados por la ref.
                        _espera_pequena = _sub_ref in ('5763', '5764')
                        if PX_POR_MM_LATERAL is not None and ANCHO_DIENTES_PX is not None:
                            _mm_medidos = ANCHO_DIENTES_PX / PX_POR_MM_LATERAL
                            _es_pequena  = abs(_mm_medidos - ANCHO_DIENTES_MM_PEQUENA) < \
                                           abs(_mm_medidos - ANCHO_DIENTES_MM_GRANDE)
                            if _espera_pequena != _es_pequena:
                                _tipo_esperado  = 'pequeña' if _espera_pequena else 'grande'
                                _tipo_detectado = 'pequeña' if _es_pequena else 'grande'
                                logger.warning(
                                    f'sub_ref {_sub_ref}: se esperaba pieza {_tipo_esperado}'
                                    f' pero se detectó {_tipo_detectado}'
                                    f' ({_mm_medidos:.1f} mm) → Rework')
                                publisher.log(
                                    f'sub_ref {_sub_ref}: tamaño incorrecto'
                                    f' ({_tipo_detectado}) → Rework')
                                if new_element.ok != new_element.results.KO:
                                    new_element.ok = new_element.results.REWORK

                        # --- Verificación de MUESCAS en taladro ---
                        # 5763 / 6907 → espera muescas  |  5764 / 6908 → espera ciego
                        _espera_muescas = _sub_ref in ('5763', '6907')
                        _tiene_muescas  = len(detecciones_por_anomalia.get('muescas_taladro', [])) > 0
                        _tiene_ciego    = len(detecciones_por_anomalia.get('taladro_ciego',   [])) > 0
                        # Solo validamos si el modelo ya detecta alguna de las dos clases
                        if _tiene_muescas or _tiene_ciego:
                            if _espera_muescas and not _tiene_muescas:
                                logger.warning(
                                    f'sub_ref {_sub_ref}: se esperan muescas pero no se'
                                    f' detectaron → Rework')
                                publisher.log(f'sub_ref {_sub_ref}: faltan muescas → Rework')
                                if new_element.ok != new_element.results.KO:
                                    new_element.ok = new_element.results.REWORK
                            elif not _espera_muescas and _tiene_muescas:
                                logger.warning(
                                    f'sub_ref {_sub_ref}: se esperaba taladro ciego pero se'
                                    f' detectaron muescas → Rework')
                                publisher.log(f'sub_ref {_sub_ref}: muescas inesperadas → Rework')
                                if new_element.ok != new_element.results.KO:
                                    new_element.ok = new_element.results.REWORK
                        else:
                            logger.warning(
                                f'sub_ref {_sub_ref}: verificación de muescas/taladro PENDIENTE'
                                f' — añadir clases al modelo YOLO')

                    # FIN CONDICIONES DE INSPECCIÓN ALICATES
 
                    logger.info("este es el elemento: ")
                    pprint(new_element.get_info())
                    logger.info(f"El elemento esta: {new_element.ok.name}")
                    publisher.log(f"El elemento esta: {new_element.ok.name}")
 
                    if new_element.ok == new_element.results.OK:
                        result = 1  # OK
                    elif new_element.ok == new_element.results.KO:
                        result = 2  # KO
                    elif new_element.ok == new_element.results.REWORK:
                        result = 3  # Rework
 
                    logger.info(f'Resultado enviado al PLC: {result}')
                    plc.write("res", result)
                    plc.set_busy(False)
 
                    publisher.post_element(new_element)
                plc.set_busy(False)
                
 
            if getenv('PLC_CONNECTION_TYPE') == 'simulated':
                logger.info('Simulando PLC, esperando 5 segundos para'
                            ' próximo elemento')
                time.sleep(2)


if __name__ == '__main__':
    main()
