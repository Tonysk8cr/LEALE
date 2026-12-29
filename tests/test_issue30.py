"""Issue 30: on Windows the torch group installs CUDA wheels, because the ones on PyPI are CPU only."""

import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return tomllib.loads((ROOT / name).read_text(encoding="utf-8"))


class TestTorchCuda(unittest.TestCase):
    def test_torch_group_uses_the_cuda_index_on_windows(self):
        project = load("pyproject.toml")
        self.assertIn("torch", project["dependency-groups"]["torch"])
        (source,) = project["tool"]["uv"]["sources"]["torch"]
        self.assertEqual(source["marker"], "sys_platform == 'win32'")
        (index,) = [i for i in project["tool"]["uv"]["index"] if i["name"] == source["index"]]
        self.assertRegex(index["url"], r"^https://download\.pytorch\.org/whl/cu\d+$")
        self.assertTrue(index["explicit"], "other packages must keep coming from PyPI")

    def test_lockfile_has_a_cuda_wheel_for_windows(self):
        wheels = [w["url"] for p in load("uv.lock")["package"] if p["name"] == "torch" for w in p["wheels"]]
        windows = [url for url in wheels if "cp312-cp312-win_amd64" in url]
        self.assertTrue(windows)
        for url in windows:
            self.assertRegex(url, r"(\+|%2B)cu\d+")

    def test_readmes_explain_how_to_check_the_gpu(self):
        for name in ("README.md", "README.es.md"):
            with self.subTest(file=name):
                text = (ROOT / name).read_text(encoding="utf-8")
                self.assertIn('$env:KERAS_BACKEND = "torch"', text)
                self.assertIn("torch.cuda.is_available()", text)


if __name__ == "__main__":
    unittest.main()
