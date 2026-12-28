"""9. 카메라 영상에서 색 찾기 (픽셀)"""
# 이번에는 이름을 묻지 않습니다. 카메라 영상의 픽셀
# 19,200개에서 빨간 박스와 초록 매트를 직접 찾습니다.
from robots import G1

robot = G1()
robot.map("거실")


def direction(points):
    """그 색 픽셀들의 중심이 왼쪽으로 몇 도인지"""
    rows, columns = points.nonzero()
    if len(columns) > 12:
        return 43 * (1 - columns.mean() / 80)


while not robot.done:
    # 1. 인식
    picture = robot.picture().astype(int)
    red, green, blue = picture.transpose(2, 0, 1)
    box = direction((red > 2 * green) & (red > 2 * blue))
    mat = direction((green > 1.5 * red) & (green > 1.3 * blue))

    # 2. 판단하고, 3. 행동하기
    if box is None:
        robot.move(turn=25)
    elif mat is None:
        robot.move(ahead=.4, turn=box)
    else:
        robot.move(ahead=.4, left=.015 * (box - mat), turn=mat)
    robot.wait(.05)

robot.stop()
robot.clap()
