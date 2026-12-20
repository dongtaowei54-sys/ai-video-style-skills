# AI Video Style Skills

一个持续更新的 **AI 视频制作风格复刻技能包合集**。每期拆解一种高辨识度的短视频制作风格，提炼其视觉分层、提示词规范与代码化渲染引擎，封装成可直接导入 **豆包工作（桌面版）**、Claude Code、Trae、Cursor 等本地 Agent 的标准 Skill，让普通人只需提供 **文案 + 配音** 就能稳定复刻同类风格。

> 设计理念：**不靠昂贵的图生视频抽卡硬拼**，而是用「AI 分层产图 + 通用本地渲染引擎」复刻真实动画/剪辑工作室的工业化流水线。

---

## 技能目录（持续更新）

| 序号 | Skill 名称 | 风格特点 | 适用题材 | 状态 |
| :---: | :--- | :--- | :--- | :---: |
| 01 | [`skills/light-comic-replica`](./skills/light-comic-replica) | 极简扁平大头 Q 版角色 + 油亮厚涂道具反差 + 音量驱动动嘴 + 程序化动态底板 + 连环擦除拆解 | 美食科普、历史趣闻、反诈避坑、职场吐槽、生活冷知识 | ✅ 已发布 |
| 02 | 筹备中 | 待下期拆解风格上线 | — | 🚧 规划中 |

---

## 仓库结构

```text
ai-video-style-skills/
├── README.md
├── LICENSE
├── .gitignore
└── skills/
    └── light-comic-replica/
        ├── SKILL.md                    # Agent 标准执行规范与提示词模板
        ├── README.md                   # 豆包工作 / 本地 Agent 上手说明
        ├── scripts/
        │   ├── extract_alpha.py        # 轮廓封口泛洪去白底工具
        │   └── render_engine.py        # 通用 JSON 驱动 1080×1920 25fps 渲染引擎
        └── examples/
            └── example_timeline.json   # 通用配置范例（无第三方素材依赖）
```

---

## 快速使用（以第 01 期 `light-comic-replica` 为例）

1. **下载仓库**：点击页面右上角 `Code → Download ZIP` 解压（国内用户也可在 Release 页面按单个 Skill 下载压缩包），或执行：
   ```bash
   git clone https://github.com/dongtaowei54-sys/ai-video-style-skills.git
   ```
2. **安装依赖**：
   ```bash
   pip install pillow numpy scipy
   ```
   并确保系统 PATH 中已安装 `ffmpeg` / `ffprobe`（Windows 可运行 `winget install Gyan.FFmpeg`）。
3. **导入技能**：在 **豆包工作** 桌面版左侧【插件·技能】中导入 `skills/light-comic-replica` 文件夹（并开启【本地电脑】权限），或将其放入你所用 Agent 的 skills 目录。
4. **开始制作**：把你的 **故事文案** 和 **配音音频（MP3/WAV）** 发给 Agent，指定使用 `light-comic-replica` 技能即可按流程生成成片。

详见各 Skill 目录内的 `README.md` 与 `SKILL.md`。

---

## 声明与协议

- 本仓库仅开源**风格方法论、提示词规范与通用渲染代码**，不包含任何第三方博主受版权保护的视频、音频或角色形象。
- 使用本仓库生成内容时，请确保角色形象、文案与配音均为原创或已获授权。
- 代码与文档采用 [MIT License](./LICENSE) 开源。
