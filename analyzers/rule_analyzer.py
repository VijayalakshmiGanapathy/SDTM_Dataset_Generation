"""
RuleAnalyzer for the SDTM Test Dataset Generation Framework.

Purpose:
    Orchestrates the metadata processing pipeline for one FDA Validator rule
    and one SDTM domain. Delegates every concern to a dedicated collaborator
    and contains no business logic of its own.

Workflow:
    1. RuleLoader       → reads rule YAML            → RuleConfig
    2. MetadataProvider → loads domain variable list → list[str]
    3. MetadataProvider → loads variable metadata    → list[SDTMVariable]
    4. VariableFilter   → applies variable_filter    → list[SDTMVariable]
    5. Returns DomainModel(domain, variables)

Assumptions:
    - domain_scope: ALL resolves to all domains in domain_metadata.yaml.
    - Variables absent from the per-domain YAML are skipped with a warning.
    - Domains that yield no variables after filtering are skipped with a warning.

Expected Input:  rule_id (str), domain (str).
Expected Output: DomainModel instance.
"""

from metadata.providers.base import MetadataProvider
from metadata.providers.yaml_provider import YamlMetadataProvider
from analyzers.rule_loader import RuleLoader
from analyzers.variable_filter import VariableFilter
from models.domain_model import DomainModel
from models.rule_config import RuleConfig
from models.variable import SDTMVariable
from utils.exceptions import RuleAnalysisError, VariableMappingError
from utils.logger import info, warning


class RuleAnalyzer:
    """Orchestrates rule loading, metadata retrieval, and variable filtering.

    Produces a DomainModel for a given rule/domain combination. Contains no
    knowledge of specific rules, domains, or filter criteria — all behaviour
    is driven by the rule YAML configuration.

    Args:
        provider:        MetadataProvider instance. Defaults to YamlMetadataProvider.
        rule_loader:     RuleLoader instance. Defaults to RuleLoader().
        variable_filter: VariableFilter instance. Defaults to VariableFilter().

    Usage:
        model  = RuleAnalyzer().analyze("SD0002", "DM")
        models = RuleAnalyzer().analyze_all("SD0002")
    """

    def __init__(
        self,
        provider: MetadataProvider | None = None,
        rule_loader: RuleLoader | None = None,
        variable_filter: VariableFilter | None = None,
    ) -> None:
        self._provider = provider or YamlMetadataProvider()
        self._rule_loader = rule_loader or RuleLoader()
        self._variable_filter = variable_filter or VariableFilter()

    def analyze(self, rule_id: str, domain: str) -> DomainModel:
        """Analyze one rule/domain combination and return a DomainModel.

        Args:
            rule_id: FDA Validator rule identifier (e.g. 'SD0002').
            domain:  SDTM domain name (e.g. 'DM').

        Returns:
            DomainModel containing the domain name and its filtered variables.

        Raises:
            RuleAnalysisError: If the domain is out of scope, or no variables
                               remain after filtering.
        """
        rule_config = self._load_rule(rule_id)
        domain_upper = domain.upper()

        self._assert_domain_in_scope(rule_config, domain_upper)

        all_variables = self._load_variables(domain_upper)
        info(f"Domain loaded: {domain_upper} | Variables found: {len(all_variables)}")

        filtered = self._variable_filter.apply(rule_config.variable_filter, all_variables)
        info(f"Variables selected: {len(filtered)} | Filter: {rule_config.variable_filter}")

        if not filtered:
            raise RuleAnalysisError(
                f"No variables matched filter {rule_config.variable_filter} "
                f"for domain '{domain_upper}' under rule '{rule_id}'."
            )

        model = DomainModel(domain=domain_upper, variables=tuple(filtered))
        info(
            f"Filtering completed: {rule_id} / {domain_upper} → "
            f"{model.variable_count} variable(s): {model.variable_names}"
        )
        return model

    def analyze_all(self, rule_id: str) -> list[DomainModel]:
        """Analyze all domains in scope for a rule.

        Domains whose variable file is missing or that yield no filtered
        variables are skipped with a warning rather than raising.

        Args:
            rule_id: FDA Validator rule identifier (e.g. 'SD0002').

        Returns:
            List of DomainModel instances, one per successfully resolved domain.
        """
        rule_config = self._load_rule(rule_id)
        domains = self._resolve_domains(rule_config)
        info(f"Rule loaded: {rule_config.rule_id} | Domains in scope: {len(domains)}")

        results: list[DomainModel] = []
        for domain in domains:
            try:
                results.append(self.analyze(rule_id, domain))
            except (RuleAnalysisError, VariableMappingError) as exc:
                warning(f"Skipping domain '{domain}': {exc}")

        info(
            f"Analysis complete: {rule_id} | "
            f"{len(results)}/{len(domains)} domain(s) resolved."
        )
        return results

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _load_rule(self, rule_id: str) -> RuleConfig:
        """Load and return the RuleConfig for the given rule ID.

        Raises:
            RuleAnalysisError: Wraps any exception raised by RuleLoader.
        """
        try:
            return self._rule_loader.load(rule_id)
        except Exception as exc:
            raise RuleAnalysisError(
                f"Failed to load rule configuration for '{rule_id}': {exc}"
            ) from exc

    def _resolve_domains(self, rule_config: RuleConfig) -> list[str]:
        """Return the list of domain names the rule applies to.

        Args:
            rule_config: Parsed rule configuration.

        Returns:
            List of uppercase domain name strings.
        """
        if rule_config.applies_to_all_domains:
            return self._provider.get_domains()
        return [d.upper() for d in rule_config.domain_scope]

    def _load_variables(self, domain: str) -> list[SDTMVariable]:
        """Load all SDTMVariable instances for a domain in SDTMIG order.

        Variables whose metadata cannot be retrieved are skipped with a warning.

        Args:
            domain: SDTM domain name in uppercase.

        Returns:
            List of SDTMVariable instances.
        """
        variable_names = self._provider.get_domain_variables(domain)
        variables: list[SDTMVariable] = []

        for name in variable_names:
            try:
                variables.append(self._provider.get_variable_metadata(domain, name))
            except VariableMappingError as exc:
                warning(f"Skipping variable '{domain}.{name}': {exc}")

        return variables

    @staticmethod
    def _assert_domain_in_scope(rule_config: RuleConfig, domain: str) -> None:
        """Assert the domain is within the rule's declared scope.

        Args:
            rule_config: Parsed rule configuration.
            domain:      SDTM domain name in uppercase.

        Raises:
            RuleAnalysisError: If the domain is not in scope.
        """
        if rule_config.applies_to_all_domains:
            return
        if domain not in [d.upper() for d in rule_config.domain_scope]:
            raise RuleAnalysisError(
                f"Domain '{domain}' is not in scope for rule "
                f"'{rule_config.rule_id}'. Scope: {rule_config.domain_scope}"
            )
