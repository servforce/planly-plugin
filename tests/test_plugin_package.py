from __future__ import annotations

import hashlib
import json
import re
import struct
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/planly"
SKILL = PLUGIN / "skills/planly-integrated-planning-assistant"
PARAMETERS = SKILL / "references/parameter-building.md"


class PluginPackageTest(unittest.TestCase):
    def test_manifest_skill_and_release_versions_agree(self):
        manifest = json.loads((PLUGIN / ".codex-plugin/plugin.json").read_text())
        version = (ROOT / "VERSION").read_text().strip()
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        self.assertEqual("1.3.17", version)
        self.assertEqual(version, manifest["version"])
        self.assertEqual(version, (SKILL / "VERSION").read_text().strip())
        frontmatter = (SKILL / "SKILL.md").read_text().split("---", 2)[1]
        self.assertRegex(frontmatter, r"(?m)^name: planly-integrated-planning-assistant$")
        self.assertIn(f'version: "{version}"', frontmatter)
        self.assertEqual(PLUGIN.name, manifest["name"])
        self.assertEqual("Planly 规划助理", manifest["interface"]["displayName"])
        self.assertIn("$planly-integrated-planning-assistant", (SKILL / "agents/openai.yaml").read_text())
        self.assertEqual("./skills/", manifest["skills"])
        self.assertEqual("./.mcp.json", manifest["mcpServers"])
        self.assertNotIn("apps", manifest)

    def test_plugin_and_skill_display_names_agree_without_renaming_technical_ids(self):
        manifest = json.loads((PLUGIN / ".codex-plugin/plugin.json").read_text())
        market = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
        skill_ui = (SKILL / "agents/openai.yaml").read_text(encoding="utf-8")
        display_name = manifest["interface"]["displayName"]
        self.assertIn(f'  display_name: "{display_name}"\n', skill_ui)
        for prompt in manifest["interface"]["defaultPrompt"]:
            self.assertIn(display_name, prompt)
        self.assertIn(display_name, skill_ui.split('  default_prompt: ', 1)[1])
        self.assertIn("$planly-integrated-planning-assistant", skill_ui)
        self.assertEqual("planly", manifest["name"])
        self.assertEqual("planly", market["plugins"][0]["name"])
        self.assertEqual("personal", market["name"])
        self.assertIn(f"| 展示名称 | {display_name} |", (ROOT / "README.md").read_text())
        published_ui = json.dumps(manifest, ensure_ascii=False) + skill_ui
        for retired_name in ("Planly 场景求解", "Planly 智能规划助理"):
            with self.subTest(retired_name=retired_name):
                self.assertNotIn(retired_name, published_ui)

    def test_installation_distinguishes_local_candidate_from_published_release(self):
        version = (ROOT / "VERSION").read_text().strip()
        readme = (ROOT / "README.md").read_text()
        self.assertIn(f"| Plugin / Skill 版本 | **{version}**", readme)
        self.assertEqual(["v1.3.13"], re.findall(r"--ref (\S+)", readme))
        self.assertIn(f"本地 `{version}` 候选尚未发布", readme)
        self.assertIn("codex plugin marketplace add .", readme)
        self.assertIn(f"## {version} 变更", readme)
        release = ROOT / "docs/releases" / f"v{version}.md"
        self.assertTrue(release.is_file(), "Current release notes must exist")
        self.assertIn(f"# Planly Plugin v{version}", release.read_text())

    def test_direct_mcp_has_no_legacy_app_dependency_or_embedded_ui(self):
        self.assertFalse((PLUGIN / ".app.json").exists())
        self.assertFalse((PLUGIN / "mcp.json").exists(), "Avoid two transport declarations")
        for path in PLUGIN.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            self.assertNotEqual(".html", path.suffix)
            if path.suffix in {".json", ".md", ".yaml", ".py"}:
                self.assertNotIn("asdk_app_", path.read_text())

    def test_published_names_and_text_do_not_reintroduce_legacy_brand(self):
        paths = [ROOT / "README.md", ROOT / ".agents/plugins/marketplace.json"]
        paths.extend(PLUGIN.rglob("*"))
        for path in paths:
            if "__pycache__" in path.parts:
                continue
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertNotIn("dfst", str(path.relative_to(ROOT)).lower())
                if path.is_file():
                    try:
                        content = path.read_text(encoding="utf-8")
                    except UnicodeDecodeError:
                        continue  # Binary brand assets have separate format checks.
                    self.assertNotIn("dfst", content.lower())

    def test_marketplace_resolves_real_plugin_and_explicit_policies(self):
        market = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
        self.assertRegex(market["name"], r"^[A-Za-z0-9_-]+$")
        self.assertEqual("Planly Plugins", market["interface"]["displayName"])
        self.assertEqual(1, len(market["plugins"]))
        entry = market["plugins"][0]
        self.assertEqual("planly", entry["name"])
        self.assertEqual("local", entry["source"]["source"])
        self.assertEqual(PLUGIN.resolve(), (ROOT / entry["source"]["path"]).resolve())
        self.assertEqual({"installation": "AVAILABLE", "authentication": "ON_INSTALL"}, entry["policy"])
        self.assertEqual("Productivity", entry["category"])

    def test_referenced_assets_exist_and_pngs_are_valid(self):
        interface = json.loads((PLUGIN / ".codex-plugin/plugin.json").read_text())["interface"]
        for key in ("composerIcon", "logo", "logoDark"):
            with self.subTest(asset=key):
                path = (PLUGIN / interface[key]).resolve()
                self.assertTrue(path.is_relative_to(PLUGIN.resolve()))
                self.assertTrue(path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
        license_path = PLUGIN / "assets/OFL-Quicksand.txt"
        license_text = license_path.read_text(encoding="utf-8")
        self.assertIn("SIL OPEN FONT LICENSE", license_text)
        self.assertIn("The Quicksand Project Authors", license_text)
        self.assertEqual(
            "b4578833b5c1ce3a9a811df806760ba4e98566c3b52689808fa1290f946450fc",
            hashlib.sha256(license_path.read_bytes()).hexdigest(),
            "Ship the complete, unchanged Quicksand license",
        )
        self.assertFalse((PLUGIN / "assets/OFL-Outfit.txt").exists())
        self.assertFalse((PLUGIN / "assets/OFL-DMSerifDisplay.txt").exists())

    def test_brand_assets_match_approved_path_p_baseline(self):
        baseline = json.loads((ROOT / "tests/brand-assets-baseline.json").read_text())
        interface = json.loads((PLUGIN / ".codex-plugin/plugin.json").read_text())["interface"]
        approved_sources = {
            "composerIcon": ("docs/brand-assets/planly/favicon/favicon.png", [256, 256]),
            "logo": ("docs/brand-assets/planly/screen/logo-horizontal.png", [1480, 440]),
            "logoDark": ("docs/brand-assets/planly/screen/logo-horizontal-dark.png", [1480, 440]),
        }
        self.assertEqual(set(approved_sources), set(baseline))
        for key, expected in baseline.items():
            with self.subTest(asset=key):
                self.assertEqual(approved_sources[key], (expected["source"], expected["size"]))
                self.assertEqual(expected["path"], interface[key])
                data = (PLUGIN / interface[key]).read_bytes()
                self.assertEqual(expected["sha256"], hashlib.sha256(data).hexdigest())
                self.assertEqual(b"IHDR", data[12:16])
                self.assertEqual(expected["size"], list(struct.unpack(">II", data[16:24])))
                self.assertEqual(6, data[25], "Brand PNG must retain its RGBA channel")

    def test_skill_icon_declarations_resolve_to_pinned_local_brand(self):
        metadata = (SKILL / "agents/openai.yaml").read_text()
        baseline = json.loads((ROOT / "tests/brand-assets-baseline.json").read_text())
        small = SKILL / "assets/icon.png"
        self.assertIn('icon_small: "./assets/icon.png"', metadata)
        self.assertIn('icon_large: "./assets/logo.png"', metadata)
        self.assertEqual(baseline["composerIcon"]["sha256"], hashlib.sha256(small.read_bytes()).hexdigest())
        large = (SKILL / "assets/logo.png").read_bytes()
        self.assertEqual((1024, 1024), struct.unpack(">II", large[16:24]))
        self.assertEqual(b"\x89PNG\r\n\x1a\n", large[:8])

    def test_skill_local_reference_links_resolve_inside_bundle(self):
        for source in SKILL.rglob("*.md"):
            for target in re.findall(r"\]\(([^)]+)\)", source.read_text()):
                if urlparse(target).scheme or target.startswith("#"):
                    continue
                target = target.split("#", 1)[0]
                path = (source.parent / target).resolve()
                with self.subTest(source=source.name, target=target):
                    self.assertTrue(path.is_relative_to(PLUGIN.resolve()))
                    self.assertTrue(path.exists(), target)

    def test_scene_version_skill_and_module_boundaries(self):
        main = (SKILL / "SKILL.md").read_text()
        references = {p.name for p in (SKILL / "references").glob("*.md")}
        self.assertEqual({"scenario-analysis.md", "parameter-building.md", "result-explanation.md"}, references)
        for name in references:
            self.assertIn("references/" + name, main)
        content = main + "".join((SKILL / "references" / name).read_text() for name in references)
        for tool in ("planly.credits.get", "planly.scenarios.list_available", "planly.scenarios.get_detail", "planly.addresses.geocode_batch",
                     "planly.solver_jobs.create", "planly.solver_jobs.get_status", "planly.solver_jobs.get_business_result",
                     "planly.solver_jobs.list", "planly.solver_jobs.get_route_map_card", "planly.solver_jobs.get_gantt_card",
                     "planly.ui.prepare_choice_card"):
            self.assertIn(tool, content)
        self.assertIn("scenario_version_id", content)
        self.assertIn("`expected_solve_duration`", main)
        self.assertIn("不超过 `PT3M`", main)
        self.assertNotIn("image_version_id", content)
        self.assertNotIn("get_summary", content)

    def test_readme_discloses_host_scope_and_real_ui_acceptance(self):
        readme = (ROOT / "README.md").read_text()
        self.assertIn("Desktop only", readme)
        self.assertIn("docs/acceptance.md", readme)
        self.assertIn("真实客户端验收", readme)
        self.assertIn("未验证", (ROOT / "docs/acceptance.md").read_text())

    def test_public_connections_match_approved_baseline(self):
        # The approved domain migration changes routing only. Public OAuth
        # registration and the package's credential boundary stay fixed.
        baseline = json.loads((ROOT / "tests/public-config-baseline.json").read_text())
        self.assertEqual({
            "skills/planly-integrated-planning-assistant/config/system-endpoint.json",
            "skills/planly-integrated-planning-assistant/config/oauth-client.json",
        }, set(baseline))
        for relative, expected in baseline.items():
            with self.subTest(path=relative):
                actual = hashlib.sha256((PLUGIN / relative).read_bytes()).hexdigest()
                self.assertEqual(expected, actual)
        endpoint = json.loads((SKILL / "config/system-endpoint.json").read_text())
        self.assertEqual({"origin", "mcp_path"}, set(endpoint))
        self.assertEqual("https://app.planly.cn", endpoint["origin"])
        self.assertEqual("/mcp", endpoint["mcp_path"])
        oauth = json.loads((SKILL / "config/oauth-client.json").read_text())
        self.assertEqual({"client_id", "callback_url", "scopes"}, set(oauth))
        self.assertEqual(["gateway:mcp", "offline_access"], oauth["scopes"])

    def test_release_excludes_environment_credentials_and_internal_resources(self):
        for path in PLUGIN.rglob("*"):
            self.assertFalse(path.is_symlink(), str(path))
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            self.assertFalse(path.name.startswith(".env"), str(path))
            self.assertNotIn(path.suffix, {".pem", ".key", ".p12"})
            self.assertNotEqual("gateway-embedded-agent.md", path.name)
            if path.suffix in {".json", ".yaml", ".md", ".py"}:
                text = path.read_text()
                self.assertNotRegex(text, r"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)")


if __name__ == "__main__":
    unittest.main()
