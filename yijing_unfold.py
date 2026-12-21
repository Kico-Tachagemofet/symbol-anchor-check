#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic Zhouyi geometry & commentary unfolder for symbol-anchor-check.

Zero randomness. Computes 64-hexagram & 386-line positional geometry (上下卦德、互/错/综、
当位/得中/中重于正、正应/无应、承/乘/比、动变经卦转换) deterministically, and loads
verified commentary texts in priority order:
  1. --no-yijing-pack: geometry only
  2. --yijing-pack <dir>: explicit pack (schema v1 private or schema v2 public)
  3. SKILL_DIR/yijing.local.json (enabled: true): local private pack
  4. Default public corpus: SYMBOL_ANCHOR_YIJING_DATA or SKILL_DIR/data/yijing/
     (Zhouyi classics + Song·Zhu Xi《周易本义》)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

SKILL_DIR = Path(__file__).resolve().parent
if str(SKILL_DIR) not in sys.path:
    sys.path.insert(0, str(SKILL_DIR))

import zhouyi_geometry as zg  # noqa: E402


class YijingPackError(ValueError):
    """Raised when an explicitly enabled or default Yijing pack cannot be loaded or fails validation."""


def _default_public_dir(skill_dir: Path) -> Path:
    env_dir = os.environ.get("SYMBOL_ANCHOR_YIJING_DATA")
    if env_dir and env_dir.strip():
        return Path(env_dir).expanduser()
    local_data = skill_dir / "data" / "yijing"
    if local_data.is_dir():
        return local_data
    # Workspace fallback for .agents/.claude skill checkouts inside this repo
    for parent in skill_dir.parents:
        cand = parent / "publish" / "symbol-anchor-check" / "data" / "yijing"
        if cand.is_dir():
            return cand
    return local_data


def resolve_yijing_pack(
    explicit: Optional[str] = None,
    *,
    disabled: bool = False,
    config_dir: Optional[Path] = None,
) -> Optional[Path]:
    if disabled:
        if explicit:
            raise YijingPackError("Choose --yijing-pack OR --no-yijing-pack.")
        return None
    if explicit:
        return Path(explicit).expanduser()
    cfg_root = Path(config_dir) if config_dir is not None else SKILL_DIR
    cfg_path = cfg_root / "yijing.local.json"
    if cfg_path.exists():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            if not isinstance(cfg, dict) or not isinstance(cfg.get("enabled"), bool):
                raise ValueError("enabled must be a boolean")
            if cfg["enabled"]:
                raw_pack = cfg.get("pack")
                if not isinstance(raw_pack, str) or not raw_pack.strip():
                    raise ValueError("enabled pack requires a path")
                p = Path(raw_pack).expanduser()
                return p if p.is_absolute() else (cfg_path.parent / p)
        except (OSError, ValueError, TypeError) as exc:
            raise YijingPackError(f"Invalid yijing.local.json configuration: {exc}") from exc
    return _default_public_dir(cfg_root)


