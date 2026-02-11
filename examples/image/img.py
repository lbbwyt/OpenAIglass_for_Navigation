import cv2
import numpy as np
from PIL import Image


class ImgProcessor:
    def __init__(self):
        self.size = (320, 240)

    def compress_for_ble (self , image_path, max_size_kb=20):
        # 1. 读取并转灰度
        img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

        # 2. 缩小尺寸（YOLOE输入通常是640x640）
        img = cv2.resize(img, self.size)  # 更小，足够检测

        # 3. JPEG压缩
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 70]
        _, buffer = cv2.imencode('.jpg', img, encode_param)

        # 4. 检查大小，必要时进一步压缩
        size_kb = len(buffer) / 1024
        print(f"压缩后: {size_kb:.1f} KB")

        if size_kb > max_size_kb:
            # 进一步降低质量或尺寸
            img = cv2.resize(img, (160, 120))
            _, buffer = cv2.imencode('.jpg', img, [int(cv2.IMWRITE_JPEG_QUALITY), 50])

        return buffer



if __name__ == '__main__':
    processor = ImgProcessor()
    processor.compress_for_ble("glassess.jpg")