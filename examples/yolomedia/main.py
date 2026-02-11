import cv2, mediapipe as mp, torch, threading, sounddevice as sd

import torch
from sympy import false
from torch.backends.mkl import verbose
from ultralytics.models import YOLOE

print(f"PyTorch版本: {torch.__version__}")
print(f"CUDA是否可用: {torch.cuda.is_available()}")
print(f"CUDA版本: {torch.version.cuda}")  # 关键！看PyTorch编译时使用的CUDA版本
print(f"cuDNN版本: {torch.backends.cudnn.version()}")
print(f"YOLOE版本: {YOLOE.__name__}")

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)


def test_cv():
    print(f"cv 测试")
    while True:
        ret, frame = cap.read()
        cv2.imshow('frame', frame)
        if cv2.waitKey(1) & 0xFF == ord('q'): break
    cap.release()
    cv2.destroyAllWindows()




# ：通过文本描述检测任意物体，无需训练
def test_yolo():
    # 1. 加载预训练模型（自动下载）
    model = YOLOE("yoloe-v8l-seg.pt")  # 可选: yoloe-v8s/m/l/x
    # 2. 设置要检测的类别（开放词汇！可以是任意描述）
    model.set_classes(["glassess"])

    # 3. 读取图像
    image = cv2.imread("glassess.jpg")

    # 4. 执行检测
    results = model.predict(image, conf=0.90)

    # 5. 绘制检测结果
    annotated_frame = results[0].plot()

    # 保存结果
    cv2.imwrite("result.jpg", annotated_frame)
    print(f"检测到 {len(results[0].boxes)} 个目标")

    # 打印详细信息
    for box in results[0].boxes:
        class_name = results[0].names[int(box.cls)]
        confidence = float(box.conf)
        print(f"类别: {class_name}, 置信度: {confidence:.2f}")

    cv2.imshow("YOLOE Detection", annotated_frame)
    cv2.waitKey(0)
    cv2.destroyAllWindows()


#实时开放词汇检测 - 支持动态修改检测目标按 '1'-'5' 切换预设类别，'q' 退出
def test_yolo_realtime():
    # 初始化模型
    model = YOLOE("yoloe-v8l-seg.pt")

    # 预设检测类别库
    class_presets = {
        '1': ["person", "phone", "cup"],
        '2': ["red bull", "cola can", "water bottle"],
        '3': ["glasses", "wallet", "keys"],
        '4': ["laptop", "mouse", "keyboard"],
        '5': ["car", "bicycle", "traffic light"]
    }

    current_classes = class_presets['1']
    model.set_classes(current_classes)

    # 打开摄像头
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    print("控制键：1-5 切换类别，q 退出")
    print(f"当前检测: {current_classes}")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # 检测
        results = model.predict(frame, conf=0.50, verbose = True)


        # 绘制结构
        annotated_frame = results[0].plot()

        # 显示当前类别
        cv2.putText(annotated_frame, f"Detecting: {', '.join(current_classes)}",  (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        cv2.imshow("YOLOE Detection", annotated_frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif chr(key)  in class_presets:
            current_classes = class_presets[chr(key)]
            model.set_classes(current_classes)
            print(f"切换到: {current_classes}")

    cap.release()
    cv2.destroyAllWindows()


# 使用视觉提示（YOLOE 高级功能）
# 注：此功能需要最新版 ultralytics，API 可能更新
def test_yolo_reference():
    model = YOLOE("yoloe-v8l-seg.pt")

    # 加载参考图像（提示图像）
    reference_image = "reference_apple.jpg"  # 参考物体照片
    target_image = "fruit_bowl.jpg"  # 目标场景照片
    result = model.predict(target_image, visual_prompts=reference_image, conf=0.90)
    result[0].show()
    result[0].save("result.jpg")


if __name__ == '__main__':
    print(mp.__version__)
    # test_cv()
    # test_yolo()
    
    test_yolo_realtime()
    
    # test_yolo_reference()









