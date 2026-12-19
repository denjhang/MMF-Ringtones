# 来源与版本

## Panasonic EB-X70

[2004 年的 X70 讨论](https://www.howardforums.com/threads/x70-menu.258248/page-2) 提到了定制包文件名。通过 [Internet Archive 的 2004-07-22 快照](https://web.archive.org/web/20040722025133id_/http://white-elephant.homeip.net:80/pcpkx70e11.rar) 取得 `PCPKX70E11.rar`。其中的 `PCPKX70E11.cpk` 长 2,458,307 字节。只需要解出这一个文件。

X70 的 30 条记录都源于该 CPK。取出的片段按逻辑顺序直接拼接，没有重写 MMF 文件头、CRC 或音乐事件。该包只代表一个定制版本。

## Panasonic G 系列

[PhoneTones 的 Panasonic 目录](https://3.onj.me/phonetones/zipped/Panasonic/) 提供 [G50.zip](https://3.onj.me/phonetones/zipped/Panasonic/G50.zip)、[G60.zip](https://3.onj.me/phonetones/zipped/Panasonic/G60.zip) 和 [G70.zip](https://3.onj.me/phonetones/zipped/Panasonic/G70.zip)。原 ZIP 内的路径保存在索引的 `location` 字段中。保留 MMF 文件中的作者、版权和制作信息。

## SHA-256

```text
3552fd13d03b8c65987ae684c68da1526ac730b85e11369ba4feb812d1fa44e2  PCPKX70E11.rar
481a16ecea744e97ace5747cadc616f8a5db876948f102426900af19a4e7bd6a  PCPKX70E11.cpk
7113740f0a848c613876e40a35589ce79827321c5daa0c62158556d5f20d1088  G50.zip
057f7ca18574a810ce88b9f7eea88e8b4d285204bc262afd1d0364dc2d1e03f4  G60.zip
2448f5204103cf2c6509ac3bbf40dab6e81022504685bcd069ec693bfd79976c  G70.zip
```

如在线文件后续更新，请保留不同版本并单独核对。重建工具按上述四个输入文件的 SHA-256 检查版本，RAR 只用于下载和解包。

## 署名

感谢 PhoneTones 及原始采集者、Internet Archive、当年的手机社区和音乐作者。曲目与音效的权利归各自权利人。本项目不对第三方音乐另行授予许可。
