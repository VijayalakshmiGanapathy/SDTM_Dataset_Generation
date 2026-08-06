"""
Unit tests for pipeline.py and main.py.

Covers:
    ValidDatasetPipeline.run():
        Happy path:
            - Returns a Path.
            - RuleAnalyzer.analyze() called with correct rule_id and domain.
            - DatasetGenerator.generate() called with DomainModel, study_config,
              and the resolved output_dir.
            - Output directory is csv_valid_dir(rule_id).
            - Returned path equals the value from DatasetGenerator.

        Logging:
            - INFO log emitted at pipeline start.
            - INFO log emitted after study config loaded.
            - INFO log emitted after DomainModel created.
            - INFO log emitted after dataset written.
            - INFO log emitted on completion.

        Error handling:
            - Missing study.yaml raises ConfigurationError.
            - Malformed study.yaml (non-dict) raises ConfigurationError.
            - YAML parse error raises ConfigurationError.
            - FrameworkError from RuleAnalyzer propagates unchanged.
            - DatasetGenerationError from DatasetGenerator propagates unchanged.

    ValidDatasetPipeline._load_study_config():
        - Returns a dict when YAML is valid.
        - Raises ConfigurationError when file is absent.
        - Raises ConfigurationError when YAML is not a mapping.

    main.main():
        - Returns 0 on success.
        - Returns 1 on FrameworkError.
        - Returns 1 on unexpected Exception.
        - Calls start_run and end_run with the correct rule_id.
        - Calls end_run with passed=True on success.
        - Calls end_run with passed=False on failure.
"""

import logging
from pathlib import Path
from unittest.mock import MagicMock, patch, mock_open

import pytest
import yaml

from dataset_generation.analyzers.rule_analyzer import RuleAnalyzer
from dataset_generation.core.dataset_generator import DatasetGenerator
from dataset_generation.models.domain_model import DomainModel
from dataset_generation.pipeline import ValidDatasetPipeline
from dataset_generation.utils.exceptions import (
    ConfigurationError,
    DatasetGenerationError,
    FrameworkError,
    RuleAnalysisError,
)
from dataset_generation.tests.conftest import make_variable


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

RULE_ID = "SD0002"
DOMAIN = "DM"

MINIMAL_STUDY_YAML = """
study:
  study_id: CDISC001
generation:
  record_count: 5
"""


def _make_domain_model(domain: str = DOMAIN) -> DomainModel:
    full_var = make_variable("STUDYID", domain=domain)
    req_var = make_variable("STUDYID", domain=domain)
    return DomainModel(
        domain=domain,
        variables=tuple([full_var]),
        rule_variables=tuple([req_var]),
    )


def _make_pipeline(
    domain_model: DomainModel | None = None,
    csv_path: Path | None = None,
    study_yaml_content: str = MINIMAL_STUDY_YAML,
    tmp_path: Path | None = None,
) -> tuple[ValidDatasetPipeline, MagicMock, MagicMock, Path]:
    """Build a fully mocked pipeline and return (pipeline, analyzer, generator, yaml_path)."""
    model = domain_model or _make_domain_model()
    out_path = csv_path or Path("/fake/data/output/DM.csv")

    analyzer = MagicMock(spec=RuleAnalyzer)
    analyzer.analyze.return_value = model

    generator = MagicMock(spec=DatasetGenerator)
    generator.generate.return_value = out_path

    # Write a real temporary study.yaml so _load_study_config() can read it
    yaml_path = (tmp_path or Path(".")) / "study.yaml"
    if tmp_path:
        yaml_path.write_text(study_yaml_content, encoding="utf-8")

    pipeline = ValidDatasetPipeline(
        rule_analyzer=analyzer,
        dataset_generator=generator,
        study_yaml_path=yaml_path if tmp_path else None,
    )
    return pipeline, analyzer, generator, yaml_path


# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------

