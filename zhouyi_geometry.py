#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic spatial geometry engine for the 64 Zhouyi hexagrams and 386 lines.

Pure classical/mathematical rules (《说卦传》《系辞下传》《杂卦传》及传统爻位条例):
- Zero randomness, zero copyrighted commentary text.
- Computes: upper/lower trigrams & virtues, 互卦 (nuclear), 错卦 (opposite/旁通),
  综卦 (inverted/反对), 三才, 当位/失位, 得中/中重于正, 正应/无应, 承/乘/比, and 动变之卦.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

YAO_KEYS: Tuple[str, ...] = ("初爻", "二爻", "三爻", "四爻", "五爻", "上爻")

# Bottom-to-top binary lines (1=阳, 0=阴)
TRIGRAM_INFO: Dict[str, Dict[str, Any]] = {
    "乾": {"lines": (1, 1, 1), "symbol": "☰", "image": "天", "virtue": "健", "family": "父"},
    "兑": {"lines": (1, 1, 0), "symbol": "☱", "image": "泽", "virtue": "说(悦)", "family": "少女"},
    "离": {"lines": (1, 0, 1), "symbol": "☲", "image": "火/日", "virtue": "丽(附丽/光明)", "family": "中女"},
    "震": {"lines": (1, 0, 0), "symbol": "☳", "image": "雷", "virtue": "动", "family": "长男"},
    "巽": {"lines": (0, 1, 1), "symbol": "☴", "image": "风/木", "virtue": "入(顺入)", "family": "长女"},
    "坎": {"lines": (0, 1, 0), "symbol": "☵", "image": "水/云/雨", "virtue": "陷(险陷)", "family": "中男"},
    "艮": {"lines": (0, 0, 1), "symbol": "☶", "image": "山", "virtue": "止", "family": "少男"},
    "坤": {"lines": (0, 0, 0), "symbol": "☷", "image": "地", "virtue": "顺", "family": "母"},
}

LINES_TO_TRIGRAM: Dict[Tuple[int, int, int], str] = {
    info["lines"]: name for name, info in TRIGRAM_INFO.items()
}

# King Wen 1..64 canonical table: (number, full_name, short_name, upper, lower)
KING_WEN_64: Tuple[Tuple[int, str, str, str, str], ...] = (
    (1, "乾为天", "乾", "乾", "乾"),
    (2, "坤为地", "坤", "坤", "坤"),
    (3, "水雷屯", "屯", "坎", "震"),
    (4, "山水蒙", "蒙", "艮", "坎"),
    (5, "水天需", "需", "坎", "乾"),
    (6, "天水讼", "讼", "乾", "坎"),
    (7, "地水师", "师", "坤", "坎"),
    (8, "水地比", "比", "坎", "坤"),
    (9, "风天小畜", "小畜", "巽", "乾"),
    (10, "天泽履", "履", "乾", "兑"),
    (11, "地天泰", "泰", "坤", "乾"),
    (12, "天地否", "否", "乾", "坤"),
    (13, "天火同人", "同人", "乾", "离"),
    (14, "火天大有", "大有", "离", "乾"),
    (15, "地山谦", "谦", "坤", "艮"),
    (16, "雷地豫", "豫", "震", "坤"),
    (17, "泽雷随", "随", "兑", "震"),
    (18, "山风蛊", "蛊", "艮", "巽"),
    (19, "地泽临", "临", "坤", "兑"),
    (20, "风地观", "观", "巽", "坤"),
    (21, "火雷噬嗑", "噬嗑", "离", "震"),
    (22, "山火贲", "贲", "艮", "离"),
    (23, "山地剥", "剥", "艮", "坤"),
    (24, "地雷复", "复", "坤", "震"),
    (25, "天雷无妄", "无妄", "乾", "震"),
    (26, "山天大畜", "大畜", "艮", "乾"),
    (27, "山雷颐", "颐", "艮", "震"),
    (28, "泽风大过", "大过", "兑", "巽"),
    (29, "坎为水", "坎", "坎", "坎"),
    (30, "离为火", "离", "离", "离"),
    (31, "泽山咸", "咸", "兑", "艮"),
    (32, "雷风恒", "恒", "震", "巽"),
    (33, "天山遁", "遁", "乾", "艮"),
    (34, "雷天大壮", "大壮", "震", "乾"),
    (35, "火地晋", "晋", "离", "坤"),
    (36, "地火明夷", "明夷", "坤", "离"),
    (37, "风火家人", "家人", "巽", "离"),
    (38, "火泽睽", "睽", "离", "兑"),
    (39, "水山蹇", "蹇", "坎", "艮"),
    (40, "雷水解", "解", "震", "坎"),
    (41, "山泽损", "损", "艮", "兑"),
    (42, "风雷益", "益", "巽", "震"),
    (43, "泽天夬", "夬", "兑", "乾"),
    (44, "天风姤", "姤", "乾", "巽"),
    (45, "泽地萃", "萃", "兑", "坤"),
    (46, "地风升", "升", "坤", "巽"),
    (47, "泽水困", "困", "兑", "坎"),
    (48, "水风井", "井", "坎", "巽"),
    (49, "泽火革", "革", "兑", "离"),
    (50, "火风鼎", "鼎", "离", "巽"),
    (51, "震为雷", "震", "震", "震"),
    (52, "艮为山", "艮", "艮", "艮"),
    (53, "风山渐", "渐", "巽", "艮"),
    (54, "雷泽归妹", "归妹", "震", "兑"),
    (55, "雷火丰", "丰", "震", "离"),
    (56, "火山旅", "旅", "离", "艮"),
    (57, "巽为风", "巽", "巽", "巽"),
    (58, "兑为泽", "兑", "兑", "兑"),
    (59, "风水涣", "涣", "巽", "坎"),
    (60, "水泽节", "节", "坎", "兑"),
    (61, "风泽中孚", "中孚", "巽", "兑"),
    (62, "雷山小过", "小过", "震", "艮"),
    (63, "水火既济", "既济", "坎", "离"),
    (64, "火水未济", "未济", "离", "坎"),
)

