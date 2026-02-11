import sys

from ultralytics import YOLOE
import mediapipe as mp
import cv2
import numpy as np
from enum import Enum
import pyttsx3

from translate import OfflineTranslator

import warnings
warnings.filterwarnings("ignore", category=UserWarning)



class GrabbingState(Enum):
    SEEKING = "seeking target "
    APPROACHING  = "approaching target "
    GRABBING = "grabbing target "
    CONFIRMED  = "confirmed"


class OpenAIClassesAssistant:
    def __init__(self):
        self.detector =  YOLOE("yoloe-v8l-seg.pt")
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        self.mp_drawing = mp.solutions.drawing_utils

        # 语音引擎
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', 150)

        self.state = GrabbingState.SEEKING
        self.target_class = None
        self.target_box = None
        self.translate = OfflineTranslator()

    def set_target(self, object_name: str):
        self.target_class = object_name
        self.detector.set_classes([object_name])
        self.state = GrabbingState.SEEKING
        self.speak(f"开始寻找{object_name}")



    def detect_target(self, frame):
         # 使用 YOLO 检测器对当前帧进行目标检测
         # conf=0.3: 置信度阈值，只保留置信度≥30%的检测结果
         # verbose=False: 不打印检测日志，减少控制台输出
        results = self.detector.predict(frame, conf=0.3, verbose= False)

        if len(results[0].boxes) > 0:
            # 如果检测到目标，获取第一个（最可能）的检测框
            box = results[0].boxes[0]

            # 提取边界框坐标 [x1, y1, x2, y2]
            # xyxy: 左上(x1,y1)和右下(x2,y2)坐标格式
            # cpu().numpy(): 从 GPU 张量转为 CPU 的 NumPy 数组
            self.target_box = box.xyxy[0].cpu().numpy()  # [x1, y1, x2, y2]

            # 返回：检测成功 + 带标注框的可视化图像
            return True, results[0].plot()
        return False, frame

    def detect_hand(self, frame):
        #BGR (OpenCV默认) → RGB (MediaPipe要求)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        #返回包含 21 个手部关键点的检测结果
        results = self.hands.process(rgb)

        if results.multi_hand_landmarks:
            #返回包含 21 个手部关键点的检测结果
            hand_landmarks = results.multi_hand_landmarks[0]

            # 计算手掌中心（基于手腕和手指根部）
            wrist = hand_landmarks.landmark[0]  ## 手腕
            middle_mcp = hand_landmarks.landmark[9]  # 中指根部
            palm_x = (wrist.x + middle_mcp.x) / 2
            palm_y = (wrist.y + middle_mcp.y) / 2

            # 绘制手部
            self.mp_drawing.draw_landmarks(
                frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)

            return True, (palm_x, palm_y), hand_landmarks
        return False, None, None

    def is_grabbing(self, hand_landmarks):
        """检测是否完成抓取动作（手指闭合）"""
        # 获取指尖和指根关键点
        finger_tips = [8, 12, 16, 20]  # 食指、中指、无名指、小指尖
        finger_bases = [5, 9, 13, 17]  # 对应指根

        closed_fingers = 0
        for tip, base in zip(finger_tips, finger_bases):

            tip_y = hand_landmarks.landmark[tip].y
            base_y = hand_landmarks.landmark[base].y
            # 指尖在指根上方（y值更小）则认为弯曲
            if tip_y > base_y:
                closed_fingers += 1

        return closed_fingers >= 3  # 至少3根手指弯曲




