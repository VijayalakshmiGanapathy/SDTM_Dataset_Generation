"""
Unit tests for config/settings.py.

Covers:
    - PROJECT_ROOT resolves to a real directory
    - All top-level directory paths are Path instances
    - LOG_DIR respects LOG_DIR and SDTM_LOG_DIR env vars
    - LOG_MAX_BYTES and LOG_BACKUP_COUNT respect env var overrides
    - rule_output_dir, csv_valid_dir, csv_invalid_dir, ttl_dir,
      reports_dir, rule_config_path return correct paths
    - ttl_file_name, ttl_file_path produce one file per dataset type
    - shacl_report_path takes rule_id + dataset_type only (no domain)
"""

import importlib
from pathlib import Path
from unittest.mock import patch

import pytest


class TestProjectRoot:
    def test_project_root_is_path(self):
        from config.settings import PROJECT_ROOT
        assert isinstance(PROJECT_ROOT, Path)

    def test_project_root_exists(self):
        from config.settings import PROJECT_ROOT
        assert PROJECT_ROOT.exists()

    def test_project_root_env_override(self, tmp_path):
        with patch.dict("os.environ", {"SDTM_PROJECT_ROOT": str(tmp_path)}):
            import config.settings as s
            importlib.reload(s)
            assert s.PROJECT_ROOT == tmp_path
        importlib.reload(s)


class TestTopLevelPaths:
    @pytest.mark.parametrize(
        "attr",
        [
            "DATA_DIR", "INPUT_DIR", "OUTPUT_DIR", "METADATA_DIR",
            "RULES_DIR", "LOG_DIR",
        ],
    )
    def test_path_is_path_instance(self, attr):
        import config.settings as s
        assert isinstance(getattr(s, attr), Path)

    def test_output_dir_under_project_root(self):
        from config.settings import OUTPUT_DIR, PROJECT_ROOT
        assert OUTPUT_DIR == PROJECT_ROOT / "data" / "output"

    def test_input_dir_under_project_root(self):
        from config.settings import INPUT_DIR, PROJECT_ROOT
        assert INPUT_DIR == PROJECT_ROOT / "data" / "input"

    def test_metadata_dir_under_project_root(self):
        from config.settings import METADATA_DIR, PROJECT_ROOT
        assert str(METADATA_DIR).startswith(str(PROJECT_ROOT))
        assert METADATA_DIR == PROJECT_ROOT / "config" / "metadata"

    def test_rules_dir_under_config(self):
        from config.settings import RULES_DIR
        assert RULES_DIR.name == "rules"

    def test_log_dir_respects_log_dir_env(self, tmp_path):
        with patch.dict("os.environ", {"LOG_DIR": str(tmp_path / "logs")}):
            import config.settings as s
            importlib.reload(s)
            assert s.LOG_DIR == tmp_path / "logs"
        importlib.reload(s)

    def test_log_dir_respects_sdtm_log_dir_env(self, tmp_path):
        import os
        env = {"SDTM_LOG_DIR": str(tmp_path / "sdtm_logs")}
        with patch.dict("os.environ", env, clear=False):
            os.environ.pop("LOG_DIR", None)
            import config.settings as s
            importlib.reload(s)
            assert s.LOG_DIR == tmp_path / "sdtm_logs"
        importlib.reload(s)


class TestLoggingConfig:
    def test_log_file_name_is_string(self):
        from config.settings import LOG_FILE_NAME
        assert isinstance(LOG_FILE_NAME, str)
        assert LOG_FILE_NAME.endswith(".log")

    def test_log_max_bytes_is_positive_int(self):
        from config.settings import LOG_MAX_BYTES
        assert isinstance(LOG_MAX_BYTES, int)
        assert LOG_MAX_BYTES > 0

    def test_log_backup_count_is_positive_int(self):
        from config.settings import LOG_BACKUP_COUNT
        assert isinstance(LOG_BACKUP_COUNT, int)
        assert LOG_BACKUP_COUNT > 0

    def test_log_max_bytes_env_override(self):
        with patch.dict("os.environ", {"SDTM_LOG_MAX_BYTES": "5242880"}):
            import config.settings as s
            importlib.reload(s)
            assert s.LOG_MAX_BYTES == 5242880
        importlib.reload(s)

    def test_log_backup_count_env_override(self):
        with patch.dict("os.environ", {"SDTM_LOG_BACKUP_COUNT": "3"}):
            import config.settings as s
            importlib.reload(s)
            assert s.LOG_BACKUP_COUNT == 3
        importlib.reload(s)