BY_NUMBER: Dict[int, Dict[str, Any]] = {}
BY_NAME: Dict[str, int] = {}
BY_LINES: Dict[Tuple[int, ...], int] = {}

for _num, _full, _short, _up, _low in KING_WEN_64:
    _lines = TRIGRAM_INFO[_low]["lines"] + TRIGRAM_INFO[_up]["lines"]
    _glyph = chr(0x4DC0 + _num - 1)
    BY_NUMBER[_num] = {
        "number": _num,
        "name": _full,
        "short_name": _short,
        "upper": _up,
        "lower": _low,
        "lines": _lines,
        "unicode_glyph": _glyph,
    }
    BY_NAME[_full] = _num
    BY_NAME[_short] = _num
    BY_NAME[f"{_short}卦"] = _num
    BY_LINES[_lines] = _num

# Common variant alias: 遯 <-> 遁
BY_NAME["遯"] = 33
BY_NAME["遯卦"] = 33
BY_NAME["天山遯"] = 33


XICI_POSITION_TAGS: Dict[int, Tuple[str, str]] = {
    1: ("地道（下位）", "初位·潜始难知"),
    2: ("地道（上位）", "二位·下中多誉"),
    3: ("人道（下位）", "三位·下极多凶"),
    4: ("人道（上位）", "四位·近尊多惧"),
    5: ("天道（下位）", "五位·上中尊位多功"),
    6: ("天道（上位）", "上位·亢极终变"),
}


def line_code(pos: int, bit: int) -> str:
    if pos == 1:
        return "初九" if bit == 1 else "初六"
    if pos == 6:
        return "上九" if bit == 1 else "上六"
    num_zh = ("二", "三", "四", "五")[pos - 2]
    return f"{'九' if bit == 1 else '六'}{num_zh}"


def resolve_hexagram_number(query: Any) -> int:
    if isinstance(query, int):
        if 1 <= query <= 64:
            return query
        raise ValueError(f"卦序超出 1..64：{query}")
    s = str(query or "").strip()
    if not s:
        raise ValueError("卦名或卦序为空")
    if s.isdigit():
        num = int(s)
        if 1 <= num <= 64:
            return num
    # Strip suffixes like "风泽中孚（巽宫）" or "#61 风泽中孚"
    cleaned = s.lstrip("#").strip()
    for token in (cleaned, cleaned.split("（")[0].split("(")[0].strip()):
        if token in BY_NAME:
            return BY_NAME[token]
    for full_name, num in BY_NAME.items():
        if len(full_name) >= 2 and full_name in cleaned:
            return num
    raise ValueError(f"无法识别卦名或卦序：{query}")


