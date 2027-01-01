"""Every text of the program: Korean as it stands in the code, then English and Chinese. {} are places for values."""

TEXTS = {
    "☀  라이트": ("☀  Light", "☀  浅色"),
    "☾  다크": ("☾  Dark", "☾  深色"),
    "테마는 이번 실행에만 적용됩니다.": ("Theme applied for this session only.", "主题仅在本次运行中生效。"),
    "PLY 저장": ("Save PLY", "保存 PLY"),
    "포인트 {:,}개   ·   반경 5 m   ·   {}회 스캔": ("{:,} points   ·   5 m range   ·   {} scans", "{:,} 个点   ·   半径 5 m   ·   扫描 {} 次"),
    "높이    0 m                  1 m                  2.5 m +": ("Height    0 m                  1 m                  2.5 m +", "高度    0 m                  1 m                  2.5 m +"),
    "드래그로 회전 · 휠로 확대 · 두 번 클릭해 시점 초기화. 맵을 바꾸거나 리셋하면 기록이 지워집니다.": (
        "Drag to orbit, scroll to zoom, double-click to reset the view. Changing or resetting the scene clears the scan.",
        "拖动旋转，滚轮缩放，双击重置视角。切换或重置场景会清空记录。"),
    "지도": ("Map", "地图"),
    "라이다 지도": ("LiDAR map", "激光雷达地图"),
    "축소": ("Zoom out", "缩小"),
    "확대": ("Zoom in", "放大"),
    "장애물": ("Obstacle", "障碍物"),
    "빈 공간": ("Free space", "空地"),
    "이동 경로": ("Path", "路径"),
    "지도 지우기": ("Clear map", "清空地图"),
    "PNG 저장": ("Save PNG", "保存 PNG"),
    "WASD로 이동하며 주변을 탐색하세요. 어두운 곳은 미탐색 영역입니다. 맵을 바꾸거나 리셋하면 지도가 지워집니다.": (
        "Use WASD to explore. Dark areas are unknown. Switching or resetting the scene clears the map.",
        "使用 WASD 探索。深色区域尚未探索。切换或重置场景会清空地图。"),
    "스캔 정지": ("Stop scan", "停止扫描"),
    "스캔 시작": ("Start scan", "开始扫描"),
    "탐색 {:.1f} m²   ·   반경 5 m   ·   {}회 스캔": ("{:.1f} m² explored   ·   5 m range   ·   {} scans", "已探索 {:.1f} m²   ·   半径 5 m   ·   扫描 {} 次"),
    "지도를 저장할 수 없습니다.": ("Could not save the map.", "无法保存地图。"),
    "패널  F9": ("Panel  F9", "面板  F9"),
    "찾기": ("Find", "查找"),
    "저장": ("Save", "保存"),
    "다음": ("Next", "下一个"),
    "검색 닫기": ("Close search", "关闭查找"),
    "재생  (Space)": ("Resume  (Space)", "继续  (Space)"),
    "작업 패널 숨기기 / 표시 (F9)": ("Hide / show workspace (F9)", "隐藏或显示面板 (F9)"),
    "실행 결과": ("Output", "运行结果"),
    "출력 지우기": ("Clear output", "清空输出"),
    "시점 초기화  (C)": ("Reset camera  (C)", "重置视角  (C)"),
    "코드 찾기 · Enter로 다음 결과": ("Find code · Enter for next match", "查找代码 · 按 Enter 查找下一个"),
    "저장 안 됨": ("Unsaved", "未保存"),
    "저장됨": ("Saved", "已保存"),
    "저장 완료 · {}": ("Saved · {}", "已保存 · {}"),
    "검색 결과가 없습니다.": ("No matches found.", "未找到匹配项。"),

    # Maps, see maps.py. Scripts can use the names of maps and things in every language.
    "스튜디오": ("Studio", "练习室"),
    "축구장": ("Soccer field", "足球场"),
    "물류창고": ("Warehouse", "物流仓库"),
    "거실": ("Living room", "客厅"),
    "공을 골대에 넣기": ("Get the ball into the goal", "把球踢进球门"),
    "부딪히지 않고 그린 존까지 가기": ("Walk to the green zone without bumping into anything", "不碰到任何东西，走到绿色区域"),
    "빨간 박스를 초록 매트로 밀기": ("Push the red box onto the green mat", "把红色箱子推到绿色垫子上"),
    "골!": ("Goal!", "进球了！"),
    "도착!": ("Arrived!", "到达！"),
    "미션 클리어!": ("Mission complete!", "任务完成！"),
    "공": ("ball", "球"),
    "골대": ("goal", "球门"),
    "그린 존": ("green zone", "绿色区域"),
    "박스 1": ("box 1", "箱子 1"),
    "박스 2": ("box 2", "箱子 2"),
    "팔레트 1": ("pallet 1", "托盘 1"),
    "팔레트 2": ("pallet 2", "托盘 2"),
    "기둥": ("pillar", "柱子"),
    "지게차": ("forklift", "叉车"),
    "빨간 박스": ("red box", "红色箱子"),
    "파란 박스": ("blue box", "蓝色箱子"),
    "노란 박스": ("yellow box", "黄色箱子"),
    "초록 매트": ("green mat", "绿色垫子"),
    "소파": ("sofa", "沙发"),
    "화분": ("plant", "盆栽"),
    "목표": ("target", "目标"),

    # Gestures
    "손 흔들기": ("Wave", "挥手"),
    "인사하기": ("Bow", "鞠躬"),
    "만세": ("Hands up", "举双手"),
    "박수": ("Clap", "鼓掌"),
    "악수": ("Shake hands", "握手"),
    "하이파이브": ("High five", "击掌"),
    "안아 주기": ("Hug", "拥抱"),
    "파이팅": ("Cheer", "加油"),

    # On the picture
    "AI 자동 실행 중 ({}/{})": ("AI is running ({}/{})", "AI 自动运行中 ({}/{})"),
    "데모 녹화 중": ("Recording demos", "正在录制演示"),
    "미션": ("Mission", "任务"),
    "외부 통신 없음 · 이 PC 안에서만": ("Offline · only on this PC", "不联网 · 只在本机运行"),
    "WASD 걷기 · QE 회전 · 드래그 시점 · 휠 줌 · 로봇이나 물건 클릭 밀기": (
        "WASD walk · QE turn · drag to look around · wheel to zoom · click the robot or a thing to push it",
        "WASD 行走 · QE 转身 · 拖动转视角 · 滚轮缩放 · 点击机器人或物体可推动"),
    "줄을 풀고 바닥에 내려놓기  (G)": ("Lower it to the floor and free it  (G)", "放到地面并松开绳子  (G)"),
    "일으켜 세우기  (R)": ("Stand it up  (R)", "扶起来  (R)"),
    "일시 정지": ("Paused", "已暂停"),
    "스크립트가 모터를 움직이는 중": ("A script moves the motors", "脚本正在控制电机"),
    "모터 꺼짐": ("Motors off", "电机已关闭"),
    "힘을 뺀 상태": ("Motors relaxed", "电机已放松"),
    "팔은 스크립트가": ("arms moved by a script", "手臂由脚本控制"),
    "걷는 중 {:.1f} m/s": ("Walking {:.1f} m/s", "行走中 {:.1f} m/s"),
    "도는 중": ("Turning", "转身中"),
    "서 있음": ("Standing", "站立"),
    "{} 맵을 불러오는 중이에요.": ("Loading the map: {}", "正在加载地图：{}"),
    "문제가 생겼어요: {}": ("Something went wrong: {}", "出了点问题：{}"),

    # Control
    "조종": ("Control", "操控"),
    "미션: {}": ("Mission: {}", "任务：{}"),
    "걷기": ("Walk", "行走"),
    "왼쪽으로 돌기 (Q)": ("Turn left (Q)", "向左转 (Q)"),
    "앞으로 (W)": ("Forward (W)", "前进 (W)"),
    "오른쪽으로 돌기 (E)": ("Turn right (E)", "向右转 (E)"),
    "왼쪽으로 (A)": ("Step left (A)", "向左走 (A)"),
    "뒤로 (S)": ("Back (S)", "后退 (S)"),
    "오른쪽으로 (D)": ("Step right (D)", "向右走 (D)"),
    "누르고 있는 동안 걷습니다. Shift를 함께 누르면 빨라집니다.": (
        "It walks while you hold a button. Hold Shift to go faster.", "按住按钮就会行走，同时按住 Shift 会更快。"),
    "제스처": ("Gestures", "动作"),
    "실험": ("Experiments", "实验"),
    "살짝 밀기": ("Push gently", "轻推"),
    "세게 밀기": ("Push hard", "用力推"),
    "맵 리셋": ("Reset map", "重置地图"),
    "일시 정지  (Space)": ("Pause  (Space)", "暂停  (Space)"),
    "로봇은 스스로 균형을 잡습니다. 넘어지면 R을 눌러 다시 세우세요.\n직접 움직여 봤다면 '코드' 탭에서 첫 스크립트를 실행해 보세요.": (
        "The robot keeps its balance on its own. If it falls, press R to stand it up.\n"
        "Once you have moved it yourself, run your first script in the 'Code' tab.",
        "机器人会自己保持平衡，摔倒了就按 R 把它扶起来。\n亲手操控过之后，可以到“代码”标签页运行第一个脚本。"),

    # Code
    "코드": ("Code", "代码"),
    '"""내 코드"""\nfrom robots import G1\n\nrobot = G1()\nrobot.say("안녕!")\nrobot.walk(1)\n': (
        '"""My code"""\nfrom robots import G1\n\nrobot = G1()\nrobot.say("Hi!")\nrobot.walk(1)\n',
        '"""我的代码"""\nfrom robots import G1\n\nrobot = G1()\nrobot.say("你好！")\nrobot.walk(1)\n'),
    "▶  실행  (F5)": ("▶  Run  (F5)", "▶  运行  (F5)"),
    "■  멈추기  (F5)": ("■  Stop  (F5)", "■  停止  (F5)"),
    "새로 만들기": ("New", "新建"),
    "원래대로": ("Reset", "还原"),
    "고치기 전의 예제로 되돌립니다. Ctrl+Z로 취소할 수 있어요.": (
        "Brings back the lesson as it was. Ctrl+Z takes this back.", "恢复成修改前的示例，可以用 Ctrl+Z 撤销。"),
    "폴더 열기": ("Open folder", "打开文件夹"),
    "다른 편집기로 고쳐서 저장해도 여기에 바로 나타납니다.": (
        "What you save in another editor appears here at once.", "用其他编辑器修改并保存后，这里会立即更新。"),
    "스크립트가 물으면 여기에 쓰고 Enter": ("If the script asks for something, type it here and press Enter", "脚本需要输入时，在这里填写并按 Enter"),
    "공식 예제 · {}": ("Official example · {}", "官方示例 · {}"),
    "멈췄어요": ("stopped", "已停止"),
    "끝": ("done", "结束"),
    "{}번째 줄에서 오류가 났어요. 바로 위의 마지막 줄이 이유입니다.": (
        "Error in line {}. The last line above says why.", "第 {} 行出错了，上面最后一行就是原因。"),
    "이 폴더에는 저장할 수 없어요. 프로그램 폴더를 다른 곳으로 옮겨 주세요. 고친 코드는 프로그램을 끄면 사라집니다.": (
        "Nothing can be saved in this folder. Please move the folder of the program elsewhere. Your changes are gone once you close it.",
        "无法保存到此文件夹，请把程序文件夹移到其他位置。关闭程序后，修改过的代码会消失。"),
    "폴더에서 지워진 스크립트라 목록에서 뺐어요.": (
        "This script was deleted in the folder, so it is no longer in the list.", "该脚本已在文件夹中删除，因此已从列表中移除。"),

    # AI
    "헤드 카메라": ("Head camera", "头部摄像头"),
    "인식: {}": ("Perceives: {}", "感知：{}"),
    "아는 물건이 안 보여요": ("nothing it knows is in sight", "没有看到认识的物体"),
    "{} 왼쪽 {:.0f}°": ("{} {:.0f}° left", "{} 左侧 {:.0f}°"),
    "{} 오른쪽 {:.0f}°": ("{} {:.0f}° right", "{} 右侧 {:.0f}°"),
    "행동: {}": ("Acts: {}", "行动：{}"),
    "앞 {:.1f} m/s": ("forward {:.1f} m/s", "前进 {:.1f} m/s"),
    "뒤 {:.1f} m/s": ("back {:.1f} m/s", "后退 {:.1f} m/s"),
    "왼쪽 {:.1f} m/s": ("left {:.1f} m/s", "向左 {:.1f} m/s"),
    "오른쪽 {:.1f} m/s": ("right {:.1f} m/s", "向右 {:.1f} m/s"),
    "왼쪽 회전 {:.0f}°/s": ("turning left {:.0f}°/s", "左转 {:.0f}°/s"),
    "오른쪽 회전 {:.0f}°/s": ("turning right {:.0f}°/s", "右转 {:.0f}°/s"),
    "정지": ("standing still", "静止"),
    "모방 학습": ("Imitation learning", "模仿学习"),
    "키보드로 미션을 세 번쯤 직접 해 보세요. AI가 그 데모로 학습해서 처음 보는 위치에서도 혼자 해냅니다.": (
        "Do the mission about three times with the keyboard. The AI learns from these demos and then does it alone, "
        "from new places as well.",
        "请用键盘亲自完成任务三次左右。AI 会从这些演示中学习，之后在没见过的位置也能独立完成。"),
    "1  데모 녹화": ("1  Record demos", "1  录制演示"),
    "2  AI 학습": ("2  Train AI", "2  训练 AI"),
    "3  AI 자동 실행": ("3  Run AI", "3  AI 自动运行"),
    "위에서 맵을 고르면 미션이 나옵니다.": ("Choose a map above to get a mission.", "在上方选择地图后会显示任务。"),
    "데모 {}개, {:.0f}초": ("Demos: {}, {:.0f} s", "演示 {} 个，{:.0f} 秒"),
    "성공할 때마다 데모가 하나씩 저장됩니다.": ("Every success is saved as a demo.", "每成功一次就会保存一个演示。"),
    "아직 데모가 없어요.": ("No demos yet.", "还没有演示。"),
    "학습 중 {:.0%}: 데모와의 오차 {:.2f} → {:.2f}": (
        "Training {:.0%}: error against the demos {:.2f} → {:.2f}", "训练中 {:.0%}：与演示的误差 {:.2f} → {:.2f}"),
    "학습 완료 (오차 {:.2f} → {:.2f}). 3번을 눌러 보세요. 잘 못하면 데모를 더 녹화하고 다시 학습하면 됩니다.": (
        "Training done (error {:.2f} → {:.2f}). Now press 3. If it does not do well, record more demos and train again.",
        "训练完成（误差 {:.2f} → {:.2f}）。请按 3。如果表现不好，多录几个演示再训练即可。"),
    "AI 자동 실행: {}번 중 {}번 성공": ("AI alone: {1} of {0} succeeded", "AI 自动运行：{} 次中成功 {} 次"),
    "AI 자동 실행 중": ("The AI is running", "AI 自动运行中"),
    "데모 삭제": ("Delete demos", "删除演示"),
    "{}에서 녹화한 데모를 모두 삭제할까요?": ("Delete all demos of this map ({})?", "要删除在“{}”录制的全部演示吗？"),
    "삭제": ("Delete", "删除"),
    "취소": ("Cancel", "取消"),
    "피지컬 AI는 인식, 판단, 행동을 반복합니다. 여기서는 신경망이 1초에 10번, 센서 값 21개(물건의 방향과 거리, 라이다)를 속도 3개(앞뒤, 좌우, 회전)로 "
    "바꿉니다. 물건의 이름과 위치는 시뮬레이터가 알려 주는 값입니다.": (
        "Physical AI repeats three steps: perceive, decide, act. Here neural networks turn 21 sensor values (direction and "
        "distance of things, lidar) into 3 speeds (forward, sideways, turning) 10 times a second. The names and places of "
        "things come from the simulator.",
        "具身智能不断重复感知、决策、行动。这里的神经网络每秒 10 次把 21 个传感器数值（物体的方向和距离、激光雷达）变成 3 个速度（前后、左右、转身）。"
        "物体的名称和位置由模拟器直接提供。"),

    # What the robot has to say
    " {}번 부딪혔어요.": (" Bumps: {}.", " 碰撞了 {} 次。"),
    "45초 안에 못 해서 새 위치에서 다시 시작합니다.": ("Not done within 45 seconds. It starts again from a new place.", "45 秒内没有完成，从新的位置重新开始。"),
    "데모를 파일로 저장하지 못했어요. 지금은 쓸 수 있지만 프로그램을 끄면 사라집니다.": (
        "The demo could not be saved to a file. It works for now, but it is gone once you close the program.",
        "演示无法保存到文件。现在可以使用，但关闭程序后就会消失。"),
    "스크립트가 로봇을 움직여서 AI 자동 실행을 멈췄어요.": (
        "A script moves the robot now, so the AI was stopped.", "脚本开始移动机器人，已停止 AI 自动运行。"),
    "저장된 데모 파일이 깨져서 읽지 못했어요. 이 맵의 데모는 새로 녹화해야 합니다.": (
        "The saved demos of this map could not be read because the file is damaged. Please record new ones.",
        "保存的演示文件已损坏，无法读取。请重新录制这个地图的演示。"),
    "넘어졌어요. 새 위치에서 다시 시작합니다.": ("It fell. It starts again from a new place.", "摔倒了，从新的位置重新开始。"),
    "넘어졌어요! '일으켜 세우기'를 누르세요.": ("It fell! Press 'Stand it up'.", "摔倒了！请按“扶起来”。"),
    "이제 스크립트가 모터를 직접 움직입니다. 넘어지지 않게 로봇을 줄에 매달았어요.": (
        "Now the script moves the motors. The robot hangs on a rope so that it cannot fall.",
        "现在由脚本直接控制电机。为了不让机器人摔倒，已把它吊在绳子上。"),
    "다른 로봇용 명령이 왔어요. G1은 unitree_hg의 LowCmd_를 씁니다.": (
        "This command is for another robot. The G1 uses LowCmd_ of unitree_hg.", "收到了其他机器人的指令。G1 使用 unitree_hg 的 LowCmd_。"),
    "명령의 CRC가 맞지 않아 무시했어요. 보내기 전에 crc.Crc(cmd)로 채우세요.": (
        "A command was ignored because its CRC is wrong. Fill it in with crc.Crc(cmd) before you send it.",
        "指令的 CRC 不正确，已忽略。发送前请用 crc.Crc(cmd) 填好。"),
    "로봇이 스스로 균형을 잡는 중이라 rt/lowcmd를 무시했어요. MotionSwitcherClient의 ReleaseMode()가 먼저입니다.": (
        "rt/lowcmd was ignored because the robot keeps its own balance. Call ReleaseMode() of MotionSwitcherClient first.",
        "机器人正在自己保持平衡，所以忽略了 rt/lowcmd。请先调用 MotionSwitcherClient 的 ReleaseMode()。"),
    "로봇이 서 있지 않아 명령을 따르지 못했어요.": ("The robot is not standing, so it could not follow the command.", "机器人没有站着，无法执行指令。"),
    "{}: 이 시뮬레이터가 아직 흉내 내지 않는 기능이에요.": ("{}: this simulator cannot do that yet.", "{}：这个模拟器还不支持该功能。"),
    "앉기": ("Sitting down", "坐下"),
    "쪼그려 앉기": ("Squatting", "蹲下"),
    "몸 높이 바꾸기": ("Changing the height of the body", "改变身体高度"),
    "발 높이 바꾸기": ("Changing the height of the steps", "改变抬脚高度"),
    "소리 재생과 음성 인식": ("Playing sounds and recognising speech", "播放声音和语音识别"),
    "팔 동작 {}번은 이 시뮬레이터에 없어요.": ("This simulator does not have arm action {}.", "这个模拟器没有第 {} 号手臂动作。"),

    # In scripts
    "시뮬레이터가 답하지 못했어요 ({}): {}": ("The simulator could not answer ({}): {}", "模拟器无法回应 ({})：{}"),
    "로봇을 찾지 못했어요. start.bat으로 시뮬레이터를 먼저 켜세요.": (
        "No robot found. Start the simulator with start.bat first.", "没有找到机器人。请先用 start.bat 启动模拟器。"),
    "다리는 균형을 잡느라 바빠서 pose()로 움직일 수 없어요.": (
        "The legs are busy keeping the balance, so pose() cannot move them.", "腿要用来保持平衡，不能用 pose() 移动。"),
    "'{}' 맵은 없어요. 축구장, 물류창고, 거실, 스튜디오 중에서 고르세요.": (
        "There is no map '{}'. Choose soccer field, warehouse, living room or studio.", "没有“{}”这个地图。请从足球场、物流仓库、客厅、练习室中选择。"),
    "카메라 영상이 오지 않았어요. 시뮬레이터 창이 켜져 있어야 합니다.": (
        "No picture came from the camera. The window of the simulator has to be open.", "没有收到摄像头画面。模拟器窗口必须是打开的。"),
    "이 프로그램은 이 PC 밖과 통신하지 않습니다. 막은 주소: {}": (
        "This program does not talk to anything outside this PC. Refused address: {}", "本程序不与本机以外通信。已阻止的地址：{}"),
    "모든 네트워크": ("every network", "所有网络"),
    "이 프로그램은 이 PC 밖과 통신하지 않습니다. unitree_sdk2py.core.channel을 쓰세요.": (
        "This program does not talk to anything outside this PC. Use unitree_sdk2py.core.channel.",
        "本程序不与本机以外通信。请使用 unitree_sdk2py.core.channel。"),
    "시뮬레이터가 아직 꺼져 있습니다. start.bat을 켜면 자동으로 연결됩니다.": (
        "The simulator is not running yet. Start it with start.bat, then the script connects on its own.",
        "模拟器还没有启动。运行 start.bat 后会自动连接。"),
    "ChannelFactoryInitialize를 먼저 호출하세요.": ("Call ChannelFactoryInitialize first.", "请先调用 ChannelFactoryInitialize。"),
    "이 정책이 쓰는 관측값 '{}'은(는) 아직 지원하지 않습니다.": (
        "This policy needs the observation '{}', which is not supported yet.", "这个策略使用的观测值“{}”还不支持。"),

    # Messages at the start
    "이 PC에 Microsoft Visual C++ 재배포 가능 패키지(x64)가 없어서 켤 수 없어요.\n\n"
    "마이크로소프트 홈페이지에서 'Visual C++ 재배포 가능 패키지 x64'를 설치한 뒤 다시 켜 주세요.": (
        "This PC does not have the Microsoft Visual C++ Redistributable (x64), so the program cannot start.\n\n"
        "Install 'Visual C++ Redistributable x64' from the website of Microsoft and start it again.",
        "这台电脑没有 Microsoft Visual C++ 可再发行程序包 (x64)，无法启动。\n\n请从微软网站安装“Visual C++ 可再发行程序包 x64”，然后重新启动。"),
    "이미 켜져 있어요.": ("It is already running.", "程序已经在运行了。"),
}
