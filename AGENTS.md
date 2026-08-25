# compare-chip-p2p 项目协作规则

本项目用于比较 MCU/SoC 的封装引脚、球位、复用功能和板级 P2P 可行性。

处理芯片 P2P、pinout、ballout、Alternate Function、封装兼容或数据手册引脚表任务时，必须使用项目 Skill：`.agents/skills/compare-chip-p2p/SKILL.md`。

## 目录约定

- `input/`：原始或裁剪后的官方 PDF、CSV、XML、原理图和网络表。
- `profiles/`：通过校验的标准芯片 Profile JSON。
- `output/`：当前项目生成的 CSV、JSON 和 Markdown 对比报告。
- `policies/`：名称别名、特殊电源脚和外设族归一策略。

## 工作要求

- 先确认完整料号、封装代码、文档编号和 Revision。
- PDF 球位图和宽表必须视觉复核，不能只依赖文本抽取。
- 电源、地、VCAP/VCORE、VDDLDO、SMPS、NC、复位、BOOT、晶振、调试和模拟参考脚优先检查。
- GPIO 同名只表示物理位置基础兼容，不能直接推导 AF、寄存器、DMA 或固件兼容。
- 没有目标板原理图或网络表时，只能给封装级结论，不能签署板级 Drop-in。

## 常用命令

```powershell
python .agents\skills\compare-chip-p2p\scripts\run_compare.py validate profiles\device.json

python .agents\skills\compare-chip-p2p\scripts\run_compare.py compare profiles\left.json profiles\right.json --out output\left_vs_right
```

