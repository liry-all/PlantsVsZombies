# 草坪守卫：横向塔防原型

这是一个使用 Python + Pygame 编写、可离线运行的 Windows 横向塔防游戏。它实现了“选择植物卡牌 → 点击 5×9 草坪种植 → 攻击和收集阳光 → 波次结算”的核心流程，并提供 3 个递增难度关卡。

当前工程包含 89 种植物、49 种僵尸、开局选卡、僵尸图鉴、主菜单、关卡选择、设置、可缩放窗口、阳光生产和收集、卡牌冷却、铲除、暂停、重开以及胜利/失败结算。选卡界面按 18 张一页分页显示全部植物。运行时读取 `assets/runtime` 中的单帧 PNG 和预先导出的僵尸动作帧；动作图按帧裁剪，缺少素材时自动回退到静态图片或 Pygame 占位图形。

## 运行

在安装了 Python 3.10 或更高版本的 Windows 电脑上执行：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

进入关卡后，先从全部 89 种植物中选择 **1～8 张**出战卡牌。默认预选推荐阵容；点击植物添加/移除，也可点击下方已选卡槽移除，或点“清空”重新搭配。选卡界面顶部的上一页/下一页按钮用于浏览全部卡牌。悬停查看植物说明；点击“开始战斗”或按 `Enter` 开始。选卡期间波次和阳光计时尚未开始。

鼠标点击卡牌后点击草坪种植；每次成功种植后自动取消选中，需要重新点击卡牌。点击掉落的阳光收集资源，每个阳光价值 100。快捷键为 `P` 暂停/继续、`R` 按当前阵容重开、`S` 铲子、`Esc` 返回菜单、`1`-`8` 按出战卡槽顺序选择植物。暂停期间无法种植、铲除或收集阳光。结算界面可“重新挑战”“返回菜单”或“重新选卡”。

## 植物与能力

所有 71 种新增植物均已接入用户提供的 plant1/plant2 本地 PAM 和 PNG 图集重组出的角色素材；卡牌、种植预览和草坪角色共用单独 PNG，不会显示整张图集。玩法数值是本项目的可调整配置，并非从安卓程序完整恢复的原版数值。

| 植物 | 阳光 | 当前能力 |
| --- | ---: | --- |
| 向日葵 | 50 | 每 7 秒生产一个价值 100 的阳光 |
| 豌豆射手 | 100 | 单行直射，每发 20 伤害 |
| 坚果 | 50 | 420 生命，阻挡敌人 |
| 樱桃炸弹 | 150 | 1 秒引信，3×3 格内各造成 120 伤害 |
| 双发射手 | 200 | 每轮两发，两发间隔 0.16 秒 |
| 高坚果 | 125 | 900 生命，阻挡敌人 |
| 寒冰射手 | 175 | 每发 20 伤害，减速 50%，持续 4 秒 |
| 土豆地雷 | 25 | 准备 8 秒后接触触发，本行近距离 400 伤害 |
| 地刺 | 100 | 对踩过的敌人每 0.8 秒造成 18 伤害，不阻挡、不被啃咬 |
| 三线射手 | 300 | 同时攻击本行及上下相邻行；边缘自动裁剪 |
| 卷心菜投手 | 100 | 抛物线攻击本行目标，40 伤害 |
| 菜问 | 150 | 本行前后近距离挥拳，每 0.38 秒造成 18 伤害 |
| 火龙草 | 150 | 前方两格、覆盖三行的区域伤害，每轮 32 |
| 回旋镖射手 | 175 | 穿透本行敌人，往返各命中一次，每次 20 伤害 |
| 西瓜投手 | 300 | 抛射，直接伤害 80，落点周围三行溅射 40 |
| 冰西瓜 | 450 | 西瓜范围伤害，并使直接/溅射命中敌人减速 4 秒 |
| 闪电芦苇 | 125 | 从前方邻近三行选择目标，向附近敌人连锁，最多 3 只，每只 22 伤害 |
| 窝瓜 | 50 | 发现本行附近敌人后跃起，0.65 秒后落地，对落点附近造成 500 伤害并消失 |

减速同时影响移动、行走/啃咬动作和攻击频率；重复命中刷新持续时间，不叠加减速倍率。投射物使用扫掠碰撞，回旋镖按僵尸唯一标识记录每程命中，范围伤害过滤已死亡目标，死亡奖励统一发放一次。攻击有发射、挥拳、喷火、闪电、落点和受伤反馈；地雷显示准备倒计时，窝瓜显示跃起轨迹。

樱桃炸弹种下 1 秒后爆炸，对以自身格子为中心的 3×3 区域内所有敌人各造成 120 点伤害，包含相邻行；草坪边缘自动裁剪范围，爆炸时显示短暂的橙色范围和扩散光圈。

