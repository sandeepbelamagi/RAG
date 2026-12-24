"""Regression checks for clean Docker setup and existing storage configuration."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
STORAGE_KEYS = (
    "UPLOAD_DIR",
    "CHROMA_PERSIST_DIR",
    "RAG_BOOKS_STORAGE",
    "RAG_CHROMA_STORAGE",
)


class ComposeStorageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shutil.which("docker"):
            raise unittest.SkipTest("Docker CLI is not installed")
        result = subprocess.run(
            ["docker", "compose", "version"], capture_output=True, text=True
        )
        if result.returncode != 0:
            raise unittest.SkipTest("Docker Compose v2 is not installed")

    def render(self, overrides=""):
        # Only synthetic configuration is used; no existing .env or data is read.
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            shutil.copyfile(ROOT / "docker-compose.yml", directory / "docker-compose.yml")
            template = (ROOT / ".env.example").read_text()
            (directory / ".env").write_text(template + "\n" + overrides)
            env = {key: value for key, value in os.environ.items() if key not in STORAGE_KEYS}
            result = subprocess.run(
                ["docker", "compose", "--project-name", "rag-test",
                 "config", "--format", "json"],
                cwd=directory, env=env, check=True, capture_output=True, text=True,
            )
            return json.loads(result.stdout)

    def assert_storage(self, config, key, source, target, mount_type):
        app = config["services"]["app"]
        self.assertEqual(app["environment"][key], target)
        mounts = [mount for mount in app["volumes"] if mount["target"] == target]
        self.assertEqual(len(mounts), 1)
        self.assertEqual(mounts[0]["type"], mount_type)
        self.assertEqual(mounts[0]["source"], source)

    def test_fresh_checkout_uses_named_volumes(self):
        config = self.render()
        self.assert_storage(config, "UPLOAD_DIR", "rag_books", "/data/books", "volume")
        self.assert_storage(config, "CHROMA_PERSIST_DIR", "rag_chroma", "/data/chroma", "volume")
        self.assertIn("rag_books", config["volumes"])
        self.assertIn("rag_chroma", config["volumes"])

    def test_legacy_absolute_paths_preserve_mounts(self):
        config = self.render(
            "UPLOAD_DIR=/existing/books\nCHROMA_PERSIST_DIR=/existing/chroma\n"
        )
        self.assert_storage(config, "UPLOAD_DIR", "/existing/books", "/existing/books", "bind")
        self.assert_storage(
            config, "CHROMA_PERSIST_DIR", "/existing/chroma", "/existing/chroma", "bind"
        )

    def test_custom_host_storage_uses_default_container_paths(self):
        config = self.render(
            "RAG_BOOKS_STORAGE=/custom/books\nRAG_CHROMA_STORAGE=/custom/chroma\n"
        )
        self.assert_storage(config, "UPLOAD_DIR", "/custom/books", "/data/books", "bind")
        self.assert_storage(config, "CHROMA_PERSIST_DIR", "/custom/chroma", "/data/chroma", "bind")


if __name__ == "__main__":
    unittest.main()
