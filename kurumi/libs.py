"""OpenCV and numpy are optional: without them she is stiff, but works."""
try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = np = None
