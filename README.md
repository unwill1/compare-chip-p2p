# compare-chip-p2p

这是一个项目内生效的 MCU/SoC 封装引脚 P2P 对比工具，包含确定性 Python 引擎和 Codex Skill。

## 在 Codex 中使用

在本项目中新建任务后，可以直接说：

```text
使用 $compare-chip-p2p，比较 input 目录中两款芯片的 BGA176 引脚和复用功能，生成 P2P 报告。
```

或者：

```text
比较这两款芯片能否在当前原理图上直接换料，优先检查电源、BOOT、晶振、调试口和已使用的 AF。
```

## 手动运行

Profile 校验和对比不依赖第三方 Python 包，可以直接从项目根目录运行：

```powershell
python .agents\skills\compare-chip-p2p\scripts\run_compare.py validate examples\profiles\GD32C231Fx_TSSOP20.json

python .agents\skills\compare-chip-p2p\scripts\run_compare.py compare examples\profiles\GD32C231Fx_TSSOP20.json examples\profiles\GD32E230Fx_TSSOP20.json --out output\example
```

输出包括：

- `comparison.json`：供工具和 Skill 继续处理。
- `comparison.csv`：完整逐球/逐引脚对比。
- `report.md`：异常位置和结论摘要。

标准 Profile 格式和 CSV 导入方式见 `.agents/skills/compare-chip-p2p/references/profile-schema.md`。

## 从 PDF 自动提取引脚表

PDF 提取需要安装可选依赖：

```powershell
python -m pip install -e .[pdf]
```

然后使用配置驱动提取，只读取配置中指定的引脚表页：

```powershell
python .agents\skills\compare-chip-p2p\scripts\run_compare.py extract-pdf input\device.pdf configs\pdf_extract\device_package.json --out profiles\device_package.json --report output\device_package_extraction.json --xlsx output\device_package_引脚表.xlsx
```

`--xlsx` 可指定 Excel 路径；省略时会在 Profile 旁自动生成 `<profile>_引脚表.xlsx`。只有明确只需要机器数据时才使用 `--no-xlsx`。工作簿包含 `引脚总表`、`提取校验` 和 `待复核项`，JSON Profile 仍作为自动校验和 P2P 比较的数据源。

仓库提供已发布数据手册对应的 GD32C231 / GD32E230 TSSOP20 Profile 样例，以及若干公开器件的 PDF 提取配置。提取报告会给出行数、球位数、重复冲突、漏提 GPIO 和必须视觉复核的页码；只有 `error_count=0` 才能进入 P2P 比较。

## 仓库资料边界

- `input/`、`output/`、`profiles/`、`tmp/` 和 `work/` 是本地资料、生成结果或评审中间产物，不纳入版本控制。
- 标注为 Confidential、NDA 或仅限工程评估的文档、Profile、提取配置和专用策略不进入远程仓库。
- 本仓库不附带芯片原始 PDF。使用 PDF 提取功能时，请自行准备有权使用的正式资料。
- `error_count=0` 只表示结构校验通过，不代表封装、电气、复用功能或板级替换已经完成签核。