class TestRulePathHelpers:
    RULE_ID = "SD0002"

    def test_rule_output_dir(self):
        from config.settings import OUTPUT_DIR, rule_output_dir
        assert rule_output_dir(self.RULE_ID) == OUTPUT_DIR / self.RULE_ID

    def test_csv_valid_dir(self):
        from config.settings import OUTPUT_DIR, csv_valid_dir
        assert csv_valid_dir(self.RULE_ID) == OUTPUT_DIR / self.RULE_ID / "SD0002_VALID"

    def test_csv_invalid_dir(self):
        from config.settings import OUTPUT_DIR, csv_invalid_dir
        assert csv_invalid_dir(self.RULE_ID) == OUTPUT_DIR / self.RULE_ID / "SD0002_INVALID"

    def test_ttl_dir(self):
        from config.settings import OUTPUT_DIR, ttl_dir
        assert ttl_dir(self.RULE_ID) == OUTPUT_DIR / self.RULE_ID / "ttl"

    def test_reports_dir(self):
        from config.settings import OUTPUT_DIR, reports_dir
        assert reports_dir(self.RULE_ID) == OUTPUT_DIR / self.RULE_ID / "reports"

    def test_rule_config_path(self):
        from config.settings import RULES_DIR, rule_config_path
        assert rule_config_path(self.RULE_ID) == RULES_DIR / "sd0002.yaml"

    def test_rule_config_path_lowercases_rule_id(self):
        from config.settings import rule_config_path
        assert rule_config_path("SD0002").name == "sd0002.yaml"

    def test_shacl_input_path(self):
        from config.settings import INPUT_DIR, shacl_input_path
        assert shacl_input_path(self.RULE_ID) == INPUT_DIR / "SD0002.ttl"

    def test_helpers_return_path_instances(self):
        from config import settings as s
        for fn in [s.rule_output_dir, s.csv_valid_dir, s.csv_invalid_dir,
                   s.ttl_dir, s.reports_dir, s.rule_config_path,
                   s.shacl_input_path]:
            assert isinstance(fn(self.RULE_ID), Path)


class TestOutputFileNameHelpers:
    RULE_ID = "SD0002"
    DOMAIN = "DM"

    def test_dataset_file_name_dm(self):
        from config.settings import dataset_file_name
        assert dataset_file_name(self.DOMAIN) == "DM.csv"

    def test_dataset_file_name_ae(self):
        from config.settings import dataset_file_name
        assert dataset_file_name("AE") == "AE.csv"

    def test_dataset_file_name_uppercases_domain(self):
        from config.settings import dataset_file_name
        assert dataset_file_name("dm") == "DM.csv"

    def test_ttl_file_name_valid(self):
        from config.settings import ttl_file_name
        assert ttl_file_name(self.RULE_ID, "VALID") == "SD0002_VALID.ttl"

    def test_ttl_file_name_invalid(self):
        from config.settings import ttl_file_name
        assert ttl_file_name(self.RULE_ID, "INVALID") == "SD0002_INVALID.ttl"

    def test_ttl_file_name_uppercases_inputs(self):
        from config.settings import ttl_file_name
        assert ttl_file_name("sd0002", "valid") == "SD0002_VALID.ttl"

    def test_ttl_file_path_valid(self):
        from config.settings import OUTPUT_DIR, ttl_file_path
        expected = OUTPUT_DIR / self.RULE_ID / "ttl" / "SD0002_VALID.ttl"
        assert ttl_file_path(self.RULE_ID, "VALID") == expected

    def test_ttl_file_path_invalid(self):
        from config.settings import OUTPUT_DIR, ttl_file_path
        expected = OUTPUT_DIR / self.RULE_ID / "ttl" / "SD0002_INVALID.ttl"
        assert ttl_file_path(self.RULE_ID, "INVALID") == expected

    def test_ttl_file_path_returns_path_instance(self):
        from config.settings import ttl_file_path
        assert isinstance(ttl_file_path(self.RULE_ID, "VALID"), Path)

    def test_coverage_report_path_contains_rule_id(self):
        from config.settings import coverage_report_path
        assert "SD0002" in coverage_report_path(self.RULE_ID).name

    def test_coverage_report_path_is_under_reports_dir(self):
        from config.settings import coverage_report_path, reports_dir
        assert coverage_report_path(self.RULE_ID).parent == reports_dir(self.RULE_ID)

    def test_result_report_path_contains_rule_id(self):
        from config.settings import result_report_path
        assert "SD0002" in result_report_path(self.RULE_ID).name

    def test_summary_report_path_contains_rule_id(self):
        from config.settings import summary_report_path
        assert "SD0002" in summary_report_path(self.RULE_ID).name

    def test_shacl_report_path_valid(self):
        from config.settings import shacl_report_path
        assert shacl_report_path(self.RULE_ID, "VALID").name == "SD0002_VALID_shacl_report.ttl"

    def test_shacl_report_path_invalid(self):
        from config.settings import shacl_report_path
        assert shacl_report_path(self.RULE_ID, "INVALID").name == "SD0002_INVALID_shacl_report.ttl"

    def test_shacl_report_path_ends_with_ttl(self):
        from config.settings import shacl_report_path
        assert shacl_report_path(self.RULE_ID, "VALID").suffix == ".ttl"

    def test_shacl_report_is_under_reports_dir(self):
        from config.settings import reports_dir, shacl_report_path
        assert shacl_report_path(self.RULE_ID, "VALID").parent == reports_dir(self.RULE_ID)

    def test_all_report_paths_return_path_instances(self):
        from config import settings as s
        assert isinstance(s.coverage_report_path(self.RULE_ID), Path)
        assert isinstance(s.result_report_path(self.RULE_ID), Path)
        assert isinstance(s.summary_report_path(self.RULE_ID), Path)
        assert isinstance(s.shacl_report_path(self.RULE_ID, "VALID"), Path)
