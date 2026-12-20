#!/usr/bin/env python3
import importlib.util
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "horus" / "horus_hardware.py"
spec = importlib.util.spec_from_file_location("horus_hardware", MODULE)
hardware = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hardware)


class HardwareRecommendationTests(unittest.TestCase):
    def test_minimal_ram_profile(self):
        result = hardware.recommend_profile({"total_gib": 4}, [])
        self.assertEqual(result["id"], "minimal")

    def test_light_ram_profile(self):
        result = hardware.recommend_profile({"total_gib": 8}, [])
        self.assertEqual(result["id"], "light")

    def test_economical_ram_profile(self):
        result = hardware.recommend_profile({"total_gib": 16}, [])
        self.assertEqual(result["id"], "economical")

    def test_balanced_cpu_profile(self):
        result = hardware.recommend_profile({"total_gib": 32}, [])
        self.assertEqual(result["id"], "balanced_cpu")

    def test_gpu_profile_uses_vram_and_ram(self):
        gpu = [{"name": "Example GPU", "vram_gib": 12}]
        result = hardware.recommend_profile({"total_gib": 32}, gpu)
        self.assertEqual(result["id"], "balanced_gpu")

    def test_advanced_profile(self):
        gpu = [{"name": "Example GPU", "vram_gib": 24}]
        result = hardware.recommend_profile({"total_gib": 64}, gpu)
        self.assertEqual(result["id"], "advanced")

    def test_missing_hardware_data_is_safe(self):
        result = hardware.recommend_profile({}, [])
        self.assertEqual(result["id"], "minimal")
        self.assertIn("model_class", result)


if __name__ == "__main__":
    unittest.main()
