from pathlib import Path

import yaml

from analyzers.rule_analyzer import RuleAnalyzer
from dataset_generation.record_builder import RecordBuilder

study_path = Path("config/study/study.yaml")
study_config = yaml.safe_load(study_path.read_text(encoding="utf-8"))

model = RuleAnalyzer().analyze("SD0002", "AE")
builder = RecordBuilder()

print(f"Using study config: {study_path}")
print(f"Total variables: {len(model.variables)}")

sample_variable = next(variable for variable in model.variables if variable.name == "AETERM")
print(f"Direct ValueFactory debug for {sample_variable.name}:")
value = builder._factory.generate_value(sample_variable, study_config, "AE", 1)
print(value)

print("\nFull RecordBuilder debug:")
record = builder.build(model, study_config, 1)
print({key: record[key] for key in list(record.keys())[:8]})