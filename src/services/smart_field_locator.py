"""智能字段定位器 - 使用模糊匹配查找表单字段"""
import re
from typing import List, Dict, Tuple
from playwright.async_api import Page, Locator
from models.form_fill_result import FieldType, FillStrategy


class SmartFieldLocator:
    """智能字段定位器 - 支持模糊匹配和多种定位策略"""

    # 字段名称模式（按置信度排序）
    FIELD_PATTERNS = {
        FieldType.NAME: [
            ("姓名", 1.0),
            ("客户姓名", 0.95),
            ("预约人姓名", 0.95),
            ("申请人姓名", 0.9),
            ("真实姓名", 0.9),
            ("用户姓名", 0.88),
            ("联系人姓名", 0.88),
            ("预留姓名", 0.85),
            ("姓", 0.7),  # 单字匹配置信度低
        ],
        FieldType.PHONE: [
            ("手机号码", 1.0),
            ("手机号", 0.98),
            ("联系电话", 0.95),
            ("电话号码", 0.95),
            ("预留手机号", 0.9),
            ("预约电话", 0.85),
            ("联系方式", 0.8),
            ("手机", 0.75),
            ("电话", 0.7),
        ],
        FieldType.ID_CARD: [
            ("证件号码", 1.0),
            ("证件号", 0.98),
            ("身份证号码", 0.98),
            ("身份证号", 0.95),
            ("个人证件号码", 0.9),
            ("身份证", 0.85),
            ("证件类型", 0.7),  # 避免匹配到证件类型下拉框
            ("证件", 0.65),
        ],
    }

    # 需要排除的输入框类型（这些不应该被用户信息自动填写）
    # 注意：图形验证码会由OCR单独处理，短信验证码需要用户手动输入
    EXCLUDE_PATTERNS = [
        "短信验证码", "smscode", "sms_code", "mobilecode", "mobile_code",
        "图形验证码", "piccode", "imgcode", "imagecode",
        "captcha", "verifycode", "vcode",
        "密码", "password", "pwd",
        "邮箱", "email", "mail"
    ]

    def __init__(self):
        pass

    @staticmethod
    def normalize_text(text: str) -> str:
        """规范化文本（去除空格、冒号、标点）

        Args:
            text: 原始文本

        Returns:
            str: 规范化后的文本
        """
        if not text:
            return ""

        # 转小写（对英文有效）
        text = text.lower()

        # 去除空格、冒号、星号等标点
        text = re.sub(r'[\s:：*＊\-—_]', '', text)

        # 去除其他标点符号
        text = re.sub(r'[^\w\u4e00-\u9fa5]', '', text)

        return text.strip()

    async def _should_exclude_input(self, page: Page, locator: Locator) -> bool:
        """检查输入框是否应该被排除（如验证码框）

        Args:
            page: Playwright页面对象
            locator: 输入框定位器

        Returns:
            bool: True表示应该排除
        """
        try:
            # 获取input的各种属性
            input_info = await page.evaluate("""
                (element) => {
                    if (!element) return null;
                    return {
                        id: element.id || '',
                        name: element.name || '',
                        placeholder: element.placeholder || '',
                        className: element.className || '',
                        // 查找关联的label文本
                        labelText: (() => {
                            if (element.id) {
                                const label = document.querySelector(`label[for="${element.id}"]`);
                                if (label) return label.textContent || '';
                            }
                            // 查找父元素中的label
                            let parent = element.parentElement;
                            while (parent && parent.tagName !== 'FORM') {
                                const label = parent.querySelector('label');
                                if (label) return label.textContent || '';
                                parent = parent.parentElement;
                            }
                            return '';
                        })()
                    };
                }
            """, await locator.element_handle())

            if not input_info:
                return False

            # 将所有属性组合成一个字符串进行检查
            all_text = f"{input_info['id']} {input_info['name']} {input_info['placeholder']} {input_info['className']} {input_info['labelText']}".lower()

            # 检查是否包含排除关键词
            for exclude_pattern in self.EXCLUDE_PATTERNS:
                if exclude_pattern.lower() in all_text:
                    print(f"[字段过滤] 排除输入框: 包含'{exclude_pattern}' - {input_info}")
                    return True

            return False

        except Exception as e:
            print(f"[字段过滤] 检查失败: {e}")
            return False

    async def find_field_candidates(self, page: Page, field_type: FieldType) -> List[Dict]:
        """查找字段的所有候选元素

        Args:
            page: Playwright页面对象
            field_type: 字段类型

        Returns:
            List[Dict]: 候选列表，每个包含 {locator, strategy, confidence}
        """
        candidates = []

        patterns = self.FIELD_PATTERNS.get(field_type, [])

        # 策略1: 通过label的for属性查找
        label_candidates = await self._find_by_label_for(page, patterns)
        candidates.extend(label_candidates)

        # 策略2: 通过label的相邻元素查找
        adjacent_candidates = await self._find_by_label_adjacent(page, patterns)
        candidates.extend(adjacent_candidates)

        # 策略3: 通过placeholder查找
        placeholder_candidates = await self._find_by_placeholder(page, patterns)
        candidates.extend(placeholder_candidates)

        # 策略4: 通过name/id属性查找
        attribute_candidates = await self._find_by_attributes(page, field_type)
        candidates.extend(attribute_candidates)

        # 过滤掉应该排除的输入框（如验证码）
        filtered_candidates = []
        for candidate in candidates:
            should_exclude = await self._should_exclude_input(page, candidate['locator'])
            if not should_exclude:
                filtered_candidates.append(candidate)

        # 按置信度降序排序
        filtered_candidates.sort(key=lambda x: x['confidence'], reverse=True)

        print(f"\n[字段定位] ========== {field_type.value} 候选元素 ==========")
        print(f"[字段定位] 总共找到: {len(candidates)}个候选, 过滤后: {len(filtered_candidates)}个")
        if len(filtered_candidates) > 0:
            print(f"[字段定位] 前{min(5, len(filtered_candidates))}个候选:")
            for i, candidate in enumerate(filtered_candidates[:5]):
                print(f"  [{i+1}] {candidate['strategy'].value} | 置信度:{candidate['confidence']:.2f} | {candidate.get('debug_info', '')}")
        else:
            print(f"[字段定位] ⚠ 没有找到任何候选元素!")
        print(f"[字段定位] ==========================================\n")

        return filtered_candidates

    async def _find_by_label_for(self, page: Page, patterns: List[Tuple[str, float]]) -> List[Dict]:
        """通过label的for属性查找input

        Args:
            page: Playwright页面对象
            patterns: 字段名称模式列表

        Returns:
            List[Dict]: 候选列表
        """
        candidates = []

        for pattern_text, base_confidence in patterns:
            try:
                # 使用模糊匹配查找label
                normalized_pattern = self.normalize_text(pattern_text)

                # JavaScript查找所有label，并进行精确匹配
                find_script = f"""
                () => {{
                    const labels = document.querySelectorAll('label');
                    const pattern = '{normalized_pattern}';
                    const matches = [];

                    for (const label of labels) {{
                        const labelText = label.textContent || '';
                        const normalized = labelText.toLowerCase()
                            .replace(/[\\s:：*＊\\-—_]/g, '')
                            .replace(/[^\\w\\u4e00-\\u9fa5]/g, '');

                        // 改进匹配逻辑：精确匹配或完全包含
                        // 避免 "证件号码" 被 "号码" 匹配到
                        const isMatch = normalized === pattern ||
                                       normalized.includes(pattern) && pattern.length >= 3;

                        if (isMatch) {{
                            const forAttr = label.getAttribute('for');
                            if (forAttr) {{
                                matches.push({{
                                    forId: forAttr,
                                    labelText: labelText.trim(),
                                    normalized: normalized
                                }});
                            }}
                        }}
                    }}

                    return matches;
                }}
                """

                matches = await page.evaluate(find_script)

                for match in matches:
                    input_id = match['forId']
                    label_text = match.get('labelText', '')
                    normalized = match.get('normalized', '')

                    # 二次验证：确保不是误匹配
                    # 例如，查找"手机号码"时，排除"证件号码"
                    if self._is_conflicting_match(pattern_text, label_text):
                        print(f"[字段定位] 跳过冲突匹配: 查找'{pattern_text}', 找到'{label_text}'")
                        continue

                    try:
                        locator = page.locator(f'#{input_id}')
                        count = await locator.count()

                        if count > 0:
                            candidates.append({
                                'locator': locator.first,
                                'strategy': FillStrategy.LABEL_FOR_ATTRIBUTE,
                                'confidence': base_confidence * 1.0,  # 最高置信度
                                'debug_info': f"label[for={input_id}]='{label_text}'"
                            })
                    except Exception:
                        continue

            except Exception as e:
                print(f"[字段定位] label-for查找出错: {e}")
                continue

        return candidates

    def _is_conflicting_match(self, pattern: str, label_text: str) -> bool:
        """检查是否是冲突的匹配（例如查找手机号却匹配到证件号）

        Args:
            pattern: 查找模式（如"手机号码"）
            label_text: 实际label文本（如"证件号码"）

        Returns:
            bool: True表示是冲突匹配，应该跳过
        """
        # 规范化文本
        norm_pattern = self.normalize_text(pattern)
        norm_label = self.normalize_text(label_text)

        # 定义互斥关键词对
        conflicts = [
            (['手机', 'phone', 'mobile'], ['证件', 'idcard', '身份证', 'identity']),
            (['证件', 'idcard', '身份证'], ['手机', 'phone', 'mobile']),
            (['姓名', 'name'], ['手机', 'phone', '证件', 'idcard']),
        ]

        for group1, group2 in conflicts:
            # 如果pattern包含group1的任何关键词
            pattern_in_group1 = any(kw in norm_pattern for kw in group1)
            # 但label包含group2的任何关键词
            label_in_group2 = any(kw in norm_label for kw in group2)

            if pattern_in_group1 and label_in_group2:
                return True

        return False

    async def _find_by_label_adjacent(self, page: Page, patterns: List[Tuple[str, float]]) -> List[Dict]:
        """通过label的相邻/父子关系查找input

        Args:
            page: Playwright页面对象
            patterns: 字段名称模式列表

        Returns:
            List[Dict]: 候选列表
        """
        candidates = []

        for pattern_text, base_confidence in patterns:
            try:
                normalized_pattern = self.normalize_text(pattern_text)

                # 查找包含该文本的label
                find_script = f"""
                () => {{
                    const labels = document.querySelectorAll('label');
                    const pattern = '{normalized_pattern}';
                    const results = [];

                    for (const label of labels) {{
                        const labelText = label.textContent || '';
                        const normalized = labelText.toLowerCase()
                            .replace(/[\\s:：*＊\\-—_]/g, '')
                            .replace(/[^\\w\\u4e00-\\u9fa5]/g, '');

                        // 改进匹配逻辑：要求pattern长度>=3以避免误匹配
                        const isMatch = (normalized === pattern) ||
                                       (normalized.includes(pattern) && pattern.length >= 3);

                        if (isMatch) {{
                            // 返回完整的label文本用于冲突检测
                            results.push({{ labelText: labelText.trim() }});
                        }}
                    }}
                    return results;
                }}
                """

                label_matches = await page.evaluate(find_script)

                for match in label_matches:
                    label_text = match.get('labelText', '')

                    # 冲突检测：确保不会把"证件号码"当成"手机号码"
                    if self._is_conflicting_match(pattern_text, label_text):
                        print(f"[字段定位] 跳过冲突匹配(adjacent): 查找'{pattern_text}', 找到'{label_text}'")
                        continue

                    # 现在查找对应的input (使用JSON编码避免JavaScript注入)
                    import json
                    escaped_label_json = json.dumps(label_text)
                    find_input_script = f"""
                () => {{
                    const labels = document.querySelectorAll('label');
                    const targetText = {escaped_label_json};
                    const results = [];

                    for (const label of labels) {{
                        if (label.textContent && label.textContent.trim() === targetText) {{
                            // 策略1: 查找label后的直接相邻input
                            let input = label.nextElementSibling;
                            while (input && input.tagName !== 'INPUT' && results.length < 3) {{
                                input = input.querySelector('input');
                                if (input) break;
                                input = label.nextElementSibling;
                                break;
                            }}

                            if (input && input.tagName === 'INPUT') {{
                                // 生成唯一标识
                                const xpath = getXPath(input);
                                results.push({{ xpath: xpath, type: 'adjacent', labelText: targetText }});
                                continue;
                            }}

                            // 策略2: 查找label内部的input
                            input = label.querySelector('input');
                            if (input) {{
                                const xpath = getXPath(input);
                                results.push({{ xpath: xpath, type: 'child', labelText: targetText }});
                                continue;
                            }}

                            // 策略3: 查找label父元素内的input
                            if (label.parentElement) {{
                                input = label.parentElement.querySelector('input');
                                if (input) {{
                                    const xpath = getXPath(input);
                                    results.push({{ xpath: xpath, type: 'parent', labelText: targetText }});
                                }}
                            }}
                        }}
                    }}

                    function getXPath(element) {{
                        if (element.id) return \`//*[@id="${{element.id}}"]\`;

                        let path = '';
                        let current = element;
                        while (current && current.tagName) {{
                            let index = 0;
                            let sibling = current;
                            while (sibling.previousElementSibling) {{
                                sibling = sibling.previousElementSibling;
                                if (sibling.tagName === current.tagName) index++;
                            }}
                            const tagName = current.tagName.toLowerCase();
                            path = \`/${{tagName}}[${{index + 1}}]\` + path;
                            current = current.parentElement;
                            if (current && current.tagName === 'BODY') break;
                        }}
                        return path;
                    }}

                    return results;
                }}
                """

                    results = await page.evaluate(find_input_script)

                    for result in results:
                        xpath = result['xpath']
                        adj_type = result['type']
                        result_label_text = result.get('labelText', label_text)

                        try:
                            locator = page.locator(f'xpath={xpath}')
                            count = await locator.count()

                            if count > 0:
                                # 根据相邻类型调整置信度
                                conf_multiplier = {
                                    'child': 0.95,
                                    'adjacent': 0.90,
                                    'parent': 0.85
                                }.get(adj_type, 0.80)

                                candidates.append({
                                    'locator': locator.first,
                                    'strategy': FillStrategy.LABEL_ADJACENT,
                                    'confidence': base_confidence * conf_multiplier,
                                    'debug_info': f"label-{adj_type}='{result_label_text}'"
                                })
                        except Exception:
                            continue

            except Exception as e:
                print(f"[字段定位] label-adjacent查找出错: {e}")
                continue

        return candidates

    async def _find_by_placeholder(self, page: Page, patterns: List[Tuple[str, float]]) -> List[Dict]:
        """通过placeholder属性查找input

        Args:
            page: Playwright页面对象
            patterns: 字段名称模式列表

        Returns:
            List[Dict]: 候选列表
        """
        candidates = []

        for pattern_text, base_confidence in patterns:
            try:
                normalized_pattern = self.normalize_text(pattern_text)

                # 使用属性选择器模糊匹配placeholder
                locator = page.locator(f'input[placeholder*="{pattern_text}"]')
                count = await locator.count()

                if count > 0:
                    # 新增：冲突检测 - 获取实际placeholder值并检查冲突
                    try:
                        actual_placeholder = await locator.first.get_attribute('placeholder')
                        if actual_placeholder and self._is_conflicting_match(pattern_text, actual_placeholder):
                            print(f"[字段定位] 跳过冲突匹配: 查找'{pattern_text}' 但匹配到 '{actual_placeholder}'")
                            continue  # 跳过冲突的候选
                    except Exception:
                        pass  # 如果获取失败，保守通过

                    candidates.append({
                        'locator': locator.first,
                        'strategy': FillStrategy.PLACEHOLDER,
                        'confidence': base_confidence * 0.85,  # placeholder置信度稍低
                        'debug_info': f"placeholder*={pattern_text}"
                    })

            except Exception as e:
                print(f"[字段定位] placeholder查找出错: {e}")
                continue

        return candidates

    async def _find_by_attributes(self, page: Page, field_type: FieldType) -> List[Dict]:
        """通过name/id属性查找input

        Args:
            page: Playwright页面对象
            field_type: 字段类型

        Returns:
            List[Dict]: 候选列表
        """
        candidates = []

        # 根据字段类型定义属性关键词（优先级从高到低）
        attr_keywords = {
            FieldType.NAME: [
                ('name', 0.75), ('username', 0.73), ('realname', 0.70),
                ('fullname', 0.68), ('customername', 0.72)
            ],
            FieldType.PHONE: [
                ('phone', 0.80), ('mobile', 0.78), ('tel', 0.75),
                ('telephone', 0.73), ('cellphone', 0.72), ('mobilephone', 0.75)
            ],
            FieldType.ID_CARD: [
                ('idcard', 0.85), ('cardno', 0.83), ('certno', 0.82),
                ('idno', 0.80), ('identno', 0.85), ('ident', 0.80),  # 添加identno和ident
                ('identity', 0.78), ('certificateno', 0.80),
                ('identitycard', 0.82), ('credentialsno', 0.75)
            ],
        }

        keyword_list = attr_keywords.get(field_type, [])

        for keyword, base_confidence in keyword_list:
            try:
                # 查找name属性包含关键词的input（不区分大小写）
                locator = page.locator(f'input[name*="{keyword}" i]')
                count = await locator.count()

                if count > 0:
                    # 新增：冲突检测 - 获取实际name值并检查冲突
                    try:
                        actual_name = await locator.first.get_attribute('name')
                        if actual_name and self._is_conflicting_match(keyword, actual_name):
                            print(f"[字段定位] 跳过name冲突: 查找'{keyword}' 但匹配到 '{actual_name}'")
                        else:
                            candidates.append({
                                'locator': locator.first,
                                'strategy': FillStrategy.NAME_ATTRIBUTE,
                                'confidence': base_confidence,
                                'debug_info': f"name*={keyword}"
                            })
                    except Exception:
                        # 如果获取失败，保守通过
                        candidates.append({
                            'locator': locator.first,
                            'strategy': FillStrategy.NAME_ATTRIBUTE,
                            'confidence': base_confidence,
                            'debug_info': f"name*={keyword}"
                        })

                # 查找id属性包含关键词的input（不区分大小写）
                locator = page.locator(f'input[id*="{keyword}" i]')
                count = await locator.count()

                if count > 0:
                    # 新增：冲突检测 - 获取实际id值并检查冲突
                    try:
                        actual_id = await locator.first.get_attribute('id')
                        if actual_id and self._is_conflicting_match(keyword, actual_id):
                            print(f"[字段定位] 跳过id冲突: 查找'{keyword}' 但匹配到 '{actual_id}'")
                        else:
                            candidates.append({
                                'locator': locator.first,
                                'strategy': FillStrategy.NAME_ATTRIBUTE,
                                'confidence': base_confidence * 0.95,  # id匹配置信度稍低一点
                                'debug_info': f"id*={keyword}"
                            })
                    except Exception:
                        # 如果获取失败，保守通过
                        candidates.append({
                            'locator': locator.first,
                            'strategy': FillStrategy.NAME_ATTRIBUTE,
                            'confidence': base_confidence * 0.95,
                            'debug_info': f"id*={keyword}"
                        })

            except Exception as e:
                print(f"[字段定位] 属性查找出错 ({keyword}): {e}")
                continue

        return candidates

    async def get_positional_fallback(self, page: Page, field_type: FieldType) -> Dict:
        """位置回退策略 - 按顺序获取第N个text input（过滤验证码等）

        Args:
            page: Playwright页面对象
            field_type: 字段类型

        Returns:
            Dict: 候选字典，如果没有则返回None
        """
        # 字段类型到位置索引的映射
        position_map = {
            FieldType.NAME: 0,      # 第1个非验证码input
            FieldType.PHONE: 1,     # 第2个非验证码input
            FieldType.ID_CARD: 2,   # 第3个非验证码input
        }

        target_index = position_map.get(field_type)
        if target_index is None:
            return None

        try:
            # 查找所有可见的text input
            all_inputs = page.locator('input[type="text"], input:not([type])')
            count = await all_inputs.count()

            # 过滤掉验证码等输入框
            valid_inputs = []
            for i in range(count):
                locator = all_inputs.nth(i)
                should_exclude = await self._should_exclude_input(page, locator)
                if not should_exclude:
                    valid_inputs.append(locator)

            print(f"[字段定位] 位置回退: 找到{count}个input，过滤后{len(valid_inputs)}个")

            if len(valid_inputs) > target_index:
                print(f"[字段定位] 使用位置回退策略: 第{target_index+1}个有效input")
                return {
                    'locator': valid_inputs[target_index],
                    'strategy': FillStrategy.POSITIONAL_FALLBACK,
                    'confidence': 0.50,  # 最低置信度
                    'debug_info': f"position-{target_index+1}-filtered"
                }

        except Exception as e:
            print(f"[字段定位] 位置回退失败: {e}")

        return None