class TestPipelineRunHappyPath:
    def test_returns_path(self, tmp_path):
        pipeline, _, _, _ = _make_pipeline(tmp_path=tmp_path)
        result = pipeline.run(RULE_ID, DOMAIN)
        assert isinstance(result, Path)

    def test_returns_generator_output_path(self, tmp_path):
        expected = Path("/some/data/output/DM.csv")
        pipeline, _, generator, _ = _make_pipeline(csv_path=expected, tmp_path=tmp_path)
        result = pipeline.run(RULE_ID, DOMAIN)
        assert result == expected

    def test_analyzer_called_with_rule_id_and_domain(self, tmp_path):
        pipeline, analyzer, _, _ = _make_pipeline(tmp_path=tmp_path)
        pipeline.run(RULE_ID, DOMAIN)
        analyzer.analyze.assert_called_once_with(RULE_ID, DOMAIN)

    def test_generator_called_with_domain_model(self, tmp_path):
        model = _make_domain_model()
        pipeline, _, generator, _ = _make_pipeline(domain_model=model, tmp_path=tmp_path)
        pipeline.run(RULE_ID, DOMAIN)
        forwarded_model = generator.generate.call_args.args[0]
        assert forwarded_model is model

    def test_generator_called_with_study_config(self, tmp_path):
        pipeline, _, generator, _ = _make_pipeline(tmp_path=tmp_path)
        pipeline.run(RULE_ID, DOMAIN)
        forwarded_cfg = generator.generate.call_args.args[1]
        assert isinstance(forwarded_cfg, dict)
        assert "study" in forwarded_cfg

    def test_generator_called_with_csv_valid_dir(self, tmp_path):
        from config import settings
        pipeline, _, generator, _ = _make_pipeline(tmp_path=tmp_path)
        pipeline.run(RULE_ID, DOMAIN)
        forwarded_dir = generator.generate.call_args.args[2]
        assert forwarded_dir == settings.csv_valid_dir(RULE_ID)

    def test_study_config_record_count_forwarded(self, tmp_path):
        pipeline, _, generator, _ = _make_pipeline(tmp_path=tmp_path)
        pipeline.run(RULE_ID, DOMAIN)
        cfg = generator.generate.call_args.args[1]
        assert cfg["generation"]["record_count"] == 5


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

class TestPipelineLogging:
    def test_start_log_emitted(self, tmp_path, caplog):
        pipeline, _, _, _ = _make_pipeline(tmp_path=tmp_path)
        with caplog.at_level(logging.INFO, logger="dataset_generation.pipeline"):
            pipeline.run(RULE_ID, DOMAIN)
        assert any("starting" in r.message for r in caplog.records)

    def test_study_config_loaded_log_emitted(self, tmp_path, caplog):
        pipeline, _, _, _ = _make_pipeline(tmp_path=tmp_path)
        with caplog.at_level(logging.INFO, logger="dataset_generation.pipeline"):
            pipeline.run(RULE_ID, DOMAIN)
        assert any("study configuration loaded" in r.message for r in caplog.records)

    def test_domain_model_created_log_emitted(self, tmp_path, caplog):
        pipeline, _, _, _ = _make_pipeline(tmp_path=tmp_path)
        with caplog.at_level(logging.INFO, logger="dataset_generation.pipeline"):
            pipeline.run(RULE_ID, DOMAIN)
        assert any("DomainModel created" in r.message for r in caplog.records)

    def test_dataset_written_log_emitted(self, tmp_path, caplog):
        pipeline, _, _, _ = _make_pipeline(tmp_path=tmp_path)
        with caplog.at_level(logging.INFO, logger="dataset_generation.pipeline"):
            pipeline.run(RULE_ID, DOMAIN)
        assert any("dataset written" in r.message for r in caplog.records)

    def test_completion_log_emitted(self, tmp_path, caplog):
        pipeline, _, _, _ = _make_pipeline(tmp_path=tmp_path)
        with caplog.at_level(logging.INFO, logger="dataset_generation.pipeline"):
            pipeline.run(RULE_ID, DOMAIN)
        assert any("completed" in r.message for r in caplog.records)

    def test_completion_log_contains_rule_and_domain(self, tmp_path, caplog):
        pipeline, _, _, _ = _make_pipeline(tmp_path=tmp_path)
        with caplog.at_level(logging.INFO, logger="dataset_generation.pipeline"):
            pipeline.run(RULE_ID, DOMAIN)
        completion = next(r for r in caplog.records if "completed" in r.message)
        assert RULE_ID in completion.message
        assert DOMAIN in completion.message


# ---------------------------------------------------------------------------
# Error handling — _load_study_config
# ---------------------------------------------------------------------------

class TestLoadStudyConfig:
    def test_returns_dict_for_valid_yaml(self, tmp_path):
        yaml_path = tmp_path / "study.yaml"
        yaml_path.write_text(MINIMAL_STUDY_YAML, encoding="utf-8")
        pipeline = ValidDatasetPipeline(study_yaml_path=yaml_path)
        result = pipeline._load_study_config()
        assert isinstance(result, dict)

    def test_raises_configuration_error_when_file_missing(self, tmp_path):
        missing = tmp_path / "nonexistent.yaml"
        pipeline = ValidDatasetPipeline(study_yaml_path=missing)
        with pytest.raises(ConfigurationError):
            pipeline._load_study_config()

    def test_raises_configuration_error_when_yaml_not_mapping(self, tmp_path):
        yaml_path = tmp_path / "study.yaml"
        yaml_path.write_text("- item1\n- item2\n", encoding="utf-8")
        pipeline = ValidDatasetPipeline(study_yaml_path=yaml_path)
        with pytest.raises(ConfigurationError, match="mapping"):
            pipeline._load_study_config()

    def test_raises_configuration_error_on_yaml_parse_error(self, tmp_path):
        yaml_path = tmp_path / "study.yaml"
        yaml_path.write_text("key: :\n  bad: [unclosed", encoding="utf-8")
        pipeline = ValidDatasetPipeline(study_yaml_path=yaml_path)
        with pytest.raises(ConfigurationError):
            pipeline._load_study_config()


