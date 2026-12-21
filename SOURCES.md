# Sources and Attribution

本页区分传统文献、结构化资料、项目方法与扩展对应。文献提供框架；在具体牌阵中怎样确定主体、关系和支持范围，由当前材料与本项目的解读流程完成。

## Golden Dawn / Book T

标准 78 张数据沿用仓库既有来源说明：

**Israel Regardie, *The Golden Dawn*（Llewellyn 第 6 版），Book T 章节。**

- [`data/tarot/atu.json`](data/tarot/atu.json)：22 张大阿卡纳的归属、路径、品质、标题与短摘要。
- [`data/tarot/pips.json`](data/tarot/pips.json)：40 张数字牌的元素、源质、世界、旬星与尊贵。
- [`data/tarot/courts.json`](data/tarot/courts.json)：16 张宫廷牌的复合元素、黄道跨度、管辖旬星与牌阶资料。

条目中的 `source.primary` 与 `source.section_label` 保留原有出处信息；未填写的页码不在本页补造。JSON 是项目整理的结构化属性和短摘要，不是该书的完整转录。牌名映射用于定位数据条目，实际使用某一牌组的图像时还需辨明版本和图像来源。

## 四元素原典与理论参照

| 原著 | 参照范围 | 本项目中的用途 |
|---|---|---|
| **Aristotle, *On Generation and Corruption*, Book II, Chapters 2–4**（亚里士多德《论生成与消灭》卷二第 2–4 章） | 冷热干湿、性质配对、元素互化及共享性质 | [冷热干湿方法](addons/symbol-field-weighing/references/hot-cold-dry-moist.md)中的共同性质、相对与转换 |
| **Heinrich Cornelius Agrippa, *Three Books of Occult Philosophy*, Book I, Chapter 3**（阿格里帕《隐秘哲学三书》卷一第 3 章） | 元素的自身／中介性质、轻重与主被动，以及三性质的排列 | [三性质方法](addons/symbol-field-weighing/references/three-properties.md)与冷热干湿的框架 |
| **Stephen Arroyo, *Astrology, Psychology, and the Four Elements*, Chapter 12, “Elements in Interpretation”** | 元素不足、强调与组合的心理及行为维度 | [能量模型](addons/symbol-field-weighing/references/element-combinations.md)中的缺乏／强化、两种偏重与六种组合 |

