"""OCR 识别模块 - 从同意书图片中提取关键字段"""
import io
import re
import os
from dataclasses import dataclass
from typing import Optional, Dict, List, Tuple
from datetime import datetime

from PIL import Image, ImageFilter, ImageOps
import pytesseract

from .ocr_config import (
    get_tesseract_cmd,
    get_tesseract_lang,
    get_tesseract_config,
    PREPROCESS_CONFIG,
    SIGNATURE_CONFIG,
)

# 图片压缩配置
IMAGE_COMPRESS_CONFIG = {
    "max_size_bytes": 2 * 1024 * 1024,  # 2MB
    "quality": 80,
    "max_dimension": 4096
}


def compress_image(image: Image.Image, max_size_bytes: int = IMAGE_COMPRESS_CONFIG["max_size_bytes"]) -> Tuple[Image.Image, int]:
    """
    压缩大图片

    Args:
        image: PIL Image 对象
        max_size_bytes: 最大文件大小（字节）

    Returns:
        (压缩后的图片, 压缩前文件大小)
    """
    # 获取原始大小
    original_size = 0
    buffer = io.BytesIO()
    image.save(buffer, format='JPEG', quality=IMAGE_COMPRESS_CONFIG["quality"])
    original_size = buffer.tell()

    # 如果文件小于限制，直接返回
    if original_size <= max_size_bytes:
        return image, original_size

    # 计算需要缩放的比例
    width, height = image.size
    scale = 1.0

    while True:
        new_width = int(width * scale)
        new_height = int(height * scale)

        # 确保宽高不超过最大尺寸
        if new_width > IMAGE_COMPRESS_CONFIG["max_dimension"] or new_height > IMAGE_COMPRESS_CONFIG["max_dimension"]:
            scale *= 0.8
            continue

        # 缩放图片
        resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)

        # 检查压缩后大小
        buffer = io.BytesIO()
        resized.save(buffer, format='JPEG', quality=IMAGE_COMPRESS_CONFIG["quality"])
        compressed_size = buffer.tell()

        if compressed_size <= max_size_bytes or scale < 0.5:
            return resized, original_size

        scale *= 0.8


@dataclass
class OCRResult:
    """OCR 识别结果"""
    extracted_fields: Dict[str, str]  # 提取的字段
    confidence: float                   # 识别置信度
    raw_text: str                       # 原始识别文本
    signature_detected: bool            # 是否检测到签名


class OCRProcessor:
    """OCR 处理器"""

    def __init__(self):
        pytesseract.pytesseract.tesseract_cmd = get_tesseract_cmd()

    def preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        预处理图片：灰度化、去噪、二值化

        Args:
            image: PIL Image 对象

        Returns:
            处理后的图片
        """
        # 转为灰度图
        gray = image.convert("L")

        # 去噪
        denoised = gray.filter(ImageFilter.MedianFilter(size=PREPROCESS_CONFIG["denoise_kernel"]))

        # 二值化
        binary = denoised.point(lambda x: 0 if x < PREPROCESS_CONFIG["binary_threshold"] else 255, "1")
        binary = binary.convert("L")

        return binary

    def extract_fields(self, image: Image.Image) -> Dict[str, str]:
        """
        从图片中提取关键字段

        Args:
            image: PIL Image 对象

        Returns:
            提取的字段字典
        """
        # 预处理
        processed = self.preprocess_image(image)

        # 使用 Tesseract 识别
        custom_config = get_tesseract_config()
        lang = get_tesseract_lang()

        text = pytesseract.image_to_string(
            processed,
            lang=lang,
            config=" ".join(custom_config)
        )

        fields = {}

        # 提取患者姓名（通常在"患者姓名："或"姓名："后面）
        name_patterns = [
            r"患者姓名[：:]\s*([^\n\s]+)",
            r"姓名[：:]\s*([^\n\s]+)",
            r"姓名\s*([^\n\s]+)",
        ]
        for pattern in name_patterns:
            match = re.search(pattern, text)
            if match:
                fields["patient_name"] = match.group(1).strip()
                break

        # 提取日期（常见格式：YYYY-MM-DD, YYYY/MM/DD, YYYY年MM月DD日）
        date_patterns = [
            r"(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)",
            r"日期[：:]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)",
        ]
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                date_str = match.group(1).strip()
                # 统一转换为 YYYY-MM-DD 格式
                date_str = date_str.replace("年", "-").replace("月", "-").replace("日", "")
                fields["date"] = date_str
                break

        # 提取表单类型
        form_type_patterns = [
            r"同意书类型[：:]\s*([^\n]+)",
            r"类型[：:]\s*([^\n]+)",
        ]
        for pattern in form_type_patterns:
            match = re.search(pattern, text)
            if match:
                fields["form_type"] = match.group(1).strip()
                break

        return fields

    def extract_signature_status(self, image: Image.Image) -> tuple[bool, float]:
        """
        判断签字栏是否已有签名

        Args:
            image: PIL Image 对象

        Returns:
            (是否检测到签名, 置信度)
        """
        # 预处理
        processed = self.preprocess_image(image)

        # 获取图片尺寸
        width, height = processed.size

        # 签名区域通常在图片下方 1/3 处
        signature_region = processed.crop((
            0,
            height * 2 // 3,
            width,
            height
        ))

        # 使用 Tesseract 识别签名区域
        custom_config = get_tesseract_config()
        lang = get_tesseract_lang()

        signature_text = pytesseract.image_to_string(
            signature_region,
            lang=lang,
            config=" ".join(custom_config)
        )

        # 检查是否有非空白字符
        has_signature = False
        confidence = 0.0

        for char in signature_text:
            if char.strip():
                has_signature = True
                confidence = 0.8  # 简化处理，检测到任何文本就认为有签名
                break

        return has_signature, confidence

    def process(self, image: Image.Image) -> OCRResult:
        """
        处理图片，提取所有字段

        Args:
            image: PIL Image 对象

        Returns:
            OCRResult 对象
        """
        # 预处理
        processed = self.preprocess_image(image)

        # 完整识别
        custom_config = get_tesseract_config()
        lang = get_tesseract_lang()

        raw_text = pytesseract.image_to_string(
            processed,
            lang=lang,
            config=" ".join(custom_config)
        )

        # 获取置信度
        data = pytesseract.image_to_data(
            processed,
            lang=lang,
            config=" ".join(custom_config),
            output_type=pytesseract.Output.DICT
        )

        # 计算平均置信度
        confidences = [int(c) for c in data["conf"] if int(c) > 0]
        avg_confidence = sum(confidences) / len(confidences) / 100 if confidences else 0.0

        # 提取字段
        extracted_fields = self.extract_fields(image)

        # 检测签名
        signature_detected, sig_confidence = self.extract_signature_status(image)

        # 更新置信度
        if signature_detected:
            avg_confidence = (avg_confidence + sig_confidence) / 2

        return OCRResult(
            extracted_fields=extracted_fields,
            confidence=avg_confidence,
            raw_text=raw_text,
            signature_detected=signature_detected
        )


def process_image_file(image_path: str) -> OCRResult:
    """
    便捷函数：处理图片文件

    Args:
        image_path: 图片文件路径

    Returns:
        OCRResult 对象
    """
    image = Image.open(image_path)
    processor = OCRProcessor()
    return processor.process(image)


def process_image_bytes(image_bytes: bytes) -> OCRResult:
    """
    便捷函数：处理图片字节数据

    Args:
        image_bytes: 图片字节数据

    Returns:
        OCRResult 对象
    """
    image = Image.open(io.BytesIO(image_bytes))
    processor = OCRProcessor()
    return processor.process(image)