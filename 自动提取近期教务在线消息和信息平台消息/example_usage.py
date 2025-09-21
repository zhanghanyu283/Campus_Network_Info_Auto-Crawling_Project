#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
学校教务在线与信息平台消息自动提取工具 - 使用示例

此脚本展示了如何在其他Python代码中集成和使用EduInfoCrawler类
"""

from edu_info_crawler import EduInfoCrawler

# 示例1: 基本使用方式
def basic_usage():
    """基本使用示例"""
    print("\n=== 示例1: 基本使用方式 ===")
    # 创建爬虫实例（将自动加载config.json中的配置）
    crawler = EduInfoCrawler()
    
    # 检查是否已配置网址
    if crawler.jw_online_url and crawler.info_platform_url:
        # 使用配置文件中的设置运行爬虫
        crawler.run()
    else:
        print("请先在config.json中配置教务在线和信息平台的网址")

# 示例2: 自定义配置文件
def use_custom_config():
    """使用自定义配置文件的示例"""
    print("\n=== 示例2: 使用自定义配置文件 ===")
    # 指定自定义配置文件路径
    crawler = EduInfoCrawler(config_file='custom_config.json')
    
    if crawler.jw_online_url and crawler.info_platform_url:
        crawler.run()

# 示例3: 运行时覆盖配置参数
def override_config_params():
    """运行时覆盖配置参数的示例"""
    print("\n=== 示例3: 运行时覆盖配置参数 ===")
    crawler = EduInfoCrawler()
    
    if crawler.jw_online_url and crawler.info_platform_url:
        # 覆盖配置文件中的参数
        # 仅抓取教务在线信息，不抓取信息平台，并过滤重要通知
        crawler.run(
            use_config=False,  # 不使用配置文件中的参数
            crawl_jw=True,     # 抓取教务在线
            crawl_info=False,  # 不抓取信息平台
            filter_important=True  # 过滤重要通知
        )

# 示例4: 单独使用各功能模块
def use_individual_functions():
    """单独使用各功能模块的示例"""
    print("\n=== 示例4: 单独使用各功能模块 ===")
    crawler = EduInfoCrawler()
    
    if crawler.jw_online_url and crawler.info_platform_url:
        # 单独抓取教务在线信息
        print("正在抓取教务在线信息...")
        jw_notices = crawler.crawl_jw_online()
        print(f"抓取到{len(jw_notices)}条教务在线通知")
        
        # 单独抓取信息平台信息
        print("正在抓取信息平台信息...")
        info_notices = crawler.crawl_info_platform()
        print(f"抓取到{len(info_notices)}条信息平台通知")
        
        # 合并所有通知
        all_notices = jw_notices + info_notices
        
        # 过滤重要通知
        important_notices = crawler.filter_important_notices(all_notices)
        print(f"过滤后有{len(important_notices)}条重要通知")
        
        # 保存到Excel
        if important_notices:
            crawler.save_to_excel(important_notices, filename="important_notices.xlsx")

# 示例5: 批量定时执行
def scheduled_execution():
    """批量定时执行的示例"""
    import time
    
    print("\n=== 示例5: 批量定时执行 ===")
    print("将每小时执行一次抓取任务，共执行3次")
    
    crawler = EduInfoCrawler()
    
    if crawler.jw_online_url and crawler.info_platform_url:
        for i in range(3):
            print(f"\n执行第{i+1}次抓取任务...")
            crawler.run()
            
            if i < 2:  # 最后一次不需要等待
                print("等待1小时后再次执行...")
                time.sleep(3600)  # 等待1小时

if __name__ == "__main__":
    # 运行所有示例
    basic_usage()
    # use_custom_config()  # 取消注释以运行此示例
    # override_config_params()  # 取消注释以运行此示例
    # use_individual_functions()  # 取消注释以运行此示例
    # scheduled_execution()  # 取消注释以运行此示例