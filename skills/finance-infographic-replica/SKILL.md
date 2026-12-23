---
name: finance-infographic-replica
description: 将任意宏观财经、商业剖析、政策解读或深度科普口播文案与配音，制作成“撕纸报纸开场 + 暗黑红晕网格信息图 + 写实 3D 微缩道具 + 虚拟主播动漫口播（5 态原生嘴型 + 防遮挡眨眼）+ 迪士尼动画法则驱动的 Remotion 丝滑运镜”风格的 9:16 竖屏中长短视频（1080×1920 30fps MP4）。内置 A-roll/B-roll 逐句强制切换规则、跨期共享素材库（Asset Vault）查重复用机制与开箱即用生图提示词模板，适配豆包工作、DeepSeek、Qwen、Kimi、Trae、Cursor、Claude Code 等各类国产与海外本地 Agent。
---

# Finance Infographic Replica（财经信息图口播风格一键复刻与系列复用技能）

本技能提炼自头部百万粉宏观财经/深度知识口播的工业化制作流水线，核心理念是 **「固定虚拟主播组件（A-roll）+ 共享素材库复用 + Remotion 代码化丝滑运镜（B-roll）」**。

> **三条不可违背的铁律**：
> 1. **禁止用 AI 视频模型逐镜抽卡替代口播或信息图**：口播必须用「4 动作半身立绘 + 4 态同画风原生张嘴图 + 避刘海眨眼层 + 音频 30fps 驱动」；信息图必须用 Remotion 代码驱动。
> 2. **禁止做成“点一下弹一个框”的静态 PPT**：所有 B-roll 必须遵守内置的《迪士尼动画 12 法则 × Remotion 动效规范》（`references/disney_12_principles_remotion.md`），做到镜头流动、元素变形、层级错峰。
> 3. **先查共享素材库，再补生新图**：凡是 `asset-vault` 里已有的通用道具（汽车、工厂、钞票、天平、空镜等）直接复用，只生缺口素材并自动回写入库，越做越快。

---

## 一、A-roll 与 B-roll 强制切换规则（国产模型必读，严禁凭感觉乱切）

收到文案与配音后，在拆分镜表时**必须严格按以下决策表逐句判定镜头类型**：

| 台词语义特征 / 所在位置 | 强制画面类型 | 画面结构与时长红线 |
| :--- | :--- | :--- |
| **开场 0–10 秒**（痛点结论、悬念抛出、年份/重磅事件） | **B-roll · 撕纸报纸拼贴 Hook** | **严禁开场直接放人物大头口播！** 必须 1~2 秒快切纸媒拼贴 + 红笔划线 + 1 张氛围底图叠撕纸白边，末尾用 RGB Glitch 故障转场切入暗黑底 |
| **开场 10–18 秒**（引出全片总问题、2~4 个核心环节预告） | **B-roll · 暗黑红晕流程图** | 纸纹卡片自上而下连接虚线箭头 + `CameraWorld` 虚拟摄像机跟焦推拉，最后压暗砸出金色核心大字 |
| **自我介绍 / 频道定调**（如“我是 XX，今天拆解…”） | **A-roll · 全屏虚拟主播** | 首次亮出主讲人（`3–5 秒`）+ 底部深蓝科技名牌条 + 频谱条；**同时在此节点将开场拨弦 BGM 淡切为正文律动 BGM** |
| **抛观点 / 设问转折 / 引案例 / 小节收尾**（如“为什么这么说？”“注意，这次不光…”“举个例子…”“对比很明显对吧？”） | **A-roll · 全屏虚拟主播** | 时长严格控制在 **`2.5–7 秒`**，单段全屏口播超过 3.5 秒必须在句中切一次手势动作（如 `explain → chin` 或 `point → explain`）配合弹性挤压过渡 |
| **列信号 / 讲政策公告 / 讲时间节点 / 讲流程转移**（如“有两个信号”“财政部发布公告”“从 A 环节后移到 B 环节”） | **B-roll · 暗黑信息图（必要时挂右上角圆形 PiP）** | 红白渐变大标题 + 写实 3D 道具 + 同元素缩放位移/沿弧线箭头转移；涉及强观点解读时右上角挂 `CircleHostPiP`（同样实时对口型+眨眼） |
| **情绪共鸣痛点 / 机制拆解**（如“为什么工作这么累这么卷”“底层机制是…”） | **B-roll · 压暗氛围底图 + 圆形 PiP → 写实 3D 隐喻道具** | 先用压暗氛围图（如加班抱头）+ 右上角圆形 PiP 建共情，再借中心缩放转场切进核心隐喻道具（如金属齿轮/机械臂） |
| **双方对比 / 利益分配 / 案例算账**（如“A 地造 vs B 地买”“过去 vs 现在”“左边 vs 右边”） | **B-roll · 双列聚光灯对比模板** | 顶部放共同核心道具，红折线左右分叉；**讲左列时右列压暗至 30% 透明度，讲右列时左列压暗**，最后用大小/数量反差道具（如厚钞票 vs 薄钞票）做视觉收口 |