种植后的植物以图像可见底部中央为支点轻微左右摇摆，各类型的幅度、速度及各格子的节奏有所区别，暂停时停止摇摆。这是在单帧素材上添加的程序动画。

植物会间隔约 3～5 秒短暂眨眼，各株时间错开，并随摇摆一起运动。向日葵、豌豆射手和坚果使用本地素材中的闭眼部件，樱桃炸弹对眼睛图层做收合处理，并在引爆前安排首次眨眼。闭眼帧为 `assets/runtime/plant_*_blink.png`，重新生成角色素材时会一起导出。

新增植物沿用根部摇摆和攻击姿态反馈；闭眼变体仅对独立眼睛图层做收合，眼睛集成在整张部件中的植物保留原图。当前植物没有完整播放安卓 PAM 的所有攻击时间轴；僵尸继续播放已导出的真实行走和啃咬时间轴。

原有僵尸使用本地 PAM 的行走/攻击动作，新增世界僵尸使用 PAM 合成的静态首帧并共享基础状态机；巨人、公牛、太阳神、船长、加农炮、淘金和墓碑召唤者额外播放特殊动作。步伐按实际移动距离推进，接触植物后停步并攻击，恢复移动后继续行走；暂停时动作停止。每种角色的动作和装备变体共用坐标原点和脚底基准。普通与快速僵尸保留完整行走/啃咬帧，其余动作预采样 8～12 帧，以控制运行时体积。

僵尸血量降至 30%（含）时掉落前臂和手掌，留下骨茬；低于 10% 时掉落头部（恰好 10% 不触发）。身体切换为相应的残缺动作帧，脱落部件从当前姿势的位置飞出、翻转落地并淡出，每个部件仅触发一次。一击击杀也会显示部件掉落，最后一只敌人死亡后会等待掉落效果结束再结算。阈值统一配置在 `constants.py`。

上述阈值继续用于新增僵尸。机器、动物和已抛出骑手的公牛仅处理模型中实际存在的可拆部件，不生成虚构的人体部件。路障、铁桶、石棺及骆驼木牌破坏后独立掉落；装备状态与断臂/掉头状态可组合。

## 僵尸与关卡

菜单点击“僵尸图鉴”可查看全部 49 种僵尸的素材、生命、速度、能力及应对方式。以下是当前 Python 实现规则，数值可在 `constants.py` 调整，不代表安卓游戏的完整数值或全部机制。

| 类型 | 生命 | 当前能力 |
| --- | ---: | --- |
| 普通 | 150 | 基础移动和啃咬 |
| 快速 | 90 | 小鬼外观，移动和攻击较快 |
| 路障 | 280 | 130 点路障护甲，按损伤切换外观 |
| 铁桶 | 350 | 200 点真实铁桶护甲，逐步破损并掉落 |
| 旗帜 | 170 | 携旗前进，速度略高 |
| 太阳神 | 200 | 每 4 秒吸走附近一个掉落阳光，消灭后返还 |
| 探险家 | 210 | 火把瞬间烧毁接触植物；寒冰可熄灭，随后普通啃咬 |
| 法老 | 600 | 石棺护甲 400，破棺后移速为原来的 2.2 倍 |
| 滚桶 | 300 | 桶额外承受 180 伤害，阻挡正面直射；破桶后释放两只小鬼 |
| 铲子 | 250 | 完整铲子挡住正面豌豆；投射、范围和背后攻击可穿过防御 |
| 巨人 | 1100 | 蓄力重击 300；半血时向后排投掷一只小鬼 |
| 海盗船长 | 240 | 放出 60 生命的鹦鹉搬走植物；途中击落可救回植物 |
| 海盗加农炮 | 420 | 停驻后发射小鬼，最多三次，随后向左进攻 |
| 淘金 | 190 | 6 秒后跳至后排，落地后向右进攻；寒冰可在起跳前熄灭引信 |
| 骆驼 | 260/只 | 头、驼峰、尾三只成组，木牌护甲 110 |
| 公牛骑士 | 500 | 受伤后冲锋；65% 生命时抛出使用牛仔素材的骑手，地刺可停止冲锋 |
| 墓碑召唤者 | 350 | 定期在前方空格召唤墓碑，最多同时六块 |

鹦鹉可被直射、投射和范围攻击命中。若其携带植物时被消灭或船长死亡，植物返回原格；原格已被占用则返还一半种植费用。鹦鹉返回船长后，被搬走的植物消失。

墓碑占用格子并阻挡直射，可以用子弹击碎，也可以用铲子直接清除。墓碑本身不阻止胜利结算。飞行中的小鬼不受地刺、地雷或拳击伤害；降落后加入普通战斗。所有召唤物统一参与清理和胜负判断，死亡奖励只结算一次。

