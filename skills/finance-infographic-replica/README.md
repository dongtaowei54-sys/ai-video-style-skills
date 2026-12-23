# Finance Infographic Replica（财经信息图口播风格技能）

> 所属仓库：[`ai-video-style-skills`](../../README.md) · 第 02 期风格 Skill  
> 适用工具：**豆包工作（桌面版）**、Trae、Cursor、Claude Code、Antigravity 等支持本地文件与命令执行的 Agent。

---

## 这个 Skill 能帮你做什么？

把任意一篇**宏观财经、政策解读、商业剖析、行业趋势或深度科普口播稿 + 配音**，按工业级标准制作成 **1080×1920 30fps** 竖屏信息图口播视频：

- **A-roll（虚拟主播口播）**：无需出镜、无需 AI 视频抽卡，用「4 动作西装立绘 + 同画风 5 态原生张嘴图 + 避刘海眨眼层 + 音频 30fps 波形/频谱驱动」实现自然动漫口播与右上角圆形画中画。
- **B-roll（视觉信息层）**：内置「10 秒撕纸报纸拼贴 Hook」「暗黑红晕网格流程图」「红白公告/环节转移」「情绪底图 + 3D 隐喻道具」「双列聚光灯对比」5 大核心视觉模板。
- **丝滑运镜（拒绝 PPT 感）**：基于 **Remotion** 框架，把**迪士尼动画 12 法则**（挤压拉伸、预备动作、焦点聚光、错峰重叠、缓入缓出、弧线运动、次要呼吸）直接写成可复用的 React 动效原语。
- **跨期共享素材库（Asset Vault）**：支持把虚拟主播资产、写实 3D 透明道具、情绪空镜、免版权 BGM 和拟音沉淀在独立素材库里——**做新视频前先自动查重复用，越做越快、生图成本趋近于零**。

---

## 目录说明

```text
skills/finance-infographic-replica/
├── SKILL.md                                   # Agent 完整执行 SOP、A/B-roll 硬切换规则、标准提示词模板
├── README.md                                  # 本使用说明
├── references/
│   └── disney_12_principles_remotion.md       # 迪士尼动画 12 法则 × Remotion 参数与代码速查手册
├── scripts/
│   ├── asset_vault.py                         # 共享素材库初始化、关键词查重、导出复用与自动入库工具
│   ├── chroma_cutout.py                       # 黑底/白底写实 3D 道具零依赖精准去背（无绿边反光）
│   ├── slice_and_register_host.py             # 2x2 主播动作+嘴型自动切片、物理擦嘴、瞳距对齐与避刘海眨眼生成
│   ├── extract_lipsync.py                     # 30fps 音频包络+频谱提取 5 态口型与点头能量表
│   ├── apply_speedup.py                       # 保音高人声提速 + 时间轴/字幕/口型联动重对齐
│   ├── build_sfx.py                           # 本地 DSP 生成撕纸/红笔划线/故障/数钱 4 类核心拟音 WAV
│   └── gen_paper_texture.py                   # 程序化生成 1080×1920 复古旧报纸纤维纹理底图
└── templates/
    ├── asset-vault-manifest.example.json      # 共享素材库索引范例
    └── remotion-kit/                          # 开箱即用的 Remotion 通用组件与动效起步套件
```

---

## 快速上手

### 1. 环境准备
- **Node.js 18+**（用于运行 Remotion）+ 本地已安装 Chrome/Edge 浏览器
- **Python 3.9+**，安装依赖：
  ```bash
  pip install pillow numpy scipy
  ```
- **FFmpeg / FFprobe**（Windows 可执行 `winget install Gyan.FFmpeg`）
- **开源中文字体**：准备 `NotoSerifSC-VF.ttf`（思源宋体）和 `NotoSansSC-VF.ttf`（思源黑体）放入 Remotion 项目的 `public/fonts/`

### 2. 建立你的个人「共享素材库」（推荐）
在你的视频工作区旁边单独建一个素材目录（也可以单独建一个 Git 仓库长期同步积累）：
```bash
python scripts/asset_vault.py init --vault "./finance-asset-vault"
```
以后每次做新视频，把你的文案和配音发给 Agent，并告诉它素材库路径（`--vault "./finance-asset-vault"`），Agent 会自动先查库存复用已有道具和虚拟主播，只补生本期新增道具并自动回写入库。

### 3. 免费商用 BGM 建议
实测下来，**现成免费商用曲库的编曲规整度明显优于 AI 生成音乐**。推荐长期备好两首固定模板曲放进 `asset-vault/audio/bgm/`：
- **开场 20 秒钩子曲（`bgm_intro.mp3`）**：轻快古典拨弦/节奏感曲目（如 Incompetech 的 *Divertissement - Pizzicato*，或 Mixkit / Pixabay 搜 `pizzicato`）
- **正文铺底曲（`bgm_body.mp3`）**：克制现代律动/纪录片铺底（如 Incompetech 的 *Pleasant Porridge*，或 Mixkit 搜 `documentary` / `groove`）

---

## 版权与开源声明
本目录仅包含通用方法论、提示词规范、Python 工具脚本与 Remotion 通用组件代码，**不包含任何个人虚拟形象、第三方博主视频/音频或受版权保护的图片素材**，采用 MIT License 开源。
