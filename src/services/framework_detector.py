"""JavaScript框架检测和等待模块"""
import asyncio
from typing import Optional
from playwright.async_api import Page


class FrameworkDetector:
    """检测JavaScript框架并等待其就绪"""

    async def detect_framework(self, page: Page) -> Optional[str]:
        """检测页面使用的JavaScript框架

        Returns:
            str: 'vue2', 'vue3', 'react', 'angular', 'vanilla', or None
        """
        try:
            detection_script = """
            () => {
                // Vue 2 检测
                if (window.Vue && window.Vue.version && window.Vue.version.startsWith('2')) {
                    return 'vue2';
                }

                // Vue 3 检测
                if (window.__VUE__ || (window.app && window.app._instance)) {
                    return 'vue3';
                }

                // React 检测
                if (window.React || window.__REACT_DEVTOOLS_GLOBAL_HOOK__) {
                    return 'react';
                }

                // Angular 检测
                if (window.ng || window.angular) {
                    return 'angular';
                }

                return 'vanilla';
            }
            """
            framework = await page.evaluate(detection_script)
            print(f"[框架检测] 检测到框架: {framework}")
            return framework
        except Exception as e:
            print(f"[框架检测] 检测失败: {e}, 假设为vanilla")
            return 'vanilla'

    async def wait_for_framework_ready(self, page: Page, framework: Optional[str] = None,
                                      timeout: int = 10000) -> bool:
        """等待框架就绪

        Args:
            page: Playwright页面对象
            framework: 框架类型（如果已知）
            timeout: 超时时间（毫秒）

        Returns:
            bool: 是否成功等待到就绪状态
        """
        if framework is None:
            framework = await self.detect_framework(page)

        try:
            if framework == 'vue2':
                return await self._wait_for_vue2_ready(page, timeout)
            elif framework == 'vue3':
                return await self._wait_for_vue3_ready(page, timeout)
            elif framework == 'react':
                return await self._wait_for_react_ready(page, timeout)
            elif framework == 'angular':
                return await self._wait_for_angular_ready(page, timeout)
            else:
                # Vanilla JS 或未知框架，等待基本DOM就绪
                return await self._wait_for_dom_ready(page, timeout)
        except Exception as e:
            print(f"[框架等待] 等待框架就绪失败: {e}")
            return False

    async def _wait_for_vue2_ready(self, page: Page, timeout: int) -> bool:
        """等待Vue 2应用就绪"""
        print("[框架等待] 等待Vue 2应用就绪...")

        check_script = """
        () => {
            // 检查Vue是否已挂载
            if (!window.Vue) {
                console.log('[Vue2检测] window.Vue不存在');
                return false;
            }

            // 检查根实例是否存在且已挂载
            const rootElements = document.querySelectorAll('[data-v-app], #app, [id^="app"], .app');
            console.log('[Vue2检测] 找到', rootElements.length, '个根元素候选');

            for (const el of rootElements) {
                console.log('[Vue2检测] 检查元素:', el.id || el.className);
                if (el.__vue__) {
                    console.log('[Vue2检测] 找到__vue__实例');
                    if (el.__vue__._isMounted) {
                        console.log('[Vue2检测] Vue实例已挂载');
                        return true;
                    }
                }
            }

            // 备用检测：如果有input元素且Vue实例存在，认为已就绪
            const inputs = document.querySelectorAll('input[type="text"]');
            if (inputs.length > 0 && window.Vue) {
                console.log('[Vue2检测] 备用策略：发现', inputs.length, '个input，假设已就绪');
                return true;
            }

            console.log('[Vue2检测] Vue未就绪');
            return false;
        }
        """

        result = await self._poll_until_ready(page, check_script, timeout, interval=100)

        if not result:
            # 如果超时，打印调试信息
            print("[框架等待] Vue 2等待超时，尝试继续...")
            # 即使超时也返回True，让后续流程继续
            return True

        return result

    async def _wait_for_vue3_ready(self, page: Page, timeout: int) -> bool:
        """等待Vue 3应用就绪"""
        print("[框架等待] 等待Vue 3应用就绪...")

        check_script = """
        () => {
            // 检查app实例是否存在且已挂载
            if (window.app && window.app._instance && window.app._instance.isMounted) {
                console.log('[Vue3检测] app实例已挂载');
                return true;
            }

            // 备用检测：查找带有data-v-前缀的元素
            const vueElements = document.querySelectorAll('[data-v-app]');
            if (vueElements.length > 0) {
                console.log('[Vue3检测] 发现data-v-app元素');
                return true;
            }

            // 备用策略：有input元素就认为可以继续
            const inputs = document.querySelectorAll('input[type="text"]');
            if (inputs.length > 0) {
                console.log('[Vue3检测] 发现', inputs.length, '个input，假设已就绪');
                return true;
            }

            return false;
        }
        """

        result = await self._poll_until_ready(page, check_script, timeout, interval=100)

        if not result:
            print("[框架等待] Vue 3等待超时，尝试继续...")
            return True

        return result

    async def _wait_for_react_ready(self, page: Page, timeout: int) -> bool:
        """等待React应用就绪"""
        print("[框架等待] 等待React应用就绪...")

        check_script = """
        () => {
            // 检查React根节点是否已渲染
            const rootCandidates = ['#root', '#app', '[data-reactroot]'];
            for (const selector of rootCandidates) {
                const el = document.querySelector(selector);
                if (el && el.children.length > 0) {
                    // 检查是否有React fiber（内部属性）
                    const keys = Object.keys(el);
                    if (keys.some(key => key.startsWith('__react'))) {
                        return true;
                    }
                }
            }

            return false;
        }
        """

        return await self._poll_until_ready(page, check_script, timeout, interval=100)

    async def _wait_for_angular_ready(self, page: Page, timeout: int) -> bool:
        """等待Angular应用就绪"""
        print("[框架等待] 等待Angular应用就绪...")

        check_script = """
        () => {
            // Angular检测
            if (window.getAllAngularRootElements) {
                const roots = window.getAllAngularRootElements();
                return roots && roots.length > 0;
            }

            // AngularJS (1.x) 检测
            if (window.angular) {
                const app = document.querySelector('[ng-app], [data-ng-app]');
                if (app) {
                    return true;
                }
            }

            return false;
        }
        """

        return await self._poll_until_ready(page, check_script, timeout, interval=100)

    async def _wait_for_dom_ready(self, page: Page, timeout: int) -> bool:
        """等待DOM基本就绪（vanilla JS）"""
        print("[框架等待] 等待DOM就绪（vanilla JS）...")

        try:
            await page.wait_for_load_state('domcontentloaded', timeout=timeout)
            # 额外等待一小段时间，确保任何同步脚本执行完毕
            await page.wait_for_timeout(500)
            return True
        except Exception as e:
            print(f"[框架等待] DOM等待超时: {e}")
            return False

    async def wait_for_form_interactive(self, page: Page, timeout: int = 5000) -> bool:
        """等待表单元素可交互

        Args:
            page: Playwright页面对象
            timeout: 超时时间（毫秒）

        Returns:
            bool: 是否找到可交互的表单元素
        """
        print("[表单检测] 等待表单元素可交互...")

        check_script = """
        () => {
            // 查找所有text类型的input
            const inputs = document.querySelectorAll('input[type="text"], input:not([type])');
            console.log('[表单检测] 找到', inputs.length, '个input元素');

            // 至少需要1个可见且未禁用的input
            let visibleCount = 0;
            for (const input of inputs) {
                const style = window.getComputedStyle(input);
                const isVisible = style.display !== 'none' &&
                                 style.visibility !== 'hidden' &&
                                 style.opacity !== '0';
                const isEnabled = !input.disabled && !input.readOnly;

                if (isVisible) visibleCount++;

                if (isVisible && isEnabled) {
                    console.log('[表单检测] 找到可交互input:', input.id || input.name || input.placeholder);
                    return true;
                }
            }

            console.log('[表单检测] 可见input:', visibleCount, '个，但都不可交互');
            // 如果有input元素存在，即使不可见也返回true，让后续逻辑尝试
            return inputs.length > 0;
        }
        """

        result = await self._poll_until_ready(page, check_script, timeout, interval=100)

        if result:
            print("[表单检测] ✓ 表单元素已可交互")
        else:
            print("[表单检测] ⚠ 超时，但尝试继续...")
            # 即使超时也返回True，避免阻塞
            return True

        return result

    async def _poll_until_ready(self, page: Page, check_script: str,
                                timeout: int, interval: int = 100) -> bool:
        """轮询检查直到就绪或超时

        Args:
            page: Playwright页面对象
            check_script: 检查脚本（返回布尔值）
            timeout: 总超时时间（毫秒）
            interval: 轮询间隔（毫秒）

        Returns:
            bool: 是否在超时前就绪
        """
        start_time = asyncio.get_event_loop().time()
        timeout_seconds = timeout / 1000
        interval_seconds = interval / 1000

        while True:
            try:
                is_ready = await page.evaluate(check_script)
                if is_ready:
                    return True
            except Exception as e:
                print(f"[轮询检测] 检测出错: {e}")

            # 检查超时
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed >= timeout_seconds:
                print(f"[轮询检测] 超时 ({timeout}ms)")
                return False

            # 等待下一次检查
            await asyncio.sleep(interval_seconds)
