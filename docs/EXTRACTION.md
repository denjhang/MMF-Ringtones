# 从松下 X70 定制包中提取 MMF

这里记录的是 `PCPKX70E11.cpk` 的实际布局。所有偏移从解压后的 CPK 第一个字节开始，按十进制计数，首字节偏移为 0。文中的区间采用左闭右开写法。其他定制版本的分块大小、起始位置和文件名字段可能不同。

## 1. 准备输入

先下载[来源页](../SOURCES.md)列出的文件。要复现 X70，只需要从 RAR 解出 CPK。完整重建还要保留 G 系列三个 ZIP 的原始压缩包。工具只在本地读取输入，使用 Python 标准库。

```text
sources/
  PCPKX70E11.cpk
  G50.zip
  G60.zip
  G70.zip
```

在仓库根目录执行。每条命令可以单独运行。前两条要求输出目录尚不存在，以免覆盖旧结果。

```sh
python tools/mmf.py x70 sources rebuilt-x70
python tools/mmf.py build sources rebuilt
python tools/mmf.py compare sources
```

`compare` 会在临时目录从头执行提取，再逐字节比较 116 个文件与索引。只想检查从 Git 克隆的原始文件时，运行 `python tools/mmf.py verify` 即可。

## 2. 识别资源包

X70 的历史刷机工具将主程序、语言和定制资源分开处理。DA28、DA30 的 RFF 中没有找到可直接提取的 MMF。根据当年社区提到的定制包名，找到了另行分发的 CPK。它在偏移 2 处包含 `x70`，偏移 14 的值为 3，偏移 576 至 585 包含 ASCII 文本 `PCPKX70E11`。

先对整个 CPK 查找 ASCII 字节串 `MMMD`。记录全部 30 处命中，按物理偏移从小到大编号。每处命中先作为候选，再逐项检查有效性。

| 相对位置 | 读取方式 | 含义 |
| --- | --- | --- |
| 0–3 | ASCII | MMMD |
| 4–7 | 32 位大端无符号整数 | 后续字节数，含末尾两字节 CRC |
| 8 起 | 4 字节标识、4 字节大端长度、数据 | 第一个块为 CNTI，后续包含音乐和音频轨 |
| 末尾 2 字节 | 16 位大端无符号整数 | 预存的 CRC-16 |

例如 *Breaks Free* 起点为 193035，长度字段为 8025，总长为 8033。直接读取 `cpk[193035:201068]` 即可。其末两字节是 `ce d9`。

## 3. 判断一段数据是否完整

`tools/mmf.py` 中的 `inspect` 和 `chunks` 检查以下条件。

1. 文件总长度等于 MMMD 声明值加 8。解析顶层块时止于 CRC 前，所有子块都要完整落在父块内。
2. 首块为 CNTI。跳过内容数据头的 5 字节，从 `ST:` 字段读取内嵌曲名。标题缺失时允许留空。
3. 对本批样本中的 MTR 音乐轨，格式字节为 0 时跳过 6 字节，格式字节为 2 时跳过 20 字节。ATR 音频轨跳过 6 字节。随后按块长度遍历，分别查找 Mtsq 或 Atsq 序列。G60 的 6 个 MMMG 样本另行处理，跳过 2 字节后检查 VOIC 和子块边界。
4. 对从 MMMD 到 CRC 之前的全部字节计算 CRC-16。使用多项式 `0x1021`、初始值 `0xFFFF`，最终异或 `0xFFFF`。计算值必须等于文件内原值。

```python
import binascii

def valid_crc(mmf):
    actual = binascii.crc_hqx(mmf[:-2], 0xFFFF) ^ 0xFFFF
    return actual == int.from_bytes(mmf[-2:], "big")
```

本批 30 处 X70 候选中，27 处连续读取即可通过。其余 3 首在第 10240 字节处遇到填充，按声明长度连续读取会截断尾部。

## 4. 复原三个分段文件

从相邻完整记录和填充区可观察到，两段数据的起始位置使用不同的对齐方式。首段包含 72 字节的文件记录头，MMMD 位于该记录头之后。续段起点满足 `offset % 256 == 195`，即余数为 `0xC3`。

