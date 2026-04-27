import cv2
import numpy as np

def get_area_from_detections(img, detections):
    """Get the area of all the contours from detections.
    Args:
        img (np.ndarray): Image.
        detections (list): List of detections.
    Returns:
        list: List of areas.
    """
    contours = detections2opencv_contours(img, detections)
    save_with_contours(img, contours)
    return get_area(contours)

def detections2opencv_contours(img, detections):
    """Convert detections to opencv contours.
    Args:
        img (np.ndarray): Image to draw the contours.
        detections (list): List of detections.
    Returns:
        opencvcontours: Contours.
    """
    h, w, _ = img.shape
    contour = []
    contours = []
    for det in detections:
        for cont in det['detections']['contours']:
            contour.append([[int(cont['x']*w), int(cont['y']*h)]])
        contours.append(np.array(contour))
        contour = []
    return contours

def save_with_contours(img, contours):
    """Draw contours in an image.
    Args:
        img (np.ndarray): Image to draw the contours.
        contours (opencvcontours): Contours.
    """
    cv2.drawContours(img, contours, -1, (255,0,0), 3)
    cv2.imwrite('/files/imgs/dedo.jpg', img)

def get_area(contours):
    """Get the area of all the contours.
    Args:
        contours (opencvcontours): Contours.
    Returns:
        float: Area.
    """
    return [cv2.contourArea(cont) for cont in contours]