"""Tests for public-domain Zhouyi corpus integrity and dual-mode yijing_unfold CLI."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
YIJING_DIR = ROOT / "data" / "yijing"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


zg = _load_module("test_zhouyi_geometry_mod", ROOT / "zhouyi_geometry.py")
yu = _load_module("test_yijing_unfold_mod", ROOT / "yijing_unfold.py")


class PublicYijingCorpusTests(unittest.TestCase):
    def test_64_hexagrams_386_lines_integrity_and_zero_legacy_leak(self):
        manifest_path = YIJING_DIR / "manifest.json"
        self.assertTrue(manifest_path.is_file())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema_version"], 2)
        self.assertEqual(manifest["hexagram_count"], 64)
        self.assertEqual(manifest["line_count"], 386)
        self.assertEqual(len(manifest["files_sha256"]), 64)

        forbidden_re = re.compile(
            r"抓到俘虏|抓获俘虏|吉利的贞卜|战胜殷商|周易第\d+卦|黄寿祺|张善文|周易译注|gua_baihua|bian_gua"
        )
        total_lines = 0

        for num in range(1, 65):
            meta = zg.BY_NUMBER[num]
            fname = f"{num:02d}_{meta['name']}.json"
            fpath = YIJING_DIR / fname
            self.assertTrue(fpath.is_file(), f"Missing {fname}")
            raw_bytes = fpath.read_bytes()
            self.assertEqual(
                hashlib.sha256(raw_bytes).hexdigest(),
                manifest["files_sha256"][fname],
                f"SHA-256 mismatch for {fname}",
            )
            raw_text = raw_bytes.decode("utf-8")
            self.assertNotIn("&", raw_text, f"HTML entity residual in {fname}")
            self.assertFalse(forbidden_re.search(raw_text), f"Forbidden term in {fname}")
            self.assertFalse(any(ord(c) >= 0x20000 for c in raw_text), f"CJK Ext-B+ char in {fname}")

            data = json.loads(raw_text)
            self.assertEqual(data["number"], num)
            self.assertEqual(data["name"], meta["name"])
            self.assertNotIn("gua_baihua", data)
            for field in ("gua_ci", "tuan", "gua_xiang", "gua_benyi"):
                self.assertIsInstance(data.get(field), str)
                self.assertGreaterEqual(len(data[field].strip()), 3, f"{fname} missing {field}")
            self.assertRegex(data["gua_benyi"], r"[，。；：、！？]")

            for idx, yk in enumerate(zg.YAO_KEYS):
                yobj = data["yao"][yk]
                self.assertNotIn("baihua", yobj)
                self.assertNotIn("bian_gua", yobj)
                expected_code = zg.line_code(idx + 1, meta["lines"][idx])
                self.assertEqual(yobj["label"], expected_code)
                self.assertTrue(yobj["yao_ci"].startswith(expected_code + "："), f"{fname} {yk}: {yobj['yao_ci']}")
                body = yobj["yao_ci"].split("：", 1)[1]
                self.assertGreaterEqual(len(re.findall(r"[\u4e00-\u9fff]", body)), 2)
                self.assertGreaterEqual(len(yobj["xiang"].strip()), 3)
                self.assertGreaterEqual(len(yobj["benyi"].strip()), 3)
                self.assertRegex(yobj["benyi"], r"[，。；：、！？]")
                total_lines += 1

            if num in (1, 2):
                yong = data["yong"]
                self.assertEqual(yong["label"], "用九" if num == 1 else "用六")
                self.assertGreaterEqual(len(yong["benyi"].strip()), 5)
                self.assertIsInstance(data.get("wen_yan"), list)
                self.assertGreaterEqual(len(data["wen_yan"]), 5)
                total_lines += 1

        self.assertEqual(total_lines, 386)
        bo = json.loads((YIJING_DIR / "23_山地剥.json").read_text(encoding="utf-8"))
        self.assertEqual(bo["gua_ci"], "剥：不利有攸往。")
        self.assertIn("得舆", bo["yao"]["上爻"]["yao_ci"])
        sun = json.loads((YIJING_DIR / "41_山泽损.json").read_text(encoding="utf-8"))
        self.assertIn("已事遄往", sun["yao"]["初爻"]["yao_ci"])
        zhongfu = json.loads((YIJING_DIR / "61_风泽中孚.json").read_text(encoding="utf-8"))
        self.assertIn("月几望", zhongfu["yao"]["四爻"]["yao_ci"])
        bi = json.loads((YIJING_DIR / "08_水地比.json").read_text(encoding="utf-8"))
        self.assertFalse(bi["gua_benyi"].startswith("比，毗意反"))
        dun = json.loads((YIJING_DIR / "33_天山遁.json").read_text(encoding="utf-8"))
        self.assertFalse(dun["yao"]["四爻"]["benyi"].startswith("好，呼报反"))
        feng = json.loads((YIJING_DIR / "55_雷火丰.json").read_text(encoding="utf-8"))
        self.assertTrue(feng["yao"]["初爻"]["yao_ci"].startswith("初九：遇其配主"))
        self.assertNotIn("归妹以娣", json.dumps(feng, ensure_ascii=False))
        tai = json.loads((YIJING_DIR / "11_地天泰.json").read_text(encoding="utf-8"))
        self.assertIn("小往大来", tai["gua_ci"])


class YijingUnfoldCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="yijing-unfold-test-")
        self.scratch = Path(self.tmp.name).resolve()
        self.addCleanup(self.tmp.cleanup)
        self.pkg = self.scratch / "installed_skill"
        self.pkg.mkdir()
        shutil.copy2(ROOT / "zhouyi_geometry.py", self.pkg)
        shutil.copy2(ROOT / "yijing_unfold.py", self.pkg)
        shutil.copytree(YIJING_DIR, self.pkg / "data" / "yijing")
        self.env = os.environ.copy()
        self.env.pop("SYMBOL_ANCHOR_YIJING_DATA", None)
        self.env["PYTHONDONTWRITEBYTECODE"] = "1"

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        cmd = [sys.executable, "-X", "utf8", "-B", str(self.pkg / "yijing_unfold.py"), *args]
        return subprocess.run(cmd, cwd=self.scratch, env=self.env, capture_output=True, text=True, encoding="utf-8", timeout=30)

    def test_default_public_mode_returns_geometry_and_benyi(self):
        run = self.run_cli("--hex", "风泽中孚", "--yao", "九二", "--changed", "风雷益")
        self.assertEqual(run.returncode, 0, run.stderr)
        out = json.loads(run.stdout)
        self.assertEqual(out["commentary_pack"]["mode"], "public_benyi")
        self.assertTrue(out["commentary_pack"]["enabled"])
        self.assertFalse(out["yizhu_pack"]["enabled"])
        self.assertEqual(out["commentary_pack"]["main_hexagram"]["name"], "风泽中孚")
        self.assertIn("豚鱼吉", out["commentary_pack"]["main_hexagram"]["gua_ci"])
        self.assertIn("九二", out["commentary_pack"]["moving_line"]["yao_ci"])
        self.assertIn("鸣鹤在阴", out["commentary_pack"]["moving_line"]["yao_ci"])
        self.assertTrue(out["commentary_pack"]["moving_line"]["benyi"])
        self.assertNotIn("周易译注", out["_notice"])

    def test_no_yijing_pack_returns_pure_geometry_only(self):
        run = self.run_cli("--hex", "1", "--yao", "用九", "--no-yijing-pack")
        self.assertEqual(run.returncode, 0, run.stderr)
        out = json.loads(run.stdout)
        self.assertEqual(out["commentary_pack"]["mode"], "disabled")
        self.assertFalse(out["commentary_pack"]["enabled"])
        self.assertFalse(out["yizhu_pack"]["enabled"])
        self.assertEqual(out["geometry"]["changed_hexagram"]["name"], "坤为地")

    def test_invalid_explicit_yijing_pack_fails_closed(self):
        run = self.run_cli("--hex", "乾", "--yao", "初九", "--yijing-pack", str(self.scratch / "missing_pack"))
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(run.stdout, "")
        self.assertIn("error", json.loads(run.stderr))

    def test_schema_v1_requires_nonempty_sha256_and_matches_bytes(self):
        v1_dir = self.scratch / "priv_v1"
        v1_dir.mkdir()
        corpus_bytes = json.dumps({"hexagrams": {}}, ensure_ascii=False).encode("utf-8")
        (v1_dir / "zhouyi_yizhu_64.json").write_bytes(corpus_bytes)

        # Missing corpus_sha256 must fail-closed
        (v1_dir / "manifest.json").write_text(
            json.dumps({"schema_version": 1, "hexagram_count": 64, "corpus_file": "zhouyi_yizhu_64.json"}),
            encoding="utf-8",
        )
        run_missing = self.run_cli("--hex", "乾", "--yao", "初九", "--yijing-pack", str(v1_dir))
        self.assertNotEqual(run_missing.returncode, 0)
        self.assertIn("corpus_sha256", json.loads(run_missing.stderr)["error"])

        # Tampered corpus must fail-closed on SHA-256 mismatch
        (v1_dir / "manifest.json").write_text(
            json.dumps({
                "schema_version": 1,
                "hexagram_count": 64,
                "corpus_file": "zhouyi_yizhu_64.json",
                "corpus_sha256": "0" * 64,
            }),
            encoding="utf-8",
        )
        run_bad_sha = self.run_cli("--hex", "乾", "--yao", "初九", "--yijing-pack", str(v1_dir))
        self.assertNotEqual(run_bad_sha.returncode, 0)
        self.assertIn("mismatch", json.loads(run_bad_sha.stderr)["error"])

    def test_strict_yao_polarity_and_yong_validation_plus_all_386_valid_lines(self):
        # Mismatched yin/yang or invalid '7'/Yong must fail-closed with JSON error on stderr
        for bad_hex, bad_yao in [("乾", "初六"), ("乾", "用六"), ("坤", "用九"), ("屯", "7"), ("屯", "用九")]:
            with self.subTest(hex=bad_hex, yao=bad_yao):
                run = self.run_cli("--hex", bad_hex, "--yao", bad_yao)
                self.assertNotEqual(run.returncode, 0)
                self.assertEqual(run.stdout, "")
                self.assertIn("error", json.loads(run.stderr))

        # All 386 valid (hex, yao) pairs unfold cleanly without raising
        for num in range(1, 65):
            meta = zg.BY_NUMBER[num]
            for pos in range(1, 7):
                code = zg.line_code(pos, meta["lines"][pos - 1])
                res = yu.unfold_yijing(num, code, pack_dir=YIJING_DIR)
                self.assertEqual(res["commentary_pack"]["moving_line"]["label"], code)
        self.assertEqual(yu.unfold_yijing(1, "用九", pack_dir=YIJING_DIR)["commentary_pack"]["moving_line"]["label"], "用九")
        self.assertEqual(yu.unfold_yijing(2, "用六", pack_dir=YIJING_DIR)["commentary_pack"]["moving_line"]["label"], "用六")

    def test_yao_ladder_and_relational_lines_expose_differential_and_peer_mechanics(self):
        # Hexagram 18 Gu line 9-2 -> Hexagram 52 Gen: 4 father lines vs 1 mother line in ladder
        gu = yu.unfold_yijing("山风蛊", "九二", "艮为山", pack_dir=YIJING_DIR)
        ladder = gu["commentary_pack"]["main_hexagram"]["hexagram_yao_ladder"]
        self.assertEqual(len(ladder), 6)
        moving_items = [x for x in ladder if x["is_moving"]]
        self.assertEqual(len(moving_items), 1)
        self.assertEqual(moving_items[0]["label"], "九二")
        self.assertIn("干母之蛊", moving_items[0]["yao_ci"])
        father_lines = [x["label"] for x in ladder if "父之蛊" in x["yao_ci"]]
        self.assertEqual(father_lines, ["初六", "九三", "六四", "六五"])
        self.assertIn("未退听也", gu["commentary_pack"]["changed_hexagram"]["corresponding_line"]["xiao_xiang"])

        # Hexagram 50 Ding line 9-2 -> Hexagram 56 Lv: ying_peer 6-5 carries cheng_gang (乘九四)
        ding = yu.unfold_yijing("火风鼎", "九二", "火山旅", pack_dir=YIJING_DIR)
        rels = ding["commentary_pack"]["moving_line"]["relational_lines"]
        self.assertIsNotNone(rels)
        self.assertEqual(rels["ying_peer"]["code"], "六五")
        self.assertTrue(rels["ying_peer"]["has_zheng_ying"])
        self.assertTrue(rels["ying_peer"]["peer_is_cheng_gang"])
        self.assertIn("下乘九四", rels["ying_peer"]["peer_cheng_below"])
        self.assertIn("鼎黄耳", rels["ying_peer"]["yao_ci"])
        self.assertEqual(rels["below_neighbor"]["code"], "初六")
        self.assertIn("鼎颠趾", rels["below_neighbor"]["yao_ci"])
        self.assertEqual(rels["above_neighbor"]["code"], "九三")
        self.assertIn("鼎耳革", rels["above_neighbor"]["yao_ci"])

        # Boundary lines: line 1 has no below_neighbor; line 6 has no above_neighbor; Yong has relations=None + 7-entry ladder
        qian_1 = yu.unfold_yijing(1, "初九", pack_dir=YIJING_DIR)
        self.assertIsNone(qian_1["commentary_pack"]["moving_line"]["relational_lines"]["below_neighbor"])
        self.assertEqual(qian_1["commentary_pack"]["moving_line"]["relational_lines"]["above_neighbor"]["code"], "九二")
        self.assertEqual(len(qian_1["commentary_pack"]["main_hexagram"]["hexagram_yao_ladder"]), 7)

        qian_6 = yu.unfold_yijing(1, "上九", pack_dir=YIJING_DIR)
        self.assertIsNone(qian_6["commentary_pack"]["moving_line"]["relational_lines"]["above_neighbor"])
        self.assertEqual(qian_6["commentary_pack"]["moving_line"]["relational_lines"]["below_neighbor"]["code"], "九五")

        qian_yong = yu.unfold_yijing(1, "用九", pack_dir=YIJING_DIR)
        self.assertIsNone(qian_yong["geometry"]["moving_line"]["relations"])
        self.assertIsNone(qian_yong["commentary_pack"]["moving_line"]["relational_lines"])

    def test_schema_v1_enriches_ladder_relations_and_dual_public_benyi_when_available(self):
        v1_dir = self.scratch / "priv_v1_full"
        v1_dir.mkdir()

        def _fake_yao(label: str, text: str, note: str, xiang: str) -> dict:
            return {
                "label": label,
                "yao_ci": {"text": text, "notes": [note], "translation": f"译:{text}", "explanation": ""},
                "xiao_xiang": {"text": xiang, "notes": [f"象注:{label}"], "translation": f"译:{xiang}", "explanation": ""},
            }

        def _fake_hex(num: int, name: str) -> dict:
            meta = zg.BY_NUMBER[num]
            yaos = {}
            for idx, yk in enumerate(zg.YAO_KEYS):
                code = zg.line_code(idx + 1, meta["lines"][idx])
                yaos[yk] = _fake_yao(code, f"{code}，爻辞{num}-{idx+1}", f"注{num}-{idx+1}", f"象{num}-{idx+1}")
            return {
                "number": num,
                "name": name,
                "gua_ci": {"text": f"{name}卦辞", "notes": [], "translation": "卦译", "explanation": ""},
                "tuan": {"text": f"{name}彖", "notes": [], "translation": "彖译", "explanation": ""},
                "da_xiang": {"text": f"{name}大象", "notes": [], "translation": "大象译", "explanation": ""},
                "zong_lun": f"{name}总论",
                "yaos": yaos,
            }

        corpus_obj = {
            "hexagrams": {
                "50": _fake_hex(50, "火风鼎"),
                "56": _fake_hex(56, "火山旅"),
                "43": _fake_hex(43, "泽天夬"),
            }
        }
        corpus_bytes = json.dumps(corpus_obj, ensure_ascii=False).encode("utf-8")
        (v1_dir / "zhouyi_yizhu_64.json").write_bytes(corpus_bytes)
        (v1_dir / "manifest.json").write_text(
            json.dumps({
                "schema_version": 1,
                "pack_id": "test-priv-pack",
                "version": "1.0.0",
                "authors": "Test",
                "hexagram_count": 64,
                "corpus_file": "zhouyi_yizhu_64.json",
                "corpus_sha256": hashlib.sha256(corpus_bytes).hexdigest(),
            }),
            encoding="utf-8",
        )

        # CLI run inside self.pkg where data/yijing (public schema v2) is also present -> dual Benyi attached
        run = self.run_cli("--hex", "火风鼎", "--yao", "九二", "--changed", "火山旅", "--yijing-pack", str(v1_dir))
        self.assertEqual(run.returncode, 0, run.stderr)
        out = json.loads(run.stdout)
        self.assertEqual(out["commentary_pack"]["mode"], "private_yizhu")
        self.assertEqual(len(out["commentary_pack"]["main_hexagram"]["hexagram_yao_ladder"]), 6)
        self.assertIn("我仇，谓初", out["commentary_pack"]["moving_line"]["public_benyi"])
        self.assertEqual(out["commentary_pack"]["moving_line"]["relational_lines"]["ying_peer"]["code"], "六五")
        self.assertIn("黄耳", out["commentary_pack"]["moving_line"]["relational_lines"]["ying_peer"]["public_benyi"])
        corr = out["commentary_pack"]["changed_hexagram"]["corresponding_line"]
        self.assertEqual(corr["label"], "六二")
        self.assertEqual(corr["xiao_xiang_notes"], ["象注:六二"])
        self.assertTrue(corr["public_benyi"])

        # Schema v1 missing 用九 on hexagram 1 must fail-closed with clean JSON error (no uncaught KeyError)
        corpus_no_yong = {
            "hexagrams": {
                "1": _fake_hex(1, "乾为天"),
                "2": _fake_hex(2, "坤为地"),
            }
        }
        b_no_yong = json.dumps(corpus_no_yong, ensure_ascii=False).encode("utf-8")
        (v1_dir / "zhouyi_yizhu_64.json").write_bytes(b_no_yong)
        (v1_dir / "manifest.json").write_text(
            json.dumps({
                "schema_version": 1,
                "pack_id": "test-priv-pack",
                "version": "1.0.0",
                "authors": "Test",
                "hexagram_count": 64,
                "corpus_file": "zhouyi_yizhu_64.json",
                "corpus_sha256": hashlib.sha256(b_no_yong).hexdigest(),
            }),
            encoding="utf-8",
        )
        run_no_yong = self.run_cli("--hex", "乾为天", "--yao", "用九", "--yijing-pack", str(v1_dir))
        self.assertNotEqual(run_no_yong.returncode, 0)
        self.assertEqual(run_no_yong.stdout, "")
        self.assertIn("用九", json.loads(run_no_yong.stderr)["error"])

        # Schema v1 with 用九 unfolds cleanly with 7-entry ladder and relations=None
        corpus_with_yong = json.loads(b_no_yong.decode("utf-8"))
        corpus_with_yong["hexagrams"]["1"]["yaos"]["用九"] = _fake_yao("用九", "用九，见群龙无首，吉。", "注用九", "象用九")
        b_with_yong = json.dumps(corpus_with_yong, ensure_ascii=False).encode("utf-8")
        (v1_dir / "zhouyi_yizhu_64.json").write_bytes(b_with_yong)
        (v1_dir / "manifest.json").write_text(
            json.dumps({
                "schema_version": 1,
                "pack_id": "test-priv-pack",
                "version": "1.0.0",
                "authors": "Test",
                "hexagram_count": 64,
                "corpus_file": "zhouyi_yizhu_64.json",
                "corpus_sha256": hashlib.sha256(b_with_yong).hexdigest(),
            }),
            encoding="utf-8",
        )
        run_with_yong = self.run_cli("--hex", "乾为天", "--yao", "用九", "--yijing-pack", str(v1_dir))
        self.assertEqual(run_with_yong.returncode, 0, run_with_yong.stderr)
        out_yong = json.loads(run_with_yong.stdout)
        self.assertEqual(len(out_yong["commentary_pack"]["main_hexagram"]["hexagram_yao_ladder"]), 7)
        self.assertIsNone(out_yong["commentary_pack"]["moving_line"]["relational_lines"])
        self.assertTrue(out_yong["commentary_pack"]["moving_line"]["public_benyi"])

    def test_public_docs_scripts_and_lens_have_no_private_pack_leak(self):
        lens_path = ROOT / "references" / "yijing-structural-lens.md"
        self.assertTrue(lens_path.is_file())
        leak_re = re.compile(r"黄寿祺|张善文|周易译注|zhouyi_yizhu")
        for rel in (
            "yijing_unfold.py",
            "zhouyi_geometry.py",
            "SKILL.md",
            "README.md",
            "CHANGELOG.md",
            "SOURCES.md",
            "references/yijing-structural-lens.md",
            "references/input-and-evidence.md",
            "references/meaning-pack.md",
            "references/voice-paragraph.md",
        ):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertFalse(leak_re.search(text), f"Private pack term leaked into public file: {rel}")


if __name__ == "__main__":
    unittest.main()
