#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
学校教务在线与信息平台消息自动提取工具
功能：
1. 自动抓取教务在线的公开通知（无需VPN）
2. 自动抓取信息平台的通知（需要VPN）
3. 将抓取的信息整理为包含时间、类型、标题、摘要、网址的表格
4. 支持过滤重要通知（竞赛、选课等与学生密切相关的信息）
"""

import os
import re
import json
import time
import logging
import socket
from datetime import datetime, timedelta
import sys

import requests     # 这里的requests是获取教务在线网页内容的库，是很重要的库。
from bs4 import BeautifulSoup     #漂亮的汤就是解析获取的内容的
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# 配置日志
logging.basicConfig(
    filename='edu_info.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)
logger = logging.getLogger(__name__)

# 配置控制台输出
console = logging.StreamHandler()
console.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
console.setFormatter(formatter)
logger.addHandler(console)

# 帮助信息
HELP_INFO = """
==== 教务信息爬虫工具 ====
使用方法:
  python edu_info_crawler.py          # 运行主程序
  python edu_info_crawler.py --test   # 测试配置
  python edu_info_crawler.py --help   # 显示帮助信息

常见问题:
  1. 配置错误: 请检查config.json文件格式是否正确
  2. VPN问题: 访问信息平台前请确保已连接VPN
  3. 依赖缺失: 运行 pip install -r requirements.txt 安装依赖
  4. Chrome问题: 确保已安装Chrome浏览器

