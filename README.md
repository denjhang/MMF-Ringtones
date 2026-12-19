# MMF Ringtones

松下功能机的原始 Yamaha SMAF（`.mmf`）铃声与提示音。首版收录 X70、G50、G60 和 G70，保留原始文件字节、曲名和音轨信息。每个文件都通过了长度、块边界和 CRC-16 校验。

**[按机型下载 116 个文件](https://github.com/denjhang/MMF-Ringtones/releases/download/v1.0.0/MMF-Ringtones.zip)** · [仅下载 X70](https://github.com/denjhang/MMF-Ringtones/releases/download/v1.0.0/Panasonic-X70.zip) · [下载去重版 114 个文件](https://github.com/denjhang/MMF-Ringtones/releases/download/v1.0.0/MMF-Ringtones-unique.zip) · [校验值](https://github.com/denjhang/MMF-Ringtones/releases/download/v1.0.0/SHA256SUMS.txt)

## 按机型浏览

| 机型 | 来源记录 | 文件数 | 内容 |
| --- | ---: | ---: | --- |
| [Panasonic X70](Panasonic/X70/) | 30 | 28 | 10 首预置音乐、3 种来电铃声、15 个其他声音 |
| [Panasonic G50](Panasonic/G50/) | 20 | 20 | Beep A、Bongo beauty 等 |
| [Panasonic G60](Panasonic/G60/) | 48 | 48 | 1987 Networks、808 Kingdom、系统音效等 |
| [Panasonic G70](Panasonic/G70/) | 20 | 20 | Blumen Walzer、Moldau、Sunny Day 等 |

[总索引 catalog.csv](catalog.csv) 的每行对应一次来源记录。X70 内部有一段音效出现三次，索引保留了三个位置。跨机型还存在两对相同文件，分别是 X70 的 Camera3 与 G60 的 Sound_25、X70 的 SJ301 与 G60 的 Sound_26。去重版保留 X70 的路径。

## X70 曲目

[预置音乐](Panasonic/X70/01_Preset/) · [Ringing Type 1–3](Panasonic/X70/02_Ringing/) · [相机及其他音效](Panasonic/X70/03_Other/)

| 手机显示名 | MMF 内嵌曲名 | 手机显示名 | MMF 内嵌曲名 |
| --- | --- | --- | --- |
| [Breaks Free](Panasonic/X70/01_Preset/01%20Breaks%20Free.mmf) | Breaks Free | [House Music](Panasonic/X70/01_Preset/06%20House%20Music.mmf) | House dm01 |
| [Cuernavaca](Panasonic/X70/01_Preset/02%20Cuernavaca.mmf) | Cuernavaca | [Madre Mia](Panasonic/X70/01_Preset/07%20Madre%20Mia.mmf) | Madre Mia! |
| [Solid Soda](Panasonic/X70/01_Preset/03%20Solid%20Soda.mmf) | Solid Soda | [Salsa Berry](Panasonic/X70/01_Preset/08%20Salsa%20Berry.mmf) | SalsaBerry Fill |
| [Funky Beats](Panasonic/X70/01_Preset/04%20Funky%20Beats.mmf) | Dot Beat | [Ring Ring](Panasonic/X70/01_Preset/09%20Ring%20Ring.mmf) | RingRing |
| [Happy Song](Panasonic/X70/01_Preset/05%20Happy%20Song.mmf) | I's Song 15 | [Sitar Song](Panasonic/X70/01_Preset/10%20Sitar%20Song.mmf) | Sitar is my Life |

## 验证和复现

在仓库根目录运行以下命令，使用 Python 3.10 或更高版本，无需安装第三方库。

```sh
python tools/mmf.py verify
python -m unittest discover -s tests -v
```

X70 来自 2003 年的定制包 `PCPKX70E11.cpk`。主固件 DA28 和 DA30 的内部格式仍未解开。G 系列来自 PhoneTones 已分离的文件。仓库不附带固件或刷机程序。

- [提取方法](docs/EXTRACTION.md) 介绍如何定位 MMF、复原分散的三个文件、核验曲名和校验值，以及重建发布包。
- [来源及输入文件指纹](SOURCES.md) 提供原始链接和 SHA-256。

文件结构校验不能确认真机播放效果。不同版本、地区和运营商定制包的曲目可能有差异。