> **全局防疲劳红线**：
> - 任何连续 **B-roll** 段落严禁超过 **18 秒** 不切回 A-roll（否则观众疲劳）；
> - 任何单段全屏 **A-roll** 严禁超过 **8 秒** 不切 B-roll（否则退化成干巴口播）。

---

## 二、跨期共享素材库（Asset Vault）规范：一次生图，长期复用

建议在本地工作区根目录单独建立一个可长期维护（甚至独立建 Git 仓库）的共享素材库目录（默认 `./asset-vault`，也可用 `--vault` 参数指定任意路径）：

```text
asset-vault/
├── manifest.json            # 全库素材索引（Agent 必须先查此表！）
├── host/<ip_name>/          # 虚拟主播长期资产（做一次用 100 期：4 动作 + 4 嘴型 + 眨眼 + 书房底图）
├── props/                   # 写实 3D 透明 PNG 道具（按英文名归档，manifest 中配中文同义标签）
├── broll/                   # 通用情绪氛围空镜 + 程序化旧报纸纹理
└── audio/
    ├── bgm/                 # 常青免版权双模板曲（intro 拨弦 + body 律动）
    └── sfx/                 # 12 个通用拟音 WAV
```

### 强制查重与回写流程
1. **初始化（首次使用运行一次）**：
   ```bash
   python "<SKILL_DIR>/scripts/asset_vault.py" init --vault "<VAULT_DIR>"
   ```
2. **每期拆分完所需道具/空镜关键词后，先查库**：
   ```bash
   python "<SKILL_DIR>/scripts/asset_vault.py" search --vault "<VAULT_DIR>" --keywords "汽车,工厂,4S店,钞票,加班"
   ```
   - **已命中素材**：直接用 `export` 命令复制到当前 Remotion 项目的 `public/assets/`，**零生图耗时**。
   - **未命中素材**：按下方提示词规范拼 2×2 四宫格生成 → 去背抠图 → **立刻运行 `add` 回写入库**，让后续第 2 期、第 10 期直接白嫖：
     ```bash
     python "<SKILL_DIR>/scripts/asset_vault.py" add --vault "<VAULT_DIR>" --category props --file "./new_prop_chip.png" --tags "芯片,半导体,科技,算力"
     ```

---

## 三、标准生图提示词模板（可直接复制给 Google Flow / 即梦 / 豆包 / Flux）

### 1. A-roll 虚拟主播 2×2 四动作图（仅建号首期生成一次！）
> **输入参考图**：用户个人 IP 形象原图（需保持发色、瞳色、画风完全一致）。  
> **红线**：必须要求**纯白 `#FFFFFF` 单色背景、四个象限人物头高与眼高完全一致、嘴部统一保持极简闭嘴细微笑线（严禁张嘴露牙）**。

