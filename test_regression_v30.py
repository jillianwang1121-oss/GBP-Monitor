import ast
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).parent


class V30Regression(unittest.TestCase):
    def test_all_python_syntax(self):
        for path in ROOT.glob("*.py"):
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))

    def test_required_delivery_files(self):
        required = ["app_v30.py", "scheduler.py", "cloud_storage.py", "alert_store.py",
                    "auth.py", "healthcheck.py", "backup_restore.py", "migrate.py",
                    "Dockerfile", "docker-compose.yml", ".env.example",
                    "scripts/install.sh", "scripts/deploy.sh", "scripts/backup.sh",
                    "scripts/restore.sh"]
        self.assertFalse([name for name in required if not (ROOT / name).exists()])

    def test_seven_workspaces_and_bilingual_mobile_are_preserved(self):
        tree = ast.parse((ROOT / "ui_navigation.py").read_text(encoding="utf-8"))
        pages = next(ast.literal_eval(node.value) for node in tree.body
                     if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "PAGES" for t in node.targets))
        self.assertEqual(len(pages), 7)
        for name in ["english_workspace.py", "mobile_theme.py", "navigation_v26.py"]:
            self.assertTrue((ROOT / name).exists())

    def test_source_allowlist_is_fail_closed(self):
        from source_policy import approved_names
        with patch.dict(os.environ, {"GBP_MONITOR_ALLOWED_SOURCES": ""}, clear=False):
            with self.assertRaises(ValueError):
                approved_names(["中国银行"])
        with patch.dict(os.environ, {"GBP_MONITOR_ALLOWED_SOURCES": "不存在银行"}, clear=False):
            with self.assertRaises(ValueError):
                approved_names(["中国银行"])
        self.assertEqual(approved_names(["中国银行"], "中国银行"), ["中国银行"])

    def test_shared_snapshot_roundtrip(self):
        import cloud_storage
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "snapshot.json"
            with patch.object(cloud_storage, "SNAPSHOT_PATH", path):
                cloud_storage.write_snapshot([{"银行": "测试"}], {}, {"saved_rows": 1})
                payload = cloud_storage.read_snapshot()
                self.assertEqual(payload["rates"][0]["银行"], "测试")
                self.assertEqual(payload["metadata"]["saved_rows"], 1)

    def test_no_private_runtime_artifacts_in_tree(self):
        forbidden = [ROOT / ".env", ROOT / "rates.db", ROOT / ".venv"]
        self.assertFalse([str(path) for path in forbidden if path.exists()])
        self.assertFalse(list(ROOT.rglob("*.pem")))

    def test_compose_has_separate_services_and_volume(self):
        text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        for token in ["web:", "collector:", "gbp_data:/data", "healthcheck:"]:
            self.assertIn(token, text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