# ---------------------------------------------------------------------------
# Error handling — pipeline.run propagation
# ---------------------------------------------------------------------------

class TestPipelineErrorPropagation:
    def test_rule_analysis_error_propagates(self, tmp_path):
        analyzer = MagicMock(spec=RuleAnalyzer)
        analyzer.analyze.side_effect = RuleAnalysisError("rule not found")
        yaml_path = tmp_path / "study.yaml"
        yaml_path.write_text(MINIMAL_STUDY_YAML, encoding="utf-8")
        pipeline = ValidDatasetPipeline(
            rule_analyzer=analyzer,
            study_yaml_path=yaml_path,
        )
        with pytest.raises(RuleAnalysisError, match="rule not found"):
            pipeline.run(RULE_ID, DOMAIN)

    def test_dataset_generation_error_propagates(self, tmp_path):
        analyzer = MagicMock(spec=RuleAnalyzer)
        analyzer.analyze.return_value = _make_domain_model()
        generator = MagicMock(spec=DatasetGenerator)
        generator.generate.side_effect = DatasetGenerationError("write failed")
        yaml_path = tmp_path / "study.yaml"
        yaml_path.write_text(MINIMAL_STUDY_YAML, encoding="utf-8")
        pipeline = ValidDatasetPipeline(
            rule_analyzer=analyzer,
            dataset_generator=generator,
            study_yaml_path=yaml_path,
        )
        with pytest.raises(DatasetGenerationError, match="write failed"):
            pipeline.run(RULE_ID, DOMAIN)

    def test_configuration_error_from_missing_yaml_propagates(self, tmp_path):
        missing = tmp_path / "no_such_file.yaml"
        pipeline = ValidDatasetPipeline(study_yaml_path=missing)
        with pytest.raises(ConfigurationError):
            pipeline.run(RULE_ID, DOMAIN)


# ---------------------------------------------------------------------------
# main.main()
# ---------------------------------------------------------------------------

class TestMain:
    def _run_main(self, pipeline_run_side_effect=None, pipeline_run_return=None):
        """Patch ValidDatasetPipeline.run and call main.main()."""
        import main as main_module

        with patch.object(
            ValidDatasetPipeline,
            "run",
            side_effect=pipeline_run_side_effect,
            return_value=pipeline_run_return or Path("/out/DM.csv"),
        ):
            return main_module.main()

    def test_returns_0_on_success(self):
        assert self._run_main() == 0

    def test_returns_1_on_framework_error(self):
        assert self._run_main(pipeline_run_side_effect=FrameworkError("boom")) == 1

    def test_returns_1_on_unexpected_exception(self):
        assert self._run_main(pipeline_run_side_effect=RuntimeError("unexpected")) == 1

    def test_start_run_called_with_rule_id(self):
        import main as main_module
        with patch.object(ValidDatasetPipeline, "run", return_value=Path("/out/DM.csv")):
            with patch("main.start_run") as mock_start:
                main_module.main()
                mock_start.assert_called_once_with(main_module._RULE_ID)

    def test_end_run_called_with_passed_true_on_success(self):
        import main as main_module
        with patch.object(ValidDatasetPipeline, "run", return_value=Path("/out/DM.csv")):
            with patch("main.end_run") as mock_end:
                main_module.main()
                mock_end.assert_called_once_with(main_module._RULE_ID, passed=True)

    def test_end_run_called_with_passed_false_on_framework_error(self):
        import main as main_module
        with patch.object(ValidDatasetPipeline, "run", side_effect=FrameworkError("x")):
            with patch("main.end_run") as mock_end:
                main_module.main()
                mock_end.assert_called_once_with(main_module._RULE_ID, passed=False)

    def test_end_run_called_with_passed_false_on_unexpected_error(self):
        import main as main_module
        with patch.object(ValidDatasetPipeline, "run", side_effect=RuntimeError("x")):
            with patch("main.end_run") as mock_end:
                main_module.main()
                mock_end.assert_called_once_with(main_module._RULE_ID, passed=False)