```text
A clean 2x2 character pose sheet of the exact same anime character from the reference image (keep exact hairstyle, eye colors, face proportion, and crisp dark-brown 2D anime lineart + cel shading), wearing a tailored light khaki casual blazer over a crisp white collared shirt with a tiny black wireless lapel mic clipped on. All four waist-up busts are framed at the EXACT same head scale, eye height, and slight 3/4 camera angle, centered cleanly in each quadrant on a completely flat solid pure white #FFFFFF background, generous white margin around each pose, no grid lines, no dividing lines, no text, no labels, no background shadows. CRITICAL: in all four poses, keep the mouth gently closed in a simple thin dark-brown smile line (no open mouth, no teeth showing). Top-left: friendly relaxed posture with open palm explaining gesture. Top-right: hand resting thoughtfully under chin with confident expression. Bottom-left: raising index finger to emphasize a key point, focused expression. Bottom-right: arms casually crossed over chest with calm knowing expression.
```

### 2. A-roll 同画风 2×2 原生张嘴表情图（严禁用代码手写几何 SVG 嘴！）
> **输入参考图**：将上面生成的第 1 个动作图裁成 1:1 头部特写作为参考图。  
> **原理**：直接让同一生图模型在同一 3/4 脸倾角、同一肤色、同一笔触下画出 4 个说话口型，再用内置脚本按瞳距自动提取并注册到全部 4 个动作上。

```text
Clean 2x2 anime lip-sync expression sheet of the exact same character head from the reference image on solid pure white #FFFFFF background, no borders, no text, no labels. Keep the exact same 3/4 head pose, hair, eyes, nose, skin color, and crisp dark-brown 2D anime lineart in all 4 panels; ONLY change the mouth: Top-left: slightly parted talking mouth following the natural 3/4 smile curve. Top-right: medium open conversational talking mouth with subtle upper white teeth and soft pink tongue. Bottom-left: wider enthusiastic talking 'ah' mouth with crisp upper teeth and warm rose-red interior. Bottom-right: rounded anime 'o' vowel talking mouth. Exact studio anime cel style matching the reference.
```

### 3. A-roll 演播室书房背景（9:16 竖图，一次建库永久复用）
```text
2D Japanese anime background art of an empty warm-dark modern home study room, 9:16 vertical, shallow depth of field bokeh, dark walnut bookshelves, warm glowing amber desk lamp on the left, green indoor plant on the right, cozy cinematic studio lighting harmonizing with dark crimson-black infographics, no people, no characters, no text.
```

### 4. B-roll 写实 3D 微缩道具 2×2 四宫格（⚠️ 黑白底分流红线！）
- **严禁使用绿幕背景**（绿色反光会污染金属/银色汽车/玻璃，抠完必留绿边）！
- **分流规则**：
  - **亮色 / 金属 / 玻璃 / 白纸 / 建筑 / 钞票类道具**（汽车、游艇、工厂、4S 店、收银机、齿轮机械臂、产业园、人民币、手机、芯片）→ **强制使用纯黑 `#000000` 背景**（适配暗黑红晕底板，边缘零白边、零绿边）：
    ```text
    A clean 2x2 grid arrangement of four separate realistic miniature 3D studio product objects on a completely flat solid pure pitch-black #000000 background, generous empty black margin around each object, no grid lines, no borders, no text, no labels. Crisp warm-white studio rim lighting cleanly defining every silhouette, slight 3/4 top-down isometric angle, editorial financial infographic miniature model aesthetic. Top-left: [道具1英文描述]. Top-right: [道具2英文描述]. Bottom-left: [道具3英文描述]. Bottom-right: [道具4英文描述].
    ```
  - **深色 / 皮革 / 木质 / 牛皮纸类道具**（皮钱包、牛皮纸袋、深木商铺、黄铜天平、黑皮箱，主要贴在浅米白纸卡片上）→ **强制使用纯白 `#FFFFFF` 背景**：
    ```text
    A clean 2x2 grid arrangement of four separate realistic miniature 3D studio objects on a completely flat solid pure white #FFFFFF background, generous empty white margin around each object, no grid lines, no borders, no text, no labels, soft minimal contact shadow only. Editorial financial infographic miniature model aesthetic, slight 3/4 angle. Top-left: [道具1]. Top-right: [道具2]. Bottom-left: [道具3]. Bottom-right: [道具4].
    ```

