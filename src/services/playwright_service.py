"""Playwright浏览器自动化服务 - 打开银行预约页面"""
import asyncio
from typing import List, Dict, Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page

from models.form_fill_result import FormFillReport
from services.form_fill_orchestrator import FormFillOrchestrator


class PlaywrightService:
    """使用Playwright管理浏览器窗口和导航"""

    def __init__(self):
        """初始化服务"""
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.contexts: List[BrowserContext] = []
        self.pages: List[Page] = []

        # 保存预约信息和page的映射关系
        self.appointment_page_map: Dict[str, Dict] = {}  # {appointment_id: {page: Page, appointment: Dict}}

        # 屏幕和窗口配置
        self.screen_width = 1920
        self.screen_height = 1080
        self.window_width = 800
        self.window_height = 600

        # 表单填写编排器
        self.form_orchestrator = FormFillOrchestrator()

    async def start(self):
        """启动Playwright和浏览器"""
        if self.playwright is None:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=False,  # 显示浏览器窗口
                args=['--start-maximized']
            )

    async def stop(self):
        """停止浏览器和Playwright"""
        # 关闭所有页面
        for page in self.pages:
            try:
                await page.close()
            except:
                pass
        self.pages.clear()

        # 关闭所有上下文
        for context in self.contexts:
            try:
                await context.close()
            except:
                pass
        self.contexts.clear()

        # 关闭浏览器
        if self.browser:
            await self.browser.close()
            self.browser = None

        # 停止Playwright
        if self.playwright:
            await self.playwright.stop()
            self.playwright = None

    def calculate_window_positions(self, count: int) -> List[Dict[str, int]]:
        """计算窗口位置 - 左侧垂直排列，居中显示

        Args:
            count: 窗口数量

        Returns:
            List[Dict]: 位置信息列表，每个包含 x, y, width, height
        """
        positions = []
        window_height = self.window_height
        window_width = self.window_width

        # 计算总高度和起始Y坐标（垂直居中）
        total_height = window_height * count
        start_y = max(0, (self.screen_height - total_height) // 2)
        start_x = 10  # 左边距

        # 垂直排列
        for i in range(count):
            y = start_y + (i * window_height)
            positions.append({
                'x': start_x,
                'y': y,
                'width': window_width,
                'height': window_height
            })

        return positions

    async def open_bank_pages(self, appointments: List[Dict]) -> bool:
        """并行打开银行预约页面，限制并发数为2，避免重复打开

        Args:
            appointments: 预约信息列表，每个包含:
                - appointment_id: 预约ID
                - user_id: 用户ID
                - user_name: 用户姓名
                - bank_name: 银行名称
                - bank_url: 银行URL
                - window_position: 窗口位置 {x, y, width, height}

        Returns:
            bool: 是否成功
        """
        try:
            # 确保浏览器已启动
            await self.start()

            # 创建信号量限制并发数为2
            import asyncio
            semaphore = asyncio.Semaphore(2)

            # 检测重复打开：收集当前已打开的 (user_id, bank_name) 组合
            already_opened = set()
            for apt_id, mapping in self.appointment_page_map.items():
                apt_info = mapping['appointment']
                key = (apt_info.get('user_id'), apt_info.get('bank_name'))
                already_opened.add(key)

            # 过滤掉重复的预约
            new_appointments = []
            skipped_count = 0
            for apt in appointments:
                key = (apt.get('user_id'), apt.get('bank_name'))
                if key in already_opened:
                    print(f"⚠ 跳过重复打开: {apt['user_name']} - {apt['bank_name']} (已经打开了，不要重复打开)")
                    skipped_count += 1
                else:
                    new_appointments.append(apt)
                    already_opened.add(key)  # 标记为即将打开

            if skipped_count > 0:
                print(f"[重复检测] 跳过 {skipped_count} 个重复页面")

            if not new_appointments:
                print("[重复检测] 所有页面都已打开，无需重复打开")
                return True

            async def open_single_page(apt):
                """打开单个页面"""
                async with semaphore:  # 获取信号量，限制并发
                    try:
                        url = apt['bank_url']
                        pos = apt['window_position']
                        appointment_id = apt.get('appointment_id', '')

                        # 创建新的浏览器上下文（隔离的会话）
                        context = await self.browser.new_context(
                            viewport={'width': pos['width'], 'height': pos['height']},
                        )
                        self.contexts.append(context)

                        # 创建新页面
                        page = await context.new_page()
                        self.pages.append(page)

                        # 保存page和预约信息的映射
                        self.appointment_page_map[appointment_id] = {
                            'page': page,
                            'appointment': apt
                        }

                        # 导航到银行预约页面
                        try:
                            await page.goto(url, wait_until='domcontentloaded', timeout=30000)
                            print(f"✓ 已打开 {apt['bank_name']} 预约页面 - 用户: {apt['user_name']}")
                            return True
                        except Exception as e:
                            print(f"✗ 打开 {apt['bank_name']} 失败: {e}")
                            return False

                    except Exception as e:
                        print(f"✗ 打开页面异常 ({apt.get('user_name', 'Unknown')}): {e}")
                        return False

            # 并行执行，但限制并发数为2
            print(f"[并发控制] 开始打开 {len(new_appointments)} 个新页面，限制并发数为2...")
            tasks = [open_single_page(apt) for apt in new_appointments]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            # 统计成功数量
            success_count = sum(1 for r in results if r is True)
            print(f"[并发控制] 页面打开完成: 成功 {success_count}/{len(new_appointments)}")

            return success_count > 0

        except Exception as e:
            print(f"打开银行页面失败: {e}")
            return False

    async def close_all_pages(self):
        """关闭所有打开的页面"""
        try:
            for page in self.pages:
                try:
                    await page.close()
                except:
                    pass
            self.pages.clear()

            for context in self.contexts:
                try:
                    await context.close()
                except:
                    pass
            self.contexts.clear()

            print(f"已关闭所有浏览器页面")
            return True

        except Exception as e:
            print(f"关闭页面失败: {e}")
            return False

    def get_opened_count(self) -> int:
        """获取已打开的页面数量"""
        return len(self.pages)

    async def force_fill_input(self, page: Page, input_id: str, value: str) -> bool:
        """使用JavaScript强制填写input,兼容Vue/React框架"""
        try:
            await page.evaluate(f'''
                (function() {{
                    const elem = document.getElementById("{input_id}");
                    if (!elem) return false;

                    // 先聚焦元素
                    elem.focus();
                    elem.click();

                    // 设置原生value属性
                    const nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
                    nativeInputValueSetter.call(elem, "{value}");

                    // 触发所有可能的事件
                    const events = ['focus', 'input', 'change', 'blur', 'keyup', 'keydown'];
                    events.forEach(eventType => {{
                        const event = new Event(eventType, {{ bubbles: true, cancelable: true }});
                        elem.dispatchEvent(event);
                    }});

                    // Vue 2特殊处理
                    if (elem.__v_model) {{
                        elem.__v_model.callback("{value}");
                    }}

                    // Vue 3特殊处理
                    if (elem._value !== undefined) {{
                        elem._value = "{value}";
                    }}

                    return true;
                }})();
            ''')
            return True
        except Exception as e:
            print(f"[调试] JavaScript强制填写失败: {e}")
            return False

    async def fill_form_by_labels(self, page: Page, user_info: Dict) -> FormFillReport:
        """使用智能编排器填写表单

        Args:
            page: Playwright Page对象
            user_info: 用户信息 {name, id_card, phone}

        Returns:
            FormFillReport: 填写报告
        """
        return await self.form_orchestrator.fill_form(
            page=page,
            user_info=user_info,
            appointment_id="",
            user_name=user_info.get('name', '')
        )

    # ===== 旧的填写方法已被移除，保留force_fill_input供参考 =====
    async def _legacy_fill_form_backup(self, page: Page, user_info: Dict) -> bool:
        """旧版本的填写方法（已废弃，保留作为参考）

        注意：此方法已被fill_form_by_labels替换，不再使用

        Args:
            page: Playwright Page对象
            user_info: 用户信息 {name, id_card, phone}

        Returns:
            bool: 是否成功
        """
        try:
            print(f"[旧版][调试] 开始填写表单,用户信息: name={user_info.get('name')}, phone={user_info.get('phone')}, id_card={user_info.get('id_card')}")

            # 等待页面加载完成
            await page.wait_for_load_state('domcontentloaded')
            print(f"[旧版][调试] 页面加载完成,当前URL: {page.url}")

            # 策略1: 通过label标签的文本定位对应的input
            # 查找包含"客户姓名"或"姓名"的label，并填写姓名
            name_filled = False
            name_labels = ['客户姓名', '姓名', '预约人姓名', '申请人姓名']
            print(f"[调试] 尝试通过label定位姓名输入框...")
            for label_text in name_labels:
                try:
                    # 查找label包含该文本的元素
                    label = page.locator(f'label:has-text("{label_text}")').first
                    label_count = await label.count()
                    print(f"[调试] 查找label '{label_text}': 找到 {label_count} 个")
                    if label_count > 0:
                        # 获取label的for属性指向的input id
                        input_id = await label.get_attribute('for')
                        print(f"[调试] label的for属性: {input_id}")
                        if input_id:
                            try:
                                # 尝试正常填写(等待可见)
                                await page.locator(f'#{input_id}').fill(user_info['name'], timeout=5000)
                                print(f"✓ 通过label定位填写姓名: {user_info['name']}")
                                name_filled = True
                                break
                            except Exception as e:
                                print(f"[调试] 正常填写失败,尝试强制填写: {e}")
                                # 使用统一的强制填写函数
                                if await self.force_fill_input(page, input_id, user_info['name']):
                                    print(f"✓ 通过JavaScript强制填写姓名: {user_info['name']}")
                                    name_filled = True
                                    break
                                else:
                                    print(f"[调试] JavaScript填写也失败")
                                    continue
                        else:
                            # 策略1.2: 尝试查找label后面紧邻的input
                            input_elem = page.locator(f'label:has-text("{label_text}") + input').first
                            input_count = await input_elem.count()
                            print(f"[调试] 查找label后的input: 找到 {input_count} 个")
                            if input_count > 0:
                                await input_elem.fill(user_info['name'])
                                print(f"✓ 通过label后input填写姓名: {user_info['name']}")
                                name_filled = True
                                break

                            # 策略1.3: 查找label所在父元素下的所有input
                            parent_inputs = page.locator(f'label:has-text("{label_text}") ~ input').first
                            parent_count = await parent_inputs.count()
                            print(f"[调试] 查找label同级的input: 找到 {parent_count} 个")
                            if parent_count > 0:
                                await parent_inputs.fill(user_info['name'])
                                print(f"✓ 通过label同级input填写姓名: {user_info['name']}")
                                name_filled = True
                                break
                except Exception as e:
                    print(f"[调试] label '{label_text}' 定位失败: {e}")
                    continue

            # 策略2: 通过placeholder或name属性定位
            if not name_filled:
                print(f"[调试] 尝试通过placeholder定位姓名输入框...")
                try:
                    placeholder_input = page.locator('input[placeholder*="姓名"]').first
                    placeholder_count = await placeholder_input.count()
                    print(f"[调试] placeholder包含'姓名'的input: 找到 {placeholder_count} 个")
                    if placeholder_count > 0:
                        await placeholder_input.fill(user_info['name'])
                        print(f"✓ 通过placeholder填写姓名: {user_info['name']}")
                        name_filled = True
                except Exception as e:
                    print(f"[调试] placeholder定位失败: {e}")

                if not name_filled:
                    print(f"[调试] 尝试通过name属性定位姓名输入框...")
                    try:
                        name_input = page.locator('input[name*="name"]').first
                        name_count = await name_input.count()
                        print(f"[调试] name包含'name'的input: 找到 {name_count} 个")
                        if name_count > 0:
                            await name_input.fill(user_info['name'])
                            print(f"✓ 通过name属性填写姓名: {user_info['name']}")
                            name_filled = True
                    except Exception as e2:
                        print(f"[调试] name属性定位失败: {e2}")

            # 策略3: 通过文本内容定位 - 查找包含"姓名"的任何元素附近的input
            if not name_filled:
                print(f"[调试] 尝试通过文本内容定位姓名输入框...")
                try:
                    # 查找页面上所有type=text的input
                    all_inputs = page.locator('input[type="text"]')
                    input_total = await all_inputs.count()
                    print(f"[调试] 页面上总共有 {input_total} 个text类型的input")

                    # 如果只有3个或更少,按顺序填写(第一个通常是姓名)
                    if input_total > 0 and input_total <= 10:
                        first_input = all_inputs.first
                        await first_input.fill(user_info['name'])
                        print(f"✓ 通过第一个text input填写姓名: {user_info['name']}")
                        name_filled = True
                except Exception as e:
                    print(f"[调试] 通过文本input定位失败: {e}")

            # 填写手机号码
            phone_filled = False
            print(f"[调试] 开始填写手机号...")
            phone_labels = ['手机号码', '手机号', '联系电话', '电话号码', '预留手机号']
            for label_text in phone_labels:
                try:
                    label = page.locator(f'label:has-text("{label_text}")').first
                    if await label.count() > 0:
                        input_id = await label.get_attribute('for')
                        if input_id:
                            try:
                                await page.locator(f'#{input_id}').fill(user_info['phone'], timeout=5000)
                                print(f"✓ 通过label定位填写手机号: {user_info['phone']}")
                                phone_filled = True
                                break
                            except:
                                try:
                                    await page.evaluate(f'''
                                        (function() {{
                                            const elem = document.getElementById("{input_id}");
                                            if (!elem) return;

                                            const nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
                                            nativeInputValueSetter.call(elem, "{user_info['phone']}");

                                            const events = ['input', 'change', 'blur', 'keyup', 'keydown'];
                                            events.forEach(eventType => {{
                                                const event = new Event(eventType, {{ bubbles: true, cancelable: true }});
                                                elem.dispatchEvent(event);
                                            }});

                                            if (elem.__v_model) {{
                                                elem.__v_model.callback("{user_info['phone']}");
                                            }}
                                        }})();
                                    ''')
                                    print(f"✓ 通过JavaScript强制填写手机号: {user_info['phone']}")
                                    phone_filled = True
                                    break
                                except:
                                    continue
                        else:
                            input_elem = page.locator(f'label:has-text("{label_text}") + input').first
                            if await input_elem.count() > 0:
                                await input_elem.fill(user_info['phone'])
                                print(f"✓ 通过label后input填写手机号: {user_info['phone']}")
                                phone_filled = True
                                break
                            # 尝试同级input
                            sibling_input = page.locator(f'label:has-text("{label_text}") ~ input').first
                            if await sibling_input.count() > 0:
                                await sibling_input.fill(user_info['phone'])
                                print(f"✓ 通过label同级input填写手机号: {user_info['phone']}")
                                phone_filled = True
                                break
                except Exception as e:
                    continue

            if not phone_filled:
                print(f"[调试] 尝试通过placeholder定位手机号...")
                try:
                    placeholder_input = page.locator('input[placeholder*="手机"]').first
                    if await placeholder_input.count() > 0:
                        await placeholder_input.fill(user_info['phone'])
                        print(f"✓ 通过placeholder填写手机号: {user_info['phone']}")
                        phone_filled = True
                except Exception as e:
                    print(f"[调试] placeholder定位失败: {e}")

            if not phone_filled:
                print(f"[调试] 尝试通过name属性定位手机号...")
                try:
                    name_input = page.locator('input[name*="phone"]').first
                    if await name_input.count() > 0:
                        await name_input.fill(user_info['phone'])
                        print(f"✓ 通过name属性填写手机号: {user_info['phone']}")
                        phone_filled = True
                except Exception as e:
                    print(f"[调试] name属性定位失败: {e}")

            # 备用策略: 按顺序填写第二个input
            if not phone_filled:
                print(f"[调试] 使用备用策略,填写第2个text input...")
                try:
                    all_inputs = page.locator('input[type="text"]')
                    input_total = await all_inputs.count()
                    if input_total >= 2:
                        second_input = all_inputs.nth(1)
                        await second_input.fill(user_info['phone'])
                        print(f"✓ 通过第2个text input填写手机号: {user_info['phone']}")
                        phone_filled = True
                except Exception as e:
                    print(f"[调试] 备用策略失败: {e}")

            # 填写证件号码
            id_card_filled = False
            print(f"[调试] 开始填写证件号...")
            id_labels = ['证件号码', '身份证号', '身份证号码', '证件号', '个人证件号码']
            for label_text in id_labels:
                try:
                    label = page.locator(f'label:has-text("{label_text}")').first
                    if await label.count() > 0:
                        input_id = await label.get_attribute('for')
                        if input_id:
                            try:
                                await page.locator(f'#{input_id}').fill(user_info['id_card'], timeout=5000)
                                print(f"✓ 通过label定位填写证件号: {user_info['id_card']}")
                                id_card_filled = True
                                break
                            except:
                                try:
                                    await page.evaluate(f'''
                                        (function() {{
                                            const elem = document.getElementById("{input_id}");
                                            if (!elem) return;

                                            const nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
                                            nativeInputValueSetter.call(elem, "{user_info['id_card']}");

                                            const events = ['input', 'change', 'blur', 'keyup', 'keydown'];
                                            events.forEach(eventType => {{
                                                const event = new Event(eventType, {{ bubbles: true, cancelable: true }});
                                                elem.dispatchEvent(event);
                                            }});

                                            if (elem.__v_model) {{
                                                elem.__v_model.callback("{user_info['id_card']}");
                                            }}
                                        }})();
                                    ''')
                                    print(f"✓ 通过JavaScript强制填写证件号: {user_info['id_card']}")
                                    id_card_filled = True
                                    break
                                except:
                                    continue
                        else:
                            input_elem = page.locator(f'label:has-text("{label_text}") + input').first
                            if await input_elem.count() > 0:
                                await input_elem.fill(user_info['id_card'])
                                print(f"✓ 通过label后input填写证件号: {user_info['id_card']}")
                                id_card_filled = True
                                break
                            # 尝试同级input
                            sibling_input = page.locator(f'label:has-text("{label_text}") ~ input').first
                            if await sibling_input.count() > 0:
                                await sibling_input.fill(user_info['id_card'])
                                print(f"✓ 通过label同级input填写证件号: {user_info['id_card']}")
                                id_card_filled = True
                                break
                except Exception as e:
                    continue

            if not id_card_filled:
                print(f"[调试] 尝试通过placeholder定位证件号...")
                try:
                    placeholder_input = page.locator('input[placeholder*="身份证"]').first
                    if await placeholder_input.count() > 0:
                        await placeholder_input.fill(user_info['id_card'])
                        print(f"✓ 通过placeholder填写证件号: {user_info['id_card']}")
                        id_card_filled = True
                except Exception as e:
                    print(f"[调试] placeholder定位失败: {e}")

            if not id_card_filled:
                print(f"[调试] 尝试通过name属性定位证件号...")
                try:
                    name_input = page.locator('input[name*="idcard"]').first
                    if await name_input.count() > 0:
                        await name_input.fill(user_info['id_card'])
                        print(f"✓ 通过name属性填写证件号: {user_info['id_card']}")
                        id_card_filled = True
                except Exception as e:
                    print(f"[调试] name属性定位失败: {e}")

            # 备用策略: 按顺序填写第三个input
            if not id_card_filled:
                print(f"[调试] 使用备用策略,填写第3个text input...")
                try:
                    all_inputs = page.locator('input[type="text"]')
                    input_total = await all_inputs.count()
                    if input_total >= 3:
                        third_input = all_inputs.nth(2)
                        await third_input.fill(user_info['id_card'])
                        print(f"✓ 通过第3个text input填写证件号: {user_info['id_card']}")
                        id_card_filled = True
                except Exception as e:
                    print(f"[调试] 备用策略失败: {e}")

            success = name_filled and phone_filled and id_card_filled
            if success:
                print(f"表单填写完成 - 姓名: {name_filled}, 手机: {phone_filled}, 证件: {id_card_filled}")
            else:
                print(f"表单填写部分完成 - 姓名: {name_filled}, 手机: {phone_filled}, 证件: {id_card_filled}")

            return success

        except Exception as e:
            print(f"填写表单失败: {e}")
            return False

    async def auto_fill_all_forms(self) -> Dict[str, FormFillReport]:
        """并行填写所有已打开页面的表单，限制并发数为2

        Returns:
            Dict[str, FormFillReport]: {appointment_id: 填写报告}
        """
        import asyncio

        # 创建信号量限制并发数为2
        semaphore = asyncio.Semaphore(2)

        async def fill_single_form(appointment_id, mapping):
            """填写单个表单"""
            async with semaphore:  # 获取信号量，限制并发
                page = mapping['page']
                appointment = mapping['appointment']

                # 检查页面是否仍然有效
                try:
                    is_closed = page.is_closed()
                    if is_closed:
                        print(f"\n⚠ 跳过已关闭的页面: {appointment['user_name']} - {appointment['bank_name']}")
                        from models.form_fill_result import FormFillReport
                        return appointment_id, FormFillReport(
                            page_url="",
                            appointment_id=appointment_id,
                            user_name=appointment.get('user_name', ''),
                            fields=[],
                            overall_success=False,
                            framework_detected=None,
                            total_time_ms=0
                        )
                except Exception as e:
                    print(f"\n⚠ 页面状态检查失败: {appointment['user_name']} - {appointment['bank_name']}, 错误: {e}")
                    from models.form_fill_result import FormFillReport
                    return appointment_id, FormFillReport(
                        page_url="",
                        appointment_id=appointment_id,
                        user_name=appointment.get('user_name', ''),
                        fields=[],
                        overall_success=False,
                        framework_detected=None,
                        total_time_ms=0
                    )

                user_info = {
                    'name': appointment.get('user_name', ''),
                    'phone': appointment.get('user_phone', ''),
                    'id_card': appointment.get('user_id_card', '')
                }

                print(f"\n[并发控制] 开始填写: {appointment['user_name']} - {appointment['bank_name']}")

                try:
                    report = await self.fill_form_by_labels(page, user_info)
                    print(f"[并发控制] ✓ 填写完成: {appointment['user_name']} - {appointment['bank_name']}")
                    return appointment_id, report
                except Exception as e:
                    print(f"[并发控制] ✗ 填写失败: {appointment['user_name']} - {e}")
                    # 创建失败报告
                    from models.form_fill_result import FormFillReport
                    return appointment_id, FormFillReport(
                        page_url=page.url if not page.is_closed() else "",
                        appointment_id=appointment_id,
                        user_name=user_info['name'],
                        fields=[],
                        overall_success=False,
                        framework_detected=None,
                        total_time_ms=0
                    )

        # 并行执行，但限制并发数为2
        print(f"\n[并发控制] 开始填写 {len(self.appointment_page_map)} 个表单，限制并发数为2...")
        tasks = [
            fill_single_form(apt_id, mapping)
            for apt_id, mapping in self.appointment_page_map.items()
        ]
        results_list = await asyncio.gather(*tasks, return_exceptions=True)

        # 转换为字典
        results = {}
        for item in results_list:
            if isinstance(item, tuple) and len(item) == 2:
                appointment_id, report = item
                results[appointment_id] = report
            else:
                print(f"[并发控制] ⚠ 异常结果: {item}")

        # 统计成功数量
        success_count = sum(1 for r in results.values() if r.overall_success)
        print(f"[并发控制] 表单填写完成: 成功 {success_count}/{len(results)}")

        return results


# 全局服务实例
_playwright_service: Optional[PlaywrightService] = None


def get_playwright_service() -> PlaywrightService:
    """获取全局Playwright服务实例"""
    global _playwright_service
    if _playwright_service is None:
        _playwright_service = PlaywrightService()
    return _playwright_service


# 同步包装函数，供PyQt5使用
def open_bank_pages_sync(appointments: List[Dict]) -> bool:
    """同步方式打开银行页面（在新的事件循环中运行）"""
    service = get_playwright_service()
    try:
        # 不要关闭事件循环,保持它运行以便后续操作
        try:
            loop = asyncio.get_event_loop()
            if loop.is_closed():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        result = loop.run_until_complete(service.open_bank_pages(appointments))
        return result
    except Exception as e:
        print(f"同步打开失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def close_all_pages_sync() -> bool:
    """同步方式关闭所有页面"""
    service = get_playwright_service()
    try:
        try:
            loop = asyncio.get_event_loop()
            if loop.is_closed():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        result = loop.run_until_complete(service.close_all_pages())
        return result
    except Exception as e:
        print(f"同步关闭失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def stop_service_sync():
    """同步方式停止服务"""
    global _playwright_service
    if _playwright_service:
        try:
            try:
                loop = asyncio.get_event_loop()
                if loop.is_closed():
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            loop.run_until_complete(_playwright_service.stop())
            # 最后才关闭事件循环
            loop.close()
        except Exception as e:
            print(f"停止服务失败: {e}")
            import traceback
            traceback.print_exc()
        finally:
            _playwright_service = None


def auto_fill_all_forms_sync() -> Dict[str, FormFillReport]:
    """同步方式自动填写所有表单

    Returns:
        Dict[str, FormFillReport]: {appointment_id: FormFillReport对象}
    """
    service = get_playwright_service()
    try:
        # 使用已存在的事件循环,不要关闭它
        try:
            loop = asyncio.get_event_loop()
            if loop.is_closed():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        result = loop.run_until_complete(service.auto_fill_all_forms())
        return result
    except Exception as e:
        print(f"同步填写失败: {e}")
        import traceback
        traceback.print_exc()
        return {}
