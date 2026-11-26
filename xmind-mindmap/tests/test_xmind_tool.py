import json
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "xmind_tool.py"
TMP = ROOT / "tests" / "_tmp"
TMP.mkdir(exist_ok=True)

class XMindToolTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)

    def sample_spec(self):
        return {
            "title": "项目规划",
            "sheets": [{
                "title": "项目规划",
                "rootTopic": {
                    "id": "root-1", "title": "项目规划", "children": [
                        {"id": "goal-1", "title": "目标", "children": [
                            {"id": "g1-1", "title": "范围", "children": []}
                        ]},
                        {"id": "plan-1", "title": "计划", "children": []}
                    ]
                }
            }]
        }

    def paths(self, stem):
        return TMP / f"{stem}.json", TMP / f"{stem}.xmind"

    def test_create_writes_valid_content_json_package(self):
        spec_path, out_path = self.paths("create")
        spec_path.write_text(json.dumps(self.sample_spec(), ensure_ascii=False), encoding="utf-8")
        result = self.run_cli("create", "--spec", spec_path, "--output", out_path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(out_path.exists())
        with zipfile.ZipFile(out_path) as zf:
            self.assertIn("content.json", zf.namelist())
            content = json.loads(zf.read("content.json"))
        self.assertEqual(content[0]["rootTopic"]["title"], "项目规划")

    def test_create_writes_modern_xmind_desktop_envelope(self):
        spec_path, out_path = self.paths("desktop-envelope")
        spec_path.write_text(json.dumps(self.sample_spec(), ensure_ascii=False), encoding="utf-8")
        result = self.run_cli("create", "--spec", spec_path, "--output", out_path)
        self.assertEqual(result.returncode, 0, result.stderr)
        with zipfile.ZipFile(out_path) as zf:
            names = set(zf.namelist())
            content = json.loads(zf.read("content.json"))
            metadata = json.loads(zf.read("metadata.json"))
        self.assertIn("cache.json", names)
        self.assertIn("content.xml", names)
        self.assertIn("Thumbnails/thumbnail.png", names)
        self.assertEqual(metadata["dataStructureVersion"], "3")
        self.assertEqual(metadata["layoutEngineVersion"], "5")
        sheet = content[0]
        self.assertIn("revisionId", sheet)
        self.assertIn("theme", sheet)
        self.assertEqual(sheet["rootTopic"]["structureClass"], "org.xmind.ui.logic.right")

    def test_create_writes_xmind_compatible_manifest_entries(self):
        spec_path, out_path = self.paths("manifest")
        spec_path.write_text(json.dumps(self.sample_spec(), ensure_ascii=False), encoding="utf-8")
        result = self.run_cli("create", "--spec", spec_path, "--output", out_path)
        self.assertEqual(result.returncode, 0, result.stderr)
        with zipfile.ZipFile(out_path) as zf:
            manifest = json.loads(zf.read("manifest.json"))
        self.assertIn("file-entries", manifest)
        self.assertNotIn("fileEntries", manifest)

    def test_inspect_returns_stable_outline_with_ids(self):
        spec_path, out_path = self.paths("inspect")
        spec_path.write_text(json.dumps(self.sample_spec(), ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.run_cli("create", "--spec", spec_path, "--output", out_path).returncode, 0)
        result = self.run_cli("inspect", out_path)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["sheets"][0]["title"], "项目规划")
        self.assertIn("goal-1", result.stdout)
        self.assertIn("范围", result.stdout)

    def test_validate_rejects_package_without_content_json(self):
        bad_path = TMP / "bad.xmind"
        with zipfile.ZipFile(bad_path, "w") as zf:
            zf.writestr("metadata.json", "{}")
        result = self.run_cli("validate", bad_path)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("content.json", result.stderr)

if __name__ == "__main__":
    unittest.main()

class EditTests(unittest.TestCase):
    def create_map(self, stem):
        helper = XMindToolTests()
        spec_path, out_path = helper.paths(stem)
        spec_path.write_text(json.dumps(helper.sample_spec(), ensure_ascii=False), encoding="utf-8")
        result = helper.run_cli("create", "--spec", spec_path, "--output", out_path)
        self.assertEqual(result.returncode, 0, result.stderr)
        return helper, out_path

    def test_edit_can_rename_add_move_and_delete_nodes(self):
        helper, source = self.create_map("edit")
        operations = TMP / "edit-ops.json"
        target = TMP / "edit-output.xmind"
        operations.write_text(json.dumps([
            {"op": "rename", "target": "goal-1", "title": "目标与范围"},
            {"op": "add", "parent": "plan-1", "node": {"id": "milestone-1", "title": "里程碑"}},
            {"op": "move", "target": "g1-1", "parent": "plan-1"},
            {"op": "delete", "target": "goal-1"},
        ], ensure_ascii=False), encoding="utf-8")
        result = helper.run_cli("edit", source, "--operations", operations, "--output", target)
        self.assertEqual(result.returncode, 0, result.stderr)
        inspected = json.loads(helper.run_cli("inspect", target).stdout)
        outline = json.dumps(inspected, ensure_ascii=False)
        self.assertNotIn("目标与范围", outline)
        self.assertIn("里程碑", outline)
        self.assertIn("范围", outline)

    def test_edit_rejects_ambiguous_title_target(self):
        helper = XMindToolTests()
        spec = helper.sample_spec()
        spec["sheets"][0]["rootTopic"]["children"].append({"id": "plan-2", "title": "计划", "children": []})
        spec_path, source = helper.paths("ambiguous")
        spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(helper.run_cli("create", "--spec", spec_path, "--output", source).returncode, 0)
        operations = TMP / "ambiguous-ops.json"
        target = TMP / "ambiguous-output.xmind"
        operations.write_text(json.dumps([{"op": "rename", "target": "计划", "title": "新计划"}], ensure_ascii=False), encoding="utf-8")
        result = helper.run_cli("edit", source, "--operations", operations, "--output", target)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("多个节点", result.stderr)

    def test_edit_preserves_non_content_package_members(self):
        helper, source = self.create_map("preserve")
        with zipfile.ZipFile(source, "a") as zf:
            zf.writestr("custom/data.txt", "keep me")
        source_bytes = source.read_bytes()
        operations = TMP / "preserve-ops.json"
        target = TMP / "preserve-output.xmind"
        operations.write_text(json.dumps([{"op": "rename", "target": "plan-1", "title": "实施计划"}], ensure_ascii=False), encoding="utf-8")
        result = helper.run_cli("edit", source, "--operations", operations, "--output", target)
        self.assertEqual(result.returncode, 0, result.stderr)
        with zipfile.ZipFile(target) as zf:
            self.assertEqual(zf.read("custom/data.txt"), b"keep me")
        self.assertEqual(source.read_bytes(), source_bytes)


class RoundTripTests(unittest.TestCase):
    def test_example_round_trips_through_create_inspect_and_edit(self):
        example = ROOT / "examples" / "generate-project.json"
        self.assertTrue(example.exists())
        spec = json.loads(example.read_text(encoding="utf-8"))
        helper = XMindToolTests()
        spec_path = TMP / "example-spec.json"
        source = TMP / "example-source.xmind"
        operations = TMP / "example-ops.json"
        target = TMP / "example-edited.xmind"
        spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(helper.run_cli("create", "--spec", spec_path, "--output", source).returncode, 0)
        self.assertEqual(helper.run_cli("validate", source).returncode, 0)
        operations.write_text(json.dumps([{"op": "add", "parent": "project-plan", "node": {"id": "review", "title": "复盘"}}], ensure_ascii=False), encoding="utf-8")
        self.assertEqual(helper.run_cli("edit", source, "--operations", operations, "--output", target).returncode, 0)
        inspected = json.loads(helper.run_cli("inspect", target).stdout)
        self.assertIn("复盘", json.dumps(inspected, ensure_ascii=False))