### 5. B-roll 情绪氛围底图（9:16 竖图，每片仅需 1~2 张）
```text
Cinematic editorial film photography, 9:16 vertical framing, [情绪场景描述，如: a tired young office worker sitting at a dimly lit desk surrounded by tall stacks of paper folders, hands resting on forehead / or a relaxed person stretching peacefully by a morning window]. Moody warm-dark vintage film color grading, upper third of the frame naturally dark and uncluttered for bold Chinese headline typography overlay, no text, no watermark.
```

---

## 四、迪士尼动画 12 法则 × Remotion 动效硬规（禁止 PPT 感）

写任何 Remotion 场景代码（`src/scenes/S*.tsx`）前，**必须先阅读 `references/disney_12_principles_remotion.md`**，并强制遵守以下 6 条可检验编码铁律：

1. **禁止线性插值（Slow In & Slow Out）**：所有位移、缩放、镜头推拉必须使用 `MotionPrimitives.tsx` 内的 `EASE.outExpo`、`EASE.camera`、`EASE.outBack` 或 `spring()`，**代码里禁止出现无 `easing` 的生硬位移**。
2. **禁止齐刷刷同时弹出（Follow Through & Overlapping Action）**：同一镜头内的「标题 → 容器框 → 写实道具 → 红色标签 → 虚线箭头」必须使用 `staggerFrame(base, index, 4)` 错开 **3–6 帧** 依次涌现。
3. **强制预备动作 + 挤压拉伸（Anticipation + Squash & Stretch）**：重磅标题砸屏或角色切动作时，必须调用 `squashBounce()`（体积守恒 `scaleX * scaleY ≈ 1`）或 `anticipatePop()`（前 3 帧先微蓄力再弹出）。
4. **虚拟镜头流动代替硬切（CameraWorld + Arcs）**：超过 2 层节点的流程图必须放进 `<CameraWorld>` 跟着口播推进镜头；转移类道具（如税负转移、资金流动）必须使用 `arcPoint()` 沿弧线运动而非直线瞬移。
5. **焦点压暗聚光（Staging）**：双列对比、因果高亮时，当前非主讲区域必须压暗（`dimmed={true}` / `opacity: 0.28` + `brightness(0.65)`），绝不让整屏元素平均争抢注意力。
6. **持续次要生命感（Secondary Action）**：A-roll 角色永远叠加微呼吸（`±4px`）+ 人声驱动点头 + 3.4 秒自然眨眼 + 底部频谱条跳动；B-roll 道具叠 `±4px` 慢浮悬浮，画面绝不完全静止死锁。

---

## 五、完整 5 阶段执行工作流（含 2 个强制人工确认关卡）

### 阶段 1：配音定速 + 声音资产准备（先声后画）
1. 拿到用户文案和配音 MP3/WAV（推荐紧凑节奏：约 `4.2~4.6 字/秒`；若原始配音偏慢，先运行 `scripts/apply_speedup.py` 做 `1.15~1.20x` 保音高提速）。
2. 准备两段免版权商用 BGM（**优先选用 Incompetech / Mixkit / Pixabay 现成纯器乐曲**，比 AI 生成编曲更规整）：
   - `bgm_intro.mp3`：轻快古典拨弦/节奏感开场曲（配 `0–20s` 钩子段，音量 `0.16`）；
   - `bgm_body.mp3`：克制现代律动/纪录片铺底曲（配正片主体，音量 `0.14`）。
3. 运行内置脚本生成 4 个财经特色拟音 WAV（`glitch_hit`, `paper_tear`, `marker_stroke`, `cash_rustle`）+ 旧报纸纹理 `paper_texture.jpg`：
   ```bash
   python "<SKILL_DIR>/scripts/build_sfx.py" --out-dir "./remotion-app/public/audio/sfx"
   python "<SKILL_DIR>/scripts/gen_paper_texture.py" --out "./remotion-app/public/assets/broll/paper_texture.jpg"
   ```
   另从 `@remotion/sfx` 缓存常用拟音（`whoosh`, `whip`, `page-turn`, `switch`, `mouse-click`, `shutter-old`, `dramatic-boomer`, `ding`）。

