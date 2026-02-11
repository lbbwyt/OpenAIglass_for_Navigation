import mediapipe as mp
import cv2
import np




class GestureRecognizer:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        self.mp_draw = mp.solutions.drawing_utils

        # OK 手势检测参数
        self.OK_THRESHOLD = 0.05  # 拇指食指距离阈值（归一化坐标）
        self.HISTORY_SIZE = 5  # 平滑窗口

        self.gesture_history = []

    def get_landmark_dict(hand_landmarks):
        """转换为易用的字典格式"""
        landmarks = {}
        names = [
            'WRIST',
            'THUMB_CMC', 'THUMB_MCP', 'THUMB_IP', 'THUMB_TIP',
            'INDEX_MCP', 'INDEX_PIP', 'INDEX_DIP', 'INDEX_TIP',
            'MIDDLE_MCP', 'MIDDLE_PIP', 'MIDDLE_DIP', 'MIDDLE_TIP',
            'RING_MCP', 'RING_PIP', 'RING_DIP', 'RING_TIP',
            'PINKY_MCP', 'PINKY_PIP', 'PINKY_DIP', 'PINKY_TIP'
        ]

        for i, name in enumerate(names):
            lm = hand_landmarks.landmark[i]
            landmarks[name] = {
                'x': lm.x,  # 归一化 0-1
                'y': lm.y,
                'z': lm.z  # 相对深度
            }

        return landmarks


    def is_finger_extended(landmarks, finger_name):
        """
        检测手指是否伸展
        原理：指尖到手腕的距离 > 指根到手腕的距离
        """
        wrist = landmarks['WRIST']

        finger_tips = {
            'THUMB': 'THUMB_TIP',
            'INDEX': 'INDEX_TIP',
            'MIDDLE': 'MIDDLE_TIP',
            'RING': 'RING_TIP',
            'PINKY': 'PINKY_TIP'
        }

        finger_mcps = {
            'THUMB': 'THUMB_MCP',
            'INDEX': 'INDEX_MCP',
            'MIDDLE': 'MIDDLE_MCP',
            'RING': 'RING_MCP',
            'PINKY': 'PINKY_MCP'
        }

        tip = landmarks[finger_tips[finger_name]]
        mcp = landmarks[finger_mcps[finger_name]]

        # 计算距离
        def dist(p1, p2):
            return ((p1['x'] - p2['x']) ** 2 + (p1['y'] - p2['y']) ** 2) ** 0.5

        return dist(tip, wrist) > dist(mcp, wrist) * 1.2





    def recognize_gesture(self, landmarks):
        """识别简单手势"""
        fingers = ['INDEX', 'MIDDLE', 'RING', 'PINKY']
        extended = [self.is_finger_extended(landmarks, f) for f in fingers]
        thumb_ext = self.is_finger_extended(landmarks, 'THUMB')


        # OK 手势判断， 拇指食指接触，其他手指伸展
        middle_open = self.is_finger_extended(landmarks, "MIDDLE")
        ring_open = self.is_finger_extended(landmarks, "RING")
        pinky_open = self.is_finger_extended(landmarks, "PINKY")
       #计算拇指与食指距离
        thumb_tip = landmarks["THUMB_TIP"]
        index_tip = landmarks["INDEX_TIP"]
        distance = np.sqrt(
            (thumb_tip['x'] - index_tip['x']) ** 2 +
            (thumb_tip['y'] - index_tip['y']) ** 2
        )
        # OK 检测：拇指食指接触 + 其他手指状态
        if distance < 0.05:
            # 严格 OK：拇指食指接触，其他手指伸展
            if middle_open and ring_open and pinky_open:
                return "OK-OK手势"


        if extended == [True, True, False, False] and thumb_ext:
            return 'PEACE-剪刀手'  # 剪刀手
        # 手势判断
        if sum(extended) == 0 and not thumb_ext:
            return 'FIST-拳头'  # 拳头 - 抓取

        if sum(extended) == 4 and thumb_ext:
            return 'OPEN-张开手掌'  #

        if extended == [True, False, False, False]:
            return 'POINTING-指向'  # 指向

        if extended == [False, True, False, False]:
            return 'MIDDLE-中指'  # 中指（可能用于特定指令）

        return 'UNKNOWN'


    def smooth_gesture(self, gesture):
        """平滑处理：防止抖动"""
        print("****************************")
        self.gesture_history.append(gesture)
        if len(self.gesture_history) > self.HISTORY_SIZE:
            self.gesture_history.pop(0)

        # 取众数
        from collections import Counter
        counter = Counter(self.gesture_history)

        return counter.most_common(1)[0][0]


if __name__ == '__main__':

    gesture_recognizer = GestureRecognizer()

    cap = cv2.VideoCapture(0)
    hands = gesture_recognizer.hands

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        # BGR 2 RGB
        image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Flip on horizontal
        image = cv2.flip(image, 1)

        # Set flag
        image.flags.writeable = False

        # Detections
        results = hands.process(image)

        # Set flag to true
        image.flags.writeable = True

        # RGB 2 BGR
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        # Detections
        # print(results)

        # Rendering results
        if results.multi_hand_landmarks:

            landmarks = gesture_recognizer.get_landmark_dict(results.multi_hand_landmarks[0])
            gesture = gesture_recognizer.smooth_gesture(gesture_recognizer.recognize_gesture(landmarks))
            print(gesture)
            # 关键点索引：
            # 0: 手腕(WRIST)
            # 1 - 4: 拇指(THUMB)
            # 5 - 8: 食指(INDEX)
            # 9 - 12: 中指(MIDDLE)
            # 13 - 16: 无名指(RING)
            # 17 - 20: 小指(PINKY)

            for num, hand in enumerate(results.multi_hand_landmarks):
                gesture_recognizer.mp_drawing.draw_landmarks(
                    image,
                    hand,
                    gesture_recognizer.mp_hands.HAND_CONNECTIONS,
                    gesture_recognizer.mp_drawing.DrawingSpec(
                        color=(121, 22, 76), thickness=2, circle_radius=4
                    ),
                    gesture_recognizer.mp_drawing.DrawingSpec(
                        color=(250, 44, 250), thickness=2, circle_radius=2
                    ),
                )

        cv2.imshow("Hand Tracking", image)

        if cv2.waitKey(10) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()