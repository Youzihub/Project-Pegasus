"""表单填写编排器 - 协调框架检测、字段定位和智能填写"""
import time
import asyncio
from typing import Dict, Optional, List
from playwright.async_api import Page, Locator, TimeoutError as PlaywrightTimeoutError

from models.form_fill_result import (
    FieldType, FillStrategy, FieldFillResult, FormFillReport
)
from services.framework_detector import FrameworkDetector
from services.smart_field_locator import SmartFieldLocator
from services.captcha_recognizer import get_captcha_recognizer
from utils.constants import FORM_FILL_CONFIG


class FormFillOrchestrator:
    """表单填写编排器 - 主要业务逻辑"""

    def __init__(self, config: Optional[Dict] = None):
        """初始化编排器

        Args:
            config: 配置字典，如果为None则使用默认配置
        """
        self.config = config or FORM_FILL_CONFIG
        self.framework_detector = FrameworkDetector()
        self.field_locator = SmartFieldLocator()
        self.captcha_recognizer = get_captcha_recognizer() if self.config.get("enable_captcha_recognition", True) else None

    async def fill_form(self, page: Page, user_info: Dict,
                       appointment_id: str = "", user_name: str = "") -> FormFillReport:
        """填写表单（主入口方法）

        Args:
            page: Playwright页面对象
            user_info: 用户信息 {name, phone, id_card}
            appointment_id: 预约ID（用于报告）
            user_name: 用户名（用于报告）

        Returns:
            FormFillReport: 填写报告
        """
        start_time = time.time()
        print(f"\n{'='*60}")
        print(f"[表单填写] 开始填写表单")
        print(f"[表单填写] URL: {page.url}")
        print(f"[表单填写] 用户: {user_name or user_info.get('name', '')}")
        print(f"{'='*60}\n")

        # 阶段1: 框架检测和等待
        framework = await self._detect_and_wait_framework(page)

        # 阶段2: 填写各个字段
        field_results = []

        for field_type in [FieldType.NAME, FieldType.PHONE, FieldType.ID_CARD]:
            field_result = await self._fill_single_field(
                page, field_type, user_info, framework
            )
            field_results.append(field_result)

        # 阶段2.5: 自动识别并填写验证码(如果存在)
        if self.captcha_recognizer:
            await self._try_fill_captcha(page)

        # 阶段3: 生成报告
        total_time_ms = int((time.time() - start_time) * 1000)
        overall_success = all(f.success for f in field_results)

        report = FormFillReport(
            page_url=page.url,
            appointment_id=appointment_id,
            user_name=user_name or user_info.get('name', ''),
            fields=field_results,
            overall_success=overall_success,
            framework_detected=framework,
            total_time_ms=total_time_ms
        )

        # 打印摘要
        print(f"\n{'-'*60}")
        print(f"[表单填写] 填写完成: {report.get_summary_text()}")
        print(f"[表单填写] 总耗时: {total_time_ms}ms")
        print(f"{'-'*60}\n")

        return report

    async def _detect_and_wait_framework(self, page: Page) -> Optional[str]:
        """检测框架并等待就绪

        Args:
            page: Playwright页面对象

        Returns:
            Optional[str]: 检测到的框架名称
        """
        try:
            # 检测框架
            framework = await self.framework_detector.detect_framework(page)

            # 等待框架就绪
            timeout = self.config.get("framework_detection_timeout", 10000)
            await self.framework_detector.wait_for_framework_ready(
                page, framework, timeout=timeout
            )

            # 等待表单可交互
            form_timeout = self.config.get("form_interactive_timeout", 5000)
            await self.framework_detector.wait_for_form_interactive(
                page, timeout=form_timeout
            )

            return framework

        except Exception as e:
            print(f"[框架检测] 等待框架就绪出错: {e}, 继续尝试填写")
            return None

    async def _fill_single_field(self, page: Page, field_type: FieldType,
                                user_info: Dict, framework: Optional[str]) -> FieldFillResult:
        """填写单个字段

        Args:
            page: Playwright页面对象
            field_type: 字段类型
            user_info: 用户信息
            framework: 框架类型

        Returns:
            FieldFillResult: 字段填写结果
        """
        field_start_time = time.time()
        value = self._get_value_for_field(field_type, user_info)

        print(f"\n[字段填写] ========================================")
        print(f"[字段填写] 开始填写字段: {field_type.value}")
        print(f"[字段填写] 要填写的值: {value}")
        print(f"[字段填写] ========================================")

        # 获取候选元素列表（按置信度降序）
        candidates = await self.field_locator.find_field_candidates(page, field_type)

        if not candidates:
            # 尝试位置回退
            print(f"[字段填写] 未找到候选元素，尝试位置回退...")
            fallback = await self.field_locator.get_positional_fallback(page, field_type)
            if fallback:
                candidates = [fallback]

        if not candidates:
            # 完全找不到元素
            time_taken_ms = int((time.time() - field_start_time) * 1000)
            print(f"[字段填写] ✗ 失败: 未找到任何候选元素")
            return FieldFillResult(
                field_type=field_type,
                success=False,
                value_set="",
                strategy_used=None,
                attempts=0,
                error_message="未找到对应的输入框",
                confidence_score=0.0,
                time_taken_ms=time_taken_ms
            )

        # 尝试每个候选元素
        max_attempts = self.config.get("max_attempts_per_strategy", 3)
        retry_delays = self.config.get("retry_delays", [100, 300, 500])

        for candidate_idx, candidate in enumerate(candidates):
            locator = candidate['locator']
            strategy = candidate['strategy']
            confidence = candidate['confidence']
            debug_info = candidate.get('debug_info', '')

            print(f"\n[字段填写] --- 尝试候选 #{candidate_idx+1} ---")
            print(f"[字段填写] 策略: {strategy.value}")
            print(f"[字段填写] 置信度: {confidence:.2f}")
            print(f"[字段填写] 调试信息: {debug_info}")
            print(f"[字段填写] 将填写值: {value}")

            for attempt in range(max_attempts):
                try:
                    # 尝试填写
                    success = await self._try_fill_with_locator(
                        page, locator, value, framework, attempt
                    )

                    if success:
                        # 验证填写结果
                        if self.config.get("enable_post_fill_verification", True):
                            verified = await self._verify_value_set(locator, value, field_type)
                            if not verified:
                                print(f"[字段填写] 警告: 填写后验证失败,值未正确设置")
                                if attempt < max_attempts - 1:
                                    await page.wait_for_timeout(retry_delays[attempt])
                                    continue
                                else:
                                    success = False

                        if success:
                            time_taken_ms = int((time.time() - field_start_time) * 1000)
                            print(f"[字段填写] ✓ 成功: {field_type.value}={value} 使用策略{strategy.value}, 尝试{attempt+1}次, 耗时{time_taken_ms}ms, 调试信息: {debug_info}")
                            return FieldFillResult(
                                field_type=field_type,
                                success=True,
                                value_set=value,
                                strategy_used=strategy,
                                attempts=attempt + 1,
                                error_message=None,
                                confidence_score=confidence,
                                time_taken_ms=time_taken_ms
                            )

                    # 失败，等待后重试
                    if attempt < max_attempts - 1:
                        delay = retry_delays[attempt] if attempt < len(retry_delays) else retry_delays[-1]
                        print(f"[字段填写] 尝试{attempt+1}失败, {delay}ms后重试...")
                        await page.wait_for_timeout(delay)

                except Exception as e:
                    error_msg = str(e)
                    print(f"[字段填写] 尝试{attempt+1}出错: {error_msg}")

                    if attempt < max_attempts - 1:
                        delay = retry_delays[attempt] if attempt < len(retry_delays) else retry_delays[-1]
                        await page.wait_for_timeout(delay)
                    else:
                        # 最后一次尝试也失败了,尝试下一个候选
                        break

        # 所有候选都失败
        time_taken_ms = int((time.time() - field_start_time) * 1000)
        print(f"[字段填写] ✗ 失败: 所有策略均失败")
        return FieldFillResult(
            field_type=field_type,
            success=False,
            value_set="",
            strategy_used=None,
            attempts=len(candidates) * max_attempts,
            error_message="所有填写策略均失败",
            confidence_score=0.0,
            time_taken_ms=time_taken_ms
        )

    async def _try_fill_with_locator(self, page: Page, locator: Locator,
                                     value: str, framework: Optional[str],
                                     attempt: int) -> bool:
        """使用定位器尝试填写

        Args:
            page: Playwright页面对象
            locator: 元素定位器
            value: 要填写的值
            framework: 框架类型
            attempt: 当前尝试次数

        Returns:
            bool: 是否成功
        """
        # 策略1: 原生Playwright fill
        try:
            await locator.fill(value, timeout=2000)
            print(f"[填写策略] 原生fill成功")
            return True
        except Exception as e:
            print(f"[填写策略] 原生fill失败: {e}, 尝试JS注入")

        # 策略2: JavaScript强制注入
        return await self._force_fill_with_js(page, locator, value, framework)

    async def _force_fill_with_js(self, page: Page, locator: Locator,
                                  value: str, framework: Optional[str]) -> bool:
        """使用JavaScript强制填写

        Args:
            page: Playwright页面对象
            locator: 元素定位器
            value: 要填写的值
            framework: 框架类型

        Returns:
            bool: 是否成功
        """
        # 使用参数化方式,避免字符串插值的安全问题
        script = """
        (element, value, framework) => {
            if (!element) {
                console.error('[FormFill] Element is null');
                return false;
            }

            try {
                // 聚焦和点击元素
                element.focus();
                element.click();

                // 设置原生value属性
                const nativeInputValueSetter = Object.getOwnPropertyDescriptor(
                    window.HTMLInputElement.prototype, "value"
                ).set;
                nativeInputValueSetter.call(element, value);

                // 触发所有相关事件
                const events = ['focus', 'input', 'change', 'blur', 'keyup', 'keydown'];
                events.forEach(eventType => {
                    const event = new Event(eventType, { bubbles: true, cancelable: true });
                    element.dispatchEvent(event);
                });

                // 框架特定处理
                if (framework === 'vue2' && element.__v_model) {
                    // Vue 2响应式更新
                    element.__v_model.callback(value);
                } else if (framework === 'vue3') {
                    // Vue 3完整响应式更新
                    // 方法1: 设置_value属性
                    if (element._value !== undefined) {
                        element._value = value;
                    }

                    // 方法2: 直接设置DOM值（已在上面完成）
                    element.value = value;

                    // 方法3: 触发Vue3响应式更新事件（增强）
                    element.dispatchEvent(new Event('input', { bubbles: true }));
                    element.dispatchEvent(new Event('change', { bubbles: true }));

                    // 方法4: 如果有vnode，强制更新props
                    if (element.__vnode && element.__vnode.props) {
                        if (element.__vnode.props.onInput) {
                            element.__vnode.props.onInput({ target: { value: value } });
                        }
                        if (element.__vnode.props['onUpdate:modelValue']) {
                            element.__vnode.props['onUpdate:modelValue'](value);
                        }
                    }

                    // 方法5: 检查v-model绑定
                    if (element._assign) {
                        element._assign(value);
                    }
                }
                // React通过事件自动处理

                console.log('[FormFill] JS injection successful');
                return true;
            } catch (error) {
                console.error('[FormFill] JS injection failed:', error);
                return false;
            }
        }
        """

        try:
            # 获取元素句柄
            element = await locator.element_handle(timeout=2000)
            if not element:
                print(f"[填写策略] 无法获取元素句柄")
                return False

            # 执行JavaScript,传递参数而非插值
            result = await page.evaluate(script, element, value, framework)

            if result:
                print(f"[填写策略] JS注入成功")
            else:
                print(f"[填写策略] JS注入返回false")

            return result

        except Exception as e:
            print(f"[填写策略] JS注入异常: {e}")
            return False

    async def _verify_value_set(self, locator: Locator, expected_value: str, field_type: FieldType = None) -> bool:
        """验证值是否正确设置

        Args:
            locator: 元素定位器
            expected_value: 期望的值
            field_type: 字段类型（用于字段类型验证）

        Returns:
            bool: 是否匹配
        """
        try:
            actual_value = await locator.input_value(timeout=1000)

            # 值匹配验证
            if actual_value.strip() != expected_value.strip():
                print(f"[验证] 值不匹配 - 期望值: '{expected_value}', 实际值: '{actual_value}'")
                return False

            # 字段类型验证（新增）- 确保填写到正确的字段类型
            if field_type == FieldType.PHONE:
                if not await self._is_phone_field(locator):
                    print(f"[验证] 字段类型不匹配 - 期望手机号字段，但实际不是")
                    return False
            elif field_type == FieldType.ID_CARD:
                if not await self._is_id_card_field(locator):
                    print(f"[验证] 字段类型不匹配 - 期望证件号字段，但实际不是")
                    return False

            print(f"[验证] ✓ 验证通过: 值匹配且字段类型正确")
            return True
        except Exception as e:
            print(f"[验证] 验证出错: {e}")
            return False

    def _get_value_for_field(self, field_type: FieldType, user_info: Dict) -> str:
        """根据字段类型获取对应的值

        Args:
            field_type: 字段类型
            user_info: 用户信息字典

        Returns:
            str: 字段值
        """
        field_mapping = {
            FieldType.NAME: 'name',
            FieldType.PHONE: 'phone',
            FieldType.ID_CARD: 'id_card',
        }

        key = field_mapping.get(field_type)
        return user_info.get(key, '') if key else ''

    async def _try_fill_captcha(self, page: Page) -> bool:
        """尝试查找并填写验证码

        Args:
            page: Playwright页面对象

        Returns:
            bool: 是否成功填写验证码
        """
        print("\n[验证码] 检查是否存在验证码...")

        # 常见的验证码图片选择器
        captcha_image_selectors = [
            'img[alt*="验证码" i]',
            'img[alt*="captcha" i]',
            'img[title*="验证码" i]',
            'img[src*="captcha" i]',
            'img[src*="code" i]',
            'img[src*="verify" i]',
            '#captcha-img',
            '#captchaImg',
            '.captcha-img',
            'img[id*="code" i]',
            'img[id*="captcha" i]',
        ]

        # 常见的验证码输入框选择器（按优先级排序）
        captcha_input_selectors = [
            # 优先匹配图形验证码（排除短信验证码）
            'input[placeholder*="图形验证码" i]',
            'input[placeholder*="图形" i]',
            'input[id*="piccode" i]',
            'input[id*="imgcode" i]',
            'input[id*="imagecode" i]',
            'input[name*="piccode" i]',
            'input[name*="imgcode" i]',
            '#piccode',
            '#imgCode',
            '#imageCode',

            # 通用验证码（但要排除短信）
            'input[placeholder*="验证码" i]:not([placeholder*="短信" i])',
            'input[placeholder*="captcha" i]',
            'input[id*="captcha" i]:not([id*="sms" i]):not([id*="mobile" i])',
            'input[id*="code" i]:not([id*="sms" i]):not([id*="mobile" i])',
            'input[name*="captcha" i]',
            'input[name*="code" i]:not([name*="sms" i]):not([name*="mobile" i])',
            '#captcha',
            '#captchaNo',
            '#verifyCode',
        ]

        try:
            # 查找验证码图片
            captcha_image = None
            for selector in captcha_image_selectors:
                locator = page.locator(selector).first
                if await locator.count() > 0:
                    # 检查是否可见
                    if await locator.is_visible():
                        captcha_image = locator
                        print(f"[验证码] 找到验证码图片: {selector}")
                        break

            if not captcha_image:
                print("[验证码] 未找到验证码图片")
                return False

            # 查找验证码输入框
            captcha_input = None
            for selector in captcha_input_selectors:
                locator = page.locator(selector).first
                if await locator.count() > 0:
                    if await locator.is_visible():
                        captcha_input = locator
                        print(f"[验证码] 找到验证码输入框: {selector}")
                        break

            if not captcha_input:
                print("[验证码] 未找到验证码输入框")
                return False

            # 使用OCR识别并填写
            retry_count = self.config.get("captcha_retry_count", 3)
            success = await self.captcha_recognizer.recognize_and_fill(
                page,
                captcha_image,
                captcha_input,
                preprocess=True,
                retry_count=retry_count
            )

            if success:
                print("[验证码] ✓ 验证码识别并填写成功")
            else:
                print("[验证码] ✗ 验证码识别失败")

            return success

        except Exception as e:
            print(f"[验证码] 处理出错: {e}")
            return False

    async def _is_phone_field(self, locator: Locator) -> bool:
        """验证是否为手机号字段

        Args:
            locator: 元素定位器

        Returns:
            bool: 是否为手机号字段
        """
        try:
            # 检查输入框的name/id/placeholder/type/maxlength等属性
            attrs = await locator.evaluate("""
                el => ({
                    name: el.name || '',
                    id: el.id || '',
                    placeholder: el.placeholder || '',
                    type: el.type || '',
                    maxlength: el.maxLength || 0
                })
            """)

            # 手机号特征关键词
            phone_keywords = ['phone', 'mobile', 'tel', '手机', '电话', '联系方式', '号码']
            # 排除关键词（避免误匹配到身份证号）
            exclude_keywords = ['证件', '身份证', 'idcard', 'id_card', 'identitycard']

            all_text = (attrs['name'] + attrs['id'] + attrs['placeholder']).lower()

            # 检查是否包含排除关键词
            has_exclude = any(kw in all_text for kw in exclude_keywords)
            if has_exclude:
                return False

            # 检查关键词
            has_keyword = any(kw in all_text for kw in phone_keywords)

            # 检查长度限制（手机号通常是11位或13位）
            has_valid_length = attrs['maxlength'] in [0, 11, 13]  # 0表示无限制

            # 检查type属性
            is_tel_type = attrs['type'] == 'tel'

            return has_keyword or is_tel_type or (has_valid_length and not has_exclude)
        except Exception as e:
            print(f"[字段验证] 手机号字段验证出错: {e}")
            return True  # 无法验证时，保守通过

    async def _is_id_card_field(self, locator: Locator) -> bool:
        """验证是否为身份证字段

        Args:
            locator: 元素定位器

        Returns:
            bool: 是否为身份证字段
        """
        try:
            # 检查输入框的name/id/placeholder/maxlength等属性
            attrs = await locator.evaluate("""
                el => ({
                    name: el.name || '',
                    id: el.id || '',
                    placeholder: el.placeholder || '',
                    maxlength: el.maxLength || 0
                })
            """)

            # 身份证特征关键词
            id_keywords = ['idcard', 'identitycard', 'id_card', '证件', '身份证', '证件号']
            # 排除关键词（避免误匹配到手机号）
            exclude_keywords = ['phone', 'mobile', 'tel', '手机', '电话']

            all_text = (attrs['name'] + attrs['id'] + attrs['placeholder']).lower()

            # 检查是否包含排除关键词
            has_exclude = any(kw in all_text for kw in exclude_keywords)
            if has_exclude:
                return False

            # 检查关键词
            has_keyword = any(kw in all_text for kw in id_keywords)

            # 检查长度限制（身份证号是18位）
            has_valid_length = attrs['maxlength'] in [0, 18]

            return has_keyword or (has_valid_length and not has_exclude)
        except Exception as e:
            print(f"[字段验证] 身份证字段验证出错: {e}")
            return True  # 无法验证时，保守通过
