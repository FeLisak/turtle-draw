#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from turtlesim.srv import SetPen, TeleportAbsolute
from std_srvs.srv import Empty

from turtle_draw_pkg.image_processor import process_image

IMG_PATH = '/ros2_ws/dog.png'
OUTPUT_DIR = '/ros2_ws/output'
MAX_GAP = 0.2


class DrawNode(Node):
    def __init__(self):
        super().__init__('draw_node')

        self.pen_cli = self.create_client(SetPen, '/turtle1/set_pen')
        self.tp_cli = self.create_client(TeleportAbsolute, '/turtle1/teleport_absolute')
        self.clear_cli = self.create_client(Empty, '/clear')

        for cli in [self.pen_cli, self.tp_cli, self.clear_cli]:
            cli.wait_for_service(timeout_sec=10.0)

    def _call(self, client, req):
        future = client.call_async(req)
        rclpy.spin_until_future_complete(self, future)

    def set_pen(self, up):
        req = SetPen.Request()
        req.r, req.g, req.b, req.width = 0, 0, 0, 2
        req.off = 1 if up else 0
        self._call(self.pen_cli, req)

    def go_to(self, x, y):
        req = TeleportAbsolute.Request()
        req.x, req.y, req.theta = float(x), float(y), 0.0
        self._call(self.tp_cli, req)

    def draw(self, points):
        self._call(self.clear_cli, Empty.Request())
        self.get_logger().info(f'desenhando {len(points)} pontos...')

        prev = None
        for x, y in points:
            gap = ((x - prev[0]) ** 2 + (y - prev[1]) ** 2) ** 0.5 if prev else MAX_GAP + 1
            if gap > MAX_GAP:
                self.set_pen(up=True)
                self.go_to(x, y)
                self.set_pen(up=False)
            else:
                self.go_to(x, y)
            prev = (x, y)

        self.get_logger().info('pronto!')


def main(args=None):
    rclpy.init(args=args)

    print('processando imagem...')
    pts = process_image(IMG_PATH, output_dir=OUTPUT_DIR)
    print(f'{len(pts)} pontos extraidos')

    node = DrawNode()
    node.draw(pts)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
