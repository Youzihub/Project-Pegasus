"""验证码识别服务 - 支持图形验证码自动识别"""
import base64
import io
from typing import Optional, Tuple
from PIL import Image, ImageEnhance, ImageFilter
from playwright.async_api import Page, Locator


class CaptchaRecognizer:
    """验证码识别器 - 截图并识别验证码"""

    def __init__(self):
        """初始化识别器"""
        self.ocr_engine = None
        self._init_ocr()

    def _init_ocr(self):
        """初始化OCR引擎"""
        try:
            # 尝试使用pytesseract
            import pytesseract
            import platform

            # Windows系统需要指定Tesseract路径
            if platform.system() == 'Windows':
                # 常见的Windows安装路径
                possible_paths = [
                    r'C:\Program Files\Tesseract-OCR\tesseract.exe',
                    r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
                    r'C:\Tesseract-OCR\tesseract.exe',
                ]

                import os
                for path in possible_paths:
                    if os.path.exists(path):
                        pytesseract.pytesseract.tesseract_cmd = path
                        print(f"[验证码识别] 找到Tesseract路径: {path}")
                        break
                else:
                    print("[验证码识别] ⚠ 未找到Tesseract安装路径，尝试使用PATH环境变量")

            self.ocr_engine = 'pytesseract'
            print("[验证码识别] 使用pytesseract引擎")
        except ImportError:
            print("[验证码识别] ⚠ 未安装pytesseract,验证码识别将不可用")
            print("[验证码识别] 请运行: pip install pytesseract")
            print("[验证码识别] 并下载Tesseract-OCR: https://github.com/UB-Mannheim/tesseract/wiki")
            self.ocr_engine = None

    async def recognize_captcha_from_element(
        self,
        page: Page,
        captcha_locator: Locator,
        preprocess: bool = True
    ) -> Optional[str]:
        """从验证码元素识别文本

        Args:
            page: Playwright页面对象
            captcha_locator: 验证码图片元素的定位器
            preprocess: 是否预处理图片(去噪、增强对比度)

        Returns:
            str: 识别出的验证码文本,失败返回None
        """
        if self.ocr_engine is None:
            print("[验证码识别] OCR引擎未初始化")
            return None

        try:
            # 截取验证码图片
            print("[验证码识别] 截取验证码图片...")
            screenshot_bytes = await captcha_locator.screenshot()

            # 转换为PIL Image
            image = Image.open(io.BytesIO(screenshot_bytes))
            print(f"[验证码识别] 原始图片尺寸: {image.size}")

            # 保存原始图片用于调试
            import os
            import time
            debug_dir = "captcha_debug"
            if not os.path.exists(debug_dir):
                os.makedirs(debug_dir)

            timestamp = int(time.time() * 1000)
            original_path = os.path.join(debug_dir, f"captcha_original_{timestamp}.png")
            image.save(original_path)
            print(f"[验证码识别] 原始图片已保存: {original_path}")

            # 图片预处理
            if preprocess:
                image = self._preprocess_image(image)
                processed_path = os.path.join(debug_dir, f"captcha_processed_{timestamp}.png")
                image.save(processed_path)
                print(f"[验证码识别] 处理后图片已保存: {processed_path}")

            # OCR识别
            text = self._recognize_image(image)

            if text:
                # 清理识别结果(去除空格、特殊字符)
                text = text.strip().replace(' ', '').replace('\n', '')
                print(f"[验证码识别] ✓ 识别结果: {text}")
                return text
            else:
                print("[验证码识别] ✗ 识别失败: 未检测到文本")
                return None

        except Exception as e:
            print(f"[验证码识别] ✗ 识别出错: {e}")
            import traceback
            traceback.print_exc()
            return None

    async def recognize_and_fill(
        self,
        page: Page,
        captcha_image_locator: Locator,
        captcha_input_locator: Locator,
        preprocess: bool = True,
        retry_count: int = 3
    ) -> bool:
        """识别验证码并自动填写

        Args:
            page: Playwright页面对象
            captcha_image_locator: 验证码图片元素
            captcha_input_locator: 验证码输入框元素
            preprocess: 是否预处理图片
            retry_count: 失败后重试次数

        Returns:
            bool: 是否成功识别并填写
        """
        for attempt in range(retry_count):
            print(f"\n[验证码识别] 第{attempt+1}次尝试...")

            # 识别验证码
            captcha_text = await self.recognize_captcha_from_element(
                page, captcha_image_locator, preprocess
            )

            if captcha_text:
                # 填写验证码
                try:
                    await captcha_input_locator.fill(captcha_text)
                    print(f"[验证码识别] ✓ 已填写验证码: {captcha_text}")
                    return True
                except Exception as e:
                    print(f"[验证码识别] 填写失败: {e}")

            # 失败,尝试刷新验证码(如果有刷新按钮)
            if attempt < retry_count - 1:
                print("[验证码识别] 识别失败,尝试刷新验证码...")
                await self._try_refresh_captcha(page)
                await page.wait_for_timeout(500)  # 等待新验证码加载

        print("[验证码识别] ✗ 多次尝试后仍然失败")
        return False

    async def _try_refresh_captcha(self, page: Page):
        """尝试刷新验证码图片"""
        # 常见的刷新验证码选择器
        refresh_selectors = [
            'img[alt*="验证码"]',
            'img[alt*="captcha"]',
            'img[title*="点击刷新"]',
            'img[src*="captcha"]',
            'img[src*="code"]',
            '.captcha-img',
            '#captcha-img',
        ]

        for selector in refresh_selectors:
            try:
                element = page.locator(selector).first
                if await element.count() > 0:
                    await element.click()
                    print(f"[验证码识别] 已点击刷新按钮: {selector}")
                    return
            except:
                continue

    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """预处理图片以提高识别率

        Args:
            image: 原始PIL Image

        Returns:
            Image: 处理后的图片
        """
        print("[验证码识别] 开始图片预处理...")

        # 1. 放大图片(提高识别率) - 放大4倍以获得更多细节
        original_size = image.size
        scale_factor = 4 if original_size[0] < 150 else 3
        new_size = (original_size[0] * scale_factor, original_size[1] * scale_factor)
        image = image.resize(new_size, Image.LANCZOS)
        print(f"[验证码识别] 图片放大: {original_size} -> {new_size} ({scale_factor}x)")

        # 2. 转换为灰度图
        image = image.convert('L')
        print("[验证码识别] 转换为灰度图")

        # 3. 轻微降噪(在增强前先降噪)
        image = image.filter(ImageFilter.MedianFilter(size=3))
        print("[验证码识别] 预降噪完成")

        # 4. 增强对比度(降低强度避免过黑)
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(1.8)  # 从2.5降到1.8
        print("[验证码识别] 对比度增强: 1.8x")

        # 5. 锐化(降低强度)
        enhancer = ImageEnhance.Sharpness(image)
        image = enhancer.enhance(1.5)  # 从2.0降到1.5
        print("[验证码识别] 锐化: 1.5x")

        # 6. 使用Otsu自适应阈值二值化(更智能的阈值选择)
        import numpy as np
        from PIL import ImageOps

        img_array = np.array(image)

        # 计算Otsu阈值
        hist, bin_edges = np.histogram(img_array, bins=256, range=(0, 256))
        bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2

        # Otsu算法
        weight1 = np.cumsum(hist)
        weight2 = np.cumsum(hist[::-1])[::-1]

        mean1 = np.cumsum(hist * bin_centers) / (weight1 + 1e-6)
        mean2 = (np.cumsum((hist * bin_centers)[::-1]) / (weight2 + 1e-6))[::-1]

        variance = weight1[:-1] * weight2[1:] * (mean1[:-1] - mean2[1:]) ** 2
        threshold = bin_centers[:-1][np.argmax(variance)]

        # 应用阈值
        image = image.point(lambda p: 255 if p > threshold else 0)
        print(f"[验证码识别] Otsu二值化阈值: {threshold:.1f}")

        # 7. 形态学处理 - 去除小噪点
        image = image.filter(ImageFilter.MinFilter(size=3))  # 腐蚀
        image = image.filter(ImageFilter.MaxFilter(size=3))  # 膨胀
        print("[验证码识别] 形态学降噪完成")

        return image

    def _recognize_image(self, image: Image.Image) -> Optional[str]:
        """使用OCR识别图片中的文本

        Args:
            image: PIL Image对象

        Returns:
            str: 识别出的文本
        """
        if self.ocr_engine == 'pytesseract':
            return self._recognize_with_pytesseract(image)
        else:
            return None

    def _recognize_with_pytesseract(self, image: Image.Image) -> Optional[str]:
        """使用pytesseract识别 - 多策略尝试

        Args:
            image: PIL Image对象

        Returns:
            str: 识别文本
        """
        try:
            import pytesseract

            print(f"[验证码识别] 图片尺寸: {image.size}, 模式: {image.mode}")

            # 多种OCR配置策略（按优先级尝试）
            configs = [
                # PSM 8: 单词模式，适合倾斜字符
                '--psm 8 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz',

                # PSM 7: 单行文本，适合标准验证码
                '--psm 7 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz',

                # PSM 13: 原始行模式，处理倾斜文本
                '--psm 13 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz',

                # PSM 6: 默认模式，作为兜底
                '--psm 6 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz',
            ]

            best_result = ""
            best_confidence = 0

            for i, config in enumerate(configs):
                try:
                    print(f"[验证码识别] 尝试策略 {i+1}/{len(configs)}: PSM模式")

                    # 获取详细识别结果（包含置信度）
                    data = pytesseract.image_to_data(image, config=config, lang='eng', output_type=pytesseract.Output.DICT)

                    # 提取文本和平均置信度
                    texts = []
                    confidences = []
                    for j, conf in enumerate(data['conf']):
                        if int(conf) > 0:  # 只取有效识别
                            text = data['text'][j].strip()
                            if text:
                                texts.append(text)
                                confidences.append(int(conf))

                    if texts:
                        result_text = ''.join(texts).replace(' ', '')
                        avg_conf = sum(confidences) / len(confidences)
                        print(f"[验证码识别] 策略{i+1}识别: '{result_text}' (置信度: {avg_conf:.1f}%)")

                        # 保存最佳结果
                        if avg_conf > best_confidence and len(result_text) >= 4:  # 验证码通常4-6位
                            best_result = result_text
                            best_confidence = avg_conf

                except Exception as e:
                    print(f"[验证码识别] 策略{i+1}失败: {e}")
                    continue

            # 如果多策略都失败，尝试简单的image_to_string
            if not best_result:
                print("[验证码识别] 所有策略置信度低，尝试简单识别...")
                config = '--psm 7 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
                text = pytesseract.image_to_string(image, config=config, lang='eng')
                best_result = text.strip().replace(' ', '').replace('\n', '')

            if best_result:
                print(f"[验证码识别] ✓ 最终识别结果: '{best_result}' (置信度: {best_confidence:.1f}%)")
                return best_result
            else:
                print("[验证码识别] ✗ 所有策略均未识别出文本")
                return None

        except Exception as e:
            print(f"[验证码识别] Pytesseract识别失败: {e}")
            import traceback
            traceback.print_exc()
            return None


# 全局验证码识别器实例
_captcha_recognizer: Optional[CaptchaRecognizer] = None


def get_captcha_recognizer() -> CaptchaRecognizer:
    """获取全局验证码识别器实例"""
    global _captcha_recognizer
    if _captcha_recognizer is None:
        _captcha_recognizer = CaptchaRecognizer()
    return _captcha_recognizer