亚里士多德所论的性质与转化见 [Internet Classics Archive 的卷二文本](https://classics.mit.edu/Aristotle/gener_corr.2.ii.html)。阿格里帕的两性质、三性质与元素相接关系见 [Esoteric Archives 的卷一第 3 章](https://esotericarchives.com/agrippa/agrippa1.htm)。这两份在线文本提供原典查阅入口；Arroyo 的章节按书中章节定位，不虚列未经确认的页码或在线全文。

## 项目应用与方法

以下属于本项目的组织、解释或实现：

- Phase 3 五层属性展开，以及来源、牌位和主补参与范围的记录。
- Phase 3.5 从整体场景、问题与视角形成重心，再以共振和张力复核的流程。
- Phase 4 的结构性候选、排除／保留／未定、跨符号核对与表达规则。
- 把三性质用于目的、状态与发展方式，把冷热干湿用于当前参与方式、共享性质与中介的塔罗应用。
- [元素关系方法](addons/symbol-field-weighing/references/element-relations.md)中的风的连接、火因水果、水影响土，以及方法卡中的场景示例。
- [小牌源质阶段、三柱与受压落点](addons/symbol-field-weighing/references/sephiroth-and-pips.md)中将 Book T 十源质与三柱落实为推进阶段、出力倾向，以及受压四花色问题层次区分的塔罗应用。
- [易经四步结构拆解镜头](references/yijing-structural-lens.md)中的去喻体提爻位力学、同卦六爻换词／阶段差分、关联爻与古注分歧转候选及双主体双向落位、动变与同位爻三连镜。

原著的物性论述、占星心理模型与本项目的牌阵应用各保留自己的语境。方法卡里的工作、情绪、关系或资源例子用于展示推导方式，不作为原作者已经写出的塔罗牌义，也不取代当前牌位与属性证据。

## 周易经传、朱熹《周易本义》与爻位几何

`data/yijing/` 与 `zhouyi_geometry.py`、`yijing_unfold.py` 为 Lite 完整包的跨符号易经核对层提供三块可追溯的公版与确定性支持：

1. **《周易》经传原文**（64 卦辞、386 爻辞含乾用九／坤用六、《彖传》《大象》《小象》、乾坤《文言》）：
   - 入口锚定至中文维基文库 `周易/*` 64 卦分页，每页的精确 `revid` 与 SHA-256 记录在 [`data/yijing/manifest.json`](data/yijing/manifest.json)（示例：`周易/乾` `oldid=2404991`，`周易/豐` `oldid=10645290`）。
   - 已清理行内异文括注与 HTML 实体，并与文渊阁四库本《周易本义》及《象传》交叉校勘：修正 5 处维基文库录入脱误／断句／生僻异体（#23 剥卦辞 `不利。有攸往。→不利有攸往。`、#49 革 `已日→己日`、#59 涣初六去误衍 `悔亡`、#60 节九二小象补 `凶`、#61 中孚六三小象 `可鼓→或鼓`），并将 36 处 `{{另|A|B}}` 异文（如剥上九 `德车→得舆`、损初九 `祀事→已事`、中孚六四 `月既望→月几望`、睽六三 `𧤊→掣` 等）统一对齐《周易本义》与《小象》通行用字，合计 41 项全量记录于 `manifest.json` 的 `classic_errata`。
2. **宋·朱熹《周易本义》短注**（64 卦卦辞注 + 386 爻爻辞注）：
   - 入口锚定至中文维基文库《周易本義 (四庫全書本)》（底本为公共领域《景印文渊阁四库全书》第 12 册，卷一上经 `oldid=12946269`，卷二下经 `oldid=12946270`）。
   - 仅截取对应卦辞与爻辞下的本义短注，剥离注首反切音注（含 2 处四库底本漏 `○` 的句首反切），统一规范 52 个四库异体字形（如 `㫁→断`、`𤣥→玄`、`隂→阴`、`髙→高`）并转为标准简体、补齐基础句读；补回维基文库页面图片字 7 处（`直`、`场`、`铉`）并修正形近扫校错字 46 处（合计 53 处，全量透明列于 `manifest.json` 的 `benyi_ocr_errata`），未作任何现代白话改写或义理增删。
3. **确定性爻位几何标尺（`zhouyi_geometry.py`）**：
   - 规则源于公共领域《周易·说卦传》《系辞下传》《杂卦传》及传统爻位通例（上下卦德、互／错／综、三才、当位／失位、得中、正应／无应、承／乘／比、动变经卦转换），由本项目编写纯确定性算法实现，不含受版权保护的现代译注文本。
4. **可选本地私有注疏接口（`yijing.local.json` / `--yijing-pack`）**：
   - 默认运行仅使用随包公版经传、朱熹《周易本义》与几何标尺，仓库内不包含任何受版权保护的现代译注或白话正文。使用者如在本地合法持有自备注疏底库，可通过 `--yijing-pack <目录>` 或 git-ignored `yijing.local.json` 在本地挂载，仓库不会将该配置或第三方正文中继进公开分发。

## Miracle 扩展

[`addons/miracle-anchor-addon/`](addons/miracle-anchor-addon/) 处理传统 78 张之外的 Miracle 扩展：

- `miracle.json` 收录项目维护的 14 张核心短释；扩展元素统一为 **Aether**。
- 源质、行星与星座主锚是**项目作者建立的对应**，不属于原 Book T 的赋值，也不以此声称为原牌组作者的官方对应。
- `miracle_unfold.py` 将这些资料展开到与标准牌兼容的属性结构；Q1／Q2 检查增量和语境一致性。
- 仓库未随附牌面美术。核心短释、主锚、程序展开与原牌组图像分别看待。

## 许可与权利说明

- 代码脚本（`phase3_unfold.py`、`card_meanings.py`、`zhouyi_geometry.py`、`yijing_unfold.py`、`addons/miracle-anchor-addon/miracle_unfold.py` 与 `tests/`）采用 **MIT** 许可。
- 维基文库页面录入文本与本项目基于该录入所做的字形规范化、勘误表与基础句读整理层按 **CC BY-SA 4.0** 协议（[https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hans](https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hans)）分发与署名；古籍原典本身属公共领域。
- 第三方古籍原典、现代出版版本、译本及原牌组素材各有其相应权利；本仓库的开源声明不额外授予这些第三方材料的复制或再分发权，也不声称已取得出版商或原牌组的额外授权。
