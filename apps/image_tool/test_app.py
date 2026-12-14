
"""图像小工具端到端测试：脚本化标准输入驱动菜单流程。"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
APP = "apps/image_tool/main.mx"
SAMPLE = "apps/image_tool/sample.png"

script = (
    "1\n" + SAMPLE + "\n"       # 读取图像
    "2\n"                       # 显示信息
    "3\n30\n"                   # 提亮 30
    "6\n128\n"                  # 阈值二值化
    "14\napps/image_tool/out_threshold.png\n"
    "8\n"                       # 水平翻转
    "14\napps/image_tool/out_flip.png\n"
    "11\n"                      # 边缘检测
    "14\napps/image_tool/out_edges.png\n"
    "13\n"                      # 直方图
    "0\n"                       # 退出
)

proc = subprocess.run(
    [sys.executable, "-m", "mx", APP],
    input=script,
    text=True,
    encoding="utf-8",
    capture_output=True,
    cwd=str(ROOT),
)

print(proc.stdout)
if proc.returncode != 0:
    print("STDERR:\n" + proc.stderr)
    sys.exit(1)

expected = [
    ROOT / "apps" / "image_tool" / "out_threshold.png",
    ROOT / "apps" / "image_tool" / "out_flip.png",
    ROOT / "apps" / "image_tool" / "out_edges.png",
]
for path in expected:
    if not path.exists():
        print("缺少输出文件:", path)
        sys.exit(1)

print("OK: 所有输出文件均已生成")