详细说明请参考: 使用指南与故障排除.md 和 VPN使用指南.md
"""

class EduInfoCrawler:
    def __init__(self, config_file='config.json'):
        """初始化爬虫并加载配置"""
        # 默认配置
        self.config = {
            "jw_online_url": "",
            "info_platform_url": "",
            "crawl_jw_online": True,
            "crawl_info_platform": True,
            "filter_important": True,
            "important_types": ["竞赛通知", "选课通知", "考试通知", "奖学金通知"],
            "competition_keywords": ["竞赛", "比赛", "挑战杯", "学科竞赛", "创新大赛", "创业大赛"],
            "course_selection_keywords": ["选课", "退课", "补选", "选课系统", "选课通知", "课程调整"],
            "exam_keywords": ["考试", "四六级", "考研", "期末", "期中", "重修", "补考"],
            "scholarship_keywords": ["奖学金", "助学金", "奖励", "资助", "补贴"]
        }
        
        # 加载配置文件
        self._load_config(config_file)
        
        # 从配置中提取常用参数
        self.jw_online_url = self.config["jw_online_url"]
        self.info_platform_url = self.config["info_platform_url"]
        
        # 创建输出目录
        self.output_dir = "output"
        os.makedirs(self.output_dir, exist_ok=True)
        
    def _load_config(self, config_file):
        """从配置文件加载配置"""
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    try:
                        loaded_config = json.load(f)
                        # 更新配置
                        self.config.update(loaded_config)
                        logger.info(f"成功加载配置文件: {config_file}")
                    except json.JSONDecodeError as e:
                        logger.error(f"配置文件格式错误: {e}")
                        logger.error(f"请检查 {config_file} 文件的JSON格式是否正确")
                        logger.error("常见错误: 缺少逗号、引号不匹配、多余的逗号")
                        # 尝试创建一个简单的配置文件
                        simple_config = {
                            "jw_online_url": "",
                            "info_platform_url": "",
                            "crawl_jw_online": True,
                            "crawl_info_platform": False,
                            "filter_important": True
                        }
                        self._save_config(config_file + '.fix', simple_config)
                        logger.info(f"已创建修复版配置文件: {config_file}.fix，请检查并使用")
            else:
                logger.warning(f"配置文件不存在: {config_file}")
                # 创建默认配置文件
                self._save_config(config_file)
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            
    def _save_config(self, config_file, config=None):
        """保存配置文件"""
        try:
            if config is None:
                config = self.config
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=4)
            logger.info(f"配置文件已保存: {config_file}")
        except Exception as e:
            logger.error(f"保存配置文件失败: {e}")
            
    def _test_connection(self, url, timeout=5):
        """测试URL连接是否正常"""
        try:
            if not url or url == "":
                return False, "URL为空"
                
            # 解析域名
            domain = url.replace('https://', '').replace('http://', '').split('/')[0]
            
            # 测试DNS解析
            logger.info(f"测试域名解析: {domain}")
            ip = socket.gethostbyname(domain)
            logger.info(f"域名解析成功: {domain} -> {ip}")
            
            # 测试HTTP连接
            logger.info(f"测试HTTP连接: {url}")
            response = requests.get(url, timeout=timeout, allow_redirects=True)
            if response.status_code == 200:
                return True, f"连接成功，状态码: {response.status_code}"
            else:
                return False, f"连接失败，状态码: {response.status_code}"
        except socket.gaierror:
            return False, f"域名解析失败: {domain}。请检查网址是否正确，或是否需要连接VPN。"
        except requests.exceptions.ConnectionError:
            return False, f"无法连接到服务器: {url}。请确保网络连接正常，可能需要连接VPN。"
        except requests.exceptions.Timeout:
            return False, f"连接超时: {url}。服务器响应太慢或网络不稳定。"
        except Exception as e:
            return False, f"连接测试失败: {str(e)}"
            
    def _get_driver(self):
        """获取Selenium WebDriver实例"""
        chrome_options = Options()
        # 注释掉无头模式，让用户可以看到浏览器操作
        # chrome_options.add_argument("--headless")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--window-size=1920,1080")
        
        try:
            driver = webdriver.Chrome(
                service=Service(ChromeDriverManager().install()),
                options=chrome_options
            )
            return driver
        except Exception as e:
            logger.error(f"初始化WebDriver失败: {e}")
            logger.error("请确保已安装Chrome浏览器并更新到最新版本")
            logger.error("如果问题依然存在，请尝试手动下载ChromeDriver并配置路径")
            return None
    
    def crawl_jw_online(self):
        """抓取教务在线的公开信息"""
        if not self.jw_online_url:
            logger.warning("教务在线网址未设置，请在config.json中填写")
            return []
        
        try:
            # 先测试连接
            success, msg = self._test_connection(self.jw_online_url)
            if not success:
                logger.warning(f"教务在线连接失败: {msg}")
                return []
            
            logger.info(f"开始抓取教务在线信息: {self.jw_online_url}")
            response = requests.get(self.jw_online_url, timeout=30)  # 这里就是调用requests库，发送HTTP GET请求获取教务在线网页，设置了30秒的超时
            response.raise_for_status() # 检查请求是否成功
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 这里需要根据实际的网页结构调整选择器
            # 以下是示例代码，需要用户根据实际情况修改
            notices = []
            
            # 尝试多种可能的选择器
            possible_selectors = [
                ".notice-list .notice-item",
                ".news-list .news-item",
                "#noticeList li",
                "table tr",
                ".article-list .article"
            ]
            
            notice_elements = []
            for selector in possible_selectors:
                elements = soup.select(selector)
                if elements:
                    notice_elements = elements
                    logger.info(f"使用选择器 '{selector}' 找到 {len(elements)} 条通知")
                    break
            
            if not notice_elements:
                logger.warning("未找到通知元素，请检查并调整选择器")
                # 保存页面源码以便调试
                with open(os.path.join(self.output_dir, "jw_online_page.html"), "w", encoding="utf-8") as f:
                    f.write(response.text)
                logger.info("页面源码已保存到 output/jw_online_page.html，请分析页面结构")
                return []
            
            for item in notice_elements:
                try:
                    # 提取标题和链接
                    # 尝试多种可能的选择器组合
                    title_elem = None
                    possible_title_selectors = ["a", ".title a", ".news-title a", "h3 a"]
                    for ts in possible_title_selectors:
                        title_elem = item.select_one(ts)
                        if title_elem:
                            break
                    
                    if not title_elem:
                        continue
                    
                    title = title_elem.get_text(strip=True)
                    link = title_elem['href'] if 'href' in title_elem.attrs else ""
                    # 确保链接是完整的
                    if link and not link.startswith('http'):
                        link = self.jw_online_url.rstrip('/') + '/' + link.lstrip('/')
                    
                    # 提取发布时间
                    publish_time = "未知"
                    possible_time_selectors = [".time", ".date", ".publish-time", "td:nth-child(2)"]
                    for ts in possible_time_selectors:
                        time_elem = item.select_one(ts)
                        if time_elem:
                            publish_time = time_elem.get_text(strip=True)
                            break
                    
                    # 提取摘要
                    summary = ""
                    possible_summary_selectors = [".summary", ".content", ".desc", "td:nth-child(3)"]
                    for ss in possible_summary_selectors:
                        summary_elem = item.select_one(ss)
                        if summary_elem:
                            summary = summary_elem.get_text(strip=True)
                            break
                    
                    # 判断信息类型
                    info_type = self._classify_info_type(title, summary)
                    
                    notices.append({
                        "标题": title,
                        "类型": info_type,
                        "发布时间": publish_time,
                        "摘要": summary,
                        "网址": link,
                        "来源": "教务在线"
                    })
                    
                except Exception as e:
                    logger.error(f"处理单个通知失败: {e}")
                    continue
            
            logger.info(f"教务在线信息抓取完成，共获取{len(notices)}条通知")
            return notices
            
        except Exception as e:
            logger.error(f"抓取教务在线信息失败: {e}")
            return []
    
    def crawl_info_platform(self):
        """抓取信息平台的信息（需要VPN）"""
        if not self.info_platform_url:
            logger.warning("信息平台网址未设置，请在config.json中填写")
            return []
        
        try:
            # 先测试连接
            success, msg = self._test_connection(self.info_platform_url)
            if not success:
                logger.warning(f"信息平台连接失败: {msg}")
                logger.warning("请确保已连接VPN并具有访问权限")
                return []
            
            logger.info(f"开始抓取信息平台信息: {self.info_platform_url}")
            
            # 使用Selenium打开页面，因为可能需要登录
            driver = self._get_driver()
            if not driver:
                return []
            
            # 打开信息平台首页
            driver.get(self.info_platform_url)
            time.sleep(3)  # 等待页面加载
            
            # 提示用户检查VPN连接并手动登录
            logger.info("===== 重要提示 =====")
            logger.info("1. 请确保已连接到学校VPN")
            logger.info("2. Chrome浏览器已打开，请手动登录信息平台")
            logger.info("3. 登录成功并看到通知列表后，返回此终端并按Enter键继续")
            logger.info("   如果看不到通知列表，请导航到通知页面")
            logger.info("=====================")
            time.sleep(2)  # 给用户时间阅读提示
            input("登录完成后按Enter键继续...")  # 暂停执行，等待用户手动登录
            
            # 刷新页面以确保获取最新内容
            driver.refresh()
            time.sleep(3)
            
            # 开始抓取通知
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            notices = []
            
            # 尝试多种可能的选择器
            possible_selectors = [
                ".notice-list .notice-item",
                ".news-list .news-item",
                "#noticeList li",
                "table tr",
                ".article-list .article"
            ]
            
            notice_elements = []
            for selector in possible_selectors:
                elements = soup.select(selector)
                if elements:
                    notice_elements = elements
                    logger.info(f"使用选择器 '{selector}' 找到 {len(elements)} 条通知")
                    break
            
            if not notice_elements:
                logger.warning("未找到通知元素，请检查并调整选择器")
                # 保存页面源码以便调试
                with open(os.path.join(self.output_dir, "info_platform_page.html"), "w", encoding="utf-8") as f:
                    f.write(driver.page_source)
                logger.info("页面源码已保存到 output/info_platform_page.html，请分析页面结构")
                
            for item in notice_elements:
                try:
                    # 提取标题和链接
                    title_elem = None
                    possible_title_selectors = ["a", ".title a", ".news-title a", "h3 a"]
                    for ts in possible_title_selectors:
                        title_elem = item.select_one(ts)
                        if title_elem:
                            break
                    
                    if not title_elem:
                        continue
                    
                    title = title_elem.get_text(strip=True)
                    link = title_elem['href'] if 'href' in title_elem.attrs else ""
                    # 确保链接是完整的
                    if link and not link.startswith('http'):
                        link = self.info_platform_url.rstrip('/') + '/' + link.lstrip('/')
                    
                    # 提取发布时间
                    publish_time = "未知"
                    possible_time_selectors = [".time", ".date", ".publish-time", "td:nth-child(2)"]
                    for ts in possible_time_selectors:
                        time_elem = item.select_one(ts)
                        if time_elem:
                            publish_time = time_elem.get_text(strip=True)
                            break
                    
                    # 提取摘要
                    summary = ""
                    possible_summary_selectors = [".summary", ".content", ".desc", "td:nth-child(3)"]
                    for ss in possible_summary_selectors:
                        summary_elem = item.select_one(ss)
                        if summary_elem:
                            summary = summary_elem.get_text(strip=True)
                            break
                    
                    # 判断信息类型
                    info_type = self._classify_info_type(title, summary)
                    
                    notices.append({
                        "标题": title,
                        "类型": info_type,
                        "发布时间": publish_time,
                        "摘要": summary,
                        "网址": link,
                        "来源": "信息平台"
                    })
                    
                except Exception as e:
                    logger.error(f"处理单个通知失败: {e}")
                    continue
            
            driver.quit()
            logger.info(f"信息平台信息抓取完成，共获取{len(notices)}条通知")
            return notices
            
        except Exception as e:
            logger.error(f"抓取信息平台信息失败: {e}")
            try:
                driver.quit()
            except:
                pass
            return []
    
    def _classify_info_type(self, title, summary):
        """根据标题和摘要判断信息类型"""
        # 合并标题和摘要用于匹配
        text = (title + " " + summary).lower()
        
        # 竞赛相关关键词
        if any(keyword in text for keyword in self.config["competition_keywords"]):
            return "竞赛通知"
        
        # 选课相关关键词
        if any(keyword in text for keyword in self.config["course_selection_keywords"]):
            return "选课通知"
        
        # 考试相关关键词
        if any(keyword in text for keyword in self.config["exam_keywords"]):
            return "考试通知"
        
        # 奖学金相关关键词
        if any(keyword in text for keyword in self.config["scholarship_keywords"]):
            return "奖学金通知"
        
        # 默认类型
        return "其他通知"
    
    def filter_important_notices(self, notices):
        """过滤出重要通知（竞赛、选课等）"""
        return [notice for notice in notices if notice["类型"] in self.config["important_types"]]
    
    def save_to_excel(self, notices, filename=None):
        """将通知保存为Excel表格"""
        if not notices:
            logger.warning("没有通知可以保存")
            return None
        
        try:
            # 创建DataFrame
            df = pd.DataFrame(notices)
            
            # 如果没有提供文件名，使用当前日期生成
            if not filename:
                today = datetime.now().strftime("%Y%m%d")
                filename = f"{today}_教务信息汇总.xlsx"
            
            # 确保文件名不包含无效字符
            filename = re.sub(r'[<>"/\\|?*]', '_', filename)
            
            # 保存为Excel文件
            filepath = os.path.join(self.output_dir, filename)
            df.to_excel(filepath, index=False)
            
            logger.info(f"通知已保存到: {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"保存Excel文件失败: {e}")
            return None
    
    def _parse_time(self, time_str):
        """解析时间字符串"""
        try:
            if not time_str or time_str == "未知":
                return datetime(1900, 1, 1)
            
            # 尝试多种时间格式
            formats = [
                "%Y-%m-%d", "%Y/%m/%d", "%m-%d-%Y", "%m/%d/%Y",
                "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S",
                "%Y年%m月%d日", "%Y年%m月%d日 %H:%M"
            ]
            
            for fmt in formats:
                try:
                    return datetime.strptime(time_str, fmt)
                except ValueError:
                    continue
            
            # 如果无法解析，返回一个很早的时间
            return datetime(1900, 1, 1)
        except:
            return datetime(1900, 1, 1)

    def run(self):
        """运行爬虫主程序"""
        logger.info("开始执行教务信息爬虫")
        
        all_notices = []
        
        # 抓取教务在线信息
        if self.config.get("crawl_jw_online", True):
            jw_notices = self.crawl_jw_online()
            all_notices.extend(jw_notices)
        
        # 抓取信息平台信息
        if self.config.get("crawl_info_platform", True):
            info_notices = self.crawl_info_platform()
            all_notices.extend(info_notices)
        
        # 过滤重要通知
        if self.config.get("filter_important", True):
            important_notices = self.filter_important_notices(all_notices)
            logger.info(f"共过滤出{len(important_notices)}条重要通知")
        else:
            important_notices = all_notices
        
        # 按时间排序（尝试解析时间）
        try:
            important_notices.sort(key=lambda x: self._parse_time(x["发布时间"]), reverse=True)
        except:
            logger.warning("排序失败，保持原顺序")
        
        # 保存到Excel
        if important_notices:
            filepath = self.save_to_excel(important_notices)
            if filepath:
                logger.info(f"程序执行完成，已生成Excel文件: {filepath}")
                logger.info(f"共提取{len(all_notices)}条通知，其中{len(important_notices)}条为重要通知")
        else:
            logger.warning("未提取到任何通知")
        
        logger.info("教务信息爬虫执行完毕")


def test_configuration():
    """测试配置并提供诊断信息"""
    print("\n=== 配置测试与诊断工具 ===")
    crawler = EduInfoCrawler()
    
    # 检查网址配置
    print("\n1. 网址配置检查:")
    if not crawler.jw_online_url:
        print("   ❌ 教务在线网址未配置")
    else:
        print(f"   ✅ 教务在线网址: {crawler.jw_online_url}")
        # 尝试简单连接测试
        try:
            import socket
            host = crawler.jw_online_url.replace('https://', '').replace('http://', '').split('/')[0]
            socket.gethostbyname(host)
            print(f"   ✅ 域名解析成功: {host}")
        except Exception as e:
            print(f"   ❌ 域名解析失败: {e}")
            print("      请检查网址是否正确，或是否需要连接VPN")
    
    if not crawler.info_platform_url:
        print("   ❌ 信息平台网址未配置")
    else:
        print(f"   ✅ 信息平台网址: {crawler.info_platform_url}")
        # 尝试简单连接测试
        try:
            import socket
            host = crawler.info_platform_url.replace('https://', '').replace('http://', '').split('/')[0]
            socket.gethostbyname(host)
            print(f"   ✅ 域名解析成功: {host}")
        except Exception as e:
            print(f"   ❌ 域名解析失败: {e}")
            print("      请检查网址是否正确，并确保已连接VPN")
    
    # 检查依赖库
    print("\n2. 依赖库检查:")
    required_libs = ["requests", "beautifulsoup4", "pandas", "openpyxl", "selenium", "webdriver_manager"]
    missing_libs = []
    for lib in required_libs:
        try:
            __import__(lib)
            print(f"   ✅ {lib}")
        except ImportError:
            missing_libs.append(lib)
            print(f"   ❌ {lib}")
    
    if missing_libs:
        print(f"\n   请安装缺失的依赖库: pip install {' '.join(missing_libs)}")
    
    # 提示下一步操作
    print("\n=== 下一步操作建议 ===")
    if not crawler.jw_online_url or not crawler.info_platform_url:
        print("1. 请编辑config.json文件，填写正确的学校网址")
    else:
        print("1. 确保已连接VPN（如果信息平台需要）")
        print("2. 运行主程序: python edu_info_crawler.py")
        print("3. 如果提取不到通知，请检查并调整程序中的HTML选择器")
    print("4. 查看'使用指南与故障排除.md'获取更多帮助")

if __name__ == "__main__":
    import sys
    
    # 检查是否需要显示帮助信息
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        print(HELP_INFO)
        sys.exit(0)
    
    # 检查是否以测试模式运行
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        test_configuration()
    else:
        # 创建爬虫实例
        crawler = EduInfoCrawler()
        
        # 检查是否已配置必要的网址
        if not crawler.jw_online_url or not crawler.info_platform_url:
            logger.warning("警告: 教务在线或信息平台网址未配置")
            logger.info("请先编辑config.json文件，填写正确的网址")
            logger.info("\n示例配置：")
            logger.info("  {\n    \"jw_online_url\": \"https://jwxt.your_school.edu.cn\",")
            logger.info("    \"info_platform_url\": \"https://info.your_school.edu.cn\"\n  }")
            logger.info("\n您可以运行: python edu_info_crawler.py --test 来测试配置")
            logger.info("\n运行: python edu_info_crawler.py --help 获取更多帮助")
            logger.info("\n此外，可能还需要根据学校网站的实际结构，调整程序中的HTML选择器")
        else:
            # 测试教务在线连接
            success, msg = crawler._test_connection(crawler.jw_online_url)
            if not success:
                logger.warning(f"教务在线连接测试失败: {msg}")
                # 询问用户是否继续
                choice = input("是否继续执行程序？(y/n): ")
                if choice.lower() != 'y':
                    logger.info("程序已取消执行")
                    sys.exit(0)
            
            # 测试信息平台连接
            if crawler.config.get("crawl_info_platform", True):
                success, msg = crawler._test_connection(crawler.info_platform_url)
                if not success:
                    logger.warning(f"信息平台连接测试失败: {msg}")
                    logger.warning("请确保已连接VPN并具有访问权限")
                    # 询问用户是否继续
                    choice = input("是否继续执行程序？(y/n): ")
                    if choice.lower() != 'y':
                        logger.info("程序已取消执行")
                        sys.exit(0)
                    # 提供选择暂时跳过信息平台抓取
                    skip_choice = input("是否暂时跳过信息平台抓取？(y/n): ")
                    if skip_choice.lower() == 'y':
                        crawler.config["crawl_info_platform"] = False
                        logger.info("已设置为跳过信息平台抓取")
            
            # 运行爬虫
            crawler.run()
