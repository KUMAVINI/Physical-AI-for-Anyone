# Physical AI for Anyone

**English** · [한국어](README.ko.md) · [简体中文](README.zh.md)

**Walk a humanoid through a room and map what it sees.**

Physical AI for Anyone is a Windows simulator for the Unitree G1. Drive the robot with the keyboard, teach it a mission by demonstration or work through nine Python lessons in the built-in editor. Physics and training run locally.

![3D point cloud in dark mode](docs/map.en.jpg)

> [!NOTE]
> This independent educational project is unaffiliated with Unitree Robotics. It has not been validated on physical hardware.

## Quick start

For a packaged Windows x64 build, extract a [release ZIP](https://github.com/KUMAVINI/Physical-AI-for-Anyone/releases) and run `start.bat`. The ZIP includes Python.

**v0.3.0** adds 3D LiDAR and theme switching. Choose `Physical-AI-for-Anyone-0.3.0.zip` for the packaged build. To run from source, install [uv](https://docs.astral.sh/uv/) and run the following commands in the project folder.

```powershell
.\build.ps1 -Online
.\start.bat
```

Choose **Living room** and open **Map**. Walk forward with `W`, turn with `Q` or `E` and watch previously hidden surfaces appear.

Tested on Windows 11. OpenGL 4.1 is recommended. A simpler renderer takes over when needed. Only the initial build requires internet access.

## 3D LiDAR and 2D mapping

| View | How to use it |
|---|---|
| **3D · default** | Drag to orbit, scroll to zoom and double-click to reset the view. Colour represents height. **Save PLY** exports XYZ coordinates in metres. |
| **2D · plan** | Mint marks obstacles, blue marks free space and orange traces your path. Dark areas are unknown. **Save PNG** includes the retained area at any zoom. |

Opening Map starts scanning. Scanning continues across panels. Use **Stop scan** to freeze the results. **Clear map** clears both views and stops scanning. Save your work before switching or resetting the scene, as either clears the scan.

![2D path](docs/plan.en.jpg)

The level scanner at the head camera casts 360 horizontal directions across 32 elevations (−60° to +25°) within 5 m. Static surfaces retain up to 60,000 samples in 6 cm voxels. Moving objects use the latest scan. The separate 2D scan samples 720 directions 20 cm above the floor on a 40 × 40 m rolling grid with 10 cm cells.

The simulator supplies the pose and collision geometry. This model omits reflectivity, noise and SLAM pose estimation. Imitation learning still uses 13 forward range readings.

## Workspace

Use the left rail to switch between Control, Code, AI and Map. Choose a language and light or dark theme at the top right. Both settings persist. Button feedback and page transitions follow the Windows animation setting.

| Control | Imitation learning |
|---|---|
| ![Control](docs/control.en.jpg) | ![Imitation learning](docs/ai.en.jpg) |

| How to use it | Workspace |
|---|---|
| Switch panels | `Ctrl+1` · `Ctrl+2` · `Ctrl+3` · `Ctrl+4` |
| Toggle the side panel | `F9` |
| Open Map from the simulation | `M` |
| Reset camera | `C` |

## User guide

### 1. Control the robot

Click the simulation once, then use the keyboard. The buttons in the `Control` tab do the same.

| What you want | How |
|---|---|
| Walk forward and back | <kbd>W</kbd> <kbd>S</kbd> or <kbd>↑</kbd> <kbd>↓</kbd> |
| Step sideways | <kbd>A</kbd> <kbd>D</kbd> |
| Turn | <kbd>Q</kbd> <kbd>E</kbd> or <kbd>←</kbd> <kbd>→</kbd> |
| Go faster | Hold <kbd>Shift</kbd> as well (forward 0.5 m/s → 1.0 m/s) |
| Gestures | <kbd>1</kbd> to <kbd>8</kbd> |
| Push the robot or a thing | Click it. <kbd>Shift</kbd> + click pushes hard |
| Stand it up after a fall | <kbd>R</kbd> |
| Change the view | Drag the floor or the background, zoom with the mouse wheel |
| Pause | <kbd>Space</kbd> |
| Back to the start | `Reset map` below the simulation |

A hard push really makes it fall. Compare that with a gentle one. The speed is limited to the range that was tested: forward 1.0, back 0.5, sideways 0.3 m/s, turning 34 degrees a second.

| Soccer field | Warehouse | Living room |
|---|---|---|
| ![Soccer field](docs/field.jpg) | ![Warehouse](docs/depot.jpg) | ![Living room](docs/living.jpg) |

### 2. Maps and missions

| Map | Mission | Done when |
|---|---|---|
| Studio | None. A wide space to practise control and code | |
| Soccer field | Get the ball into the goal | The ball is behind the goal line |
| Warehouse | Walk to the green zone without bumping into anything | It stands in the green zone. It also tells how often it bumped into something |
| Living room | Push the red box onto the green mat | The box is on the mat |

The robot cannot grasp things with its hands. It walks to the ball and the boxes and kicks or pushes them with its body.

### 3. Teach a mission to the AI

The `AI` tab lets you try **imitation learning**: neural networks learn by copying what a person demonstrates. Research with real robots uses it widely.

1. Choose a map and open the `AI` tab.
2. Press `1 Record demos` and do the mission yourself with the keyboard. Every success is saved as a demo, and then it starts again with the things or the target in another place. Three times or more is good.
3. Press `2 Train AI`. This usually takes 1 to 2 seconds and shows how much the error against your demos went down.
4. Press `3 Run AI` and watch. The robot does the mission alone from new places each time, and the window counts its successes. A fall, or more than 45 seconds, counts as a failure.

If it does not do well, record more demos and train again. The AI can only do what it has seen, so it learns best from demos that are clean and always done in the same way.

This is how the AI decides:

| Step | What happens here |
|---|---|
| Perceive | Direction and distance of the thing and the target, and the lidar in 13 directions: 21 numbers in all |
| Decide | 6 small neural networks with 2 layers of 64 neurons each give an answer, and the average counts |
| Act | 3 speeds: forward, sideways, turning. They are decided anew 10 times a second |

Measured with demos from a script that imitates key presses, it succeeded this often from 12 new places. Demos recorded by a person can give other results.

| Demos | Soccer field | Warehouse | Living room |
|---|---|---|---|
| 3 | 11 / 12 | 12 / 12 | 11 / 12 |
| 6 | 12 / 12 | 12 / 12 | 12 / 12 |

The demos of each map are saved in the folder `my`. The trained networks are not, so press `2 Train AI` once more after you restart the program.

### 4. Move it with Python

Choose a lesson in the `Code` tab and press <kbd>F5</kbd>. The robot in the window moves right away.

**Editor** · Save with `Ctrl+S`, find with `Ctrl+F`, go to the next match with `F3` and close search with `Esc`. Click Output to collapse it. Running a script opens it again.

```python
from robots import G1

robot = G1()
robot.say("Hello!")
robot.wave()
robot.walk(1)       # 1 m forward
robot.turn(90)      # 90 degrees to the left
```

![The Code tab and its output panel](docs/code.en.jpg)

| Lesson | What you learn |
|---|---|
| 1. Say hello | First commands |
| 2. Walk in a square | Loops, walking and turning |
| 3. Notice a push | Reading sensors |
| 4. Make your own dance | Joints of the arms and the waist |
| 5. Walk with the official SDK of Unitree | The same commands as for a real G1 |
| 6. Move every motor yourself | Low-level control |
| 7. Find the ball and score | Perceive, decide and act again and again with the head camera |
| 8. Walk around obstacles | Finding a free way with the lidar |
| 9. Find colours in the camera picture | Computer vision: finding things in the pixels |

- Changed code is saved in the folder `my` on its own. `Reset` brings back the original lesson.
- `New` creates a script of your own.
- After an error, the line that caused it is marked in red.
- Other editors such as VS Code work too. Choose `runtime\python.exe` as Python and run your script while the simulator is open.

**Moving**

| Command | Meaning |
|---|---|
| `walk(1)` `side(0.5)` `turn(90)` | 1 m forward, 0.5 m to the left, 90 degrees to the left. Negative numbers go the other way |
| `move(0.5, 0, 0)` `stop()` | Keep moving with these speeds forward and left (m/s) and turning (degrees/s), and stop |
| `wave()` `bow()` `hands_up()` `clap()` `shake_hand()` `high_five()` `hug()` `cheer()` | Gestures |
| `pose(1, left_elbow=90)` `relax()` | Move joints of the arms and the waist to these angles within 1 second, and let go |
| `say("Hi")` `light(0, 255, 0)` | Speech bubble, colour of the head |

**Maps and perception**

| Command | Meaning |
|---|---|
| `map("soccer field")` | Change the map. Also `"warehouse"`, `"living room"` and `"studio"` |
| `done` `target` | Whether the mission is done, and the distance and direction of the target |
| `see()` `find("ball")` | Name, distance and direction of everything the head camera sees, or of one thing |
| `distance(30, width=40)` | Lidar: metres to the nearest thing within 40 degrees around 30 degrees to the left |
| `picture()` | Picture of the head camera, a NumPy array with 120 × 160 pixels |

The names of maps and things work in all three languages: `find("ball")` and `find("공")` are the same.

**State of the robot**

| Command | Meaning |
|---|---|
| `position` `heading` `tilt` `fallen` `joints` | Place, direction, how far it leans, whether it has fallen, angles of the joints |
| `home()` `get_up()` `wait(1)` | Back to the start, stand up, wait 1 second |

### 5. Run code for the official SDK

G1 scripts written with the [official Python SDK of Unitree](https://github.com/unitreerobotics/unitree_sdk2_python) run on Windows here. On its own, that SDK cannot even be imported on Windows. The 5 official examples at the end of the list in the `Code` tab are the originals without any change.

| Works | Does not work yet |
|---|---|
| `LocoClient`: walk, stop, wave, shake hands, relax | Sit, squat, change the height of the body |
| `G1ArmActionClient`: 8 of 15 actions, and lowering the arms | Kisses, hearts, x-ray, refuse |
| `rt/arm_sdk`: moving the arms and the waist directly | Fingers, camera and lidar of the SDK |
| Reading `rt/lowstate`, controlling 29 motors at 500 Hz with `rt/lowcmd` | AB mode of the ankles (it moves as in PR mode) |
| `AudioClient`: speech (as a speech bubble), colour of the head | Real sound, speech recognition |
| `MotionSwitcherClient` | ROS 2 and the C++ SDK |

When a script turns the balance off to use `rt/lowcmd`, the robot hangs on a rope so that it cannot fall. To test a balance controller of your own, press `Lower it to the floor and free it`.

## How the simulation differs from reality

Things that work in a simulation often fail on a real robot. This is called the **sim-to-real gap**, and it is one of the hardest problems of physical AI. This program simplifies reality a lot so that it is easy to learn with. What you can learn here are the principles and terms of physical AI and the structure of the code. A real robot also needs calibrated sensors, safety measures and tests on the machine itself.

| | This program | Reality |
|---|---|---|
| Recognising things | The simulator itself gives the correct names and places of things (only lesson 9 finds them in the pixels) | An AI has to find them in camera pictures, and it can be wrong or miss some |
| Sensors | No noise and no delay. The 3D mapper and planar AI sensor run separately | There are noise, delay, reflections and hidden things |
| Floor and things | A perfectly flat and hard floor, things with simple shapes | There are steps, slippery places, things that bend or dent, and people who move suddenly |
| Body of the robot | Heat of the motors, battery, wear and play of the parts are not computed | The same command gives different movements depending on the state of the body |
| Walking and gestures | A reinforcement learning policy published by Unitree with a speed correction, and newly made gestures | The software of the real product is different |
| After a fall | A button puts it back on its feet. The robot does not get up by itself | The robot breaks, and a body of about 35 kg can injure people |

**If you want to try it on a real robot**

- Code from here and an AI trained here may not work properly on a real robot. Code for the official SDK sends the same commands to a real G1, so please check it first.
- It is best to read the manual and the safety rules of the manufacturer first, to have an emergency stop and enough free space, and to start slowly.
- This program comes without warranty under the [MIT License](LICENSE), and it does not guarantee safety or performance on a real robot.

## No connection to the outside

- The window and the scripts only talk to each other through `127.0.0.1`, inside this PC. That is why no firewall message appears, and why no command reaches a real robot in the same network.
- If a Python socket tries to connect to another address or to open a port to the outside, it is refused with an error. This also applies to your own scripts. It does not stop a script that deliberately starts another program such as `curl`.
- There are no update checks, no usage statistics and no downloads. The telemetry of ONNX Runtime is turned off.
- The graphics of the maps are drawn by code. No pictures or 3D models are downloaded.

## If something goes wrong

| Problem | Solution |
|---|---|
| It says that the Visual C++ Redistributable is missing | This can happen on a fresh Windows. Install the x64 version from the website of Microsoft |
| It says `It is already running` | The window is already open. Look at the taskbar |
| The graphics look simple | The graphics card or its driver does not support OpenGL 4.1, so the program switched on its own. All functions are the same |
| The picture is blurred | On a slow graphics card the program draws smaller pictures. A smaller window helps |
| A script does not find the robot | Start the simulator first |
| The AI keeps failing | Check that you recorded at least three demos, record some more and train again |

## License

The code of this project is under the [MIT License](LICENSE). Everybody may use, change and share it as long as the copyright notice and the license text stay with it. The parts that come with it have licenses of their own.

| Part | Made by | License |
|---|---|---|
| [Robot model](https://github.com/unitreerobotics/unitree_mujoco), [Python SDK and its official examples](https://github.com/unitreerobotics/unitree_sdk2_python) | Unitree Robotics | BSD-3-Clause |
| [Walking policy](https://github.com/unitreerobotics/unitree_rl_lab) | Unitree Robotics | Apache-2.0 |
| [MuJoCo](https://github.com/google-deepmind/mujoco) | Google DeepMind | Apache-2.0 |
| [ONNX Runtime](https://github.com/microsoft/onnxruntime) | Microsoft | MIT |
| [Qt for Python](https://doc.qt.io/qtforpython-6/) | The Qt Company | LGPL-3.0 |
| [Eclipse Cyclone DDS](https://github.com/eclipse-cyclonedds/cyclonedds-python) | Eclipse Foundation | EPL-2.0 or BSD-3-Clause |

The full list, the license texts and the place to get the source code of Qt are in [licenses](licenses/README.md). The files of Unitree in the folder `files` are unchanged originals, see [files/README.md](files/README.md) for where they come from. G1 and Unitree are a product name and a trademark of Unitree.

## For developers

If you only have the source, make the folder `runtime` once. This needs [uv](https://docs.astral.sh/uv/), and only this step with `-Online` downloads Python and the packages.

```powershell
.\build.ps1 -Online     # once at the beginning
.\build.ps1             # again from the downloaded parts, without the internet
.\build.ps1 -Zip        # and the ZIP for a release
.\build.ps1 -Rust       # only after changes in the folder fast, needs Rust

runtime\python.exe -m unittest discover tests
```

| File | What it does |
|---|---|
| `robots/robot.py` | The body: MuJoCo model, motors, sensors |
| `robots/walker.py` | Runs a walking policy in the format of `unitree_rl_lab` |
| `robots/brain.py` | The brain: balance, walking, gestures, missions, answers to scripts |
| `robots/gestures.py` | The gestures. One more line here gives one more button |
| `robots/maps.py` | Maps and missions. A new map is a subclass of `Map` |
| `robots/things.py`, `robots/looks.py` | Shapes and surfaces of furniture, racks, forklift and goal |
| `robots/artist.py` | The renderer, and the simpler one for PCs that cannot run it |
| `robots/mapping.py`, `robots/cloud.py` | 2D occupancy grid and 3D point cloud |
| `robots/motion.py` | Button feedback and page transitions |
| `robots/eyes.py`, `robots/learner.py` | Head camera and lidar, imitation learning |
| `robots/simple.py` | The commands of `G1()` |
| `robots/window.py`, `robots/lab.py` | The window, the AI tab |
| `robots/texts.py`, `lessons` | Texts and lessons in three languages |
| `robots/link.py`, `robots/message.py` | Communication inside the PC and its messages |
| `robots/autoload.py`, `robots/sdk` | Refuse connections to the outside, run the official SDK on Windows |
| `fast` | Rust code for the two slow parts, drawing surfaces and training the networks. It uses no other libraries |
