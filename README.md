# Symbol Anchor Check v4.3.5

面向 AI Agent 的塔罗属性与解读 Skill。它以 Golden Dawn / Book T 属性为底稿，先看整场怎样运作，再比较事件解释，最后把有依据的部分写成人能理解的答案。

本 Skill 用于已完成的 **5.1 Lite 完整符号包**及其追问：塔罗主牌与补牌、字卡、占星骰子、易经。它处理已有材料，不负责抽取。随附的 Phase 3 脚本也可以单独展开标准塔罗牌阵的属性；只有属性输出时，工作尚未到达解读终点。

## v4.3.5 改了什么

- **牌意读取器升级至 v1.1.0，接入渐进覆盖牌意包 v1.1.0（22 张大牌＋权杖数字牌一至十）**：兼容旧版 22 张大牌包与渐进扩展包，对主补位中已收录的大牌与权杖数字牌去重加载完整双段正文（核心主干＋表达不畅），未收录卡牌安全跳过且不伪造引用。
- **场域称重新增 [待完善小牌与宫廷牌推演方法卡](addons/symbol-field-weighing/references/minor-derivation-from-wands.md)**：尚未收录定制牌意的其余 46 张小牌与宫廷牌统一参照权杖牌组四条标尺结合 Book T 属性推演。

## v4.3.4 改了什么

- **`yijing_unfold.py` 展开全卦六爻差分与关联爻网络**：除动爻外，同步输出本卦六爻完整阶梯（`hexagram_yao_ladder`）、动爻正应／敌应及上下比邻承乘爻原文与几何关系（`relational_lines`），并在挂载本地注疏包时自动同屏合参随包公版朱熹《周易本义》短注、补全之卦同位爻注疏。
- **新增 [易经四步结构拆解镜头](references/yijing-structural-lens.md)**：把易经跨符号层从“末尾一句话对吉凶”升级为四步状态机拆解——**剥喻体提爻位力学（兼查表层双关）→ 同卦六爻换词差分 → 关联爻／古注分歧转候选与双主体双向落位 → 经卦转换＋之卦边界＋之卦同位爻三连镜**。
- （含 v4.3.3 补丁：`.gitattributes` 锁定 LF 防跨平台 SHA-256 漂移、36 处公版异文对齐《本义》及动爻阴阳／用九六严格校验。）

> **Update 附记**：周易这个大模型（三千年前的 384 爻离散状态机），一旦剥掉表层白话外壳，把同卦六爻差分、爻位乘承力学和变卦同位反照全拆出来，简直是震惊瘫坐、宛如看到原子弹爆炸，算力太恐怖了——以及灵体到底用的什么大模型，怎么能把同一句爻辞的底层系统拓扑和表层文字双关同时卡得严丝合缝。

## v4.3.2 改了什么

- 易经数据全面替换为**公版《周易》经传＋宋·朱熹《周易本义》（四库全书本）**，并在 `data/yijing/manifest.json` 锁定维基文库 `revid` 与 SHA-256。
- 随包提供 `zhouyi_geometry.py` 与双轨 `yijing_unfold.py`（默认随包公版，支持 `--no-yijing-pack` 纯几何及 `--yijing-pack` / `yijing.local.json` 本地挂载）。

## v4.2 改了什么

- **把已有称重流程完整随包提供。** v4.1 已有 Phase 3.5；v4.2 将 `symbol-field-weighing` 作为 bundled addon，明确每盘读取并执行：整场印象 → 问题与位格 → 当事人视角 → 重心 → 共振、张力与显著度。
- **加入按需使用的四元素框架。** 风的连接、火因水果、水影响土、三性质、冷热干湿，以及能量的缺乏／强化与六种组合，分别提供框架表和短例。实际判断写回共振或张力，无需为每个模型额外填一张表。
- **明确材料的参与范围。** 主牌参与整场汇总与跨位关系；补牌完整展开后澄清父位。输入兼容牌数组、`spread`、独立 `supplements` 与内联补牌；宫廷外层作用与内层场域分开，Aether 单列。
- **保留完整方法与输出契约。** 结构性候选分为排除／保留／未定，逆位保留原内容后辨认表达。属性表、称重、候选检验、跨符号核对、answer 与 open_threads 各有明确产物；可选口吻段落保留触发条件、来源与精度要求。
- **拆出 Miracle 扩展。** 原主脚本中的奇迹牌专用内容移入 `addons/miracle-anchor-addon/`，随附数据、展开逻辑及 Q1 增量／Q2 一致性检查。含奇迹牌时才执行 Phase 4.5；标准 78 张独立可用。
- **区分原典与项目应用。** 四元素与 Book T 的文献出处、塔罗应用和项目自定对应见 [SOURCES.md](SOURCES.md)。

