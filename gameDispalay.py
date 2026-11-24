"""兼容层：旧文件名把 Display 拼成了 Dispalay。

保留这个文件是为了不破坏可能存在的旧引用；新代码请直接 `import ui`。
"""

from ui import *  # noqa: F401,F403
