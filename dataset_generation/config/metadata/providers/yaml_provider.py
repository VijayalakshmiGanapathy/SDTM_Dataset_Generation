"""
YAML metadata provider for the SDTM Test Dataset Generation Framework.

Purpose:
    Implements the MetadataProvider interface by loading SDTM domain and
    variable metadata from YAML files on the local filesystem.

Workflow:
    1. domain_metadata.yaml is loaded once at construction and cached.
    2. Per-domain variable YAML files (config/metadata/variables/<DOMAIN>.yaml)
       are loaded lazily on first access and cached — no repeated file I/O.
    3. All public methods query the cached data and return typed models.

Assumptions:
    - domain_metadata.yaml lives at settings.METADATA_DIR / 'domain_metadata.yaml'.
    - Per-domain variable files live at settings.METADATA_DIR / 'variables/<DOMAIN>.yaml'.
    - Each variable file has the structure: <DOMAIN>: { <VAR>: { label, role, core, ... } }
    - Domain and variable names are uppercase in all YAML files.

Expected Input:  Optional path overrides for domain_metadata.yaml and variables dir.
Expected Output: SDTMVariable instances, domain/variable name lists, boolean guards.
"""

from dataclasses import fields as dataclass_fields
from pathlib import Path

import yaml

from dataset_generation.config import settings
from .base import MetadataProvider
from dataset_generation.models.variable import SDTMVariable
from dataset_generation.utils.exceptions import VariableMappingError
from dataset_generation.utils.file_utils import assert_file_exists
from dataset_generation.utils.logger import info

# Set of valid SDTMVariable attribute names — used to validate filter keys.
_SDTM_VARIABLE_ATTRIBUTES: frozenset[str] = frozenset(
    f.name for f in dataclass_fields(SDTMVariable)
)


