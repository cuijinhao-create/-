import json
import cv2
import asyncio
from channels.generic.websocket import AsyncWebsocketConsumer


class VideoDetectConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.accept()

    async def receive(self, text_data):
        # 接收前端指令，例如开启摄像头
        data = json.loads(text_data)
        if data.get('action') == 'start_stream':
            self.cap = cv2.VideoCapture(0)  # 0为本地摄像头
            await self.process_stream()

    async def process_stream(self):
        while self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret: break

            # 这里调用YOLO进行推理
            # results = model(frame)
            # label = map_8_to_38(results)

            # 将处理后的帧编码并发送给前端
            # _, buffer = cv2.imencode('.jpg', frame_with_boxes)
            # frame_base64 = base64.b64encode(buffer).decode('utf-8')

            await self.send(text_data=json.dumps({
                'type': 'frame',
                'image': "data:image/jpeg;base64,...",  # 填入真实base64
                'label': "Center+Donut",
                'confidence': 0.89
            }))
            await asyncio.sleep(0.05)  # 控制帧率