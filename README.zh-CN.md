# Paper Figure

[English](README.md) · [示例图库](examples/gallery/) · [Skill 使用规则](skills/paper-figure/SKILL.md)

用 Codex 设计和修改论文插图。先从论文里找出这张图需要回答的问题，再核对证据、安排阅读顺序，最后生成可在 draw.io 中继续编辑的图。

**两个分类器的准确率都是 80%，它们在夜间的表现也一样吗？**

![两种模型总体准确率相同，夜间模型 A 漏检两次，模型 B 漏检一次。](examples/gallery/motivation.png)

## 同一个研究，三种图

[示例脚本](examples/build_examples.py)用 10 条合成记录构造一个鸟类检测实验。三张图共享同一份数据，各自承担不同的论证任务。复现示例无需调用模型，也无需 API 密钥。

| 图 | 读者看完能够回答的问题 | 文件 |
| --- | --- | --- |
| 引言图 | 总体准确率掩盖了什么差异？ | [draw.io](examples/gallery/motivation.drawio) · [PDF](examples/gallery/motivation.pdf) · [PNG](examples/gallery/motivation.png) |
| 方法图 | 模型能看到什么？哪些信息只用于评测？ | [draw.io](examples/gallery/method.drawio) · [PDF](examples/gallery/method.pdf) · [PNG](examples/gallery/method.png) |
| 案例图 | 对于同一张夜间图像，两个模型的判断如何不同？ | [draw.io](examples/gallery/case.drawio) · [PDF](examples/gallery/case.pdf) · [PNG](examples/gallery/case.png) |

![方法图将推理路径与标签、光照信息的评测路径分开。](examples/gallery/method.png)

<details>
<summary>展开夜间样例 N04 和论文图注</summary>

![图像中有一只鸟。模型 A 漏检，模型 B 正确检出。](examples/gallery/case.png)

[LaTeX 插图代码和英文图注](examples/captions.tex)

</details>

## 在本地复现

建议使用 Python 3.10 或更高版本，新建并激活虚拟环境后，在仓库根目录运行以下命令。此步骤可以独立于 Codex 执行。

```sh
python -m pip install -r requirements.txt
python examples/build_examples.py
python skills/paper-figure/scripts/check_drawio.py build/gallery/method.drawio
```

首次运行会在 `build/gallery/` 下生成三组图。为保护手工修改，脚本遇到同名输出会停止。再次生成时可以指定新目录，例如 `python examples/build_examples.py --out build/revision-2`。

## 安装为 Codex Skill

下载或克隆仓库后，将 [skills/paper-figure](skills/paper-figure/) 复制到个人 Skills 目录。以下命令从仓库根目录执行，遇到同名安装会保留原文件。需要脚本绘图时，请使用上一步安装了 PyMuPDF 的 Python 环境。结构检查脚本只需要 Python 标准库。

**Windows PowerShell**

```powershell
$skills = Join-Path $HOME '.agents\skills'
New-Item -ItemType Directory -Path $skills -Force | Out-Null
if (Get-ChildItem -LiteralPath $skills -Force | Where-Object Name -eq 'paper-figure') {
    throw 'Existing installation left untouched.'
}
Copy-Item -LiteralPath '.\skills\paper-figure' -Destination $skills -Recurse
```

**macOS / Linux**

```sh
mkdir -p "$HOME/.agents/skills"
if [ ! -e "$HOME/.agents/skills/paper-figure" ] && [ ! -L "$HOME/.agents/skills/paper-figure" ]; then
  cp -R skills/paper-figure "$HOME/.agents/skills/"
else
  echo "Existing installation left untouched."
fi
```

重新开启 Codex 会话后，按当前的写作阶段调用。

> $paper-figure 阅读引言，设计一张单栏动机图。先说明读者第一眼应该看到什么，只讨论方案。

> $paper-figure 按已确定的布局绘制双栏方法图，宽 165 mm。区分模型输入和评测标签，交付 draw.io、PDF、PNG 和英文图注。

> $paper-figure 对照论文检查我手动修改的图，找出缺少依据的箭头和缩小后看不清的文字。先给意见，保留文件原样。

> $paper-figure 从我最新的 draw.io 文件起步，只精简图中的文字，保留布局和配色。另存一版，重新导出并核对图注。

## 资源与使用边界

- [图的叙事和证据](skills/paper-figure/references/story.md)说明引言图、方法图、案例图各自如何取材。
- [32 个 SVG 图标预览](skills/paper-figure/references/icons.png)配有 [draw.io 自定义图库](skills/paper-figure/assets/paper-icons.xml)。在 draw.io 中依次选择 **File → Open Library from → Device** 打开 XML。
- [制作指南](skills/paper-figure/references/production.md)包含 Python 绘图示例、字体设置和印刷尺寸检查。
- Codex 理解论文并提出布局，[绘图脚本](skills/paper-figure/scripts/figure.py)按指定坐标绘制元素。单个 SVG 图标可整体移动，箭头采用自由连线，移动节点后需检查端点。在 draw.io 中修改后，请从更新过的源文件重新导出 PDF 和 PNG。
- 示例使用 PDF 内置西文字体。绘制中文时，请指定覆盖所需字符且允许嵌入的本地字体。[结构检查脚本](skills/paper-figure/scripts/check_drawio.py)能发现失效的对象引用、损坏的内嵌 SVG 等问题。论文结论、标注位置和最终印刷效果仍需人工核对。

## 测试与贡献

运行 `python -W error -m unittest discover -s tests -v`。如果改动影响渲染，请附最小复现示例和按论文栏宽显示的前后对照图。提交问题时请使用公开或合成材料，避免上传未发表稿件和密钥。

## 许可

项目代码、说明和原创示例采用 [AGPL-3.0-only](LICENSE)。绘图依赖 [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html) 提供 AGPL 和商业授权两种选择。7 个图标包含以 Apache 2.0 授权的 IconPark 元素，详见[来源与改动说明](skills/paper-figure/assets/ICON-SOURCES.md)和[原始许可](skills/paper-figure/assets/LICENSE-IconPark.txt)。
