import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

from nur import combine


class RepoSourceTest(unittest.TestCase):
    def test_local_sources(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            fixture = root / "fixture"
            fixture.mkdir()
            (fixture / "data").write_text("local fixture")
            store_path = subprocess.check_output(
                ["nix-store", "--add", fixture], text=True
            ).strip()
            (root / "default.nix").write_text(
                """
                {}: let pkgs = import <nixpkgs> {}; in {
                  repo-sources = {
                    string = %s;
                    wrapped.outPath = %s;
                    built = pkgs.runCommand "repo-source-%s" {} ''
                      mkdir -p "$out"
                      echo realized > "$out/marker"
                    '';
                  };
                }
                """
                % (json.dumps(store_path), json.dumps(store_path), uuid4().hex)
            )
            with patch.object(combine, "ROOT", root):
                for name in ("string", "wrapped"):
                    with self.subTest(name=name):
                        self.assertEqual(combine.repo_source(name), store_path)
                output = Path(combine.repo_source("built"))
                self.assertEqual((output / "marker").read_text(), "realized\n")
                with self.assertRaises(subprocess.CalledProcessError):
                    combine.repo_source("missing")
