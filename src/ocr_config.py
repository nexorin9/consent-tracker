"""Tesseract OCR 路径配置和语言包设置"""
import os
from pathlib import Path


def get_tesseract_cmd() -> str:
    """获取 Tesseract 命令路径"""
    # 从环境变量读取，若未设置则尝试常见路径
    cmd = os.environ.get("TESSERACT_CMD")
    if cmd:
        return cmd

    # 常见路径尝试
    common_paths = [
        "tesseract",  # Unix 系统默认
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",  # Windows 默认
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]

    for path in common_paths:
        if path == "tesseract" or os.path.exists(path):
            return path

    # 默认返回命令行名称，由系统 PATH 解析
    return "tesseract"


def get_tesseract_lang() -> str:
    """获取 Tesseract 识别语言"""
    return os.environ.get("TESSERACT_LANG", "chi_sim+eng")


def get_tesseract_config() -> list:
    """获取 Tesseract 识别配置"""
    return [
        "--oem 3",  # 使用最新的 LSTM 神经网络模型
        "--psm 6",  # 假设统一块文本
    ]


# OCR 预处理配置
PREPROCESS_CONFIG = {
    "gray_threshold": 128,  # 灰度阈值
    "denoise_kernel": 3,    # 去噪核大小
    "binary_threshold": 127,  # 二值化阈值
}

# 签名检测配置
SIGNATURE_CONFIG = {
    "min_signature_height": 20,      # 签名最小高度（像素）
    "max_signature_height": 100,      # 签名最大高度（像素）
    "min_signature_width": 50,        # 签名最小宽度（像素）
    "aspect_ratio_tolerance": 0.3,    # 宽高比容差
}