# Ember 27 · 运动员屈肘与衣袖变形

打开 Reference/main.blend，使用 CAM_01_Hero 播放 1–61 帧，24 fps，默认第 31 帧。切换 Front、Profile、Face、Elbow 四台辅助相机核对比例、表情和手臂。角色 43 骨，Athlete_Rig 驱动分件衣服和身体，Head 的 smile、blink 控制表情。两张贴图已内嵌，台座保留几何节点。动作使用动画曲线和形态键，无布料模拟或缓存依赖。主要动作是 ElbowFlexion_Check，备用动作为 Sprint_Cycle。五视图和 [动作演示](Evidence/Flex.mp4) 见 Evidence。

## 拆题与复验

在副本上把双肘从自然位带至第 31 帧目标姿态，保持至第 43 帧。左肘目标 113.08°，右肘目标 122.92°，容差各 1°。以 Forearm 尾端作腕部标记，保持服饰无新增穿插。第 61 帧后回到第 1 帧核对腕部位置，误差不超过 0.1 mm。重开原件恢复初始状态。仅抬腕而肘部角度仍接近 6° 的结果不通过。

在 Reference 目录对新的工作副本执行下列命令，JSON 输出会刷新。
~~~sh
blender -b --factory-startup --disable-autoexec main.blend --python-exit-code 7 --python wrist.py -- test
blender -b --factory-startup --disable-autoexec --python-exit-code 7 --python check.py
~~~

[wrist.json](Reference/wrist.json) 记录上臂姿态、腕点、屈肘角、恢复以及组合测试。第 31 帧同时设置微笑 0.65、眨眼 0.75，表情形态键响应，左腕位移小于 0.1 mm。 [check.json](Reference/check.json) 记录 61 帧的衣物与身体交叠测试，以及第 1、16、31、43、61 帧的渲染细分复测。所测部件交叠面片对为零。仅检查默认动作，不推断所有服装自交、头发或手指接触。

## 文件与版本

[原始要求](Input/Original.md) 单独存放。Reference 为 5.0.0 版本答案和复测脚本，Evidence 为配套预览。素材原稿与 Cycles 预览由协作项目在 Blender 4.5.3 制作，本版在 Blender 5.0.0 中另存并从新进程复验。预览沿用原始画面，测量以本版 JSON 为准。来源及授权见 [逐文件表](SOURCES.csv) 和 [使用范围](RIGHTS.md)。