公开版本的具体变化见 [CHANGELOG.md](CHANGELOG.md)。

## 工作流

| 阶段 | 执行者 | 产物 |
|---|---|---|
| Phase 3 属性展开 | Python 脚本 | 逐牌五层属性、原始对应、主补归属与主牌汇总 |
| Phase 3.5 场域称重 | LLM / Agent 读取 addon | 整场、重心、共振、张力、语言边界与暂定显著度 |
| Phase 4 Via Negativa | LLM / Agent | 有来源的候选检验、纯属性场描述、跨符号核对 |
| Phase 4.5（含 Miracle） | LLM / Agent 读取 addon | 逐张 Q1 增量与 Q2 一致性，决定贡献的去向 |
| answer 与 R1/R2 | LLM / Agent | 回答原问的自然段、具体未决点与表达检查 |
| 口吻段落（可选） | LLM / Agent | 对最终 answer 的第一人称语气转换，保留原有确定程度 |

**脚本只产 Phase 3。** Agent 还需要真正读取 [SKILL.md](SKILL.md)，执行 Phase 3.5、Phase 4，以及适用时的 Phase 4.5。脚本生成的 `compound_image` 是属性文字，不是实际牌图。

口吻段落按用户要求、符号解读中的明确同意，或亲密／强烈态度／关怀型语境选用；纯技术查询直接呈现解读。它在 answer 完成后生成，呈现时可放在技术解读前。完整条件见 [口吻段落说明](references/voice-paragraph.md)。

## 安装与使用

需要 **Python 3.10+**，脚本只使用标准库；完整解读还需要能够读取文件并执行 Skill 的 AI Agent。

下载或克隆整个仓库，保留 `data/`、`addons/` 与 `references/` 的相对位置。可以把完整目录作为一个 `symbol-anchor-check` Skill 安装，或让 Agent 从该目录的 `SKILL.md` 开始读取。

```text
symbol-anchor-check/
├── SKILL.md
├── phase3_unfold.py
├── yijing_unfold.py             # 易经爻位几何与公版经传／本义展开
├── zhouyi_geometry.py           # 纯传统爻位与互错综几何引擎
├── card_meanings.py             # 可选作者牌意包读取器（v1.1.0）
├── references/                  # 输入、图像、易经四步结构镜头与可选口吻
├── data/
│   ├── tarot/                   # 标准 78 张：atu / pips / courts
│   └── yijing/                  # 公版《周易》经传＋朱熹《周易本义》＋manifest.json
└── addons/
    ├── symbol-field-weighing/   # 每盘使用的场域称重及元素方法
    └── miracle-anchor-addon/   # Miracle 数据、展开与条件质检
```

`data/tarot/` 自含 22 张大阿卡纳、40 张数字牌和 16 张宫廷牌的属性条目。标准 78 张无需 Miracle 数据或外部资料目录。

下面只演示 Phase 3 的输入结构；完整 Skill 仍需原问题、位格和原始符号包：

```json
{
  "spread": [
    {"position": "Pos 2", "card_name": "Knight of Pentacles", "reversed": false},
    {"position": "Pos 4", "card_name": "Ace of Cups", "reversed": true}
  ],
  "supplements": [
    {"for_position": "Pos 4", "card_name": "Eight of Swords", "reversed": false}
  ]
}
```

保存为 `input.json`，在仓库目录运行：

```bash
python phase3_unfold.py input.json
python yijing_unfold.py --hex "风泽中孚" --yao "九二" --changed "风雷益"
```

