# 语言设置
# Language setting
# 'zhcn','en'
LANGUAGE = 'zhcn'

# typrint方法的全局变速值，小于1表示加速
# Global speed var in Method: typrint() , less than 1 means print faster.
TYPRINT_SPEED_UP = 0.5

# 调试模式：开启后不清屏，并把关键状态打到屏幕上（调试输出固定英文，不参与多语言）
# Debug mode: keeps old output on screen and prints key state to the console.
# Debug output is always in English and is not localized.
debugMode = False

# ---- 普通模式（随机三局）参数 ----
# 教程模式的关卡配表在 core.py 的 STAGES 里，不走这些参数。
# Tutorial stage tables live in core.STAGES and ignore these.

# 双方生命值的取值范围
# Range of health value for both sides
HEALTH_RANGE = [2, 4]

# 双方每局拿到的物品数量取值范围
# Range of item count for both sides
ITEM_RANGE = [2, 4]

# 游戏局数
# Game rounds
TOTAL_ROUND = 3

# 是否开启子弹随机选择
# Enable random bullet selection or not
USE_RANDOM_BULLET = False

# 不使用子弹随机选择时，预设的子弹排列组合
# [真弹数，空包弹数]
# The preset bullet arrangement when not using random bullet selection.
# [live, blank]
INIT_BULLET_LIST = [[3, 2], [1, 1], [4, 4], [2, 3], [1, 3], [2, 4]]