墓碑现使用本地埃及墓碑原型，包含完整与四级破损外观，按 80%、60%、40%、20% 血量切换，并显示受击闪亮。所有状态使用同一画布和脚底位置，破损后的变矮效果保留。重建素材可执行 `python tools/build_tombstone_sprites.py`（需要本地埃及图集、PAM 和 Pillow）；游戏直接读取 `assets/runtime/tombstone_*.png`，无需原始资源。

发射小鬼的最近落点为从左侧数第三列：巨人和公牛骑手落在同一行第三列，加农炮三次依次落在同一行第三、第四、第五列。飞行时间为 1.2 秒，实际飞行距离随发射者的位置变化。

第一关加入路障、旗帜和骆驼；第二关引入太阳神、探险家、法老、滚桶、铲子和墓碑；第三关包含全部 49 种。波次按配置轮换类型，保证每种都实际出场，行号由固定种子的随机数决定。“每波组数”不含额外召唤物，骆驼每组为三只。

中文界面使用明确的 CJK 字体文件加载顺序：项目内 `assets/fonts`，然后 Windows 的 `msyh.ttc`、`simhei.ttf`、`Deng.ttf` 和 `NotoSansSC-VF.ttf`。这样不会因为 Arial 不支持中文而显示方框；如果是精简版 Windows，请安装任意可用的中文字体后再运行。

## 导出并替换素材

项目中的 `com.popcap.pvz2cthduc\files` 是手机安装目录的资源副本。批量导出植物、僵尸、界面和三个世界背景：

```powershell
powershell -ExecutionPolicy Bypass -File tools\extract_pvz2_assets.ps1
```

`plant1.rsb.smf` 约 557 MB，默认跳过以便快速完成；需要完整导出时追加 `-IncludePlant1`。

脚本调用 PopStudio 6.2（Apache-2.0，<https://github.com/PopGameTool/PopStudio>）处理 `.rsb.smf`。已经导出的图集位于 `assets\pvz2_extracted\plants`、`zombies`、`ui` 和 `backgrounds`。其中 `ATLASES/*.PNG` 是多个动画部件的组合图，不能直接当作角色。基础角色图只从 `assets\runtime` 读取已经裁剪好的单帧 PNG，且超过 512×512 的疑似图集会被拒绝；僵尸动作图由专门的动画加载器按元数据逐帧裁剪。游戏不会在运行时直接打开 APK、SMF 或 RSB 文件。

这些导出的图像属于原游戏资源，仅用于本地参考和个人测试。对外发布源码、exe 或素材包前，请替换成原创或已获授权的素材；音效接口默认静音，不包含原游戏音乐。

如果要重新生成当前运行时角色和 HUD 图标：

```powershell
powershell -ExecutionPolicy Bypass -File tools\build_runtime_sprites.ps1
powershell -ExecutionPolicy Bypass -File tools\build_runtime_sprites.ps1 -Mode zombies -ExtractedRoot .\com.popcap.pvz2cthduc\files\zombie1.rsb_unpack
powershell -ExecutionPolicy Bypass -File tools\build_ui_icons.ps1
python tools\build_plant_sprites.py
```

`build_ui_icons.ps1` 需要先把 `uicommon.rsb.smf` 解包，并将 `RESOURCESUICOMMON.RTON` 解码为同目录下的 `RESOURCESUICOMMON.json`；当前工程已经包含这些中间文件和三个已解码的 HUD 图集 PNG。

`build_plant_sprites.py` 使用本地 PopStudio 控制台将 plant1/plant2 中的 85 个 PAM（14 个原有扩展植物和 71 个新增植物）转成 JSON，再按资源索引、父子层级、注册点、颜色和透明度合成默认外观；基础四种植物仍由基础素材导出流程提供。土豆地雷先顺序应用主时间轴增量，找到 `idle` 状态，并额外导出未武装外观。输出 `plant_*.png`、`plant_*_blink.png`、`plant_potatomine_unarmed.png` 及 `extra_plants.json`。仅重新导出时需要安装 Pillow；游戏直接使用现成 PNG，依赖仍只有 Pygame。

2026-12-31 已修复角色重组错误：早期脚本将 PAM 子动画引用误当成图片索引，并遗漏图片的注册点变换，导致取错部件、器官错位及装饰叠加。现在按嵌套层级合成默认外观，正确继承变换、颜色和透明度，并隐藏可选饰品及异常状态。卡牌、草坪和种植预览使用同一套修正后的角色图，正常角色以不透明颜色绘制。植物通过 `idle` 首帧和闭眼变体实现程序摇摆、眨眼。

