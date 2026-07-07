"""
配置文件 - 调整程序参数
"""

# ========== 基本配置 ==========
GAME_URL = "https://www.4399.com/flash/224973_2.htm"  # 游戏网址
USER_NAME = "杨慧玲"  # 用户名（显示在标注中）
GAME_LOAD_TIME = 5  # 游戏加载等待时间（秒）

# ========== 特征点匹配配置 ==========
# 现在使用ORB特征点匹配，效果更好，无需手动调整阈值
# ORB算法参数已在程序中优化

# ========== 颜色配置（BGR格式）==========
COLORS = {
    'ball': (0, 0, 255),          # 红色 - 黑色球
    'star': (0, 165, 255),        # 橙色 - 星星
    'destination': (0, 255, 0)    # 绿色 - 终点
}

# 中文标签
LABELS = {
    'ball': '黑球',
    'star': '星星',
    'destination': '终点'
}

# ========== 字体配置 ==========
FONT_SIZE = 24  # 大字体大小
FONT_SIZE_SMALL = 16  # 小字体大小

# 字体路径（Windows）
FONT_PATHS = [
    "C:\\Windows\\Fonts\\msyh.ttc",      # 微软雅黑
    "C:\\Windows\\Fonts\\SimSun.ttc",    # 宋体
    "C:\\Windows\\Fonts\\ARIAL.TTF",     # Arial
]

# ========== 输出配置 ==========
SAVE_RESULT = True  # 是否保存标注结果
RESULT_PREFIX = "result_"  # 结果文件前缀

# ========== 调试配置 ==========
DEBUG = False  # 调试模式
SHOW_CONFIDENCE = True  # 显示置信度
DRAW_CENTER_POINT = True  # 绘制中心点
DRAW_BOX_THICKNESS = 3  # 方框线条厚度

# ========== 键盘配置 ==========
TRIGGER_KEY = "space"  # 触发键 ("space", "enter", etc.)

# ========== 模板图片路径配置 ==========
# 星星模板绝对路径（如果设置为有效路径，程序将只使用该模板进行匹配）
STAR_TEMPLATE_PATH = r"D:\D盘vscode\实验九\实验\star.png"
# 黑色球模板绝对路径（可选，当前未使用模板匹配）
BALL_TEMPLATE_PATH = r"D:\D盘vscode\实验九\实验\ball.png"
# 终点模板绝对路径（可选）
DESTINATION_TEMPLATE_PATH = r"D:\D盘vscode\实验九\实验\destination.png"

