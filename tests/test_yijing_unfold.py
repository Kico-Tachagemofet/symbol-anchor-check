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


if __name__ == "__main__":
    unittest.main()