重新导出全部僵尸、护甲及特殊动作（仅导出工具需要 Pillow，游戏运行无需 Pillow）：

```powershell
python -m pip install Pillow
python tools/build_zombie_roster.py
python tools/verify_zombie_roster.py
python tools/verify_zombie_animation.py
python tools/verify_zombie_damage.py
```

导出器顺序应用 PAM 的新增、移除和变换增量，保留未变化的身体部件，递归合成关节并过滤定位辅助层。输出位于 `assets/runtime/animations/zombie_*/`，包含共用原点的 `walk.png`、`eat.png` 和 `animation.json`，以及 `_no_arm`、`_headless`、`_arm`、`_head` 对应的残缺身体和脱落部件变体；已有这些输出时，直接启动游戏即可。

`zombie_roster.json` 记录全部源 PAM 及装备变体。`_damaged` / `_heavy` / `_bare` 分别对应破损、严重破损及卸甲，`_unlit` 为熄火，`_empty` 为抛出小鬼或放飞鹦鹉后的身体。`ability.png` 为特殊动作，巨人另有 `smash.png`，公牛另有 `run.png`。辅助目录 `zombie_parrot`、`zombie_barrel_object`、`zombie_bull_rider` 提供飞鸟、木桶和牛仔骑手。仅重导出某些类型可使用 `--only cone tank`；旧 `build_zombie_animations.py` 入口也已转接完整导出器，避免覆盖成旧的假铁桶外观。

离屏验证及截图：

```powershell
python tools\verify_runtime_assets.py
```

脚本会检查 138 张主要角色图（89 植物、49 僵尸）、4 张 HUD 图片的加载，以及选择卡牌、扣除阳光、占用格子和冷却限制，并生成 `artifacts/asset_review/all_plants.png`、`artifacts/asset_review/expanded_battle.png`。

`python tools/verify_zombie_roster.py` 检查新增僵尸的全部装备/伤残动作、护甲外观、血量阈值、偷阳光返还、挡伤方向、破桶召唤、寒冰灭火、淘金跳跃反向进攻、巨人重击/投掷、公牛冲锋/骑手、加农炮有限召唤、鹦鹉拦截救回植物、墓碑占格/清除、三关类型覆盖、暂停重开和结算，并生成 `zombie_roster.png` 和 `zombie_roster_battle.png`。原动画/掉落验证器保留普通和快速僵尸的完整逐帧回归检查，其余类型由新增验证器覆盖。

新增植物和开局选卡的集成验证：

```powershell
python tools\verify_plant_roster.py
```

该验证覆盖 89 种植物的卡牌与种植、分页选卡数量限制/移除/确认、资源和冷却、暂停/重开、缩放鼠标坐标、范围/投射/减速/生产等植物能力，以及三关完整自然刷怪后的胜利结算、失败和重新选卡流程。关卡测试使用预先部署的固定防线，属于离屏集成验证，不代表完整的经济平衡或人工试玩。输出 `artifacts/asset_review/seed_selection.png`、`all_plants.png`、`expanded_battle.png`。本机使用 Anaconda Python 3.9.18 + Pygame 2.6.1 验证。

## 打包 Windows exe

```powershell
python -m pip install pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name LawnGuardian --add-data "assets/runtime;assets/runtime" main.py
```

也可以双击 `build_windows.bat`。输出文件是 `dist\LawnGuardian.exe`；仅打包 `assets/runtime` 中实际使用的 PNG 和动作帧，避免把数 GB 的 APK/RSB 参考素材放进 exe。中文使用 Windows 系统字体；若要携带项目中的字体，可在上述命令中追加 `--add-data "assets/fonts;assets/fonts"`（该目录存在时）。

## 目录

```text
main.py                        程序入口
game.py                        菜单、输入、游戏循环和绘制
selection.py                   开局选卡、卡槽及植物说明
combat.py                      植物能力、投射物和伤害规则
enemies.py                     僵尸状态机、护盾、召唤和鹦鹉
bestiary.py                    可分页点击的 49 种僵尸图鉴
models.py                      植物、僵尸、阳光和子弹数据模型
animation.py                   僵尸动作帧加载、缓存和播放
constants.py                   关卡、植物和僵尸配置
assets.py                      PNG 资源加载和缓存
assets/pvz2_extracted/         PopStudio 导出的本地参考素材
tools/extract_pvz2_assets.ps1  资源批量导出脚本
tools/build_plant_sprites.py   89 种植物的 PAM 重组导出
tools/verify_plant_roster.py   选卡、能力和三关集成验证
tools/build_zombie_roster.py  全部僵尸、装备与动作导出
tools/verify_zombie_roster.py 新增僵尸专项集成验证
requirements.txt               Python 依赖
build_windows.bat              Windows 打包脚本
```
