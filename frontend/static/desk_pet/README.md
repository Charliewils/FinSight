# 桌宠自定义立绘（可选）
#
# 默认使用原创 Q 版「Anya」。若你有**已获授权**的素材，可把透明底 PNG 放到本目录：
#
# 基础表情（已支持）：
#   idle.png        待机
#   thinking.png    思考 / 调用工具中
#   happy.png       回答完成、心情不错
#   curious.png     查新闻等好奇场景
#   confused.png    出错 / 没查到数据
#   blink.png       眨眼（可选；没有则眨眼时用 idle）
#
# 拓展情绪（新增，全部可选，缺失会自动回退到 idle）：
#   sleeping.png    长时间无操作时睡觉（前端约 90 秒无交互后自动触发）
#   surprised.png   收到通知 / 风险预警提醒时短暂展示
#   excited.png     一次问答里连续调用 ≥2 个工具都成功，视为完成复杂任务
#   waving.png      每个浏览器会话首次打开页面时打招呼
#   typing.png      收到 LLM 流式 token、正在“打字”生成回答时
#   loading.png     长时间等待时的循环动画；若提供多帧会自动轮播（见下）
#
# 多帧 loading 动画：
#   若要做成真正的循环动画，把帧图命名为 loading_1.png、loading_2.png … loading_8.png
#   （最多 8 帧，从 1 开始连续编号，中间不能断号），前端会按约 220ms/帧自动轮播；
#   只提供单张 loading.png 时则展示静态图。
#
# 建议尺寸：256×256 或 512×512，正方形，透明背景。
# 角色主体请尽量铺满画布（四周留白别差太多），否则 sleeping 等「趴着」的图会显得比 idle 小。
# 若各表情主体大小不一致，可先把原图放进本目录后运行：
#   .venv/bin/python scripts/panel/normalize_desk_pet_sprites.py
# （会把原图备份到 _raw_original/，再按主体连通域统一缩放到同尺寸。）
# 放好后刷新页面；存在 idle.png 时会自动改用图片立绘（其余表情缺失会回退到 idle.png）。
#
# 注意：请勿放入未经授权的《间谍过家家》等版权角色官方图。
