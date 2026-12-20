# OneKM Remote · Rev A 原理图评审包

[PRD](../../docs/remote/PRD.md) / [设计说明](../../docs/remote/design.md) / [A2 单页原理图](OneKM.pdf) / [BOM](bom.csv)

## 打开与修改

1. 保留整个 [lceda](lceda/) 文件夹。在嘉立创 EDA 专业版 4.1 系列或兼容新版中打开本地工程 [OneKM.eprj3](lceda/OneKM.eprj3)，进入 OneKM 原理图。索引文件不能单独复制，图形与嵌入符号位于 `sch/OneKM/OneKM.esch2`。
2. 图纸从左至右为 Linux 电源与通信、ESP32 和 Mac USB、HDMI 和电源检测。同名网络在本页内互连。L5、M5、H5 各自独立，V33 为逻辑电源。D4 的 1 脚为阴极。R12 默认焊接，拆除可禁止 Q3 拉低 HPD。
3. 桌面端打开后重点核对 U3 的 13、14、36、37、41 脚，以及 J1/J2 双面触点。转换器将 41 个未接脚的 × 转为图形线，专业版可能需要重新放置未连接标志。请在专业版重新运行 ERC 并导出网表后再进入封装阶段。
4. PDF 来自 [KiCad 9 源文件](source/OneKM.kicad_sch)。同时保留项目符号库与 sym-lib-table。修改任一工程后另一份不会自动同步。

## 工具与验证

云机未预装专业版，两个官方桌面下载入口均返回 HTTP 403。依据 [官方 CLI 说明](https://github.com/easyeda/easyeda-client-cli) 区分桌面 CLI 与离线转换器。本次运行的是嘉立创官方 [kicad-to-easyeda-eprj3 1.0.9](https://github.com/easyeda/kicad-to-easyeda-eprj3/tree/c9ee416a8cf52bae403d70e8fabe6d6b08e52ddd)。尚未在桌面客户端打开、保存或执行原生 ERC。

在本目录可用 KiCad CLI 9.0.2 和 Python 3.10+ 复查本次交付。验证器适用于本版未旋转、单引脚单线段的画法。它从 .esch2 的元件、符号引脚坐标、导线和网络属性重建连接，与 KiCad 导出的 XML 网表比对，同时核对 BOM 位号、数值与 Supplier Part。后续重新布线或旋转元件需更新验证器。

```sh
python3 verify.py
kicad-cli sch export pdf -o review.pdf source/OneKM.kicad_sch
```

本次 KiCad ERC 为 0 错误、0 警告。两侧 148 个已接引脚、26 条网络匹配。自建符号的部分端子为 passive，检查不能证明真实芯片管脚、电气兼容或封装正确。

如需从源重新生成未加注的专业版工程，在新的空目录输出。转换完成后需按位号恢复 Supplier、Supplier Part、Manufacturer Part 隐藏属性及标签排版。本次交付已完成这些处理。

```sh
node "$CONVERTER/scripts/convert-kicad.js" convert source fresh-output --project-name OneKM
```

## 采购与打样门槛

BOM 以 [jlcparts 公开目录](https://github.com/yaqwsx/jlcparts/tree/gh-pages/data) 的 browse-components 数据匹配型号和立创编号。查询时 gh-pages 树为 `166a0fd99eb9ea45907d02fba64dd9297ef939e9`。数据手册链接来自目录。商城与手册下载站点没有逐项在线确认，库存、价格、封装及焊盘编号需采购前复核。39 个位号中 38 个附料号，另一个是 J3。外部 USB 线、外壳和应力释放件另计。

|位号|候选型号|立创编号|重点复核|
|---|---|---|---|
|U1|AP2112K-3.3TRG1|C51118|散热、输出电容有效容量、USB 取电|
|U2|CH340C|C84681|3.3 V 接法、串口方向、主机枚举功耗|
|U3|ESP32-S3-WROOM-1-N8R2|C2913204|裸焊盘、天线净空、复位时 USB 状态|
|U4|AT24C02C-SSHM-T|C6203|先写 EDID 再焊接，WP 硬件写保护|
|J1/J2|TYPE-C-31-M-12|C165948|按实际焊盘映射合并的 VBUS、GND、外壳触点，验证线缆正反插|
|J3|定制 HDMI A 公头线束|待定|实测 15–19、屏蔽和出线方向，补线焊盘与固定孔|

当前只有原理图，没有 PCB 和封装绑定。先用开发板和成品虚拟显示器验证睡眠、USB 授权和屏幕共享，再核对数据手册、反灌、VBUS 阈值、Type-C 取电和 ESD。不得直接下单制板。首版未包含可烧录 EDID 文件、固件改动或 Linux 守护进程。