对连续校验失败的长文件，先检查首段之后的 184 字节是否全部为 `FF`。保留前 10240 字节，令剩余长度为 `tail = total - 10240`。在整个 CPK 内从 195 开始，每隔 256 字节取一个候选位置。验证候选尾段后的对齐填充、原始 CRC、所有块边界和序列标识。只有唯一候选通过时才写出。

| 手机曲名 | 第一段（起点 + 长度） | 第二段（起点 + 长度） | 总字节 | 原始 CRC |
| --- | --- | --- | ---: | --- |
| Madre Mia | 230923 + 10240 | 241347 + 3528 | 13768 | F7D0 |
| Salsa Berry | 245003 + 10240 | 255427 + 2197 | 12437 | EB8C |
| Sitar Song | 271115 + 10240 | 129731 + 1361 | 11601 | 6559 |

*Sitar Song* 的第二段在第一段之前。按偏移升序拼接会把结尾放在曲首。下面的最小示例可独立复原该曲，输出与仓库里的文件完全一致。

```python
import binascii
from pathlib import Path

cpk = Path("sources/PCPKX70E11.cpk").read_bytes()
song = cpk[271115:281355] + cpk[129731:131092]
assert len(song) == 8 + int.from_bytes(song[4:8], "big") == 11601
assert (binascii.crc_hqx(song[:-2], 0xffff) ^ 0xffff) == 0x6559
assert song[-2:] == bytes.fromhex("6559")
assert song == Path("Panasonic/X70/01_Preset/10 Sitar Song.mmf").read_bytes()
```

*Salsa Berry* 说明了多重校验的必要性。只按 256 字节对齐和 CRC 比较，242627 与 255427 两处都会命中。2197 字节的尾段还需要 107 个 `FF` 字节才能填满最后一个分配单元。这个条件排除了 242627。保留 255427 对应的片段后，内部音轨、采样块和校验值都能对上。整个过程中没有改写 CRC。

## 5. 恢复机内曲名

对于首批十首预置音乐，令 `i` 为 MMMD 的位置。检查 `cpk[i-16:i-12]` 是否等于 `FF 66 6D 6D`。将 `cpk[i-72:i-30]` 按 UTF-16LE 解码，遇到第一个空字符停止。将这个显示名记入 `phone_name`，CNTI 内的 ST 则写入 `title`。例如手机菜单中的 *Funky Beats* 对应 *Dot Beat*。

策略按手机显示名、内嵌标题、原始命中编号依次取名。缺少标题时使用 Sound 和编号。按机型内 SHA-256 首次出现的文件名保存，原编号不重排，因此编号 23 和 25 的记录都指向 21。

## 6. G 系列与跨机型去重

对三个 ZIP 先检查 SHA-256 与 ZIP 成员校验，再对每个 MMF 执行相同的结构检查。G60 的 `system/j/Sound_1.mmf` 和 `system/j/Sound_3.mmf` 缺少有效 CNTI，CRC 也不匹配，已排除。另有 20 个 MIDI 文件不在收录范围内。

[索引](../catalog.csv) 的 `location` 在 X70 行记录“偏移:长度”，多段用加号按播放文件顺序连接。G 系列使用原始 ZIP 内路径。`file` 为发行包内路径，`size` 为字节数，`tracks` 为顶层音乐块，`crc16` 为原文件尾部值，`sha256` 标识完整字节内容。

118 行记录映射到 116 个机型文件。全局去重时，Camera3 和 SJ301 各再合并一份，得到 114 个不同文件。不同编码或编曲即使同名也会保留。

## 7. 打包和复核

```sh
python -m unittest discover -s tests -v
python tools/mmf.py release dist
```

发布工具按路径排序并使用固定 ZIP 时间。每个包都包含本包的索引和来源说明。去重版的 `file` 指向保留的文件，`original_file` 记录各机型原路径。程序写完会重新打开 ZIP，逐个比较解出的字节，最后生成 `SHA256SUMS.txt`。不同版本的压缩库可能影响压缩包的二进制内容，可用索引中的 SHA-256 比对单曲。
