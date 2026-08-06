"""
RuleLoader for the SDTM Test Dataset Generation Framework.

Purpose:
    Reads a rule YAML configuration file, validates its structure and values,
    and returns a strongly typed RuleConfig instance. Knows nothing about
    domains, variables, or dataset generation.

Workflow:
    1. Resolve the rule YAML path from settings.RULES_DIR / '<rule_id>.yaml'.
    2. Load and parse the YAML file.
    3. Validate required keys are present and values are well-formed.
    4. Return a populated RuleConfig dataclass.

Expected Input:  FDA Validator rule ID string (e.g. 'SD0002').
Expected Output: RuleConfig instance.
"""

from pathlib import Path

import yaml

from dataset_generation.config import settings
from dataset_generation.models.rule_config import RuleConfig
from dataset_generation.utils.exceptions import ConfigurationError
from dataset_generation.utils.file_utils import assert_file_exists
from dataset_generation.utils.logger import info

_REQUIRED_KEYS: frozenset[str] = frozenset(
    {"rule_id", "description", "domain_scope", "variable_filter", "shacl_file"}
)

# Supported values for domain_scope when supplied as a plain string.
_DOMAIN_SCOPE_KEYWORDS: frozenset[str] = frozenset({"ALL"})


class RuleLoader:
    """Loads and validates a rule YAML file into a RuleConfig instance.

    Responsibilities:
        - File I/O and YAML parsing.
        - Structural validation (required keys present).
        - Value validation (correct types and recognised values).
        - Construction of a RuleConfig dataclass.

    This class never inspects variable names, domain names, or filter values
    beyond confirming they are the correct Python types.

    Usage:
        config = RuleLoader().load("SD0002")
    """

    def load(self, rule_id: str, rules_dir: Path | None = None) -> RuleConfig:
        """Load the YAML configuration for a given rule ID.

        Args:
            rule_id:   FDA Validator rule identifier (e.g. 'SD0002').
            rules_dir: Optional override for the rules directory.
                       Defaults to settings.RULES_DIR.

        Returns:
            Populated and validated RuleConfig instance.

        Raises:
            ConfigurationError: If the file is missing, malformed, has missing
                                 keys, or contains invalid values.
        """
        path = (rules_dir or settings.RULES_DIR) / f"{rule_id.lower()}.yaml"
        raw = self._parse_yaml(path)
        self._validate_keys(raw, path)
        self._validate_values(raw, path)

        config = RuleConfig(
            rule_id=raw["rule_id"],
            description=raw["description"],
            domain_scope=raw["domain_scope"],
            variable_filter=raw["variable_filter"],
            shacl_file=raw["shacl_file"],
        )
        info(f"Rule loaded: {config.rule_id} | scope={config.domain_scope} | "
             f"filter={config.variable_filter}")
        return config

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_yaml(path: Path) -> dict:
        """Load and parse a YAML file into a dict.

        Args:
            path: Path to the YAML file.

        Returns:
            Parsed YAML content as a dict.

        Raises:
            ConfigurationError: If the file is missing or cannot be parsed.
        """
        assert_file_exists(path)
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ConfigurationError(
                    f"Expected a YAML mapping in '{path}', got {type(data).__name__}."
                )
            return data
        except yaml.YAMLError as exc:
            raise ConfigurationError(
                f"Failed to parse rule YAML '{path}': {exc}"
            ) from exc

    @staticmethod
    def _validate_keys(raw: dict, path: Path) -> None:
        """Assert all required top-level keys are present.

        Args:
            raw:  Parsed YAML dict.
            path: Source file path (used in error messages).

        Raises:
            ConfigurationError: If any required key is missing.
        """
        missing = _REQUIRED_KEYS - raw.keys()
        if missing:
            raise ConfigurationError(
                f"Rule YAML '{path}' is missing required keys: {sorted(missing)}"
            )

    @staticmethod
    def _validate_values(raw: dict, path: Path) -> None:
        """Validate the types and values of key fields.

        Checks:
            - rule_id and description are non-empty strings.
            - domain_scope is either a recognised keyword string or a
              non-empty list of strings.
            - variable_filter is a non-empty dict.
            - shacl_file is a non-empty string.

        Args:
            raw:  Parsed YAML dict.
            path: Source file path (used in error messages).

        Raises:
            ConfigurationError: If any value fails validation.
        """
        for key in ("rule_id", "description", "shacl_file"):
            if not isinstance(raw[key], str) or not raw[key].strip():
                raise ConfigurationError(
                    f"Rule YAML '{path}': '{key}' must be a non-empty string."
                )

        scope = raw["domain_scope"]
        if isinstance(scope, str):
            if scope.upper() not in _DOMAIN_SCOPE_KEYWORDS:
                raise ConfigurationError(
                    f"Rule YAML '{path}': 'domain_scope' string value '{scope}' "
                    f"is not recognised. Allowed keywords: {sorted(_DOMAIN_SCOPE_KEYWORDS)}"
                )
        elif isinstance(scope, list):
            if not scope or not all(isinstance(d, str) and d.strip() for d in scope):
                raise ConfigurationError(
                    f"Rule YAML '{path}': 'domain_scope' list must be a "
                    f"non-empty list of non-empty strings."
                )
        else:
            raise ConfigurationError(
                f"Rule YAML '{path}': 'domain_scope' must be a string or list, "
                f"got {type(scope).__name__}."
            )

        vf = raw["variable_filter"]
        if not isinstance(vf, dict) or not vf:
            raise ConfigurationError(
                f"Rule YAML '{path}': 'variable_filter' must be a non-empty mapping."
            )
