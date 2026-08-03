"""
Unit tests for dataset_generation/generators/base_generator.py.

Covers:
    - BaseGenerator cannot be instantiated directly
    - Concrete subclass must implement generate()
    - Concrete subclass satisfying the contract can be instantiated
"""

import pytest


class TestBaseGeneratorInterface:
    def test_cannot_instantiate_directly(self):
        from dataset_generation.generators.base_generator import BaseGenerator
        with pytest.raises(TypeError):
            BaseGenerator()  # type: ignore[abstract]

    def test_subclass_without_generate_cannot_be_instantiated(self):
        from dataset_generation.generators.base_generator import BaseGenerator

        class Incomplete(BaseGenerator):
            pass

        with pytest.raises(TypeError):
            Incomplete()

    def test_concrete_subclass_can_be_instantiated(self):
        from dataset_generation.generators.base_generator import BaseGenerator

        class Concrete(BaseGenerator):
            def generate(self, variable, study_config, domain, subject_num):
                return "value"

        assert Concrete() is not None

    def test_concrete_subclass_generate_is_callable(self, study_config):
        from dataset_generation.generators.base_generator import BaseGenerator
        from tests.conftest import make_variable

        class Concrete(BaseGenerator):
            def generate(self, variable, study_config, domain, subject_num):
                return "test"

        result = Concrete().generate(make_variable("STUDYID"), study_config, "DM", 1)
        assert result == "test"