def parse_yao_position(yao: Any, hex_number: Optional[int] = None) -> int:
    """Resolve 1..6 (or 7 for 用九/用六 on Qian/Kun) with strict yin/yang verification."""
    pos: Optional[int] = None
    explicit_code: Optional[str] = None

    if isinstance(yao, bool):
        raise ValueError(f"无法识别爻位：{yao}")
    if isinstance(yao, int):
        if 1 <= yao <= 7:
            pos = yao
        else:
            raise ValueError(f"爻位超出范围：{yao}")
    else:
        s = str(yao or "").strip()
        if s.isdigit():
            val = int(s)
            if 1 <= val <= 7:
                pos = val
            else:
                raise ValueError(f"爻位超出范围：{yao}")
        else:
            mapping = {
                "初": 1, "初爻": 1, "初九": 1, "初六": 1,
                "二": 2, "二爻": 2, "九二": 2, "六二": 2,
                "三": 3, "三爻": 3, "九三": 3, "六三": 3,
                "四": 4, "四爻": 4, "九四": 4, "六四": 4,
                "五": 5, "五爻": 5, "九五": 5, "六五": 5,
                "上": 6, "上爻": 6, "上九": 6, "上六": 6,
                "用九": 7, "用六": 7, "用": 7,
            }
            coded = {
                "初九", "初六", "九二", "六二", "九三", "六三",
                "九四", "六四", "九五", "六五", "上九", "上六", "用九", "用六",
            }
            s_clean = s.replace("动爻", "").replace("动", "").replace("·", "").strip()
            if s_clean in mapping:
                pos = mapping[s_clean]
                if s_clean in coded:
                    explicit_code = s_clean
            else:
                for k, v in mapping.items():
                    if len(k) == 2 and k in s_clean:
                        pos = v
                        if k in coded:
                            explicit_code = k
                        break

    if pos is None:
        raise ValueError(f"无法识别爻位：{yao}")

    if hex_number is not None:
        if hex_number not in BY_NUMBER:
            raise ValueError(f"卦序超出 1..64：{hex_number}")
        meta = BY_NUMBER[hex_number]
        if pos == 7 and hex_number not in (1, 2):
            raise ValueError(f"仅乾坤两卦含用九/用六（当前为 #{hex_number} {meta['name']}）")
        if explicit_code is not None:
            expected_code = (
                ("用九" if hex_number == 1 else "用六")
                if pos == 7
                else line_code(pos, meta["lines"][pos - 1])
            )
            if explicit_code != expected_code:
                raise ValueError(
                    f"爻名阴阳不符：#{hex_number} {meta['name']} 第{pos}爻应为「{expected_code}」，但输入为「{explicit_code}」"
                )
    return pos


