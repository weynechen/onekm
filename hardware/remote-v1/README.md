# OneKM Remote · A1 布局布线评审版

[整板 STEP](Assembly.step) / [裸板顶视图](Board.png) / [布局与分层图](Layout.pdf) / [原理图](OneKM.pdf) / [物料清单](bom.csv) / [PRD](../../docs/remote/PRD.md) / [设计说明](../../docs/remote/design.md)

![A1 装配预览，含示意尾线](Assembly.png)

## 打开工程

- 嘉立创 EDA 专业版打开 [lceda/OneKM.eprj3](lceda/OneKM.eprj3)，在 Board1 下进入 PCB1。保留整个 lceda 文件夹。使用 [官方转换器](https://github.com/easyeda/kicad-to-easyeda-eprj3/tree/c9ee416a8cf52bae403d70e8fabe6d6b08e52ddd) 生成后，修正了 USB 座长槽、U3 钢网分窗、背面文字镜像及网络名称，补齐了原理图中的封装引用。未在桌面版打开或运行其原生 DRC。
- KiCad 9 打开 [source/OneKM.kicad_pro](source/OneKM.kicad_pro)，查看 [PCB](source/OneKM.kicad_pcb) 和原理图。需安装 KiCad 9 标准封装库，保留项目库及库表。本版以 KiCad 为布线源，两种格式不会自动同步。
- [Layout.pdf](Layout.pdf) 首页给出主要器件和外壳避让位置，后六页分别是四个铜层和双面丝印，统一从顶面看，背面文字为镜像。PDF 仅供查看，机械加工应取源板轮廓。

## 3D 装配

- 嘉立创 PCB1 的 38 个采购件及原理图器件已写入模型库标识和封装局部变换。J3 是六个直焊孔和两个固定孔，没有插座。嘉立创模型需要客户端访问对应模型库，尚未在客户端验证下载与显示。
- KiCad 的 39 个位号均引用 [项目内的 STEP](source/models)，保留整个 source 目录即可离线查看。整板 STEP 由 KiCad 导出，原点在板框左上角。J3 用六段短线表示出线方向，颜色仅供识别，未定义线材、弯曲半径或 HDMI 插头位置。
- USB-C、按钮、尾线的离线模型按候选封装尺寸简化。其余器件也可能使用同封装模型。预览用于装配评审，开模前需按实物和供应商图纸校核。

## 结构与布线

板框 **60 × 35 mm，四角 R3**。KiCad 使用四段圆弧，嘉立创板框为闭合折线近似。板厚暂定 1.6 mm。全部 39 个位号在正面，沿用 Rev A 原理图。以下以板框左上角为原点，向右、向下为正，单位 mm。

|位置|接口与装配|
|---|---|
|左边 J2，中心 y = 17.335|Mac USB HID，接短 C-C 数据线。右边 J1，中心 y = 9.00，接 Linux 供电及串口。两座外壳名义突出约 0.75，需用实物复核|
|上边 U3，中心 x = 25.95|天线端按封装超出板边 6.03，整机深度至少考虑约 41.03 再加外壳余量。天线下方无基板，不要在天线附近放金属或折回线束|
|下边 J3，y = 32.50|从左到右为 15 SCL、16 SDA、17 GND、18 H5、19 HPD、SH 屏蔽。首孔 x = 42.05，孔距 2.54，成品孔径目标 1.0。左右扎带孔 x = 39.4、57.4，直径 2.2。用护套承力，不要压焊点|
|下边 SW1 / SW2|RESET 和 BOOT 按钮中心分别为 (22, 29.3)、(32, 29.3)。TS-1088 焊盘间距暂取 4.4，打样前必须对照 C720477 封装图或实物|

顶层走元件及两组 USB 数据，第二层 GND，第三层 V33，底层走其余跨接信号。USB 数据线宽 0.18，两组数据线全程顶层无过孔。普通信号主要用 0.20，Linux 输入电源用 0.36，常规通孔过孔为 0.54 / 0.28，模块中心地焊盘含 0.20 钻孔。三路 5 V 共地，正端不并联。

## 验证与限制

本目录运行以下检查。第二条使用安装了 KiCad 9 pcbnew 模块的系统 Python，第三条需要 Shapely 2.x。

```sh
python3 verify.py
/usr/bin/python3 verify_layout.py
python3 verify_copper.py
```

- KiCad 9.0.2 原理图 ERC 和 PCB DRC 均为零违规，未连接项和原理图差异均为零。检查未设置 DRC 排除项。
- 两个内层铺铜间距改为 0.40 mm，并在 KiCad 自定义规则中约束铺铜到孔的距离。专业版保留原有规则，更新已填充多边形。离线读取 PCB1 的 POURED 缓存，对异网焊盘、过孔及非金属孔外形做 124 次间距检查。扣除半个轮廓线宽后 GND 最小 11.773 mil，V33 最小 11.772 mil，均高于 10 mil。逐层检查异网铜间距和 26 条网络几何连通性。此检查无法确认专业版重新铺铜后的结果或原生网表报错是否消失。
- 与专业版源码比对了 148 个已接引脚、26 条网络、213 个焊盘和孔位记录、255 段铜线、66 个过孔，以及板框和内层网络。脚本针对本版坐标、层数和布局编写，不执行专业版重新铺铜。
- [官方格式校验器](https://github.com/easyeda/easyeda-format-skill) 的 `skill_zh-cn/validate-source.js` 分别检查 .esch2 和 .epcb2，均为零错误、零警告。单文件校验中各有一条跨文档引用信息，已通过工程索引核对。原理图的未连接叉号是图形，专业版内仍需确认未连接标志。
- **投板前**在目标客户端重新铺铜并检查网络与间距，按板厂实际四层叠构复核 USB 差分阻抗和回流，检查过孔盖油、U3 中心焊盘的分窗与吸锡、Type-C 长槽方向、尾线孔径和开关脚距。尚未做真机唤醒或电气实测。无生产文件、烧录镜像或量产结论。

### 封装来源

[KiCad 官方封装库](https://gitlab.com/kicad/libraries/kicad-footprints) © 2025 KiCad Community，采用 [CC BY-SA 4.0 及 KiCad 库例外](https://www.kicad.org/libraries/license/)。项目库中 S3_WROOM_1 和 USB_C_HRO_31_M_12 分别改自 ESP32-S3-WROOM-1 和 USB_C_Receptacle_HRO_TYPE-C-31-M-12，沿用库许可。前者移除板外丝印和已在板外的禁布区，后者调整外壳脚名及越界丝印。移动 U3 时需重新确认天线禁布范围。另两项是自建的按钮与线束候选封装。

## 采购与打样门槛

BOM 以 [jlcparts 公开目录](https://github.com/yaqwsx/jlcparts/tree/gh-pages/data) 的 browse-components 数据匹配型号和立创编号。查询时 gh-pages 树为 `166a0fd99eb9ea45907d02fba64dd9297ef939e9`。数据手册链接来自目录。商城与手册下载站点没有逐项在线确认，库存、价格、封装及焊盘编号需采购前复核。39 个位号中 38 个附料号，另一个是 J3。外部 USB 线、外壳和应力释放件另计。

|位号|候选型号|立创编号|重点复核|
|---|---|---|---|
|U1|AP2112K-3.3TRG1|C51118|散热、输出电容有效容量、USB 取电|
|U2|CH340C|C84681|3.3 V 接法、串口方向、主机枚举功耗|
|U3|ESP32-S3-WROOM-1-N8R2|C2913204|裸焊盘、天线净空、复位时 USB 状态|
|U4|AT24C02C-SSHM-T|C6203|先写 EDID 再焊接，WP 硬件写保护|
|J1/J2|TYPE-C-31-M-12|C165948|按实际焊盘映射合并的 VBUS、GND、外壳触点，验证线缆正反插|
|J3|定制 HDMI A 公头线束|待定|实测 15–19、屏蔽和出线方向，复核焊盘与固定孔|