#hand_pos:手掌中心 (x, y)，范围 0.0~1.0， MediaPipe 输出,   target_box:检测框 (x1, y1, x2, y2)，YOLOE 输出;  frame_shape:  图像形状 (H, W, C)
    def get_guidance(self, hand_pos, target_box, frame_shape):
        """生成语音引导指令"""
        h, w = frame_shape[:2]
        hand_x, hand_y = hand_pos
        tx1, ty1, tx2, ty2 = target_box
        target_x = (tx1 + tx2) / 2 / w   #目标中心归一化坐标
        target_y = (ty1 + ty2) / 2 / h

        directions = []

        # 水平方向
        print(f"hand_x: {hand_x}, target_x: {target_x}")
        if hand_x < target_x - 0.1:
            directions.append("向右移动")
        elif hand_x > target_x + 0.1:
            directions.append("向左移动")

        # 垂直方向
        if hand_y < target_y - 0.1:
            directions.append("向下移动")
        elif hand_y > target_y + 0.1:
            directions.append("向上移动")

        # 距离判断
        box_area = (tx2 - tx1) * (ty2 - ty1)  #目标检测框面积（像素²）
        frame_area = w * h  #整帧图像面积（像素²）
        if box_area / frame_area < 0.1:   #目标占画面比例 ， 占比 < 10%， 目标较小（远离镜头， 距离较远）
            directions.append("再靠近一点")

        if directions:
            return "，".join(directions)
        else:
            return "目标在手边"


    def speak(self, text):
        """语音播报"""
        print(f"[语音] {text}")
        self.engine.say(text)
        self.engine.runAndWait()

    def process_frame(self, frame):
        """处理单帧图像（主循环）"""
        display = frame.copy()

        # 1. 检测目标
        found, display = self.detect_target(frame)  # 检测成功 + 带标注框的可视化图像

        if not found:
            if self.state != GrabbingState.SEEKING:
                self.state = GrabbingState.SEEKING
                self.speak("未找到目标，请调整视角")
            return display

        # 2. 检测手部
        hand_found, hand_pos, hand_landmarks = self.detect_hand(frame)   # 检测成功 + 手掌中心坐标  +  手部的21个关键节点

        if not hand_found:
            self.speak("请伸出你的手")
            return display

        # 3. 状态机处理
        if self.state == GrabbingState.SEEKING:
            self.state = GrabbingState.APPROACHING
            self.speak(f"发现{self.target_class}，开始引导")

        elif self.state == GrabbingState.APPROACHING:
            guidance = self.get_guidance(hand_pos, self.target_box, frame.shape)
            self.speak(guidance)

            # 检查是否接近目标， 计算手与目标的像素距离
            h, w = frame.shape[:2]

            # 欧几里得距离计算
            hand_pixel_x = hand_pos[0] * w  # 归一化 → 像素
            hand_pixel_y = hand_pos[1] * h

            target_center_x = (self.target_box[0] + self.target_box[2]) / 2  # (x1 + x2) / 2
            target_center_y = (self.target_box[1] + self.target_box[3]) / 2  # (y1 + y2) / 2

            dist = np.sqrt((hand_pixel_x - target_center_x) ** 2 +  (hand_pixel_y - target_center_y) ** 2)

            # dist = np.sqrt((hand_pos[0] * w - (self.target_box[0] + self.target_box[2]) / 2) ** 2 +
            #                (hand_pos[1] * h - (self.target_box[1] + self.target_box[3]) / 2) ** 2)
            if dist < 100:  # 像素距离阈值， dist < 100 像素（约 3-5cm，取决于相机距离）
                self.state = GrabbingState.GRABBING
                self.speak("已接近目标，请准备抓取")

        elif self.state == GrabbingState.GRABBING:
            if self.is_grabbing(hand_landmarks):
                self.state = GrabbingState.CONFIRMED
                self.speak(f"已抓到{self.target_class}，任务完成")
            else:
                self.speak("请握住物品")

        # 绘制目标框
        x1, y1, x2, y2 = map(int, self.target_box)  #将目标检测框的浮点坐标转换为整数像素坐标，以便 OpenCV 绘制函数使用。
        cv2.rectangle(display, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(display, self.target_class, (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

        return display


def main():
    assistant = OpenAIClassesAssistant()
   # 设置目标（可以是任意物品名称）
    text = input("请输入要寻找的物品（如：red bull、手机、水杯）: ")
    lang = assistant.translate.detect_lang_zh_en(text)
    if lang == "unknown":
        print("未知语音")
        sys.exit(1)

    print(lang)

    if lang == "zh":
        text = assistant.translate.translate(text, "zh", "en")


    assistant.set_target(text)

    cap = cv2.VideoCapture(0)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        display = assistant.process_frame(frame)
        # 显示状态
        cv2.putText(display, f"State: {assistant.state.value}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        cv2.imshow("OpenAIglasses Assistant", display)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
            # 完成后重置
        if assistant.state == GrabbingState.CONFIRMED:
            cv2.waitKey(2000)
            new_target = input("寻找下一个物品（或按q退出）: ")
            if new_target.lower() == 'q':
                break
            assistant.set_target(new_target)
    cap.release()
    cv2.destroyAllWindows()







if __name__ == "__main__":
    main()