def load_verified_manifest(pack_dir: Path) -> Dict[str, Any]:
    manifest_path = pack_dir / "manifest.json"
    if not manifest_path.is_file():
        raise YijingPackError(f"Missing manifest.json in {pack_dir}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise YijingPackError(f"Invalid manifest.json in {pack_dir}: {exc}") from exc
    if not isinstance(manifest, dict) or manifest.get("hexagram_count") != 64:
        raise YijingPackError(f"Unexpected manifest schema in {manifest_path}")
    return manifest


def load_verified_corpus(pack_dir: Path) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    manifest = load_verified_manifest(pack_dir)
    if manifest.get("schema_version") != 1:
        raise YijingPackError(f"Expected schema_version 1 private pack in {pack_dir}")
    raw_corpus_file = manifest.get("corpus_file")
    if not isinstance(raw_corpus_file, str) or not raw_corpus_file.strip():
        raise YijingPackError(f"Missing corpus_file in {pack_dir / 'manifest.json'}")
    corpus_file = pack_dir / raw_corpus_file
    if not corpus_file.is_file():
        raise YijingPackError(f"Missing corpus file: {corpus_file}")
    raw_bytes = corpus_file.read_bytes()
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    expected_sha = manifest.get("corpus_sha256")
    if not isinstance(expected_sha, str) or not expected_sha.strip():
        raise YijingPackError(f"Missing corpus_sha256 in {pack_dir / 'manifest.json'}")
    if actual_sha != expected_sha:
        raise YijingPackError(
            f"Corpus SHA-256 mismatch for {corpus_file}: expected {expected_sha}, got {actual_sha}"
        )
    corpus = json.loads(raw_bytes.decode("utf-8"))
    return manifest, corpus


def _load_verified_public_hexagram(
    pack_dir: Path,
    manifest: Dict[str, Any],
    number: int,
    name: str,
) -> Dict[str, Any]:
    fname = f"{number:02d}_{name}.json"
    fpath = pack_dir / fname
    if not fpath.is_file():
        raise YijingPackError(f"Missing public hexagram file: {fpath}")
    raw_bytes = fpath.read_bytes()
    hashes = manifest.get("files_sha256") or {}
    expected_sha = hashes.get(fname)
    if not expected_sha:
        raise YijingPackError(f"Missing SHA-256 entry for {fname} in manifest.json")
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    if actual_sha != expected_sha:
        raise YijingPackError(
            f"Public Yijing SHA-256 mismatch for {fname}: expected {expected_sha}, got {actual_sha}"
        )
    return json.loads(raw_bytes.decode("utf-8"))


def parse_shorthand_expr(expr: str) -> Tuple[str, str, Optional[str]]:
    """Parse expressions like '风泽中孚 之 风雷益 动九二' or '风水涣 六四 之 天水讼'."""
    s = expr.strip()
    yao_match = re.search(
        r"(初九|初六|九二|六二|九三|六三|九四|六四|九五|六五|上九|上六|用九|用六|初爻|二爻|三爻|四爻|五爻|上爻)",
        s,
    )
    if not yao_match:
        raise ValueError(f"未在表达式中识别到动爻（如 九二 / 六四 / 二爻）：{expr}")
    yao_token = yao_match.group(1)
    s_wo_yao = (s[: yao_match.start()] + " " + s[yao_match.end() :]).strip()
    parts = re.split(r"\s*(?:之|⇢|->|→|变)\s*", s_wo_yao)
    parts = [p.strip(" ，,。·:：()（）") for p in parts if p.strip(" ，,。·:：()（）")]
    if not parts:
        raise ValueError(f"未在表达式中识别到本卦：{expr}")
    main_token = parts[0]
    chg_token = parts[1] if len(parts) >= 2 else None
    return main_token, yao_token, chg_token


def _compute_line_relations(main_geom: Dict[str, Any], yao_pos: int) -> Optional[Dict[str, Any]]:
    """Return deterministic peer (ying) and adjacent (cheng/cheng_below/bi) line metadata for lines 1..6."""
    if not (1 <= yao_pos <= 6):
        return None
    yaos = main_geom["yaos"]
    yao_key = zg.YAO_KEYS[yao_pos - 1]
    line_geom = yaos[yao_key]

    peer_pos = yao_pos + 3 if yao_pos <= 3 else yao_pos - 3
    peer_key = zg.YAO_KEYS[peer_pos - 1]
    peer_geom = yaos[peer_key]
    ying_peer = {
        "pos": peer_pos,
        "yao_key": peer_key,
        "code": peer_geom["code"],
        "has_zheng_ying": line_geom["has_zheng_ying"],
        "relation": line_geom["ying"],
        "peer_zhong_zheng": peer_geom["short_zhong_zheng"],
        "peer_is_cheng_gang": peer_geom["is_cheng_gang"],
        "peer_cheng_below": peer_geom["cheng_below"],
        "peer_cheng_above": peer_geom["cheng_above"],
    }

    below_neighbor = None
    if yao_pos > 1:
        b_pos = yao_pos - 1
        b_key = zg.YAO_KEYS[b_pos - 1]
        b_geom = yaos[b_key]
        below_neighbor = {
            "pos": b_pos,
            "yao_key": b_key,
            "code": b_geom["code"],
            "relation": line_geom["cheng_below"],
            "is_cheng_gang": line_geom["is_cheng_gang"],
            "neighbor_zhong_zheng": b_geom["short_zhong_zheng"],
        }

    above_neighbor = None
    if yao_pos < 6:
        a_pos = yao_pos + 1
        a_key = zg.YAO_KEYS[a_pos - 1]
        a_geom = yaos[a_key]
        above_neighbor = {
            "pos": a_pos,
            "yao_key": a_key,
            "code": a_geom["code"],
            "relation": line_geom["cheng_above"],
            "neighbor_is_cheng_gang": a_geom["is_cheng_gang"],
            "neighbor_zhong_zheng": a_geom["short_zhong_zheng"],
        }

    return {
        "ying_peer": ying_peer,
        "below_neighbor": below_neighbor,
        "above_neighbor": above_neighbor,
    }


def _try_load_optional_public_pair(
    public_dir: Optional[Path],
    main_num: int,
    main_name: str,
    chg_num: int,
    chg_name: str,
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
    """Best-effort verified load of bundled public Benyi entries for dual-commentary cross-check."""
    if public_dir is None or not (public_dir / "manifest.json").is_file():
        return None, None
    try:
        pub_manifest = load_verified_manifest(public_dir)
        if pub_manifest.get("schema_version") != 2:
            return None, None
        pub_main = _load_verified_public_hexagram(public_dir, pub_manifest, main_num, main_name)
        pub_chg = (
            pub_main
            if chg_num == main_num
            else _load_verified_public_hexagram(public_dir, pub_manifest, chg_num, chg_name)
        )
        return pub_main, pub_chg
    except (YijingPackError, OSError, ValueError, KeyError):
        return None, None


def _build_private_pack_payload(
    pack_dir: Path,
    main_geom: Dict[str, Any],
    chg_geom: Dict[str, Any],
    hu_num: int,
    yao_key: str,
    yao_pos: int,
    relations: Optional[Dict[str, Any]],
    public_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    main_num = main_geom["number"]
    expected_chg_num = chg_geom["number"]
    manifest, corpus = load_verified_corpus(pack_dir)
    hex_map = corpus.get("hexagrams")
    if not isinstance(hex_map, dict):
        raise YijingPackError(f"Missing hexagrams map in private pack {pack_dir}")
    for req_num in (main_num, expected_chg_num, hu_num):
        if str(req_num) not in hex_map or not isinstance(hex_map[str(req_num)], dict):
            raise YijingPackError(f"Missing hexagram #{req_num} in private pack {pack_dir}")
    main_entry = hex_map[str(main_num)]
    chg_entry = hex_map[str(expected_chg_num)]
    hu_entry = hex_map[str(hu_num)]
    main_yaos = main_entry.get("yaos")
    chg_yaos = chg_entry.get("yaos")
    if not isinstance(main_yaos, dict) or not isinstance(chg_yaos, dict):
        raise YijingPackError(f"Invalid yaos map in private pack {pack_dir}")
    for req_yk in (*zg.YAO_KEYS, yao_key):
        if req_yk not in main_yaos:
            raise YijingPackError(f"Missing line '{req_yk}' for hexagram #{main_num} in private pack {pack_dir}")
    yao_entry = main_yaos[yao_key]
    chg_corr_key = zg.YAO_KEYS[yao_pos - 1] if 1 <= yao_pos <= 6 else None
    chg_corr_yao = chg_yaos.get(chg_corr_key) if chg_corr_key else None

    pub_main, pub_chg = _try_load_optional_public_pair(
        public_dir, main_num, main_geom["name"], expected_chg_num, chg_geom["name"]
    )

    ladder_keys = list(zg.YAO_KEYS)
    if main_num == 1 and "用九" in main_entry["yaos"]:
        ladder_keys.append("用九")
    elif main_num == 2 and "用六" in main_entry["yaos"]:
        ladder_keys.append("用六")

    hexagram_yao_ladder = []
    for yk in ladder_keys:
        ye = main_entry["yaos"][yk]
        yg = main_geom["yaos"][yk]
        hexagram_yao_ladder.append(
            {
                "yao_key": yk,
                "label": ye["label"],
                "is_moving": (yk == yao_key),
                "short_zhong_zheng": yg["short_zhong_zheng"],
                "yao_ci_text": ye["yao_ci"]["text"],
                "xiao_xiang_text": ye["xiao_xiang"]["text"],
            }
        )

    def _enrich_priv_rel(rel_meta: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if rel_meta is None:
            return None
        rk = rel_meta["yao_key"]
        re_obj = main_entry["yaos"][rk]
        item: Dict[str, Any] = {
            **rel_meta,
            "yao_ci_text": re_obj["yao_ci"]["text"],
            "yao_ci_notes": re_obj["yao_ci"].get("notes", []),
            "xiao_xiang_text": re_obj["xiao_xiang"]["text"],
        }
        if pub_main is not None and rk in pub_main.get("yao", {}):
            item["public_benyi"] = pub_main["yao"][rk]["benyi"]
        return item

    relational_lines = (
        {
            "ying_peer": _enrich_priv_rel(relations["ying_peer"]),
            "below_neighbor": _enrich_priv_rel(relations["below_neighbor"]),
            "above_neighbor": _enrich_priv_rel(relations["above_neighbor"]),
        }
        if relations is not None
        else None
    )

    pub_moving_benyi = None
    if pub_main is not None:
        if yao_key in ("用九", "用六") and "yong" in pub_main:
            pub_moving_benyi = pub_main["yong"]["benyi"]
        elif yao_key in pub_main.get("yao", {}):
            pub_moving_benyi = pub_main["yao"][yao_key]["benyi"]

    pub_chg_corr_benyi = None
    if pub_chg is not None and chg_corr_key and chg_corr_key in pub_chg.get("yao", {}):
        pub_chg_corr_benyi = pub_chg["yao"][chg_corr_key]["benyi"]

    main_payload: Dict[str, Any] = {
        "number": main_entry["number"],
        "name": main_entry["name"],
        "gua_ci": main_entry["gua_ci"],
        "tuan": main_entry["tuan"],
        "da_xiang": main_entry["da_xiang"],
        "zong_lun": main_entry["zong_lun"],
        "hexagram_yao_ladder": hexagram_yao_ladder,
    }
    if pub_main is not None:
        main_payload["public_gua_benyi"] = pub_main["gua_benyi"]

    moving_payload: Dict[str, Any] = {
        "yao_key": yao_key,
        "label": yao_entry["label"],
        "yao_ci": yao_entry["yao_ci"],
        "xiao_xiang": yao_entry["xiao_xiang"],
        "relational_lines": relational_lines,
    }
    if pub_moving_benyi is not None:
        moving_payload["public_benyi"] = pub_moving_benyi

    corr_payload: Optional[Dict[str, Any]] = None
    if chg_corr_yao:
        corr_payload = {
            "label": chg_corr_yao["label"],
            "yao_ci_text": chg_corr_yao["yao_ci"]["text"],
            "yao_ci_notes": chg_corr_yao["yao_ci"].get("notes", []),
            "yao_ci_translation": chg_corr_yao["yao_ci"]["translation"],
            "xiao_xiang_text": chg_corr_yao["xiao_xiang"]["text"],
            "xiao_xiang_notes": chg_corr_yao["xiao_xiang"].get("notes", []),
            "xiao_xiang_translation": chg_corr_yao["xiao_xiang"].get("translation", ""),
            "xiao_xiang_explanation": chg_corr_yao["xiao_xiang"].get("explanation", ""),
        }
        if pub_chg_corr_benyi is not None:
            corr_payload["public_benyi"] = pub_chg_corr_benyi

    return {
        "enabled": True,
        "pack_id": manifest["pack_id"],
        "version": manifest["version"],
        "authors": manifest["authors"],
        "corpus_sha256": manifest["corpus_sha256"],
        "main_hexagram": main_payload,
        "moving_line": moving_payload,
        "nuclear_hexagram_brief": {
            "number": hu_entry["number"],
            "name": hu_entry["name"],
            "gua_ci_text": hu_entry["gua_ci"]["text"],
            "gua_ci_translation": hu_entry["gua_ci"]["translation"],
            "tuan_text": hu_entry["tuan"]["text"],
            "tuan_translation": hu_entry["tuan"]["translation"],
        },
        "changed_hexagram": {
            "number": chg_entry["number"],
            "name": chg_entry["name"],
            "gua_ci": chg_entry["gua_ci"],
            "tuan": chg_entry["tuan"],
            "da_xiang": chg_entry["da_xiang"],
            "corresponding_line": corr_payload,
            "zong_lun": chg_entry["zong_lun"],
        },
    }


def _build_public_pack_payload(
    pack_dir: Path,
    manifest: Dict[str, Any],
    main_geom: Dict[str, Any],
    hu_geom: Dict[str, Any],
    chg_geom: Dict[str, Any],
    yao_key: str,
    yao_pos: int,
    relations: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    main_entry = _load_verified_public_hexagram(pack_dir, manifest, main_geom["number"], main_geom["name"])
    hu_entry = (
        main_entry
        if hu_geom["number"] == main_geom["number"]
        else _load_verified_public_hexagram(pack_dir, manifest, hu_geom["number"], hu_geom["name"])
    )
    chg_entry = (
        main_entry
        if chg_geom["number"] == main_geom["number"]
        else _load_verified_public_hexagram(pack_dir, manifest, chg_geom["number"], chg_geom["name"])
    )
    if yao_key in ("用九", "用六"):
        yao_entry = main_entry["yong"]
    else:
        yao_entry = main_entry["yao"][yao_key]

    chg_corr_key = zg.YAO_KEYS[yao_pos - 1] if 1 <= yao_pos <= 6 else None
    chg_corr_yao = chg_entry["yao"].get(chg_corr_key) if chg_corr_key else None

    hexagram_yao_ladder = []
    for yk in zg.YAO_KEYS:
        yobj = main_entry["yao"][yk]
        yg = main_geom["yaos"][yk]
        hexagram_yao_ladder.append(
            {
                "yao_key": yk,
                "label": yobj["label"],
                "is_moving": (yk == yao_key),
                "short_zhong_zheng": yg["short_zhong_zheng"],
                "yao_ci": yobj["yao_ci"],
                "xiao_xiang": yobj["xiang"],
            }
        )
    if main_geom["number"] in (1, 2) and "yong" in main_entry:
        yong_key = "用九" if main_geom["number"] == 1 else "用六"
        yobj = main_entry["yong"]
        yg = main_geom["yaos"][yong_key]
        hexagram_yao_ladder.append(
            {
                "yao_key": yong_key,
                "label": yobj["label"],
                "is_moving": (yong_key == yao_key),
                "short_zhong_zheng": yg["short_zhong_zheng"],
                "yao_ci": yobj["yao_ci"],
                "xiao_xiang": yobj["xiang"],
            }
        )

    def _enrich_pub_rel(rel_meta: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if rel_meta is None:
            return None
        rk = rel_meta["yao_key"]
        robj = main_entry["yao"][rk]
        return {
            **rel_meta,
            "yao_ci": robj["yao_ci"],
            "xiao_xiang": robj["xiang"],
            "benyi": robj["benyi"],
        }

    relational_lines = (
        {
            "ying_peer": _enrich_pub_rel(relations["ying_peer"]),
            "below_neighbor": _enrich_pub_rel(relations["below_neighbor"]),
            "above_neighbor": _enrich_pub_rel(relations["above_neighbor"]),
        }
        if relations is not None
        else None
    )

    return {
        "mode": "public_benyi",
        "enabled": True,
        "schema_version": manifest["schema_version"],
        "source": "《周易》经传（维基文库公版底本）＋ 宋·朱熹《周易本义》（四库全书本）",
        "license": manifest.get("license"),
        "main_hexagram": {
            "number": main_entry["number"],
            "name": main_entry["name"],
            "gua_ci": main_entry["gua_ci"],
            "tuan": main_entry["tuan"],
            "da_xiang": main_entry["gua_xiang"],
            "gua_benyi": main_entry["gua_benyi"],
            "hexagram_yao_ladder": hexagram_yao_ladder,
            "source": main_entry.get("source"),
        },
        "moving_line": {
            "yao_key": yao_key,
            "label": yao_entry["label"],
            "yao_ci": yao_entry["yao_ci"],
            "xiao_xiang": yao_entry["xiang"],
            "benyi": yao_entry["benyi"],
            "relational_lines": relational_lines,
        },
        "nuclear_hexagram_brief": {
            "number": hu_entry["number"],
            "name": hu_entry["name"],
            "gua_ci": hu_entry["gua_ci"],
            "da_xiang": hu_entry["gua_xiang"],
            "gua_benyi": hu_entry["gua_benyi"],
        },
        "changed_hexagram": {
            "number": chg_entry["number"],
            "name": chg_entry["name"],
            "gua_ci": chg_entry["gua_ci"],
            "tuan": chg_entry["tuan"],
            "da_xiang": chg_entry["gua_xiang"],
            "gua_benyi": chg_entry["gua_benyi"],
            "corresponding_line": (
                {
                    "label": chg_corr_yao["label"],
                    "yao_ci": chg_corr_yao["yao_ci"],
                    "xiao_xiang": chg_corr_yao["xiang"],
                    "benyi": chg_corr_yao["benyi"],
                }
                if chg_corr_yao
                else None
            ),
            "source": chg_entry.get("source"),
        },
    }


def unfold_yijing(
    hex_query: Any,
    yao_query: Any,
    changed_query: Optional[Any] = None,
    *,
    pack_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    main_num = zg.resolve_hexagram_number(hex_query)
    yao_pos = zg.parse_yao_position(yao_query, hex_number=main_num)
    main_geom = zg.compute_hexagram_geometry(main_num)

    if yao_pos == 7:
        yao_key = "用九" if main_num == 1 else "用六"
    else:
        yao_key = zg.YAO_KEYS[yao_pos - 1]
    line_geom = main_geom["yaos"][yao_key]

    expected_chg_num = line_geom["changed_number"]
    if changed_query is not None and str(changed_query).strip():
        provided_chg_num = zg.resolve_hexagram_number(changed_query)
        if provided_chg_num != expected_chg_num:
            raise ValueError(
                f"变卦校验不一致：{main_geom['name']} 动 {line_geom['code']}({yao_key}) "
                f"应变为 #{expected_chg_num} {line_geom['changed_name']}，"
                f"但输入为 #{provided_chg_num} {zg.BY_NUMBER[provided_chg_num]['name']}"
            )

    chg_geom = zg.compute_hexagram_geometry(expected_chg_num)
    hu_num = main_geom["hu_gua"]["number"]
    hu_geom = zg.compute_hexagram_geometry(hu_num)
    relations = _compute_line_relations(main_geom, yao_pos)
    moving_geom_out = {**line_geom, "relations": relations}
    hexagram_lines_compact = [
        {
            "pos": idx + 1,
            "yao_key": yk,
            "code": main_geom["yaos"][yk]["code"],
            "is_moving": (yk == yao_key),
            "short_zhong_zheng": main_geom["yaos"][yk]["short_zhong_zheng"],
            "ying": main_geom["yaos"][yk]["ying"],
            "is_cheng_gang": main_geom["yaos"][yk]["is_cheng_gang"],
        }
        for idx, yk in enumerate(zg.YAO_KEYS)
    ]

    result: Dict[str, Any] = {
        "_notice": "周易卦爻空间标尺已展开（纯几何模式）；请在 Phase 3.5 / Phase 4 跨符号校验中按爻位约束使用，勿退回无锚点自由发挥。",
        "summary": {
            "expression": f"{main_geom['name']}（动{line_geom['code']}）⇢ {chg_geom['name']}",
            "main_structure": main_geom["structure_compact"],
            "moving_line_ruler": line_geom["ruler_compact"],
            "changed_structure": chg_geom["structure_compact"],
        },
        "geometry": {
            "main_hexagram": {
                **{k: v for k, v in main_geom.items() if k != "yaos"},
                "hexagram_lines_compact": hexagram_lines_compact,
            },
            "moving_line": moving_geom_out,
            "nuclear_hexagram": {k: v for k, v in hu_geom.items() if k != "yaos"},
            "changed_hexagram": {k: v for k, v in chg_geom.items() if k != "yaos"},
        },
        "commentary_pack": {"mode": "disabled", "enabled": False},
        "yizhu_pack": {"enabled": False},
    }

    if pack_dir is not None:
        manifest = load_verified_manifest(pack_dir)
        sv = manifest.get("schema_version")
        if sv == 1:
            priv_payload = _build_private_pack_payload(
                pack_dir,
                main_geom,
                chg_geom,
                hu_num,
                yao_key,
                yao_pos,
                relations,
                public_dir=_default_public_dir(SKILL_DIR),
            )
            result["yizhu_pack"] = priv_payload
            result["commentary_pack"] = {"mode": "private_yizhu", **priv_payload}
            result["_notice"] = (
                "周易卦爻空间标尺与本地挂载注疏包已展开；"
                "请在 Phase 3.5 / Phase 4 跨符号校验中按爻位约束与注疏实据使用，勿退回无锚点自由发挥。"
            )
        elif sv == 2:
            result["commentary_pack"] = _build_public_pack_payload(
                pack_dir, manifest, main_geom, hu_geom, chg_geom, yao_key, yao_pos, relations
            )
            result["_notice"] = (
                "周易卦爻空间标尺与公版经传／朱熹《周易本义》短注已展开；"
                "请在 Phase 3.5 / Phase 4 跨符号校验中按爻位约束与经传本义实据使用，勿退回无锚点自由发挥。"
            )
        else:
            raise YijingPackError(f"Unsupported manifest schema_version={sv} in {pack_dir}")

    return result


def main(argv: Optional[list[str]] = None) -> int:
    reconf = getattr(sys.stdout, "reconfigure", None)
    if callable(reconf):
        reconf(encoding="utf-8")
    reconf_err = getattr(sys.stderr, "reconfigure", None)
    if callable(reconf_err):
        reconf_err(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="Unfold Zhouyi hexagram/moving-line spatial geometry and verified commentary."
    )
    parser.add_argument("expr", nargs="?", help="Optional shorthand, e.g. '风泽中孚 之 风雷益 动九二'")
    parser.add_argument("--hex", dest="hex_query", help="Main hexagram name or number (1..64)")
    parser.add_argument("--yao", dest="yao_query", help="Moving line (1..6, 初爻..上爻, or 初九..上六)")
    parser.add_argument("--changed", dest="changed_query", help="Optional changed hexagram for fail-closed verification")
    parser.add_argument("--yijing-pack", dest="yijing_pack", help="Explicit path to a Yijing commentary pack")
    parser.add_argument("--no-yijing-pack", action="store_true", help="Disable commentary pack (geometry only)")
    args = parser.parse_args(argv)

    try:
        if args.expr and not args.hex_query:
            main_q, yao_q, chg_q = parse_shorthand_expr(args.expr)
            if args.yao_query:
                yao_q = args.yao_query
            if args.changed_query:
                chg_q = args.changed_query
        else:
            if not args.hex_query or not args.yao_query:
                parser.error("Provide either a shorthand expression or both --hex and --yao.")
            main_q, yao_q, chg_q = args.hex_query, args.yao_query, args.changed_query

        pack_dir = resolve_yijing_pack(
            args.yijing_pack,
            disabled=args.no_yijing_pack,
            config_dir=SKILL_DIR,
        )
        payload = unfold_yijing(main_q, yao_q, chg_q, pack_dir=pack_dir)
    except (YijingPackError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
