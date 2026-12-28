"""9. 在摄像头画面中找颜色 (像素)"""
# 这次不询问名称，直接从摄像头画面的 19,200 个像素中
# 找出红色箱子和绿色垫子。
from robots import G1

robot = G1()
robot.map("客厅")


def direction(points):
    """这些像素的中心在左边多少度"""
    rows, columns = points.nonzero()
    if len(columns) > 12:
        return 43 * (1 - columns.mean() / 80)


while not robot.done:
    # 1. 感知
    picture = robot.picture().astype(int)
    red, green, blue = picture.transpose(2, 0, 1)
    box = direction((red > 2 * green) & (red > 2 * blue))
    mat = direction((green > 1.5 * red) & (green > 1.3 * blue))

    # 2. 决策，3. 行动
    if box is None:
        robot.move(turn=25)
    elif mat is None:
        robot.move(ahead=.4, turn=box)
    else:
        robot.move(ahead=.4, left=.015 * (box - mat), turn=mat)
    robot.wait(.05)

robot.stop()
robot.clap()
