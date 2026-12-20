# A1 装配模型来源

- [Espressif](https://github.com/espressif/kicad-libraries/tree/main/3dmodels/espressif.3dshapes) 的 ESP32-S3-WROOM-1.STEP 使用[库许可](Espressif-LICENSE.md)。封装将模型底面原点平移 (-9, -12.75, 0) mm。
- [KiCad Community](https://github.com/KiCad/kicad-packages3D) 的 Capacitor_SMD、Resistor_SMD、Diode_SMD、Package_SO、Package_TO_SOT_SMD 库提供 C、R、SOD-523、SOIC 和 SOT 系列模型，遵循 [CC BY-SA 4.0 及 KiCad 库例外](https://www.kicad.org/libraries/license/)。U2 使用 SOIC-16_3.9x9.9mm_P1.27mm.step，文件名改为 SOP-16 前缀。
- 项目自建 USB_C_Receptacle_HRO_TYPE-C-31-M-12、TS_1088、HDMI_Tail_6 示意模型。USB-C 外壳 8.94 × 7.30 × 3.20 mm，按键 3.9 × 2.9 × 2.0 mm，尾线孔距 2.54 mm。

## 嘉立创模型对应关系

嘉立创使用库模型，KiCad 使用本目录的 STEP。以下编号仅用于追踪同封装模型来源，实际采购编号见 [BOM](../../bom.csv)。

|位号|模型参考料号|外形|
|---|---|---|
|J1、J2|C165948|TYPE-C-31-M-12|
|SW1、SW2|C720477|TS-1088|
|U1|C82942|SOT-23-5|
|U2|C84681|SOP-16|
|U3|C2913201|ESP32-S3-WROOM-1，同外形不同存储配置|
|U4|C9865|SOIC-8|
|D1–D3|C7519|SOT-23-6|
|D4|C21714000|SOD-523|
|Q1–Q3|C2146|SOT-23-3|
|R1–R15、C1–C8|C25804、C14663|0603|