class YamlMetadataProvider(MetadataProvider):
    """Metadata provider that reads SDTM metadata from YAML files.

    domain_metadata.yaml is loaded once at construction. Per-domain variable
    files are loaded lazily on first access and cached for all subsequent calls.

    Args:
        domain_metadata_path: Path to domain_metadata.yaml.
                              Defaults to settings.METADATA_DIR / 'domain_metadata.yaml'.
        variables_dir:        Directory containing per-domain variable YAML files.
                              Defaults to settings.METADATA_DIR / 'variables'.
    """

    def __init__(
        self,
        domain_metadata_path: Path | None = None,
        variables_dir: Path | None = None,
    ) -> None:
        self._domain_data: dict = self._load_yaml(
            domain_metadata_path
            or settings.METADATA_DIR / "domain_metadata.yaml"
        )
        self._variables_dir: Path = (
            variables_dir or settings.METADATA_DIR / "variables"
        )
        self._variable_cache: dict[str, dict] = {}
        info(
            f"YamlMetadataProvider initialised — "
            f"{len(self._domain_data)} domain(s) loaded from domain metadata."
        )

    # ------------------------------------------------------------------
    # Domain-level queries
    # ------------------------------------------------------------------

    def get_domains(self) -> list[str]:
        """Return all domain names available in domain_metadata.yaml.

        Returns:
            Sorted list of domain name strings.

        Raises:
            VariableMappingError: If the domain metadata is empty or malformed.
        """
        if not self._domain_data:
            raise VariableMappingError("Domain metadata is empty or could not be loaded.")
        return sorted(self._domain_data.keys())

    def has_domain(self, domain: str) -> bool:
        """Return True if the domain exists in domain_metadata.yaml.

        Args:
            domain: SDTM domain name (case-insensitive).

        Returns:
            True if the domain is present, False otherwise.
        """
        return domain.upper() in self._domain_data

    # ------------------------------------------------------------------
    # Variable-level queries
    # ------------------------------------------------------------------

    def get_domain_variables(self, domain: str) -> list[str]:
        """Return all variable names defined for a given domain.

        Args:
            domain: SDTM domain name (case-insensitive).

        Returns:
            Ordered list of variable name strings in SDTMIG definition order.

        Raises:
            VariableMappingError: If the domain is not found in domain metadata.
        """
        key = domain.upper()
        self._assert_domain_exists(key)
        return self._domain_data[key].get("variables", [])

    def get_variable_metadata(self, domain: str, variable: str) -> SDTMVariable:
        """Return SDTMIG v3.4 metadata for a specific domain variable.

        Args:
            domain:   SDTM domain name (case-insensitive).
            variable: Variable name (case-insensitive).

        Returns:
            SDTMVariable instance populated from the per-domain YAML file.

        Raises:
            VariableMappingError: If the domain file or variable is not found.
        """
        domain_key = domain.upper()
        variable_key = variable.upper()

        domain_vars = self._load_domain_variable_data(domain_key)

        if variable_key not in domain_vars:
            raise VariableMappingError(
                f"Variable '{variable_key}' not found in domain '{domain_key}'."
            )

        return self._build_variable(domain_key, variable_key, domain_vars[variable_key])

    def get_all_variable_metadata(self, domain: str) -> list[SDTMVariable]:
        """Return metadata for every variable in a domain, in SDTMIG order.

        Uses the variable order defined in domain_metadata.yaml to preserve
        the canonical SDTMIG sequence. Variables present in the variable YAML
        but absent from domain_metadata.yaml are excluded.

        Args:
            domain: SDTM domain name (case-insensitive).

        Returns:
            Ordered list of SDTMVariable instances.

        Raises:
            VariableMappingError: If the domain is not found.
        """
        domain_key = domain.upper()
        self._assert_domain_exists(domain_key)

        ordered_names = self.get_domain_variables(domain_key)
        domain_vars = self._load_domain_variable_data(domain_key)

        variables = [
            self._build_variable(domain_key, name, domain_vars[name])
            for name in ordered_names
            if name in domain_vars
        ]

        info(f"Loaded {len(variables)} variable(s) for domain '{domain_key}'.")
        return variables

    def get_variables_by_filter(self, domain: str, **filters: object) -> list[SDTMVariable]:
        """Return variables whose attributes match all supplied filter criteria.

        Filters are combined with AND logic. Each keyword argument must be a
        valid SDTMVariable attribute name. The method is fully generic — no
        filter key or value is hardcoded.

        Args:
            domain:   SDTM domain name (case-insensitive).
            **filters: Attribute-value pairs (e.g. core='Req', role='Timing',
                       data_type='Char', origin='Derived').

        Returns:
            Ordered list of matching SDTMVariable instances.

        Raises:
            VariableMappingError: If the domain is not found or a filter key
                                  is not a valid SDTMVariable attribute.

        Examples:
            provider.get_variables_by_filter("DM", core="Req")
            provider.get_variables_by_filter("DM", role="Timing")
            provider.get_variables_by_filter("DM", data_type="Char", origin="Derived")
        """
        self._validate_filter_keys(filters)

        variables = self.get_all_variable_metadata(domain)
        result = [
            v for v in variables
            if all(getattr(v, attr, None) == value for attr, value in filters.items())
        ]

        info(
            f"Filtered {len(result)}/{len(variables)} variable(s) in '{domain.upper()}' "
            f"using filter {filters}."
        )
        return result

    def get_required_variables(self, domain: str) -> list[SDTMVariable]:
        """Return all variables whose core attribute is 'Req'.

        Convenience wrapper around get_variables_by_filter(domain, core='Req').

        Args:
            domain: SDTM domain name (case-insensitive).

        Returns:
            Ordered list of required SDTMVariable instances.

        Raises:
            VariableMappingError: If the domain is not found.
        """
        return self.get_variables_by_filter(domain, core="Req")

    def has_variable(self, domain: str, variable: str) -> bool:
        """Return True if the variable exists in the domain's variable YAML.

        Args:
            domain:   SDTM domain name (case-insensitive).
            variable: Variable name (case-insensitive).

        Returns:
            True if the variable is present, False otherwise.
        """
        try:
            domain_vars = self._load_domain_variable_data(domain.upper())
            return variable.upper() in domain_vars
        except VariableMappingError:
            return False

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _load_domain_variable_data(self, domain: str) -> dict:
        """Return the variable dict for a domain, loading and caching if needed.

        Args:
            domain: SDTM domain name in uppercase.

        Returns:
            Dict mapping variable names to their raw metadata dicts.

        Raises:
            VariableMappingError: If the domain YAML file cannot be loaded.
        """
        if domain in self._variable_cache:
            info(f"Cache hit: variable metadata for domain '{domain}'.")
            return self._variable_cache[domain]

        info(f"Cache miss: loading variable metadata for domain '{domain}'.")
        path = self._variables_dir / f"{domain}.yaml"
        raw = self._load_yaml(path)

        if domain not in raw:
            raise VariableMappingError(
                f"Expected top-level key '{domain}' not found in '{path}'."
            )

        self._variable_cache[domain] = raw[domain]
        info(f"Loaded {len(raw[domain])} variable(s) from '{path.name}'.")
        return self._variable_cache[domain]

    def _assert_domain_exists(self, domain: str) -> None:
        """Raise VariableMappingError if the domain is not in domain_metadata.

        Args:
            domain: SDTM domain name in uppercase.

        Raises:
            VariableMappingError: If the domain is not found.
        """
        if domain not in self._domain_data:
            raise VariableMappingError(
                f"Domain '{domain}' not found in domain metadata. "
                f"Available domains: {sorted(self._domain_data.keys())}"
            )

    @staticmethod
    def _validate_filter_keys(filters: dict) -> None:
        """Assert all filter keys are valid SDTMVariable attribute names.

        Args:
            filters: Dict of attribute-value pairs from get_variables_by_filter.

        Raises:
            VariableMappingError: If any key is not a valid SDTMVariable attribute.
        """
        unknown = set(filters.keys()) - _SDTM_VARIABLE_ATTRIBUTES
        if unknown:
            raise VariableMappingError(
                f"Invalid filter attribute(s): {sorted(unknown)}. "
                f"Valid SDTMVariable attributes: {sorted(_SDTM_VARIABLE_ATTRIBUTES)}"
            )

    @staticmethod
    def _build_variable(domain: str, name: str, meta: dict) -> SDTMVariable:
        """Construct an SDTMVariable from a raw metadata dict.

        Args:
            domain: SDTM domain name in uppercase.
            name:   Variable name in uppercase.
            meta:   Raw metadata dict from the YAML file.

        Returns:
            Populated SDTMVariable instance.
        """
        return SDTMVariable(
            domain=domain,
            name=name,
            label=meta.get("label", ""),
            role=meta.get("role", ""),
            core=meta.get("core", "Perm"),
            data_type=meta.get("data_type", "Char"),
            origin=meta.get("origin", ""),
            length=meta.get("length"),
            codelist=meta.get("codelist"),
        )

    @staticmethod
    def _load_yaml(path: Path) -> dict:
        """Load and parse a YAML file, returning its contents as a dict.

        Args:
            path: Path to the YAML file.

        Returns:
            Parsed YAML content as a dictionary.

        Raises:
            VariableMappingError: If the file does not exist or cannot be parsed.
        """
        assert_file_exists(path)
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise VariableMappingError(
                    f"Expected a YAML mapping at the top level of '{path}', "
                    f"got {type(data).__name__}."
                )
            return data
        except yaml.YAMLError as exc:
            raise VariableMappingError(
                f"Failed to parse YAML file '{path}': {exc}"
            ) from exc
