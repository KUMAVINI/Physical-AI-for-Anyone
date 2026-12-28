# 함께 들어 있는 부품의 라이선스

[English](#licenses-of-the-parts-that-come-with-it)

이 프로젝트의 코드(`robots`, `fast`, `lessons`, `tests`, `build.ps1`)는 [MIT 라이선스](../LICENSE)입니다. 아래 부품은 각자의 라이선스를 그대로 따릅니다.

## 저장소와 ZIP에 모두 들어 있는 것

| 부품 | 저작권자 | 라이선스 | 원문 위치 |
|---|---|---|---|
| G1 모델 (`files/g1`) | Unitree Robotics | BSD-3-Clause | `files/g1/LICENSE` |
| SDK 공식 예제 (`files/official`) | Unitree Robotics | BSD-3-Clause | `files/official/LICENSE` |
| 걷기 정책 (`files/walk`) | Unitree Robotics | Apache-2.0 | `files/walk/LICENSE` |
| Rust 표준 라이브러리 (`robots/fast.dll` 안) | The Rust Project Developers | MIT 또는 Apache-2.0 | <https://www.rust-lang.org/policies/licenses> |

## ZIP의 `runtime` 폴더에만 들어 있는 것

| 부품 | 저작권자 | 라이선스 | 원문 위치 |
|---|---|---|---|
| Python | Python Software Foundation | PSF-2.0 | `runtime/LICENSE.txt` |
| Qt 6, Qt for Python (PySide6, shiboken6) | The Qt Company과 기여자들 | LGPL-3.0 | [LGPL-3.0.txt](LGPL-3.0.txt), [GPL-3.0.txt](GPL-3.0.txt) |
| MuJoCo | Google DeepMind | Apache-2.0 | `mujoco-*.dist-info/licenses` |
| ONNX Runtime | Microsoft | MIT | `onnxruntime/LICENSE` |
| Unitree SDK2 Python | Unitree Robotics | BSD-3-Clause | `unitree_sdk2py-*.dist-info/licenses` |
| Eclipse Cyclone DDS | Eclipse Foundation과 기여자들 | EPL-2.0 또는 BSD-3-Clause | `cyclonedds-*.dist-info/licenses` |
| NumPy | NumPy Developers | BSD-3-Clause | `numpy-*.dist-info/licenses` |
| Visual C++ 런타임 (`msvcp140*.dll`, `vcruntime140*.dll`) | Microsoft | Microsoft 재배포 조건 | |

나머지 작은 파이썬 패키지는 MIT, BSD, Apache-2.0, PSF-2.0 라이선스입니다. 원문은 `runtime/Lib/site-packages`의 각 `*.dist-info` 폴더에 있습니다.

## Qt (LGPL-3.0)

창을 그리는 데 Qt 6.12.1과 PySide6 6.12.1을 고치지 않은 원본 그대로 씁니다. 별도의 DLL 파일로 들어 있어서 `runtime/Lib/site-packages/PySide6`의 파일을 호환되는 다른 버전으로 바꿔 쓸 수 있습니다. ZIP에는 QtCore, QtGui, QtWidgets만 넣었고, GPL로만 공개된 Qt 모듈과 개발 도구는 넣지 않았습니다.

소스 코드는 Qt 프로젝트에서 받을 수 있습니다.

- Qt: <https://download.qt.io/official_releases/qt/>
- Qt for Python: <https://download.qt.io/official_releases/QtForPython/pyside6/>

---

# Licenses of the parts that come with it

The code of this project (`robots`, `fast`, `lessons`, `tests`, `build.ps1`) is under the [MIT License](../LICENSE). The parts below keep licenses of their own.

## In the repository and in the ZIP

| Part | Copyright | License | Text |
|---|---|---|---|
| Model of the G1 (`files/g1`) | Unitree Robotics | BSD-3-Clause | `files/g1/LICENSE` |
| Official examples of the SDK (`files/official`) | Unitree Robotics | BSD-3-Clause | `files/official/LICENSE` |
| Walking policy (`files/walk`) | Unitree Robotics | Apache-2.0 | `files/walk/LICENSE` |
| Standard library of Rust (inside `robots/fast.dll`) | The Rust Project Developers | MIT or Apache-2.0 | <https://www.rust-lang.org/policies/licenses> |

## Only in the folder `runtime` of the ZIP

| Part | Copyright | License | Text |
|---|---|---|---|
| Python | Python Software Foundation | PSF-2.0 | `runtime/LICENSE.txt` |
| Qt 6, Qt for Python (PySide6, shiboken6) | The Qt Company and contributors | LGPL-3.0 | [LGPL-3.0.txt](LGPL-3.0.txt), [GPL-3.0.txt](GPL-3.0.txt) |
| MuJoCo | Google DeepMind | Apache-2.0 | `mujoco-*.dist-info/licenses` |
| ONNX Runtime | Microsoft | MIT | `onnxruntime/LICENSE` |
| Unitree SDK2 Python | Unitree Robotics | BSD-3-Clause | `unitree_sdk2py-*.dist-info/licenses` |
| Eclipse Cyclone DDS | Eclipse Foundation and contributors | EPL-2.0 or BSD-3-Clause | `cyclonedds-*.dist-info/licenses` |
| NumPy | NumPy Developers | BSD-3-Clause | `numpy-*.dist-info/licenses` |
| Visual C++ runtime (`msvcp140*.dll`, `vcruntime140*.dll`) | Microsoft | Microsoft redistribution terms | |

The other, smaller Python packages are under MIT, BSD, Apache-2.0 or PSF-2.0 licenses. Their texts are in the `*.dist-info` folders in `runtime/Lib/site-packages`.

## Source code of Qt (LGPL-3.0)

The window uses Qt 6.12.1 and PySide6 6.12.1 as unchanged originals. They are separate DLL files, so the files in `runtime/Lib/site-packages/PySide6` can be replaced by another compatible version. The ZIP contains only QtCore, QtGui and QtWidgets. Qt modules and tools that are published under the GPL only are not included.

The source code is available from the Qt Project:

- Qt: <https://download.qt.io/official_releases/qt/>
- Qt for Python: <https://download.qt.io/official_releases/QtForPython/pyside6/>
