"""
RuleAnalyzer for the SDTM Test Dataset Generation Framework.

Purpose:
    Orchestrates the metadata processing pipeline for one FDA Validator rule
    and one SDTM domain.  Produces a DomainModel whose:

        variables      — FULL ordered set of every variable in the domain
                          (drives DatasetGenerator / RecordBuilder).
        rule_variables — FILTERED subset matching the rule's variable_filter
                          (reserved for RuleMutator and coverage reporting).

    The rule filter identifies which variables are rule *targets*; it does
    NOT control which columns appear in the generated dataset.

Workflow:
    1. RuleLoader       → reads rule YAML            → RuleConfig
    2. MetadataProvider → loads all domain variables  → list[SDTMVariable]
    3. VariableFilter   → applies variable_filter     → list[SDTMVariable]
    4. Returns DomainModel(domain,
                           variables=all_variables,
                           rule_variables=filtered)

Assumptions:
    - domain_scope: ALL resolves to all domains in domain_metadata.yaml.
    - Variables absent from the per-domain YAML are skipped with a warning.
    - Domains that yield no variables at all are skipped with a warning.
    - An empty rule_variables list is allowed (warns but does not raise).

Expected Input:  rule_id (str), domain (str).
Expected Output: DomainModel instance.
"""

from dataset_generation.config.metadata.providers.base import MetadataProvider
from dataset_generation.config.metadata.providers.yaml_provider import YamlMetadataProvider
from dataset_generation.analyzers.rule_loader import RuleLoader
from dataset_generation.analyzers.variable_filter import VariableFilter
from dataset_generation.models.domain_model import DomainModel
from dataset_generation.models.rule_config import RuleConfig
from dataset_generation.models.variable import SDTMVariable
from dataset_generation.utils.exceptions import RuleAnalysisError, VariableMappingError
from dataset_generation.utils.logger import info, warning


class RuleAnalyzer:
    """Orchestrates rule loading, metadata retrieval, and variable filtering.

    Produces a DomainModel for a given rule/domain combination.  The model
    always contains the complete domain variable list; the rule filter result
    is stored separately in rule_variables for downstream mutation/reporting.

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

        The returned model always contains every variable defined in the
        domain metadata (variables).  The rule_variables field holds only
        the subset that matches the rule's variable_filter.

        Args:
            rule_id: FDA Validator rule identifier (e.g. 'SD0002').
            domain:  SDTM domain name (e.g. 'DM').

        Returns:
            DomainModel with variables=full set, rule_variables=filtered set.

        Raises:
            RuleAnalysisError: If the domain is out of scope or has no
                               variables at all in the metadata.
        """
        rule_config = self._load_rule(rule_id)
        domain_upper = domain.upper()

        self._assert_domain_in_scope(rule_config, domain_upper)

        all_variables = self._load_variables(domain_upper)
        if not all_variables:
            raise RuleAnalysisError(
                f"Domain '{domain_upper}' has no variables in metadata."
            )
        info(f"Domain loaded: {domain_upper} | Variables found: {len(all_variables)}")

        rule_vars = self._variable_filter.apply(
            rule_config.variable_filter, all_variables
        )
        info(
            f"Rule targets: {len(rule_vars)} variable(s) matched filter "
            f"{rule_config.variable_filter} for {rule_id}/{domain_upper}"
        )
        if not rule_vars:
            warning(
                f"No variables matched filter {rule_config.variable_filter} "
                f"for domain '{domain_upper}' under rule '{rule_id}'."
            )

        model = DomainModel(
            domain=domain_upper,
            variables=tuple(all_variables),
            rule_variables=tuple(rule_vars),
        )
        info(
            f"DomainModel built: {rule_id}/{domain_upper} — "
            f"{model.variable_count} total variable(s), "
            f"{len(rule_vars)} rule target(s): {model.rule_variable_names}"
        )
        return model

    def analyze_all(self, rule_id: str) -> list[DomainModel]:
        """Analyze all domains in scope for a rule.

        Domains whose variable file is missing or that have no variables
        are skipped with a warning rather than raising.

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
