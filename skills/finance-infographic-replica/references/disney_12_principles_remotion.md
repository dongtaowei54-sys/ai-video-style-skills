# 迪士尼动画 12 法则 × Remotion 财经信息图动效速查手册

> **写给本地 Agent（含国产大模型）的硬性编码指南**：  
> 为什么代码生成的视频常常看着像“点鼠标翻 PPT”？因为默认 `interpolate(frame, [0, 15], [0, 1])` 是僵硬的匀速运动，且所有元素同帧齐刷刷弹出。  
> 下表把迪士尼动画 12 法则里最适合信息图与 2D 口播的 **8 条核心法则**，直接翻译为 `MotionPrimitives.tsx` 里可直接调用的函数和具体参数。

---

## 一、PPT 感反面教材 vs 电影级丝滑正例

| 维度 | ❌ PPT 感反面教材（严禁出现） | ✅ 电影级丝滑正例（必须执行） |
| :--- | :--- | :--- |
| **入场节奏** | 标题、卡片、道具、标签全都在 `frame = 0` 同时淡入 | 卡片 `f+0` → 道具 `f+4` → 红标签 `f+8` → 虚线箭头 `f+11` 错峰涌现（**重叠动作**） |
| **速度曲线** | 匀速线性移动 `interpolate(f, [0, 20], [200, 0])` | `easeVal(f, 0, 20, 200, 0, EASE.outExpo)` 快起慢刹 + 尾端微缓冲（**缓入缓出**） |
| **转场方式** | 整页突然消失，下一页突然出现 | 用 `<CameraWorld>` 推拉摇移到画布下一块区域，或同元素缩放位移变形（**连贯演出**） |
| **转移路径** | 红色标签从左上角沿直线僵硬滑到右下角 | 使用 `arcPoint(t, p0, ctrl, p1)` 沿抛物弧线滑落 + 轻微倾角随动（**弧线运动**） |
| **道具与人物** | 出现后就一动不动僵成 JPG 死图 | 人物持续呼吸 + 随音量微点头 + 3.4s 眨眼；道具叠 `±4px` 慢浮悬浮（**次要动作**） |
| **双栏对比** | 左右两边一直同样亮，观众不知道该看哪边 | 讲左时右列压暗 `opacity: 0.28, brightness(0.65)`，讲右时反转聚光（**演出布局**） |

---

## 二、8 条核心法则 → Remotion 代码与参数速查表

### 1. 挤压与拉伸（Squash & Stretch）
- **适用场景**：A-roll 虚拟主播切换手势动作、重磅红色标签弹出、公告卡片砸入。
- **核心原理**：保持视觉面积守恒（`scaleX * scaleY ≈ 1`）——压扁时微宽、拉高时微窄，瞬间产生 Q 弹物理惯性。
- **直接调用**：
  ```tsx
  const { scaleX, scaleY, offsetY } = squashBounce(sinceSwitch, fps, 0.045);
  // 作用在 transform: `translateY(${offsetY}px) scale(${scaleX}, ${scaleY})`
  ```

### 2. 预备动作（Anticipation）
- **适用场景**：金句大字砸屏（如《重大转变》）、道具飞入、箭头冲出。
- **核心原理**：发力前给 **3–4 帧反向蓄力**（先微缩 `0.94` 或反方向退 `10px`，再猛冲到目标值 `1.04 → 1.0`）。
- **直接调用**：
  ```tsx
  const scale = anticipatePop(localFrame, 16); // f=0..3 微蓄力，f=4..11 猛弹过冲，f=12..16 稳落 1.0
  ```

### 3. 演出布局 / 焦点引导（Staging）
- **适用场景**：双列对比（广东造 vs 浙江买）、全屏主讲背景、流程图高亮当前节点。
- **硬参数**：
  - 当前焦点：`opacity: 1`，叠加柔和红光晕 `drop-shadow(0 0 22px rgba(210, 28, 36, 0.36))`；
  - 非焦点陪衬：`opacity: 0.28`，`filter: 'grayscale(0.45) brightness(0.65)'`；
  - 演播室书房背景：强制加浅景深虚化 `filter: 'brightness(0.82) contrast(1.06) blur(3.5px)'`，让前景 2D 角色跳出来。

### 4. 跟随与重叠动作（Follow Through & Overlapping Action）
- **适用场景**：任何包含 2 个以上元素的组合卡片（卡片底板 + 道具 + 文字标签 + 连接线）。
- **硬参数**：使用 `staggerFrame(baseFrame, index, step = 4)`，相邻层级延迟 `3–5 帧`，绝不同帧齐刷刷出现。

### 5. 缓入缓出（Slow In & Slow Out）
- **适用场景**：一切移动、缩放、推拉镜头、旋转。
- **内置曲线选择指南**：
  - `EASE.outExpo`：元素入场、卡片滑入（凌厉起步、丝滑慢刹，最常用）；
  - `EASE.inOutExpo`：横推转场、翻页甩镜（中段极速配合 `whipBlur()` 动态模糊）；
  - `EASE.camera`：`<CameraWorld>` 虚拟摄像机跟焦推拉（平滑稳重不晕镜头）；
  - `EASE.outBack`：印章、红标、价格/数据弹窗（带 5% 轻回弹活力）。

### 6. 弧线运动（Arcs）
- **适用场景**：环节转移标签（生产 → 零售）、车辆飘移入场、钞票堆叠落位。
- **直接调用**：
  ```tsx
  const pt = arcPoint(t, { x: 260, y: 680 }, { x: 540, y: 520 }, { x: 800, y: 920 });
  // pt = { x, y, angleDeg } 沿二次贝塞尔弧线平滑移动并自动计算切线微倾角
  ```

### 7. 次要动作（Secondary Action）
- **适用场景**：避免静态画面像“死图”。
- **硬参数**：
  - 虚拟主播呼吸：`Math.sin(globalFrame * 0.075) * 4.5`（px）；
  - 人声能量点头：`energy * Math.sin(globalFrame * 0.42) * 5.2`（px）；
  - 自然眨眼：每 `~103 帧（3.4 秒）` 触发 `4 帧` 防遮挡刘海闭眼层；
  - 写实 3D 道具悬停：`Math.sin(frame * 0.08 + seed) * 4.5`（px）；
  - 背景暗红光晕慢漂：`dx = Math.sin(frame * 0.025) * 4%`。

### 8. 节奏与物理质感分级（Timing & Solid Weight）
- **不同重量物体的 `spring` 推荐配置**（直接导入 `SPRING_PRESETS`）：
  - `SPRING_PRESETS.snappyTag`（红标签 / 轻量贴纸）：`{ damping: 13, stiffness: 230, mass: 0.55 }`
  - `SPRING_PRESETS.card`（纸纹卡片 / 写实道具）：`{ damping: 14, stiffness: 185, mass: 0.72 }`
  - `SPRING_PRESETS.heavyTitle`（公告公文 / 金色重磅大字）：`{ damping: 18, stiffness: 145, mass: 0.95 }`
  - `SPRING_PRESETS.hostSwitch`（虚拟主播切换动作）：`{ damping: 12, stiffness: 260, mass: 0.55 }`
- **极速甩镜模糊**：凡是 8–14 帧内跨半屏以上的快速位移，必须叠加 `filter: blur(${whipBlur(f, f0, f1, 8)}px)` 消除频闪锯齿。
