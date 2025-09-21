@echo off
cls

:menu
    echo ============================
    echo       教务信息爬虫工具
    echo ============================
    echo 1. 测试配置（检查网址和依赖）
    echo 2. 运行主程序（抓取教务信息）
    echo 3. 安装依赖库
    echo 4. 查看日志文件
    echo 5. 退出
    echo ============================
    set /p choice=请输入选项 [1-5]: 
    
    if %choice%==1 goto test
    if %choice%==2 goto run
    if %choice%==3 goto install
    if %choice%==4 goto view_log
    if %choice%==5 goto exit
    
    echo 无效的选项，请重新输入！
    pause
    cls
goto menu

:test
    cls
    echo 正在测试配置...
    echo ============================
    
    REM 检查是否有Python环境
    python --version >nul 2>&1
    if %errorlevel% neq 0 (
        echo 错误：未找到Python环境
        echo 请先安装Python并添加到环境变量
        pause
        cls
goto menu
    )
    
    REM 检查是否有venv环境
    if exist .venv (
        echo 激活虚拟环境...
        call .venv\Scripts\activate.bat
    ) else (
        echo 未找到虚拟环境，使用系统Python...
    )
    
    python edu_info_crawler.py --test
    pause
    cls
goto menu

:run
    cls
    echo 正在运行主程序...
    echo ============================
    
    REM 检查是否有Python环境
    python --version >nul 2>&1
    if %errorlevel% neq 0 (
        echo 错误：未找到Python环境
        echo 请先安装Python并添加到环境变量
        pause
        cls
goto menu
    )
    
    REM 检查是否有venv环境
    if exist .venv (
        echo 激活虚拟环境...
        call .venv\Scripts\activate.bat
    ) else (
        echo 未找到虚拟环境，使用系统Python...
    )
    
    python edu_info_crawler.py
    echo. 
    echo 程序执行完毕，按任意键返回菜单...
    pause
    cls
goto menu

:install
    cls
    echo 正在安装依赖库...
    echo ============================
    
    REM 检查是否有Python环境
    python --version >nul 2>&1
    if %errorlevel% neq 0 (
        echo 错误：未找到Python环境
        echo 请先安装Python并添加到环境变量
        pause
        cls
goto menu
    )
    
    REM 检查是否有venv环境，没有则创建
    if not exist .venv (
        echo 创建虚拟环境...
        python -m venv .venv
    )
    
    echo 激活虚拟环境...
    call .venv\Scripts\activate.bat
    
    echo 安装依赖库...
    pip install -r requirements.txt
    
    echo. 
    echo 依赖库安装完成，按任意键返回菜单...
    pause
    cls
goto menu

:view_log
    cls
    echo 查看日志文件...
    echo ============================
    
    if exist edu_info.log (
        type edu_info.log
    ) else (
        echo 未找到日志文件
    )
    
    echo. 
    echo 按任意键返回菜单...
    pause
    cls
goto menu

:exit
    echo 感谢使用，再见！
    pause
    exit