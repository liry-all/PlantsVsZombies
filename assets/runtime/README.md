# 运行时资源

这里放已经从图集裁剪出的单个 PNG 帧。角色文件包括 `plant_sunflower.png`、`zombie_normal.png` 等；`sun_icon.png`、`shovel_icon.png` 和 `pause_icon.png` 是从 `uicommon.rsb.smf` 的 HUD 图集裁剪出的界面图标。

现有 89 种植物及 49 种僵尸。植物由 `python tools/build_plant_sprites.py` 导出；脚本按本地 `plant1.rsb_unpack` 和 `plant2.rsb_unpack` 中的 PAM、资源坐标逐层合成，不直接显示图集。导出工具需要 Pillow，运行游戏只需要 Pygame。

`extra_plants.json` 记录 85 个 PAM 植物的源名称、裁剪区域和合成部件数；连同基础四种植物共 89 种可选卡牌。`plant_potatomine_unarmed.png` 与武装外观共用裁剪范围，准备阶段不会切换位置。新增闭眼变体只处理独立眼睛图层，不改动其他部件；无独立眼睛的部件保留原图。摇摆、攻击反馈、范围伤害、减速、生产、闪电和抛射轨迹由游戏逻辑驱动，未声称恢复所有安卓攻击时间轴。

寒冰射手的 `snowpea_crystalgroup` 是默认外观中的头后冰晶叶片，必须保留。导出器只按确切名称隐藏坚果的可选水晶状态，不再按 `crystal` 子串统一隐藏，以免误删正常身体部件。寒冰射手的睁眼和闭眼图已一并重新导出。

`assets/pvz2_extracted/**/ATLASES/*.PNG` 是图集，包含多个动画部件，不能直接作为植物或僵尸绘制。没有对应单帧文件时，游戏会使用 Pygame 占位图形；这样不会把组合图错误地显示在角色格子中。

角色由 RTON 中的 atlas 坐标和 PAM 的 `idle` 首帧重组，并自动裁剪透明边界。HUD 图标使用 `tools/build_ui_icons.ps1` 按 RTON 坐标裁剪，运行时不会读取 APK、RSB 或 SMF。

2026-12-31 修正：PAM 条目中 `sprite=true` 时，`resource` 引用的是 `pam.sprite` 子动画，而不是 `pam.image` 图片。导出脚本现已递归解析子动画，依次合成图片自身及各父级的变换，并继承颜色、透明度及绘制顺序；每个分支独立复制颜色，避免阴影色污染其他部件。

当前输出使用无装饰的默认外观：隐藏 `custom_*` / `_custom*` 饰品层，以及坚果的护甲、水晶状态层；普通埃及僵尸隐藏两种护甲和黄油状态。原 Android 游戏由程序选择这些可选层，仅凭 PAM 同时绘制所有部件会出现多套饰品、装备叠加。

根目录中的角色图片是静态首帧，`build_runtime_sprites.ps1` 对非零子动画帧请求会明确报错，避免把变化帧误当成完整角色。可运行 `python tools/verify_runtime_assets.py` 检查素材加载、种植操作，并在 `artifacts/asset_review` 生成植物预览和游戏画面截图。

`plant_*_blink.png` 是与原首帧尺寸一致的闭眼变体。向日葵、豌豆射手和坚果替换为原素材的闭眼部件并对齐眼睛中心；樱桃炸弹仅压扁眼睛图层。游戏按植物生存时间混合睁眼/闭眼帧，再以根部为支点摇摆；卡牌继续使用睁眼首帧。运行 `tools/build_runtime_sprites.ps1` 会同时生成这四张变体。

`animations/zombie_*/` 存放原有僵尸及辅助角色的动作，由 `python tools/build_zombie_roster.py` 从本地 PAM 生成（导出时需要 Pillow）。新增世界僵尸同时生成 `zombie_*.png` 真实静态首帧，运行时共享基础移动、攻击和伤残状态机。每张动作图包含多个帧，游戏通过专门的动画加载器逐帧裁剪播放。每种角色的所有帧共用裁剪区域和脚底基准；行走按实际移动距离推进，啃咬按战斗时间播放。定位辅助层 `ground_swatch*`、可选饰品和黄油状态不参与合成。路障和铁桶分别选择真实 armor1 / armor2 层，不同时显示。用 `python tools/verify_zombie_roster.py` 检查全阵容，旧动画验证器继续检查原普通/快速僵尸的逐帧行为。

`zombie_roster.json` 记录源 PAM、装备模式。`_damaged`、`_heavy`、`_bare` 对应破损/重损/破甲；`_unlit` 对应熄灭火把或引信，`_empty` 对应巨人/公牛投掷后及船长放飞后的外观。骆驼有头/驼峰/尾三块木牌。装备模式可与伤残模式组合，例如 `walk_no_arm_bare.png`，保持脚底原点不变。特殊动作使用 `ability.png`，巨人有 `smash.png`，公牛有 `run.png`。辅助角色为鹦鹉、木桶和牛仔骑手；辅助角色不计入图鉴的 49 种类型。

`tombstone_0.png` 至 `tombstone_4.png` 为埃及墓碑的完整及四级破损外观，来自本地 `EGYPT_GRAVESTONE_1200_00.PNG` 和 `TOMBSTONE_EGYPT_HIEROGLYPH.PAM`。背景资源没有解码后的图集坐标索引，因此导出器使用按 PAM 图片尺寸和实际图集核对的区域，再应用 PAM 注册点和每级状态的位置；具体区域写入 `tombstone.json`。所有状态共用 121×151 画布，破损后保留原有高度变化和脚底位置，不单独拉伸。运行 `python tools/build_tombstone_sprites.py` 可重建，不生成 `.log` / `.err`；运行游戏只需这些 PNG。生命在 80%、60%、40%、20% 时逐级切换，并有受击闪亮反馈。原占格、挡弹和铲除逻辑不变；图片缺失时保留占位绘制。

每组动作另有 `_no_arm`（断臂身体）、`_headless`（断臂无头身体）、`_arm`（前臂、手掌及上臂表层）、`_head`（头部、下颌及头饰）四种变体。它们通过原分层重新合成，共用同一帧原点；身体移除部件后会显露其后的衣服、骨茬。掉落效果采样命中时的部件帧，随后独立运动。运行 `python tools/verify_zombie_damage.py` 可验证 30% 断臂、严格低于 10% 掉头、阈值不重复触发及子弹/炸弹/死亡结算。