def compute_hexagram_geometry(number: int) -> Dict[str, Any]:
    meta = BY_NUMBER[number]
    lines = meta["lines"]
    low_name, up_name = meta["lower"], meta["upper"]
    low_info, up_info = TRIGRAM_INFO[low_name], TRIGRAM_INFO[up_name]

    # 互卦 (2,3,4 lower; 3,4,5 upper)
    hu_low = LINES_TO_TRIGRAM[(lines[1], lines[2], lines[3])]
    hu_up = LINES_TO_TRIGRAM[(lines[2], lines[3], lines[4])]
    hu_num = BY_LINES[TRIGRAM_INFO[hu_low]["lines"] + TRIGRAM_INFO[hu_up]["lines"]]
    hu_meta = BY_NUMBER[hu_num]

    # 错卦 / 旁通 (flip all 6 lines)
    cuo_lines = tuple(1 - b for b in lines)
    cuo_num = BY_LINES[cuo_lines]
    cuo_meta = BY_NUMBER[cuo_num]

    # 综卦 / 反对 (invert top-to-bottom)
    zong_lines = tuple(reversed(lines))
    zong_num = BY_LINES[zong_lines]
    zong_meta = BY_NUMBER[zong_num]
    is_self_zong = zong_num == number

    codes = [line_code(pos, lines[pos - 1]) for pos in range(1, 7)]
    line_geoms: Dict[str, Dict[str, Any]] = {}

    for pos in range(1, 7):
        bit = lines[pos - 1]
        code = codes[pos - 1]
        is_yang_pos = (pos % 2 == 1)
        is_dang_wei = (bit == 1 and is_yang_pos) or (bit == 0 and not is_yang_pos)
        is_zhong = pos in (2, 5)

        if is_zhong and is_dang_wei:
            zhong_zheng = "刚中且正（上卦尊中得位）" if bit == 1 else "柔中且正（下卦居中得位）"
            short_zz = "刚中正" if bit == 1 else "柔中正"
        elif is_zhong and not is_dang_wei:
            if bit == 1:
                zhong_zheng = "失位而得下卦之中（阳居阴位，易例「中重于正」）"
                short_zz = "失位得中（中重于正）"
            else:
                zhong_zheng = "柔居五位得尊中（阴居阳尊位，易例「中重于正」）"
                short_zz = "柔得尊中（中重于正）"
        elif not is_zhong and is_dang_wei:
            zhong_zheng = f"当位而不居中（{'阳居阳位' if bit == 1 else '阴居阴位'}）"
            short_zz = "当位不中"
        else:
            zhong_zheng = f"失位且不居中（{'阳居阴位' if bit == 1 else '阴居阳位'}）"
            short_zz = "失位不中"

        # 应 (1-4, 2-5, 3-6)
        peer_pos = pos + 3 if pos <= 3 else pos - 3
        peer_bit = lines[peer_pos - 1]
        peer_code = codes[peer_pos - 1]
        has_zheng_ying = (bit != peer_bit)
        if has_zheng_ying:
            ying_desc = f"与{peer_code}阴阳正应"
            short_ying = f"正应{peer_code}"
        else:
            same_tag = "两刚同位" if bit == 1 else "两柔同位"
            ying_desc = f"与{peer_code}无正应（{same_tag}）"
            short_ying = f"无正应（{peer_code}{same_tag}）"

        # 承 (relation to pos+1)
        if pos < 6:
            above_bit = lines[pos]
            above_code = codes[pos]
            if bit == 0 and above_bit == 1:
                cheng_desc = f"上承{above_code}（柔顺承刚）"
                short_cheng = f"上承{above_code}"
            else:
                cheng_desc = f"上比{above_code}"
                short_cheng = f"上比{above_code}"
        else:
            cheng_desc = "居全卦最上（无上承）"
            short_cheng = "居上极"

        # 乘 (relation to pos-1)
        is_cheng_gang = False
        if pos > 1:
            below_bit = lines[pos - 2]
            below_code = codes[pos - 2]
            if bit == 0 and below_bit == 1:
                is_cheng_gang = True
                cheng_below_desc = f"下乘{below_code}（柔乘刚，易例多有张力或危难）"
                short_below = f"下乘{below_code}（乘刚）"
            else:
                cheng_below_desc = f"下比{below_code}"
                short_below = f"下比{below_code}"
        else:
            cheng_below_desc = "居全卦最下（无下乘）"
            short_below = "居初始"

        # Single-line change
        mutated = list(lines)
        mutated[pos - 1] = 1 - mutated[pos - 1]
        chg_num = BY_LINES[tuple(mutated)]
        chg_meta = BY_NUMBER[chg_num]
        if pos <= 3:
            old_t, new_t = low_name, chg_meta["lower"]
            t_shift = (
                f"下卦由{old_t}（{TRIGRAM_INFO[old_t]['symbol']}{TRIGRAM_INFO[old_t]['image']}·{TRIGRAM_INFO[old_t]['virtue']}）"
                f"变{new_t}（{TRIGRAM_INFO[new_t]['symbol']}{TRIGRAM_INFO[new_t]['image']}·{TRIGRAM_INFO[new_t]['virtue']}），"
                f"上卦{up_name}（{up_info['symbol']}{up_info['image']}·{up_info['virtue']}）不变"
            )
            short_shift = f"下{old_t}({TRIGRAM_INFO[old_t]['virtue']})变{new_t}({TRIGRAM_INFO[new_t]['virtue']})"
        else:
            old_t, new_t = up_name, chg_meta["upper"]
            t_shift = (
                f"上卦由{old_t}（{TRIGRAM_INFO[old_t]['symbol']}{TRIGRAM_INFO[old_t]['image']}·{TRIGRAM_INFO[old_t]['virtue']}）"
                f"变{new_t}（{TRIGRAM_INFO[new_t]['symbol']}{TRIGRAM_INFO[new_t]['image']}·{TRIGRAM_INFO[new_t]['virtue']}），"
                f"下卦{low_name}（{low_info['symbol']}{low_info['image']}·{low_info['virtue']}）不变"
            )
            short_shift = f"上{old_t}({TRIGRAM_INFO[old_t]['virtue']})变{new_t}({TRIGRAM_INFO[new_t]['virtue']})"

        sancai, xici_tag = XICI_POSITION_TAGS[pos]
        adj_parts = []
        if pos < 6 and bit == 0 and lines[pos] == 1:
            adj_parts.append(short_cheng)
        elif pos < 6:
            adj_parts.append(short_cheng)
        if is_cheng_gang:
            adj_parts.append(short_below)
        elif pos > 1:
            adj_parts.append(short_below)

        ruler_compact = " · ".join([
            f"{'阳' if bit == 1 else '阴'}居{'初二三四五上'[pos - 1]}位",
            short_zz,
            short_ying,
            " / ".join(adj_parts),
            xici_tag.split("·")[1],
            f"{short_shift} ⇢ {chg_meta['name']}",
        ])

        line_geoms[YAO_KEYS[pos - 1]] = {
            "pos": pos,
            "yao_key": YAO_KEYS[pos - 1],
            "code": code,
            "bit": bit,
            "polarity": "阳刚" if bit == 1 else "阴柔",
            "body_half": f"下卦{low_name}体" if pos <= 3 else f"上卦{up_name}体",
            "sancai": sancai,
            "xici_tag": xici_tag,
            "is_dang_wei": is_dang_wei,
            "is_zhong": is_zhong,
            "zhong_zheng": zhong_zheng,
            "short_zhong_zheng": short_zz,
            "has_zheng_ying": has_zheng_ying,
            "ying": ying_desc,
            "cheng_above": cheng_desc,
            "cheng_below": cheng_below_desc,
            "is_cheng_gang": is_cheng_gang,
            "changed_number": chg_num,
            "changed_name": chg_meta["name"],
            "trigram_shift": t_shift,
            "ruler_compact": ruler_compact,
        }

    if number == 1:
        line_geoms["用九"] = {
            "pos": 7,
            "yao_key": "用九",
            "code": "用九",
            "bit": 1,
            "polarity": "纯阳总用",
            "body_half": "全卦六阳皆变之总例",
            "sancai": "贯通三才",
            "xici_tag": "乾用九·刚柔相济不居首",
            "is_dang_wei": True,
            "is_zhong": True,
            "zhong_zheng": "六阳全变坤柔，刚而能柔、群龙无首",
            "short_zhong_zheng": "六阳总用",
            "has_zheng_ying": False,
            "ying": "六爻皆动变坤为地",
            "cheng_above": "无固定单爻乘承",
            "cheng_below": "无固定单爻乘承",
            "is_cheng_gang": False,
            "changed_number": 2,
            "changed_name": "坤为地",
            "trigram_shift": "六阳皆变六阴 ⇢ 之卦坤为地",
            "ruler_compact": "纯阳总用 · 六阳皆动刚而能柔 · 群龙无首 ⇢ 坤为地",
        }
    elif number == 2:
        line_geoms["用六"] = {
            "pos": 7,
            "yao_key": "用六",
            "code": "用六",
            "bit": 0,
            "polarity": "纯阴总用",
            "body_half": "全卦六阴皆变之总例",
            "sancai": "贯通三才",
            "xici_tag": "坤用六·永守贞固以大终",
            "is_dang_wei": True,
            "is_zhong": True,
            "zhong_zheng": "六阴全变乾刚，柔顺终归刚正",
            "short_zhong_zheng": "六阴总用",
            "has_zheng_ying": False,
            "ying": "六爻皆动变乾为天",
            "cheng_above": "无固定单爻乘承",
            "cheng_below": "无固定单爻乘承",
            "is_cheng_gang": False,
            "changed_number": 1,
            "changed_name": "乾为天",
            "trigram_shift": "六阴皆变六阳 ⇢ 之卦乾为天",
            "ruler_compact": "纯阴总用 · 六阴皆动柔顺守正 · 以大终也 ⇢ 乾为天",
        }

    zong_label = f"自综（上下反身同体）" if is_self_zong else f"{zong_meta['name']}(#{zong_num})"
    hu_label = (
        f"本卦自互（{hu_meta['name']}）"
        if hu_num == number
        else f"{hu_meta['name']}(#{hu_num}，下互{hu_low}·上互{hu_up})"
    )
    structure_compact = (
        f"下{low_name}（{low_info['symbol']}{low_info['image']}·{low_info['virtue']}）"
        f"上{up_name}（{up_info['symbol']}{up_info['image']}·{up_info['virtue']}）"
        f" ｜ 互卦：{hu_label} ｜ 错卦：{cuo_meta['name']}(#{cuo_num}) ｜ 综卦：{zong_label}"
    )

    return {
        "number": number,
        "name": meta["name"],
        "short_name": meta["short_name"],
        "unicode_glyph": meta["unicode_glyph"],
        "upper": up_name,
        "upper_symbol": up_info["symbol"],
        "upper_image": up_info["image"],
        "upper_virtue": up_info["virtue"],
        "lower": low_name,
        "lower_symbol": low_info["symbol"],
        "lower_image": low_info["image"],
        "lower_virtue": low_info["virtue"],
        "lines": list(lines),
        "hu_gua": {"number": hu_num, "name": hu_meta["name"], "lower": hu_low, "upper": hu_up},
        "cuo_gua": {"number": cuo_num, "name": cuo_meta["name"]},
        "zong_gua": {"number": zong_num, "name": zong_meta["name"], "is_self_zong": is_self_zong},
        "structure_compact": structure_compact,
        "yaos": line_geoms,
    }
