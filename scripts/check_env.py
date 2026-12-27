"""Read-only, offline prerequisites check. Does not install or start services."""

import argparse
import importlib.util
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile


TOOLS = {
    "git": "--version",
    "ffmpeg": "-version",
    "ffprobe": "-version",
    "go2rtc": "--version",
}
RELEASE = "https://github.com/AlexxIT/go2rtc/releases/download/v1.11.0/"
INSTALL = {
    "Darwin": {"python3": "brew install python", "git": "brew install git",
               "ffmpeg": "brew install ffmpeg"},
    "Linux": {"python3": "sudo apt install python3", "git": "sudo apt install git",
              "ffmpeg": "sudo apt install ffmpeg"},
    "Windows": {name: "winget install --exact --id " + package for name, package in
                (("python3", "Python.Python.3.12"), ("git", "Git.Git"),
                 ("ffmpeg", "Gyan.FFmpeg"))},
}


def stream_hint(system, machine):
    """Use official release assets instead of assuming package availability."""
    arch = {"arm64": "arm64", "aarch64": "arm64", "x86_64": "amd64",
            "amd64": "amd64"}.get(machine.lower())
    if arch and system == "Windows":
        asset = "go2rtc_win64.zip" if arch == "amd64" else "go2rtc_win_arm64.zip"
        return (f"Invoke-WebRequest {RELEASE}{asset} -OutFile go2rtc.zip\n"
                "  Expand-Archive go2rtc.zip -DestinationPath tools")
    if arch and system in ("Linux", "Darwin"):
        asset = f"go2rtc_{system.lower()}_{arch}.tar.gz"
        return (f"curl -fL {RELEASE}{asset} -o go2rtc.tar.gz\n"
                "  tar -xzf go2rtc.tar.gz")
    return "按系统与架构选择 https://github.com/AlexxIT/go2rtc/releases"


def probe(name, flag, folder):
    exe = shutil.which(name)
    if not exe:
        return "未在 PATH 找到"
    try:
        result = subprocess.run(
            [os.path.abspath(exe), flag], cwd=folder, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=5,
            encoding="utf-8", errors="replace", check=False,
        )
    except subprocess.TimeoutExpired:
        return "版本查询超时"
    except OSError:
        return "无法运行"
    if result.returncode:
        return f"版本查询失败（退出码 {result.returncode}）"
    if not re.search(rf"(?im)^{name} version\s+\S+", result.stdout):
        return "无法识别版本"
    return ""


def main(argv=None):
    parser = argparse.ArgumentParser(description="检查本地工具，不会安装软件或启动服务。")
    parser.add_argument("--strict", action="store_true", help="缺少任一命令时返回非零")
    args = parser.parse_args(argv)
    system = platform.system()
    machine = platform.machine()
    print("系统", "macOS" if system == "Darwin" else system, machine)
    supported = sys.hexversion >= 0x030A0000  # Python 3.10
    print("python3", sys.version.split()[0], "当前解释器达标" if supported else "需要 3.10+")
    missing = set() if supported else {"python3"}
    with tempfile.TemporaryDirectory() as folder:
        for name, flag in TOOLS.items():
            reason = probe(name, flag, folder)
            print(name, reason or "可用")
            if reason:
                missing.add(name)
    print("离线演示", "可运行" if supported else "请升级 Python 后重试")
    video = missing.intersection({"ffmpeg", "ffprobe", "go2rtc"})
    print("视频工具", "缺少或异常：" + "、".join(sorted(video)) if video else "版本查询通过，尚未验证设备")
    if missing:
        print("以下仅为手动安装建议。已安装时请先检查 PATH，再重开终端复查。")
        if system == "Linux":
            print("apt 命令适用于 Debian / Ubuntu，其他发行版请改用对应包管理器。")
        packages = {"ffmpeg" if name == "ffprobe" else name for name in missing}
        for package in sorted(packages - {"go2rtc"}):
            print(" ", INSTALL.get(system, {}).get(package, "请安装 " + package))
        if "go2rtc" in missing:
            print("在空目录下载官方包，核验来源和摘要后解压，将可执行文件所在目录加入 PATH。")
            print(" ", stream_hint(system, machine))
    if importlib.util.find_spec("onnxruntime") is None:
        command = "py -3" if system == "Windows" else "python3"
        print(f"声音可选项 onnxruntime 未发现。按需在兼容的虚拟环境中执行 {command} -m pip install onnxruntime")
    else:
        print("声音可选项 onnxruntime 已发现，未加载模型。")
    return int(not supported or (args.strict and bool(missing)))


if __name__ == "__main__":
    sys.exit(main())
