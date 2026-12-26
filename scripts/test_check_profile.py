"""Planted-bug and regression tests for scripts/check-profile.py."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "check-profile.py"
REAL_README = REPO_ROOT / "profile" / "README.md"


def _load_checker():
    spec = importlib.util.spec_from_file_location("check_profile", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


checker = _load_checker()

VALID_BASELINE = """\
# SISO Labs

Four independent open-source domains. Five MIT flagship repositories.

| Domain | Repo |
|---|---|
| **Bedrock** | [siso-os/siso-ecosystem](https://github.com/siso-os/siso-ecosystem) |
| **Agent OS** | [siso-os/agent-os](https://github.com/siso-os/agent-os) |
"""


class CheckProfileTests(unittest.TestCase):
    def _run_on_temp_readme(
        self,
        content: str,
        *,
        assets: dict[str, bytes] | None = None,
        max_lines: int = 140,
        private_terms: list[str] | None = None,
        deny_file_content: str | None = None,
    ) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            profile_dir = root / "profile"
            profile_dir.mkdir(parents=True)
            readme = profile_dir / "README.md"
            readme.write_text(content, encoding="utf-8")

            if assets:
                for rel_path, data in assets.items():
                    target = root / rel_path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)

            deny_file = None
            if deny_file_content is not None:
                deny_file = root / "deny.txt"
                deny_file.write_text(deny_file_content, encoding="utf-8")

            return checker.check_profile(
                readme,
                repo_root=root,
                max_lines=max_lines,
                private_terms=private_terms,
                deny_file=deny_file,
            )

    def test_real_profile_readme_passes_and_within_budget(self) -> None:
        errors = checker.check_profile(REAL_README, repo_root=REPO_ROOT)
        self.assertEqual(errors, [], f"Expected zero errors on real profile/README.md, got: {errors}")
        line_count = len(REAL_README.read_text(encoding="utf-8").splitlines())
        self.assertLessEqual(line_count, 130, f"Expected <=130 lines, got {line_count}")

    def test_valid_baseline_passes(self) -> None:
        errors = self._run_on_temp_readme(VALID_BASELINE)
        self.assertEqual(errors, [])

    def test_planted_bug_rejects_retired_business_os_url(self) -> None:
        bad = VALID_BASELINE + "\n[Old](https://business-os.sisolabs.space/)\n"
        errors = self._run_on_temp_readme(bad)
        self.assertTrue(any("business-os" in e for e in errors), errors)

    def test_planted_bug_rejects_retired_agent_base_link(self) -> None:
        bad = VALID_BASELINE + "\n[Hooks](https://www.sisolabs.space/agent-base/agent-hooks/)\n"
        errors = self._run_on_temp_readme(bad)
        self.assertTrue(any("agent-base" in e for e in errors), errors)

    def test_planted_bug_rejects_stale_seven_pillars_and_seven_parts(self) -> None:
        bad_pillars = VALID_BASELINE + "\nOur 7 pillars power everything.\n"
        errors_p = self._run_on_temp_readme(bad_pillars)
        self.assertTrue(any("7-pillar" in e for e in errors_p), errors_p)

        bad_parts = VALID_BASELINE + "\nThe seven parts SISO builds with.\n"
        errors_parts = self._run_on_temp_readme(bad_parts)
        self.assertTrue(any("seven-parts" in e for e in errors_parts), errors_parts)

    def test_planted_bug_rejects_local_users_path(self) -> None:
        synthetic_path = "/".join(["", "Users", "example", "repo"])
        bad = VALID_BASELINE + f"\nBuilt at `{synthetic_path}`.\n"
        errors = self._run_on_temp_readme(bad)
        self.assertTrue(any("/Users/" in e for e in errors), errors)

    def test_planted_bug_rejects_tailscale_ip_and_ts_net(self) -> None:
        cgnat_low = ".".join(["100", "64", "12", "34"])
        cgnat_high = ".".join(["100", "127", "255", "1"])
        bad_ip = VALID_BASELINE + f"\nReach host at {cgnat_low} or {cgnat_high}.\n"
        errors_ip = self._run_on_temp_readme(bad_ip)
        self.assertEqual(sum("Tailscale CGNAT IP" in e for e in errors_ip), 2, errors_ip)

        # Out-of-range octets 63 and 128 are outside CGNAT /10 and must not false-positive
        non_low = ".".join(["100", "63", "1", "2"])
        non_high = ".".join(["100", "128", "0", "1"])
        non_cgnat = VALID_BASELINE + f"\nVersion {non_low} and {non_high}.\n"
        errors_non = self._run_on_temp_readme(non_cgnat)
        self.assertEqual(errors_non, [])

        bad_ts = VALID_BASELINE + "\nSee host.example." + "ts.net for logs.\n"
        errors_ts = self._run_on_temp_readme(bad_ts)
        self.assertTrue(any(".ts.net" in e for e in errors_ts), errors_ts)

    def test_planted_bug_rejects_private_client_deny_term_without_echoing_it(self) -> None:
        secret_client = "AcmePrivateClient99"
        bad = VALID_BASELINE + f"\nBuilt for {secret_client} operations.\n"
        errors = self._run_on_temp_readme(bad, deny_file_content=f"# private list\n{secret_client}\n")
        self.assertTrue(any("private deny-list term matched" in e for e in errors), errors)
        self.assertFalse(any(secret_client in e for e in errors), "Must not echo private term in logs")

    def test_planted_bug_rejects_secret_token_prefix(self) -> None:
        fake_token = "ghp_" + ("a" * 36)
        bad = VALID_BASELINE + f"\nToken: {fake_token}\n"
        errors = self._run_on_temp_readme(bad)
        self.assertTrue(any("secret token prefix" in e for e in errors), errors)

    def test_planted_bug_rejects_missing_local_assets_and_accepts_existing(self) -> None:
        missing_md = VALID_BASELINE + "\n![Demo](assets/missing-demo.webp)\n"
        errors_md = self._run_on_temp_readme(missing_md)
        self.assertTrue(any("missing-demo.webp" in e for e in errors_md), errors_md)

        missing_srcset = (
            VALID_BASELINE
            + '\n<picture><source srcset="assets/missing-dark.webp"><img src="assets/ok.webp"></picture>\n'
        )
        errors_ss = self._run_on_temp_readme(missing_srcset, assets={"profile/assets/ok.webp": b"RIFF"})
        self.assertTrue(any("missing-dark.webp" in e for e in errors_ss), errors_ss)

        valid_local = VALID_BASELINE + "\n![Demo](assets/ok.webp)\n"
        errors_ok = self._run_on_temp_readme(valid_local, assets={"profile/assets/ok.webp": b"RIFF"})
        self.assertEqual(errors_ok, [])

    def test_planted_bug_rejects_missing_self_repo_raw_asset(self) -> None:
        bad = (
            VALID_BASELINE
            + "\n![Old](https://raw.githubusercontent.com/siso-os/.github/main/profile/assets/nonexistent.webp)\n"
        )
        errors = self._run_on_temp_readme(bad)
        self.assertTrue(any("self-repo raw URL points to missing file" in e for e in errors), errors)

    def test_planted_bug_rejects_non_https_and_malformed_table_links(self) -> None:
        bad_http = VALID_BASELINE + "| **Bad** | [http link](http://sisolabs.space) |\n"
        errors_http = self._run_on_temp_readme(bad_http)
        self.assertTrue(any("table link must be well-formed HTTPS" in e for e in errors_http), errors_http)

        bad_rel = VALID_BASELINE + "| **Bad** | [rel](assets/ok.webp) |\n"
        errors_rel = self._run_on_temp_readme(bad_rel, assets={"profile/assets/ok.webp": b"RIFF"})
        self.assertTrue(any("table link must be well-formed HTTPS" in e for e in errors_rel), errors_rel)

        bad_malformed = VALID_BASELINE + "| **Bad** | [broken](https://not a host/path) |\n"
        errors_mal = self._run_on_temp_readme(bad_malformed)
        self.assertTrue(any("table link must be well-formed HTTPS" in e for e in errors_mal), errors_mal)

    def test_planted_bug_enforces_line_count_budget(self) -> None:
        exact_140 = "\n".join(["# Line"] + [f"line {i}" for i in range(2, 141)]) + "\n"
        self.assertEqual(self._run_on_temp_readme(exact_140, max_lines=140), [])

        over_141 = "\n".join(["# Line"] + [f"line {i}" for i in range(2, 142)]) + "\n"
        errors = self._run_on_temp_readme(over_141, max_lines=140)
        self.assertTrue(any("line budget exceeded" in e for e in errors), errors)

    def test_planted_bug_rejects_deprecated_media_tags(self) -> None:
        bad_frag = VALID_BASELINE + "\n![Hero](https://example.com/a.png#gh-dark-mode-only)\n"
        errors_frag = self._run_on_temp_readme(bad_frag)
        self.assertTrue(any("deprecated GitHub theme fragment" in e for e in errors_frag), errors_frag)

        bad_video = VALID_BASELINE + '\n<video src="https://example.com/demo.mp4"></video>\n'
        errors_vid = self._run_on_temp_readme(bad_video)
        self.assertTrue(any("raw <video> tag" in e for e in errors_vid), errors_vid)

    def test_cli_exit_codes(self) -> None:
        env = {**os.environ, "TZ": "UTC"}
        ok_proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH)],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(ok_proc.returncode, 0, ok_proc.stderr)
        self.assertIn("OK:", ok_proc.stdout)

        with tempfile.TemporaryDirectory() as tmp:
            bad_readme = Path(tmp) / "README.md"
            bad_readme.write_text("[stale](https://business-os.sisolabs.space/)\n", encoding="utf-8")
            fail_proc = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), str(bad_readme), "--repo-root", tmp],
                cwd=REPO_ROOT,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(fail_proc.returncode, 1)
            self.assertIn("FAIL:", fail_proc.stderr)


if __name__ == "__main__":
    unittest.main()
