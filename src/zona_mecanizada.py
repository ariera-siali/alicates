import cv2
import os


def abrir_im(ruta_imagen):
    imagen = cv2.imread(ruta_imagen, cv2.COLOR_BGR2RGB)
    return imagen


def guardar_im(ruta_imagen, imagen_cv2, **kwargs):
    spliteado = ruta_imagen.split('.')
    nombre_final = spliteado[0]+'_1.'+spliteado[1]
    print('Guardado: {}'.format(nombre_final))
    cv2.imwrite(nombre_final, imagen_cv2)


# def anomaly_in_zona_mec(image, detection_bbox):
#     '''Devuelve un booleano indicando si la anomalia esta en la zona mecanizada
#     Args: 
#         image(img)
#         detection_bbox()
#     Returns:
#     bool:
#     '''
#     cx, cy = abs_bbox_centre(image, detection_bbox)
#     x_min, x_max, y_min, y_max = get_zona_mecanizada(image)
#     dibujo_caja(image, detection_bbox)

#     if cx > x_min and cx < x_max and cy > y_min and cy < y_max:
#         return True
#     else:
#         return False


def anomaly_in_zona_mec_v2(image, detection_bbox):
    '''Devuelve un booleano indicando si la anomalia esta en la zona mecanizada
    Args: 
        image(img)
        detection_bbox()
    Returns:
    bool:
    '''
    cx, lowest_point = abs_lower_bbox_point(image, detection_bbox)
    x_min, x_max, y_min, y_max = get_zona_mecanizada(image)
    dibujo_linea(image, detection_bbox)

    if lowest_point > y_min:
        return True
    else:
        return False


# def abs_bbox_centre(image, detection_bbox):
#     """This function transforms the relative coordinates into absolute coordinates.

#     Args:
#         image (matrix): The input image.
#         bbox (tuple): The relative bounding box.

#     Returns:
#         float: Absolute coordinates of the bbox.
#     """
#     x, y, _, _ = detection_bbox
#     h, w, _ = image.shape
#     cx = int(x * w)
#     cy = int(y * h)

#     return cx, cy


def abs_lower_bbox_point(image, detection_bbox):
    x, y, w_bbox, h_bbox = detection_bbox
    h, w, _ = image.shape
    lowest_point = y + (h_bbox/2)
    cx = int(x * w)
    return cx, int(lowest_point * h)


def get_zona_mecanizada(image):
    y_thres = 0.72
    x_centro = 0.495
    ancho = 1/1.2
    alto = 1/4.7
    y_centro = y_thres+alto/2
    h, w, _ = image.shape
    # Calculamos valores absolutos
    x_min, x_max = int(w*(x_centro-ancho/2)), int(w*(x_centro+ancho/2))
    y_min, y_max = int(h*(y_centro-alto/2)), int(h*(y_centro+alto/2))

    return x_min, x_max, y_min, y_max


# def dibujo_caja(image, detection_bbox, save_path='/files/imgs/bbox.jpg'):
#     '''Dibuja un rectangulo en la imagen, en coordenadas relativas da igual
#         el tamaño de la imagen'''
#     height, width, channels = image.shape
#     borde = 0.002
#     thickness = int(height*borde)  # grosor proporcionado

#     x_min, x_max, y_min, y_max = get_zona_mecanizada(image)
#     cx, cy = abs_bbox_centre(image, detection_bbox)

#     # Esquina superior izquierda
#     start_point = (x_min, y_min)
#     # Esquina inferior derecha
#     end_point = (x_max, y_max)
#     color = (0, 255, 0)

#     image_with_rectangle1 = cv2.rectangle(
#         img=image.copy(),
#         pt1=start_point,
#         pt2=end_point,
#         color=color,
#         thickness=thickness
#         )

#     anomaly_image = cv2.circle(
#         image_with_rectangle1.copy(), (int(cx), int(cy)), radius=0, color=(0, 0, 255), thickness=7)

#     cv2.imwrite(save_path, anomaly_image)


def dibujo_linea(image, detection_bbox, save_path='/files/imgs/bbox.jpg'):
    '''Dibuja un rectangulo en la imagen, en coordenadas relativas da igual
        el tamaño de la imagen'''
    height, width, channels = image.shape
    borde = 0.002
    thickness = int(height*borde)  # grosor proporcionado

    x_min, x_max, y_min, y_max = get_zona_mecanizada(image)
    cx, cy = abs_lower_bbox_point(image, detection_bbox)

    # Esquina superior izquierda
    start_point = (0, y_min)
    # Esquina inferior derecha
    end_point = (width, y_min)
    color = (0, 255, 0)

    image_with_rectangle1 = cv2.line(
        image.copy(), start_point, end_point, color, thickness)

    anomaly_image = cv2.circle(
        image_with_rectangle1.copy(), (int(cx), int(cy)), radius=0, color=(0, 0, 255), thickness=7)

    cv2.imwrite(save_path, anomaly_image)


# def muchas(ruta_carpeta):
#     lista_img = os.listdir(ruta_carpeta)
#     for name in lista_img:
#         ruta = '{}/{}'.format(ruta_carpeta, name)
#         imagen = abrir_im(ruta)
#         im = dibujo_caja(imagen)
#         # guardar_im(ruta, im)


if __name__ == "__main__":
    '''ruta = '/home/faraujo/Desktop/web_first_images_release_0.png'
    imagen = abrir_im(ruta)
    im = dibujo_caja(imagen)
    guardar_im(ruta, im)'''
    carpeta = '/home/pedrocasado/github/ecrimesa-cilindros-main/files/imgs/frontal/'
    muchas(carpeta)