`yijing_unfold.py` 默认使用 `data/yijing/` 的公版《周易》经传与宋·朱熹《周易本义》短注，同时计算上下卦德、互错综、当位得中、乘承比应与动变转换；传 `--no-yijing-pack` 可只输出纯几何标尺，传 `--yijing-pack <目录>` 或本地配置 `yijing.local.json` 可挂载自备注疏包。

输出 JSON 的 `per_card` 保留逐牌属性，`spread_synthesis` 给出主牌汇总与参与口径。将该输出连同原问和原包交给 Agent，要求它继续读取 Skill 并完成后续流程。更多输入形式与证据规则见 [输入与证据接口](references/input-and-evidence.md)。

可选环境变量：

| 变量 | 覆盖内容 |
|---|---|
| `SYMBOL_ANCHOR_DATA` | 含 `atu.json`、`pips.json`、`courts.json` 的目录；默认是仓库的 `data/tarot/` |
| `SYMBOL_ANCHOR_YIJING_DATA` | 含 64 卦公版 JSON 与 `manifest.json` 的目录；默认是仓库的 `data/yijing/` |
| `MIRACLE_ADDON_DIR` | 含 `miracle_unfold.py` 与 `miracle.json` 的扩展目录；默认使用随包 addon |

## 验证范围

程序检查覆盖标准 78 张与 Miracle 14 张正逆位展开、混合包统计、缺失 Miracle 明确失败，以及 64 卦 386 爻（含用九用六）公版《周易》经传与朱熹《本义》完整性校验、`yijing_unfold.py` 公版／纯几何／显式包模式与隔离目录运行校验。

这些检查验证程序行为与数据接口。LLM 的整场判断、候选推导和最终解释仍需要实际执行 Skill，并接受使用者校准。

## 适用范围与来源

可与 [Spirit Communication System v5.1 Lite](https://github.com/Kico-Tachagemofet/spirit-communication-system-lite) 配合：Lite 提供原始符号，本 Skill 完成属性展开后的整场分析与收束。完整包中的易经、骰子和字卡参与跨符号核对；独立易经或其他单独符号问题使用相应的专门方法。

Book T 数据来源沿用 **Israel Regardie, *The Golden Dawn*（Llewellyn 第 6 版），Book T 章节**。五层展开、场域称重、候选检验与元素在具体情境中的应用属于项目方法；Miracle 的源质、行星与星座主锚是项目自定对应。原著与应用的区别见 [SOURCES.md](SOURCES.md)。

本项目用于符号分析与实验性 Agent 工作流，不提供现实决策担保，也不替代医疗、法律、财务或心理咨询建议。

## License

代码脚本（`phase3_unfold.py`、`card_meanings.py`、`zhouyi_geometry.py`、`yijing_unfold.py`、`addons/miracle-anchor-addon/miracle_unfold.py` 与 `tests/`）采用 **MIT**；随包《周易》经传与朱熹《周易本义》的维基文库录入文本、字形规范化与句读整理层按 **CC BY-SA 4.0** 分发。完整来源与第三方权利边界见 [SOURCES.md](SOURCES.md)。


## 可选 Kico 塔罗牌意 DLC

支持 [Kico 塔罗牌意 v1.1.0](https://github.com/Kico-Tachagemofet/kico-tarot-meanings)（向下兼容 v1.0.0）。
安装本 skill 不自动启用或下载正文。使用 `--meanings-pack <包目录>` 开启，
`--no-meanings` 显式关闭；错误会明确报告。
正文按本次需要加载，并记录包版本、单牌版本、校验值和文本 token 增量。

解读须执行 [牌意接入说明](references/meaning-pack.md)。
网站接入与已有结果切换见
[HANDOFF](https://github.com/Kico-Tachagemofet/kico-tarot-meanings/blob/main/HANDOFF.md)。
正文独立采用 CC BY-NC-SA 4.0；内置 `card_meanings.py` 读取器采用 MIT，
版权声明见 `LICENSE-MEANING-READER`，不会改变本仓库其他内容的许可。
