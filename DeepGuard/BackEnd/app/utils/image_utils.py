# app/utils/image_utils.py

from PIL import Image, ImageOps
import numpy as np
from io import BytesIO
import tensorflow as tf

def preprocess_image(image_bytes):
    image = Image.open(BytesIO(image_bytes)).convert("RGB")
    image = ImageOps.exif_transpose(image)
    image = image.resize((256, 256), Image.Resampling.LANCZOS)
    img_array = tf.keras.utils.img_to_array(image)
    img_array = img_array / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    return img_array