### 阶段 2：逐句 A/B-roll 分镜 + 查共享素材库 + 补生缺口图
1. 按本文「第一节 A/B-roll 强制切换规则」写出逐秒分镜表（`timeline.ts` 与 `subtitles.ts`，字幕单行强制 **≤ 11 个汉字**，禁止单字孤行换行）。
2. **先查 `asset-vault`**：
   - 若用户 IP 已有 A-roll 资产，直接复用；否则按第三节模板 1/2/3 生成，并运行一键切片+注册脚本：
     ```bash
     python "<SKILL_DIR>/scripts/slice_and_register_host.py" \
       --poses-sheet "./raw/host_4poses_2x2.jpg" \
       --mouths-sheet "./raw/host_4mouths_2x2.jpg" \
       --out-dir "./remotion-app/public/assets/host" \
       --qa-dir "./qa_previews"
     ```
     脚本会自动完成：4 动作无破损白衬衫去背 → 物理擦嘴生成 `*_nomouth.png` → 按瞳距提取 4 态原生嘴型并对齐 3/4 倾角 → 生成头皮保护防遮挡刘海眨眼层 → 输出 `hostPoses.ts` 与 `debug_mouth_matrix.jpg` / `debug_blink_check.jpg`。
   - **【强制停顿关卡 ①】**：若本期是首次构建虚拟主播，必须先请用户查看 `debug_mouth_matrix.jpg` 和 `debug_blink_check.jpg` 确认嘴型贴合度与眨眼无穿帮，通过后再继续。
3. 查询并补生 B-roll 缺口写实道具（2×2 四宫格），使用内置零依赖抠图脚本批量去背并回写入 `asset-vault`：
   ```bash
   python "<SKILL_DIR>/scripts/chroma_cutout.py" "<src_quad.png>" "<dst_prop.png>" --mode auto
   ```

### 阶段 3：提取 30fps 5 态动漫口型包络
```bash
python "<SKILL_DIR>/scripts/extract_lipsync.py" \
  --voice "./remotion-app/public/audio/voice/voice.mp3" \
  --out "./remotion-app/src/data/mouthEnvelope.ts"
```
自动按音量包络 + 频谱质心区分 `0(闭嘴) / 1(微张) / 2(中张) / 3(大张) / 4(圆唇o)` 与点头能量。

### 阶段 4：基于 `templates/remotion-kit` 装配场景 + 抽帧质检（关卡 ②）
1. 拷贝 `<SKILL_DIR>/templates/remotion-kit/` 初始化 Remotion 工程（如本地已装 Chrome，在 `remotion.config.ts` 中指定本地 Chrome 路径以跳过缓慢下载）。
2. 按分镜表编写 `src/scenes/S*.tsx`（复用内置 `CameraWorld`, `DarkGridBackdrop`, `HostPresenter`, `InfographicPrimitives`, `Typography`, `MotionPrimitives`）。
3. 先跑 `npx tsc --noEmit`，再抽取 **4–6 张关键静帧**（含至少 1 张 A-roll 口播帧、1 张圆形 PiP 帧、2 张核心信息图帧）发给用户检查。
4. **【强制停顿关卡 ②】**：确认文字无截断、嘴型贴合、道具边缘干净后，再启动完整渲染。

### 阶段 5：完整渲染与成品抽检
```bash
npx remotion render src/index.ts MainComposition "./output_final.mp4" --codec=h264 --crf=18 --concurrency=4
```
渲染完成后必须用 `ffprobe` 校验音视频流、时长与码率，并用 `ffmpeg` 抽取 12 帧总览拼图和 2 段混音音频自检无黑帧、无爆音后交付用户。

---

## 六、环境依赖
- **Node.js 18+** & **Remotion 4.x**（`remotion`, `@remotion/cli`, `@remotion/media`, `@remotion/sfx`）+ 本地 Chrome/Chromium
- **Python 3.9+**：`pip install pillow numpy scipy`
- **FFmpeg / FFprobe**（已加入系统 PATH）
- **中文字体**：在 `public/fonts/` 放入开源字体 `NotoSerifSC-VF.ttf`（思源宋体可变版）与 `NotoSansSC-VF.ttf`（思源黑体可变版）
